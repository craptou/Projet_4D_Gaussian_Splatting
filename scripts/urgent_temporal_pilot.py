"""Short actor-only temporal trial using the pinned 4DGS deformation network."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw
import torch
from train_background_first import Population,joined,fingerprint,ROOT
from arguments import ModelHiddenParams
from scene.deformation import deform_network
from scene.cameras import Camera
from utils.graphics_utils import focal2fov
from gaussian_renderer import render


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--steps',type=int,default=3000)
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/urgent-temporal-2026-12-03')
    parser.add_argument('--source',type=Path,default=ROOT/'data/processed/true-skate-paired-2026-12-03')
    parser.add_argument('--resume',type=Path)
    parser.add_argument('--progress-every',type=int,default=250)
    parser.add_argument('--checkpoint-every',type=int,default=2000)
    args=parser.parse_args();out=args.output;out.mkdir(exist_ok=False,parents=True)
    if min(args.steps,args.progress_every,args.checkpoint_every)<=0:raise ValueError('Counts must be positive')
    (out/'worker.pid').write_text(str(os.getpid()))
    torch.manual_seed(42);torch.set_num_threads(4);rng=np.random.default_rng(42)
    original=ROOT/'outputs/background-densification-20261203-171906-082718Z'
    source=args.source.resolve()
    static=json.loads((original/'result.json').read_text());manifest=json.loads((source/'manifest.json').read_text())
    manifest_hash=hashlib.sha256((source/'manifest.json').read_bytes()).hexdigest()
    reference_hashes={name:hashlib.sha256((original/name).read_bytes()).hexdigest() for name in ['background.pt','frozen-actor.pt']}
    sample_count=len({r['time'] for r in manifest['frames']})
    def restore(name):
        state=torch.load(original/name,map_location='cuda')
        p=Population(state['xyz'].cpu().numpy(),np.full((len(state['xyz']),3),.5))
        p.load_state_dict(state);p.requires_grad_(False);return p
    bg=restore('background.pt');actor=restore('frozen-actor.pt')
    before=fingerprint(bg);actor_before=fingerprint(actor)
    hp=argparse.ArgumentParser();ModelHiddenParams(hp);hidden=hp.parse_args([])
    hidden.net_width=64;hidden.defor_depth=1;hidden.multires=[1,2]
    hidden.kplanes_config=dict(grid_dimensions=2,input_coordinate_dim=4,output_coordinate_dim=16,resolution=[32,32,32,sample_count])
    hidden.no_do=True;hidden.no_dshs=True
    network=deform_network(hidden).cuda()
    low=actor.xyz.detach().min(0).values-.5;high=actor.xyz.detach().max(0).values+.5
    network.deformation_net.set_aabb(high.cpu().tolist(),low.cpu().tolist())
    network.cuda()  # The upstream AABB setter creates a CPU Parameter.
    optimizer=torch.optim.Adam([{'params':network.get_mlp_parameters(),'lr':.0005},
                                {'params':network.get_grid_parameters(),'lr':.0016}])
    width,height=282,610;data=[]
    for i,r in enumerate(manifest['frames']):
        if r['camera_id'] not in static['training_cameras']+['view11']:continue
        with Image.open(source/r['image_path']) as im:
            gt=torch.tensor(np.array(im.convert('RGB').resize((width,height),Image.Resampling.LANCZOS))/255,
                            dtype=torch.float32,device='cuda').permute(2,0,1)
        with Image.open(source/r['candidate_mask_path']) as im:
            mask=torch.tensor(np.array(im.resize((width,height),Image.Resampling.NEAREST))>0,device='cuda')
        if not mask.any():raise ValueError('Empty candidate mask')
        pose=np.array(r['world_to_camera']);pose[:,3]*=4;f=r['intrinsics'][0]
        camera=Camera(i,pose[:,:3].T,pose[:,3],focal2fov(f,563),focal2fov(f,1218),gt,
            torch.ones((1,height,width),device='cuda'),r['camera_id'],i,time=r['time'])
        data.append(dict(r=r,gt=gt,mask=mask,camera=camera))
    train=[d for d in data if d['r']['split']=='train'];test=[d for d in data if d['r']['split']=='test']
    train.sort(key=lambda d:(d['r']['camera_id'],d['r']['time']));test.sort(key=lambda d:d['r']['time'])
    assert len(train)==len(static['training_cameras'])*sample_count and len(test)==sample_count
    canonical=manifest.get('canonical_time',.75)
    base=(actor.xyz,actor.scale,actor.rotation,actor.opacity,actor.sh)
    def deformed(t):
        times=torch.full((len(actor.xyz),1),float(t),device='cuda')
        ref=torch.full_like(times,canonical)
        changed=network(*base,times);anchor=network(*base,ref)
        return tuple(v+(a-b) for v,a,b in zip(base,changed,anchor))
    pipeline=SimpleNamespace(debug=False,compute_cov3D_python=False,convert_SHs_python=False)
    black=torch.zeros(3,device='cuda')
    def draw(d,t=None,frozen=False):
        model=joined(bg,actor)
        if not frozen:
            xyz,scale,rot,opacity,sh=deformed(d['r']['time'] if t is None else t)
            model.get_xyz=torch.cat([bg.xyz,xyz]);model._scaling=torch.cat([bg.scale,scale])
            model._rotation=torch.cat([bg.rotation,rot]);model._opacity=torch.cat([bg.opacity,opacity])
            model.get_features=torch.cat([bg.sh,sh])
        return render(d['camera'],model,pipeline,black,stage='coarse')['render']
    history=[];checkpoint_metrics=[];started=time.monotonic();order=[];first_step=0
    if args.resume:
        saved=torch.load(args.resume,map_location='cpu')
        if saved['manifest_sha256']!=manifest_hash or saved['reference_hashes']!=reference_hashes:
            raise ValueError('Resume inputs differ from checkpoint')
        if saved['total_steps']!=args.steps:raise ValueError('Resume requires the original total-step budget')
        network.load_state_dict(saved['network']);optimizer.load_state_dict(saved['optimizer'])
        first_step=saved['step'];order=saved['order'];rng.bit_generator.state=saved['rng_state']
        history=saved['history'];checkpoint_metrics=saved['checkpoint_metrics']
        if first_step>=args.steps:raise ValueError('Checkpoint already completed this budget')
        print('REPRISE a l etape',first_step,flush=True)
    print(f'TEMPOREL 4DGS: {len(train)} images apprentissage, {len(test)} validation, {args.steps} etapes; decor fige',flush=True)
    checkpoints=out/'checkpoints';checkpoints.mkdir()
    def checkpoint(step):
        with torch.no_grad():
            values=[]
            for d in test:
                pred=draw(d).clamp(0,1);error=(pred-d['gt']).square()
                values.append(dict(time=d['r']['time'],full_psnr_db=float(-10*error.mean().log10()),
                    mask_psnr_db=float(-10*error[:,d['mask']].mean().log10())))
            preview=pixels(draw(test[len(test)//2]))
            Image.fromarray(preview).save(checkpoints/f'preview-{step:06d}.png')
        assert before==fingerprint(bg) and actor_before==fingerprint(actor)
        checkpoint_metrics.append(dict(step=step,validation=values))
        payload=dict(step=step,total_steps=args.steps,network=network.state_dict(),optimizer=optimizer.state_dict(),
            manifest_sha256=manifest_hash,reference_hashes=reference_hashes,order=order,rng_state=rng.bit_generator.state,
            history=history,checkpoint_metrics=checkpoint_metrics)
        temporary=checkpoints/'writing.tmp'
        torch.save(payload,temporary);temporary.replace(checkpoints/f'step-{step:06d}.pt')
        print('SAUVEGARDE REPRENABLE',step,flush=True)
    def pixels(tensor):return (tensor.clamp(0,1).permute(1,2,0).detach().cpu().numpy()*255).round().astype(np.uint8)
    for step in range(first_step,args.steps):
        if step%len(train)==0:order=rng.permutation(len(train)).tolist()
        fraction=step/max(1,args.steps-1)
        for group,initial in zip(optimizer.param_groups,[.0005,.0016]):group['lr']=initial*(.1**fraction)
        d=train[order[step%len(train)]];optimizer.zero_grad(set_to_none=True)
        pred=draw(d);mask=d['mask'];loss=(pred-d['gt']).abs().mean()+.2*(pred[:,mask]-d['gt'][:,mask]).abs().mean()
        changed=deformed(d['r']['time'])
        regularizer=1e-4*sum((v-b).square().mean() for v,b in zip(changed[:3],base[:3]))
        (loss+regularizer).backward();torch.nn.utils.clip_grad_norm_(network.parameters(),1.)
        optimizer.step()
        if not torch.isfinite(loss+regularizer):raise ValueError('Non-finite loss; use the last completed checkpoint')
        if (step+1)%args.progress_every==0 or step+1==args.steps:
            elapsed=time.monotonic()-started;done=step+1-first_step;remaining=(args.steps-step-1)*elapsed/max(1,done)
            try:
                gpu=subprocess.check_output(['/usr/lib/wsl/lib/nvidia-smi','--query-gpu=utilization.gpu,memory.used',
                    '--format=csv,noheader,nounits'],text=True,timeout=3).strip()
            except (OSError,subprocess.SubprocessError):gpu='indisponible'
            row=dict(step=step+1,loss=float(loss),elapsed_seconds=elapsed,eta_seconds=remaining,gpu_percent_and_mib=gpu)
            history.append(row);(out/'progress.json').write_text(json.dumps(row,indent=2)+'\n')
            print(f'{step+1:,}/{args.steps:,} ({100*(step+1)/args.steps:.1f}%) | ecoule {elapsed/60:.1f} min | '
                  f'restant ~{remaining/60:.1f} min | perte {float(loss):.5f} | GPU % / MiB: {gpu}',flush=True)
        if (step+1)%args.checkpoint_every==0 or step+1 in {7000,15000,args.steps}:checkpoint(step+1)
    assert before==fingerprint(bg) and actor_before==fingerprint(actor)
    torch.save(network.state_dict(),out/'deformation.pt')
    metrics=[];gif=[];sheet=Image.new('RGB',(3*width,sample_count*(height+24)),'white');labels=ImageDraw.Draw(sheet)
    with torch.no_grad():
        anchor_error=max(float((a-b).abs().max()) for a,b in zip(deformed(canonical),base))
        assert anchor_error<1e-6
        for i,d in enumerate(test):
            temporal=draw(d).clamp(0,1);fixed=draw(d,frozen=True).clamp(0,1);gt=d['gt'];mask=d['mask']
            values={}
            for name,pred in [('temporal',temporal),('static_control',fixed)]:
                error=(pred-gt).square()
                values[name]=dict(full_psnr_db=float(-10*error.mean().log10()),mask_psnr_db=float(-10*error[:,mask].mean().log10()))
            metrics.append(dict(time=d['r']['time'],relative_seconds=d['r']['time_relative_to_score_seconds'],**values))
            frame=Image.new('RGB',(3*width,height+24),'white');fd=ImageDraw.Draw(frame)
            for col,(name,tensor) in enumerate([('Recorded',gt),('Temporal',temporal),('Static control',fixed)]):
                im=Image.fromarray(pixels(tensor));im.save(out/f'{i:02d}-{name.replace(" ","-")}.png')
                frame.paste(im,(col*width,24));fd.text((col*width+4,4),f'{name} / t={d["r"]["time"]:.2f}',fill='black')
                sheet.paste(im,(col*width,i*(height+24)+24));labels.text((col*width+4,i*(height+24)+4),f'{name} / t={d["r"]["time"]:.2f}',fill='black')
            gif.append(frame)
        gif[0].save(out/'observed-times.gif',save_all=True,append_images=gif[1:],duration=600,loop=0)
        sheet.save(out/'observed-times.jpg',quality=90)
        intermediate=[]
        for t in np.linspace(0,1,21):
            frame=Image.fromarray(pixels(draw(test[0],float(t))))
            intermediate.append(frame)
        intermediate[0].save(out/'interpolation-unvalidated.gif',save_all=True,append_images=intermediate[1:],duration=100,loop=0)
    report=dict(date='2026-12-03',training_images=len(train),training_cameras=static['training_cameras'],
        validation_camera='view11',validation_images=len(test),steps=args.steps,canonical_time=canonical,
        source_manifest_sha256=manifest_hash,reference_hashes=reference_hashes,resumed_from_step=first_step,
        upstream_network='third_party/4DGaussians/scene/deformation.py:deform_network',
        grid_resolution=[32,32,32,sample_count],multires=[1,2],background_unchanged=before==fingerprint(bg),
        actor_reference_unchanged=actor_before==fingerprint(actor),anchor_max_error=anchor_error,
        metrics=metrics,history=history,checkpoint_metrics=checkpoint_metrics,elapsed_seconds=time.monotonic()-started,
        limitations='Small-grid actor-only trial with supervised times and approximate synchronization/masks. Actor xyz/scale/quaternion deform; reference appearance and background frozen. Canonical anchoring adapts upstream deformation. Coarse rasterization follows explicit deformation. Interpolation lacks ground truth; no rigid tracking/rotation claim.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('COMPLETED:',len(metrics),'instants de validation; mesures dans',out/'report.json',flush=True)

if __name__=='__main__':main()
