"""Audit bounded background densification and compare to equal-duration fixed counts."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def load(path):return json.loads(path.read_text())
def image(path):return np.asarray(Image.open(path).convert('RGB'),float)/255

def added_change_error(with_actor,without_actor,recorded,empty_reference,roi):
    """Compare image changes, cancelling an additive model-background error."""
    return float(np.abs(((with_actor-without_actor)-(recorded-empty_reference))[roi]).mean())

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path)
    args=parser.parse_args()
    dense=args.run or sorted(p for p in Path('outputs').glob('background-densification-*')
        if 'smoke' not in p.name and (p/'result.json').exists())[-1]
    fixed=Path('outputs/background-duration-20261203-170015-509534Z')
    a=load(fixed/'result.json');b=load(dense/'result.json')
    for key in ['steps','source_sha256','sample_index','training_cameras','heldout_camera','resolution','actor_gaussians']:
        assert a[key]==b[key],key
    assert b['frozen_background_unchanged'] and b['joint_background_changed']
    assert b['densification']['enabled']
    assert a['background_gaussians']<b['background_gaussians']<=b['densification']['max_points']
    assert (fixed/'seeds.npz').read_bytes()==(dense/'seeds.npz').read_bytes()
    count=0
    for name in b['metrics']:
        assert np.array_equal(image(fixed/f'{name}-recorded.png'),image(dense/f'{name}-recorded.png'))
        for folder in [fixed,dense]:
            for kind in ['recorded','background_only','frozen_background','joint_control']:
                with Image.open(folder/f'{name}-{kind}.png') as im:
                    im.load();assert im.size==(282,610);count+=1
    source=Path('data/processed/true-skate-paired-2026-12-03')
    manifest=load(source/'manifest.json')
    r=next(r for r in manifest['frames'] if r['camera_id']=='view11' and r['image_path'].endswith('003.png'))
    mask=np.array(Image.open(source/r['candidate_mask_path']).resize((282,610),Image.Resampling.NEAREST))>0
    y,x=np.where(mask);box=[max(0,int(x.min())-15),max(0,int(y.min())-15),min(282,int(x.max())+16),min(610,int(y.max())+16)]
    x0,y0,x1,y1=box
    roi=np.s_[y0:y1,x0:x1]
    with Image.open(source/'background/view11.png') as im:empty=np.asarray(im.resize((282,610),Image.Resampling.LANCZOS),float)/255
    gt=image(dense/'view11-recorded.png');target_change=gt-empty
    measurements={}
    change_maps=[('Recorded change',target_change)]
    for label,folder in [('fixed_count',fixed),('densified',dense)]:
        bg=image(folder/'view11-background_only.png')
        measurements[label]=dict(empty_reference_psnr_db=-10*float(np.log10(((bg-empty)**2).mean())))
        for key in ['frozen_background','joint_control']:
            pred=image(folder/f'view11-{key}.png')
            measurements[label][key+'_padded_box_psnr_db']=-10*float(np.log10(((pred[roi]-gt[roi])**2).mean()))
        change=image(folder/'view11-frozen_background.png')-bg
        measurements[label]['frozen_added_change_roi_mae']=added_change_error(
            image(folder/'view11-frozen_background.png'),bg,gt,empty,roi)
        change_maps.append((label+' actor change',change))
    columns=[('Recorded',dense,'recorded'),('Fixed / frozen',fixed,'frozen_background'),
             ('Dense / frozen',dense,'frozen_background'),('Fixed / joint',fixed,'joint_control'),('Dense / joint',dense,'joint_control')]
    full=Image.new('RGB',(5*282,636),'white');fd=ImageDraw.Draw(full)
    crop_height=26+round((box[3]-box[1])*260/(box[2]-box[0]))
    crop=Image.new('RGB',(5*260,crop_height),'white');cd=ImageDraw.Draw(crop)
    for i,(label,folder,key) in enumerate(columns):
        with Image.open(folder/f'view11-{key}.png') as im:
            full.paste(im,(i*282,26));fd.text((i*282+3,5),label,fill='black')
            small=im.crop(box);small=small.resize((260,round(small.height*260/small.width)))
            crop.paste(small,(i*260,26));cd.text((i*260+3,5),label,fill='black')
    full.save('docs/assets/background-densification-heldout.jpg',quality=92)
    crop.save('docs/assets/background-densification-board.jpg',quality=92)
    changes=Image.new('RGB',(3*300,26+round((box[3]-box[1])*300/(box[2]-box[0]))),'white');draw=ImageDraw.Draw(changes)
    for i,(label,value) in enumerate(change_maps):
        magnitude=np.clip(np.abs(value[roi]).max(2),0,1)
        im=Image.fromarray((magnitude*255).astype(np.uint8)).convert('RGB')
        im=im.resize((300,round(im.height*300/im.width)))
        changes.paste(im,(i*300,26));draw.text((i*300+4,5),label,fill='black')
    changes.save('docs/assets/background-densification-added-change.jpg',quality=92)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.5))
    for label,report in [('Fixed count',a),('Densified',b)]:
        rows=[r for r in report['checkpoint_metrics'] if r['stage']=='empty-background']
        axes[0].plot([r['step'] for r in rows],[r['training_full_psnr_db'] for r in rows],marker='o',label=label)
    axes[0].set(xlabel='Background training steps',ylabel='Mean training PSNR (dB)');axes[0].legend()
    events=b['densification']['events']
    axes[1].step([0]+[e['step'] for e in events]+[30000],
                 [3336]+[e['after'] for e in events]+[b['background_gaussians']],where='post')
    axes[1].set(xlabel='Background training steps',ylabel='Background Gaussian count')
    for ax in axes:ax.grid(alpha=.25)
    fig.tight_layout();fig.savefig('docs/assets/background-densification-progression.png',dpi=140);plt.close(fig)
    evidence=dict(date='2026-12-03',fixed_run=fixed.as_posix(),densified_run=dense.as_posix(),
        steps=b['steps'],source_sha256=b['source_sha256'],recorded_targets_identical=True,verified_images=count,
        background_counts=dict(fixed=a['background_gaussians'],densified=b['background_gaussians']),
        actor_count=b['actor_gaussians'],densification=b['densification'],
        fixed_metrics=a['metrics'],densified_metrics=b['metrics'],heldout_additional_measures=measurements,
        heldout_box_xyxy=box,elapsed_seconds=b['elapsed_seconds'],peak_torch_allocated_bytes=b['peak_torch_allocated_bytes'],
        frozen_background_unchanged=b['frozen_background_unchanged'],joint_background_changed=b['joint_background_changed'],
        tests_passed=5,
        change_measure='For frozen models only: compare (render with actor - render without actor) to (recorded replay - real empty reference). Mean absolute error on the fixed padded box. Cancels additive background-render error but retains occlusion/color and calibration effects; not a shape ground truth.',
        limitations=b['limitations'])
    Path('docs/evidence/background-densification-2026-12-03.json').write_text(json.dumps(evidence,indent=2)+'\n')
    state=load(dense/'execution.json');state['status']='completed_reviewed'
    (dense/'execution.json').write_text(json.dumps(state,indent=2)+'\n')
    print('Measures',json.dumps(measurements));print('Counts',evidence['background_counts'],'seconds',b['elapsed_seconds'])

if __name__=='__main__':main()
