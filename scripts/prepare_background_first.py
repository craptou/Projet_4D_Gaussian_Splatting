"""Training-only geometry gate and seeds for the background-first static pilot."""
import itertools,json
from pathlib import Path
import numpy as np
from PIL import Image
import pycolmap
from static_board_geometry import triangulate_centers,project

def main():
    src=Path('data/processed/true-skate-paired-2026-12-03')
    out=Path('outputs/background-first-2026-12-03');out.mkdir(exist_ok=False)
    m=json.loads((src/'manifest.json').read_text())
    rs=[r for r in m['frames'] if r['split']=='train' and r['image_path'].endswith('003.png')]
    masks=[np.array(Image.open(src/r['candidate_mask_path']))>0 for r in rs]
    centers=[np.array(np.where(mask))[::-1].mean(1) for mask in masks]
    poses=[np.array(r['world_to_camera']) for r in rs]
    options=[]
    for pair in itertools.combinations(range(len(rs)),2):
        pt=triangulate_centers([centers[i] for i in pair],[poses[i] for i in pair],rs[0]['intrinsics'])
        errors=[]
        for r,pose,c in zip(rs,poses,centers):
            pix,z=project(pt[None],pose,r['intrinsics'])
            errors.append(float(np.linalg.norm(pix[0]-c)) if z[0]>.2 else 1e9)
        options.append((sum(e<20 for e in errors),float(np.median(errors)),pt,errors))
    best=sorted(options,key=lambda o:(-o[0],o[1]))[0]
    selected=[i for i,e in enumerate(best[3]) if e<20]
    report=dict(sample_index=3,time_relative_to_score=-.25,center=best[2].tolist(),
        centroid_errors={r['camera_id']:e for r,e in zip(rs,best[3])},
        selected_training_cameras=[rs[i]['camera_id'] for i in selected],
        gate='At least three training views within 20 pixels of a triangulated mask centroid, positive depth >0.2. Diagnostic proxy, not measured board surface.',
        passed=len(selected)>=3)
    (out/'geometry-gate.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
    if not report['passed']:return
    # Sample a bounded training-only approximate silhouette volume.
    rng=np.random.default_rng(42)
    center=best[2]
    sizes=[]
    for i in selected:
        _,z=project(center[None],poses[i],rs[i]['intrinsics'])
        y,x=np.where(masks[i]);sizes.append(max(np.ptp(x),np.ptp(y))*z[0]/rs[i]['intrinsics'][0])
    radius=float(np.median(sizes))*.9
    candidates=center+rng.uniform(-radius,radius,(250000,3))
    votes=np.zeros(len(candidates),int)
    for i in selected:
        pix,z=project(candidates,poses[i],rs[i]['intrinsics']);xy=np.rint(pix).astype(int)
        valid=(z>.2)&(xy[:,0]>=0)&(xy[:,0]<563)&(xy[:,1]>=0)&(xy[:,1]<1218)
        hits=np.zeros(len(candidates),bool);hits[valid]=masks[i][xy[valid,1],xy[valid,0]];votes+=hits
    seeds=candidates[votes>=len(selected)]
    if len(seeds)<100:
        seeds=candidates[votes>=max(2,len(selected)-1)]
    if len(seeds)<50:raise ValueError('Silhouettes do not support even a bounded actor initialization')
    seeds=seeds[rng.choice(len(seeds),min(2500,len(seeds)),replace=False)]
    model=pycolmap.Reconstruction('outputs/paired-geometry-2026-12-03/sparse/0')
    xyz=np.array([p.xyz for p in model.points3D.values()]);rgb=np.array([p.color for p in model.points3D.values()])/255
    np.savez(out/'seeds.npz',background_xyz=xyz,background_rgb=rgb,actor_xyz=seeds)
    report.update(actor_seeds=len(seeds),background_seeds=len(xyz),seed_radius=radius)
    (out/'geometry-gate.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main()
