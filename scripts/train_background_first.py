"""Bounded static Gaussian pilot: empty scene, frozen background, joint control.

Uses the pinned upstream coarse renderer with a small fixed Gaussian population.
No deformation network. Optional bounded background densification.
"""
import argparse,hashlib,json,math,os,subprocess,sys,time
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw
import torch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'third_party/4DGaussians'))
from gaussian_renderer import render
from scene.cameras import Camera
from utils.graphics_utils import focal2fov
from simple_knn._C import distCUDA2


class Population(torch.nn.Module):
    def __init__(self,xyz,rgb):
        super().__init__()
        xyz=torch.tensor(xyz,dtype=torch.float32,device='cuda')
        self.xyz=torch.nn.Parameter(xyz)
        colors=torch.tensor(rgb,dtype=torch.float32,device='cuda')
        self.sh=torch.nn.Parameter(((colors-.5)/.28209479177387814)[:,None,:])
        scale=distCUDA2(xyz.contiguous()).clamp_min(1e-6).sqrt().clamp_max(.3)
        self.scale=torch.nn.Parameter(scale[:,None].repeat(1,3).log())
        q=torch.zeros((len(xyz),4),device='cuda');q[:,0]=1
        self.rotation=torch.nn.Parameter(q)
        self.opacity=torch.nn.Parameter(torch.full((len(xyz),1),-2.,device='cuda'))

    def optimizer(self):
        return torch.optim.Adam([{'params':[self.xyz],'lr':.0005},
            {'params':[self.sh],'lr':.01},{'params':[self.scale],'lr':.003},
            {'params':[self.rotation],'lr':.001},{'params':[self.opacity],'lr':.02}],eps=1e-15)


def joined(*populations):
    cat=lambda key:torch.cat([getattr(p,key) for p in populations])
    xyz=cat('xyz')
    return SimpleNamespace(get_xyz=xyz,get_features=cat('sh'),_scaling=cat('scale'),
        _rotation=cat('rotation'),_opacity=cat('opacity'),
        _deformation_table=torch.zeros(len(xyz),dtype=torch.bool,device='cuda'),
        active_sh_degree=0,max_sh_degree=0,scaling_activation=torch.exp,
        rotation_activation=torch.nn.functional.normalize,opacity_activation=torch.sigmoid)


def fingerprint(population):
    return {k:hashlib.sha256(v.detach().cpu().numpy().tobytes()).hexdigest()
            for k,v in population.state_dict().items()}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/background-first-2026-12-03')
    parser.add_argument('--background-steps',type=int,default=2000)
    parser.add_argument('--actor-steps',type=int,default=1500)
    parser.add_argument('--control-steps',type=int,default=1500)
    parser.add_argument('--progress-every',type=int,default=250)
    parser.add_argument('--densify-background',action='store_true')
    parser.add_argument('--max-background-points',type=int,default=20000)
    args=parser.parse_args()
    if min(args.background_steps,args.actor_steps,args.control_steps,args.progress_every)<=0:
        raise ValueError('Step counts must be positive')
    torch.manual_seed(42);np.random.seed(42)
    torch.set_num_threads(4)
    out=args.output.resolve()
    if (out/'result.json').exists():raise ValueError('Experiment already completed')
    (out/'worker.pid').write_text(str(os.getpid()))
    source=ROOT/'data/processed/true-skate-paired-2026-12-03'
    manifest=json.loads((source/'manifest.json').read_text())
    gate=json.loads((out/'geometry-gate.json').read_text())
    if not gate['passed']:raise ValueError('Geometry gate failed')
    selected=gate['selected_training_cameras']
    records=[r for r in manifest['frames'] if r['image_path'].endswith('003.png')
             and (r['camera_id'] in selected or r['split']=='test')]
    seed=np.load(out/'seeds.npz');rng=np.random.default_rng(42)
    # Fixed similarity avoids the CUDA rasterizer's 0.2 near cutoff.
    factor=4.
    xyz=np.repeat(seed['background_xyz'],6,axis=0)
    xyz+=rng.normal(0,.015,xyz.shape)
    bg=Population(xyz*factor,np.repeat(seed['background_rgb'],6,axis=0))
    if args.max_background_points<len(xyz):raise ValueError('Point limit below initial population')
    densifier=None
    if args.densify_background:
        from background_densification import BackgroundDensifier
        densifier=BackgroundDensifier(bg,args.max_background_points)
    actor_xyz=seed['actor_xyz']*factor
    actor_rgb=np.full((len(actor_xyz),3),.5)
    def actor():return Population(actor_xyz,actor_rgb)
    width,height=282,610
    data=[]
    for i,r in enumerate(records):
        def image(path):
            with Image.open(path) as im:
                return torch.tensor(np.array(im.convert('RGB').resize((width,height),Image.Resampling.LANCZOS))/255.,dtype=torch.float32,device='cuda').permute(2,0,1)
        target=image(source/r['image_path']);empty=image(source/f"background/{r['camera_id']}.png")
        with Image.open(source/r['candidate_mask_path']) as im:
            mask=torch.tensor(np.array(im.resize((width,height),Image.Resampling.NEAREST))>0,device='cuda')
        pose=np.array(r['world_to_camera']);pose[:,3]*=factor
        f=r['intrinsics'][0]
        cam=Camera(i,pose[:,:3].T,pose[:,3],focal2fov(f,563),focal2fov(f,1218),
                   target,torch.ones((1,height,width),device='cuda'),r['camera_id'],i,time=0)
        depths=(actor_xyz@pose[:,:3].T+pose[:,3])[:,2]
        if depths.min()<=.2:raise ValueError('Actor seeds behind/near camera '+r['camera_id'])
        data.append(dict(record=r,camera=cam,target=target,empty=empty,mask=mask))
    train=[d for d in data if d['record']['split']=='train']
    assert len(train)==6 and len(data)==7
    pipeline=SimpleNamespace(debug=False,compute_cov3D_python=False,convert_SHs_python=False)
    black=torch.zeros(3,device='cuda')
    def packet(populations,d):return render(d['camera'],joined(*populations),pipeline,black,stage='coarse')
    def draw(populations,d):return packet(populations,d)['render']
    history=[];checkpoint_metrics=[];started=time.monotonic()
    completed=0;total=args.background_steps+args.actor_steps+args.control_steps
    def clock(seconds):
        seconds=max(0,int(seconds));return f'{seconds//3600:02d}:{seconds//60%60:02d}:{seconds%60:02d}'
    def fit(label,populations,optimizers,steps,empty=False):
        nonlocal completed
        phase_started=time.monotonic()
        print(f'\nDEBUT {label}: {steps} etapes | GPU: {torch.cuda.get_device_name()}',flush=True)
        for step in range(steps):
            d=train[step%len(train)]
            for opt in optimizers:opt.zero_grad(set_to_none=True)
            rendered=packet(populations,d);pred=rendered['render'];target=d['empty'] if empty else d['target']
            loss=(pred-target).abs().mean()
            if not empty:loss=loss+.2*(pred[:,d['mask']]-target[:,d['mask']]).abs().mean()
            loss.backward()
            if empty and densifier and step<15000:densifier.observe(rendered)
            for opt in optimizers:opt.step()
            with torch.no_grad():
                for p in populations:
                    if p.scale.requires_grad:p.scale.clamp_(-8,1.5)
            if empty and densifier and 500<=step+1<=15000 and (step+1)%100==0:
                densifier.apply(optimizers[0],step+1)
            if (step+1)%args.progress_every==0 or step+1==steps:
                elapsed=time.monotonic()-started
                phase_elapsed=time.monotonic()-phase_started
                done=completed+step+1
                remaining=(steps-step-1)*phase_elapsed/(step+1)
                row=dict(stage=label,step=step+1,steps=steps,loss=float(loss),elapsed_seconds=elapsed,
                    stage_eta_seconds=remaining,total_eta_seconds=(total-done)*elapsed/done,
                    completed_steps=done,total_steps=total)
                try:
                    gpu=subprocess.check_output(['/usr/lib/wsl/lib/nvidia-smi',
                        '--query-gpu=utilization.gpu,memory.used','--format=csv,noheader,nounits'],
                        text=True,timeout=3).strip()
                except (OSError,subprocess.SubprocessError):gpu='indisponible'
                row['gpu_utilization_percent_and_memory_mib']=gpu
                history.append(row)
                (out/'progress.json').write_text(json.dumps(row,indent=2)+'\n')
                print(f'{label} {step+1:,}/{steps:,} ({100*(step+1)/steps:.1f}%) | '
                    f'total {done:,}/{total:,} | ecoule {clock(elapsed)} | '
                    f'restant phase ~{clock(remaining)}, total ~{clock(row["total_eta_seconds"])} | '
                    f'perte {float(loss):.5f} | GPU % / MiB: {gpu}',flush=True)
            if step+1 in {2000,7000,15000,30000,steps}:
                checkpoint=out/'checkpoints';checkpoint.mkdir(exist_ok=True)
                torch.save({f'population_{i}':{k:v.detach().cpu() for k,v in p.state_dict().items()}
                            for i,p in enumerate(populations)},checkpoint/f'{label}-{step+1}.pt')
                with torch.no_grad():
                    errors=[(draw(populations,d).clamp(0,1)-(d['empty'] if empty else d['target'])).square().mean()
                            for d in train]
                    psnr=float(torch.stack([-10*e.log10() for e in errors]).mean())
                    checkpoint_metrics.append(dict(stage=label,step=step+1,training_full_psnr_db=psnr))
                    preview=draw(populations,data[-1]).clamp(0,1).permute(1,2,0).cpu().numpy()
                    Image.fromarray((preview*255).round().astype(np.uint8)).save(checkpoint/f'{label}-{step+1}.png')
                print(f'SAUVEGARDE {label} / {step+1} | PSNR moyen des 6 vues apprentissage: {psnr:.2f} dB',flush=True)
        completed+=steps
    fit('empty-background',[bg],[bg.optimizer()],args.background_steps,True)
    bg_state={k:v.detach().clone() for k,v in bg.state_dict().items()}
    before=fingerprint(bg)
    torch.save({k:v.cpu() for k,v in bg_state.items()},out/'background.pt')
    with torch.no_grad():
        empty_predictions={d['record']['camera_id']:draw([bg],d).detach().clone() for d in data}
    frozen_actor=actor();actor_initial={k:v.detach().clone() for k,v in frozen_actor.state_dict().items()}
    bg.requires_grad_(False)
    fit('frozen-background-plus-board',[bg,frozen_actor],[frozen_actor.optimizer()],args.actor_steps)
    after=fingerprint(bg)
    assert before==after,'Frozen background changed'
    with torch.no_grad():
        frozen_predictions={d['record']['camera_id']:draw([bg,frozen_actor],d).detach().clone() for d in data}
    torch.save({k:v.detach().cpu() for k,v in frozen_actor.state_dict().items()},out/'frozen-actor.pt')
    bg.requires_grad_(True);bg.load_state_dict(bg_state)
    joint_actor=actor();joint_actor.load_state_dict(actor_initial)
    fit('unfrozen-background-control',[bg,joint_actor],[bg.optimizer(),joint_actor.optimizer()],args.control_steps)
    joint_hash=fingerprint(bg)
    torch.save({k:v.detach().cpu() for k,v in bg.state_dict().items()},out/'joint-background.pt')
    torch.save({k:v.detach().cpu() for k,v in joint_actor.state_dict().items()},out/'joint-actor.pt')
    metrics={}
    sheet=Image.new('RGB',(4*width,(height+24)*len(data)),'white');labels=ImageDraw.Draw(sheet)
    with torch.no_grad():
        for row,d in enumerate(data):
            name=d['record']['camera_id'];target=d['target'];mask=d['mask']
            predictions={'background_only':empty_predictions[name],
                         'frozen_background':frozen_predictions[name],
                         'joint_control':draw([bg,joint_actor],d).detach()}
            values={}
            for key,pred in predictions.items():
                pred=pred.clamp(0,1)
                error=(pred-target).square()
                values[key]=dict(full_psnr_db=float(-10*error.mean().log10()),
                    candidate_mask_psnr_db=float(-10*error[:,mask].mean().log10()))
            metrics[name]=dict(split=d['record']['split'],candidate_mask_pixels=int(mask.sum()),**values)
            for col,(key,value) in enumerate({'recorded':target,**predictions}.items()):
                pixels=(value.clamp(0,1).permute(1,2,0).cpu().numpy()*255).round().astype(np.uint8)
                Image.fromarray(pixels).save(out/f'{name}-{key}.png')
                sheet.paste(Image.fromarray(pixels),(col*width,row*(height+24)+24))
                labels.text((col*width+3,row*(height+24)+5),name+' '+key,fill='black')
    sheet.save(out/'comparison.jpg',quality=90)
    result=dict(date='2026-12-03',experiment='Static empty-background pretraining and true parameter freezing',
        source_sha256=manifest['source_sha256'],sample_index=3,time_relative_to_score=-.25,
        training_cameras=selected,heldout_camera='view11',resolution=[width,height],
        world_scale=factor,initial_background_gaussians=len(xyz),background_gaussians=len(bg.xyz),actor_gaussians=len(actor_xyz),
        densification=dict(enabled=args.densify_background,max_points=args.max_background_points,
            events=densifier.events if densifier else [],scope='Background pretraining only; disabled in both actor trials'),
        steps=dict(background=args.background_steps,frozen_actor=args.actor_steps,joint_control=args.control_steps),
        frozen_background_hashes_before=before,frozen_background_hashes_after=after,
        frozen_background_unchanged=before==after,joint_background_changed=joint_hash!=before,
        metrics=metrics,history=history,checkpoint_metrics=checkpoint_metrics,elapsed_seconds=time.monotonic()-started,
        peak_torch_allocated_bytes=torch.cuda.max_memory_allocated(),gpu=torch.cuda.get_device_name(),
        limitations='One static instant, six selected training views, approximate masks and event timing. Degree-zero SH, no temporal deformation. Optional bounded background clone/split without pruning or opacity resets; fixed actor population. Restricted coarse-renderer pilot, not full 4DGS training. Candidate masks are not ground truth. View11 near training viewpoints; no tracking or rotation claim.')
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
    print('COMPLETED',json.dumps(result['metrics']['view11']),flush=True)

if __name__=='__main__':main()
