"""Render genuinely new 3D camera poses with frozen-time and moving-time controls."""
import argparse,hashlib,json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import torch
from scipy.spatial.transform import Rotation,Slerp
from train_background_first import ROOT,Population,joined,fingerprint
from arguments import ModelHiddenParams
from scene.cameras import Camera
from scene.deformation import deform_network
from utils.graphics_utils import focal2fov
from gaussian_renderer import render


def virtual_pose(a,b,fraction):
    rotations=Rotation.from_matrix(np.stack([a[:,:3].T,b[:,:3].T]))
    rotation=Slerp([0,1],rotations)([fraction]).as_matrix()[0].T
    ca=-a[:,:3].T@a[:,3];cb=-b[:,:3].T@b[:,3]
    center=(1-fraction)*ca+fraction*cb
    return np.column_stack([rotation,-rotation@center])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'outputs/virtual-camera-2026-12-03')
    args=parser.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=False)
    for role in ['static','motion','comparison']:(out/role).mkdir()
    source=ROOT/'outputs/background-densification-20261203-171906-082718Z'
    temporal=ROOT/'outputs/temporal-long-20261203-180336-536913Z/run'
    manifest=json.loads((ROOT/'data/processed/true-skate-temporal-17-2026-12-03/manifest.json').read_text())
    records={r['camera_id']:r for r in manifest['frames']}
    a=np.array(records['view11']['world_to_camera']);b=np.array(records['view10']['world_to_camera'])
    for fraction,expected in [(0,a),(1,b)]:assert np.allclose(virtual_pose(a,b,fraction),expected,atol=1e-6)
    def restore(name):
        state=torch.load(source/name,map_location='cuda')
        p=Population(state['xyz'].cpu().numpy(),np.full((len(state['xyz']),3),.5))
        p.load_state_dict(state);p.requires_grad_(False);return p
    bg=restore('background.pt');actor=restore('frozen-actor.pt')
    hashes=dict(background=fingerprint(bg),actor=fingerprint(actor))
    hp=argparse.ArgumentParser();ModelHiddenParams(hp);hidden=hp.parse_args([])
    hidden.net_width=64;hidden.defor_depth=1;hidden.multires=[1,2]
    hidden.kplanes_config=dict(grid_dimensions=2,input_coordinate_dim=4,output_coordinate_dim=16,resolution=[32,32,32,17])
    hidden.no_do=True;hidden.no_dshs=True
    net=deform_network(hidden).cuda();net.load_state_dict(torch.load(temporal/'deformation.pt',map_location='cuda'));net.eval()
    base=(actor.xyz,actor.scale,actor.rotation,actor.opacity,actor.sh)
    ref=torch.full((len(actor.xyz),1),.75,device='cuda')
    width,height=564,1220;fps=20;frames=120
    pipe=SimpleNamespace(debug=False,compute_cov3D_python=False,convert_SHs_python=False)
    black=torch.zeros(3,device='cuda');dummy=torch.zeros((3,height,width))
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',19)
    positions=[];depths=[]
    with torch.no_grad():
        reference=net(*base,ref)
        for i,u in enumerate(np.linspace(0,1,frames)):
            fraction=.05+.4*(.5-.5*np.cos(2*np.pi*u))
            pose=virtual_pose(a,b,fraction)
            assert np.allclose(pose[:,:3]@pose[:,:3].T,np.eye(3),atol=1e-6)
            assert np.linalg.det(pose[:,:3])>.99999
            positions.append(dict(index=i,fraction=float(fraction),normalized_time=float(u),world_to_camera=pose.tolist()))
            translated=pose.copy();translated[:,3]*=4
            f=records['view11']['intrinsics'][0]
            cam=Camera(i,translated[:,:3].T,translated[:,3],focal2fov(f,563),focal2fov(f,1218),
                dummy,torch.ones((1,height,width)),'virtual',i,time=float(u))
            panels=[]
            for role,t in [('static',.75),('motion',float(u))]:
                model=joined(bg,actor)
                if role=='motion':
                    times=torch.full_like(ref,t);changed=net(*base,times)
                    values=tuple(v+x-y for v,x,y in zip(base,changed,reference))
                    model.get_xyz=torch.cat([bg.xyz,values[0]]);model._scaling=torch.cat([bg.scale,values[1]])
                    model._rotation=torch.cat([bg.rotation,values[2]]);model._opacity=torch.cat([bg.opacity,values[3]])
                    model.get_features=torch.cat([bg.sh,values[4]])
                z=(model.get_xyz[-len(actor.xyz):]@torch.tensor(translated[:,:3].T,device='cuda',dtype=torch.float32)
                    +torch.tensor(translated[:,3],device='cuda',dtype=torch.float32))[:,2]
                depths.append(float((z>.2).float().mean()))
                pixels=(render(cam,model,pipe,black,stage='coarse')['render'].clamp(0,1).permute(1,2,0).cpu().numpy()*255).round().astype(np.uint8)
                panel=Image.new('RGB',(width,height+80),'#f4f7f8');panel.paste(Image.fromarray(pixels),(0,80))
                draw=ImageDraw.Draw(panel)
                draw.text((12,8),'Virtual camera / '+('frozen instant' if role=='static' else 'moving time'),font=font,fill='#007c78')
                draw.text((12,37),'Model render; '+('t = -0.25 s' if role=='static' else 'motion remains imperfect'),font=font,fill='#18343f')
                panel.save(out/role/f'{i:04d}.png');panels.append(panel)
            pair=Image.new('RGB',(width*2,height+80),'white');pair.paste(panels[0],(0,0));pair.paste(panels[1],(width,0))
            pair.save(out/'comparison'/f'{i:04d}.png')
            if (i+1)%20==0:print('Rendered',i+1,'/',frames,'virtual camera positions',flush=True)
    assert hashes['background']==fingerprint(bg) and hashes['actor']==fingerprint(actor)
    report=dict(date='2026-12-03',fps=fps,frames=frames,duration_seconds=frames/fps,
        image_resolution=[width,height],panel_resolution=[width,height+80],
        trajectory='Slerp of camera-to-world rotations, linear interpolation of centers; smooth fraction 0.05..0.45..0.05 from view11 toward view10.',
        all_views_synthetic=True,ground_truth_for_virtual_poses=False,training_performed=False,
        min_actor_fraction_beyond_cuda_near=min(depths),reference_parameters_unchanged=True,
        temporal_model_sha256=hashlib.sha256((temporal/'deformation.pt').read_bytes()).hexdigest(),
        source_model_training_resolution=[282,610],
        limitations='Small nearby camera path, no ground-truth images at these poses. Higher render resolution does not add learned detail. Moving-time sequence is slowed down; board fragmentation and scene artifacts remain.',
        cameras=positions)
    (out/'render-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Completed virtual views; no training performed',flush=True)

if __name__=='__main__':main()
