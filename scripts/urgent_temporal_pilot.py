"""Short actor-only temporal trial using the pinned 4DGS deformation network."""
import argparse,json,sys,time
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
    args=parser.parse_args();out=args.output;out.mkdir(exist_ok=False,parents=True)
    torch.manual_seed(42);torch.set_num_threads(4);rng=np.random.default_rng(42)
    original=ROOT/'outputs/background-densification-20261203-171906-082718Z'
    source=ROOT/'data/processed/true-skate-paired-2026-12-03'
    static=json.loads((original/'result.json').read_text());manifest=json.loads((source/'manifest.json').read_text())
    def restore(name):
        state=torch.load(original/name,map_location='cuda')
        p=Population(state['xyz'].cpu().numpy(),np.full((len(state['xyz']),3),.5))
        p.load_state_dict(state);p.requires_grad_(False);return p
    bg=restore('background.pt');actor=restore('frozen-actor.pt')
    before=fingerprint(bg);actor_before=fingerprint(actor)
    hp=argparse.ArgumentParser();ModelHiddenParams(hp);hidden=hp.parse_args([])
    hidden.net_width=64;hidden.defor_depth=1;hidden.multires=[1,2]
    hidden.kplanes_config=dict(grid_dimensions=2,input_coordinate_dim=4,output_coordinate_dim=16,resolution=[32,32,32,5])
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
    assert len(train)==30 and len(test)==5
    canonical=.75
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
    history=[];started=time.monotonic();order=[]
    for step in range(args.steps):
        if step%len(train)==0:order=rng.permutation(len(train)).tolist()
        d=train[order[step%len(train)]];optimizer.zero_grad(set_to_none=True)
        pred=draw(d);mask=d['mask'];loss=(pred-d['gt']).abs().mean()+.2*(pred[:,mask]-d['gt'][:,mask]).abs().mean()
        changed=deformed(d['r']['time'])
        regularizer=1e-4*sum((v-b).square().mean() for v,b in zip(changed[:3],base[:3]))
        (loss+regularizer).backward();torch.nn.utils.clip_grad_norm_(network.parameters(),1.)
        optimizer.step()
        if (step+1)%250==0:
            row=dict(step=step+1,loss=float(loss),elapsed_seconds=time.monotonic()-started)
            history.append(row);print(json.dumps(row),flush=True)
    assert before==fingerprint(bg) and actor_before==fingerprint(actor)
    torch.save(network.state_dict(),out/'deformation.pt')
    metrics=[];gif=[];sheet=Image.new('RGB',(3*width,5*(height+24)),'white');labels=ImageDraw.Draw(sheet)
    def pixels(tensor):return (tensor.clamp(0,1).permute(1,2,0).detach().cpu().numpy()*255).round().astype(np.uint8)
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
    report=dict(date='2026-12-03',training_images=30,training_cameras=static['training_cameras'],
        validation_camera='view11',validation_images=5,steps=args.steps,canonical_time=canonical,
        upstream_network='third_party/4DGaussians/scene/deformation.py:deform_network',
        grid_resolution=[32,32,32,5],multires=[1,2],background_unchanged=before==fingerprint(bg),
        actor_reference_unchanged=actor_before==fingerprint(actor),anchor_max_error=anchor_error,
        metrics=metrics,history=history,elapsed_seconds=time.monotonic()-started,
        limitations='Urgent small-grid pilot, five supervised times, approximate synchronization/masks. Only actor xyz/scale/quaternion deform; reference appearance and background are frozen. Canonical anchoring adapts the upstream deformation. Rasterization uses coarse after explicit deformation to avoid applying it twice. Interpolation has no target ground truth; no rigid tracking or rotation measurement claim.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('COMPLETED',json.dumps(metrics),flush=True)

if __name__=='__main__':main()
