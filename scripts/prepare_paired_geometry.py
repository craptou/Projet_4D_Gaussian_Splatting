"""Estimate a new background SfM map, excluding view11 before feature matching."""
import json
from pathlib import Path
import time
import numpy as np
from PIL import Image
import pycolmap


def main():
    raw=Path('data/raw/true-skate-paired-2026-12-03')
    out=Path('outputs/paired-geometry-2026-12-03')
    if out.exists():raise ValueError('Choose a fresh output')
    out.mkdir(parents=True)
    images=out/'images';images.mkdir()
    names=[p['id'] for p in json.loads((raw/'manifest.json').read_text())['pairs']]
    holdout=names[-1];train=names[:-1]
    for name in names:
        with Image.open(raw/f'background/{name}.png') as im:im.save(images/f'{name}.png')
    db=out/'database.db'
    reader=pycolmap.ImageReaderOptions(camera_model='SIMPLE_PINHOLE',camera_params='2040,563,1218')
    extraction=pycolmap.FeatureExtractionOptions(num_threads=4,max_image_size=1800)
    extraction.sift.max_num_features=6000
    started=time.monotonic()
    pycolmap.extract_features(db,images,image_names=[n+'.png' for n in train],
        camera_mode=pycolmap.CameraMode.SINGLE,reader_options=reader,
        extraction_options=extraction,device=pycolmap.Device.cpu)
    pycolmap.match_exhaustive(db,matching_options=pycolmap.FeatureMatchingOptions(num_threads=4),device=pycolmap.Device.cpu)
    options=pycolmap.IncrementalPipelineOptions(num_threads=4,random_seed=0,
        min_model_size=3,max_num_models=3,max_runtime_seconds=120,ba_refine_principal_point=False)
    models=pycolmap.incremental_mapping(db,images,out/'sparse',options=options)
    summaries=[]
    for key,model in models.items():
        registered=sorted(i.name for i in model.images.values() if i.has_pose)
        assert holdout+'.png' not in registered
        summaries.append(dict(model_id=key,registered_images=len(registered),names=registered,
            points3D=model.num_points3D(),mean_reprojection_error=model.compute_mean_reprojection_error(),
            cameras={str(k):v.params.tolist() for k,v in model.cameras.items()}))
        model.export_PLY(out/f'model-{key}.ply')
        poses=[dict(name=i.name,world_to_camera=i.cam_from_world().matrix().tolist(),
                    center=i.projection_center().tolist()) for i in model.images.values() if i.has_pose]
        (out/f'poses-{key}.json').write_text(json.dumps(poses,indent=2)+'\n')
    report=dict(date='2026-12-03',source_sha256=json.loads((raw/'manifest.json').read_text())['source_sha256'],
        training_views=train,reserved_holdout=holdout,holdout_used_in_mapping=False,models=summaries,
        elapsed_seconds=time.monotonic()-started,
        assumptions='Shared SIMPLE_PINHOLE; focal initialized 2040px and optimized; principal point fixed at (563,1218); full-resolution real empty backgrounds.',
        limitations='Arbitrary scale and orientation; no metric ground truth. Background reprojection residual does not validate board geometry. Holdout pose not yet estimated.')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2),flush=True)
    if summaries:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        best=max(summaries,key=lambda s:s['registered_images'])
        model=models[best['model_id']]
        xyz=np.array([p.xyz for p in model.points3D.values()]);lo,hi=np.percentile(xyz,[2,98],axis=0)
        xyz=xyz[((xyz>=lo)&(xyz<=hi)).all(axis=1)]
        fig=plt.figure(figsize=(9,7));ax=fig.add_subplot(111,projection='3d');ax.scatter(*xyz.T,s=2,alpha=.4,c='gray')
        for i in model.images.values():
            if i.has_pose:
                c=i.projection_center();ax.scatter(*c,c='royalblue');ax.text(*c,i.name[:-4],fontsize=8)
        ax.set(title=f"New empty-background map: {best['registered_images']}/10 training cameras\nview11 reserved; arbitrary world units",xlabel='X',ylabel='Y',zlabel='Z')
        fig.tight_layout();fig.savefig(out/'geometry.png',dpi=120);plt.close(fig)


if __name__=='__main__':main()
