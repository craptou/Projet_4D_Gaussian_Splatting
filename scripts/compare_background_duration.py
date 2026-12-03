"""Compare completed duration controls without overwriting the short experiment."""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path)
    args=parser.parse_args()
    long=args.run or sorted(p for p in Path('outputs').glob('background-duration-*')
                           if 'smoke' not in p.name and (p/'result.json').exists())[-1]
    short=Path('outputs/background-first-2026-12-03')
    a=json.loads((short/'result.json').read_text());b=json.loads((long/'result.json').read_text())
    assert a['source_sha256']==b['source_sha256']
    for key in ['resolution','training_cameras','heldout_camera','sample_index','background_gaussians','actor_gaussians']:
        assert a[key]==b[key],key
    assert b['steps']==dict(background=30000,frozen_actor=30000,joint_control=30000)
    assert b['frozen_background_hashes_before']==b['frozen_background_hashes_after']
    assert b['joint_background_changed']
    source=Path('data/processed/true-skate-paired-2026-12-03')
    m=json.loads((source/'manifest.json').read_text())
    checked=0
    for name in b['metrics']:
        assert np.array_equal(np.array(Image.open(short/f'{name}-recorded.png')),
                              np.array(Image.open(long/f'{name}-recorded.png')))
        for folder in [short,long]:
            for key in ['recorded','background_only','frozen_background','joint_control']:
                with Image.open(folder/f'{name}-{key}.png') as im:
                    im.load();assert im.size==tuple(b['resolution']);checked+=1
    record=next(r for r in m['frames'] if r['camera_id']=='view11' and r['image_path'].endswith('003.png'))
    mask=np.array(Image.open(source/record['candidate_mask_path']).resize((282,610),Image.Resampling.NEAREST))>0
    y,x=np.where(mask);box=[max(0,int(x.min())-15),max(0,int(y.min())-15),
                          min(282,int(x.max())+16),min(610,int(y.max())+16)]
    padded={};empty_metrics={}
    for label,folder,report in [('short',short,a),('long',long,b)]:
        gt=np.asarray(Image.open(folder/'view11-recorded.png'),float)/255
        padded[label]={}
        x0,y0,x1,y1=box
        for key in ['background_only','frozen_background','joint_control']:
            pred=np.asarray(Image.open(folder/f'view11-{key}.png'),float)/255
            mse=((pred[y0:y1,x0:x1]-gt[y0:y1,x0:x1])**2).mean()
            padded[label][key]=-10*float(np.log10(mse))
        empty_metrics[label]={}
        for name in report['metrics']:
            with Image.open(source/f'background/{name}.png') as im:
                target=np.asarray(im.resize((282,610),Image.Resampling.LANCZOS),float)/255
            pred=np.asarray(Image.open(folder/f'{name}-background_only.png'),float)/255
            empty_metrics[label][name]=-10*float(np.log10(((pred-target)**2).mean()))
    columns=[('Recorded',long,'recorded'),('Short / frozen',short,'frozen_background'),
             ('Long / frozen',long,'frozen_background'),('Short / joint',short,'joint_control'),
             ('Long / joint',long,'joint_control')]
    sheet=Image.new('RGB',(5*282,636),'white');draw=ImageDraw.Draw(sheet)
    detail=Image.new('RGB',(5*260,26+round((box[3]-box[1])*260/(box[2]-box[0]))),'white');dd=ImageDraw.Draw(detail)
    for col,(label,folder,key) in enumerate(columns):
        with Image.open(folder/f'view11-{key}.png') as im:
            sheet.paste(im,(col*282,26));draw.text((col*282+3,5),label,fill='black')
            crop=im.crop(box);crop=crop.resize((260,round(crop.height*260/crop.width)))
            detail.paste(crop,(col*260,26));dd.text((col*260+3,5),label,fill='black')
    sheet.save('docs/assets/background-duration-heldout.jpg',quality=92)
    detail.save('docs/assets/background-duration-board.jpg',quality=92)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8,4.8))
    for stage in ['empty-background','frozen-background-plus-board','unfrozen-background-control']:
        rows=[r for r in b['checkpoint_metrics'] if r['stage']==stage]
        ax.plot([r['step'] for r in rows],[r['training_full_psnr_db'] for r in rows],marker='o',label=stage)
    ax.set(xlabel='Steps in each phase',ylabel='Mean training full-image PSNR (dB)',
           title='Training progression; phases start from different model states')
    ax.legend(fontsize=8);ax.grid(alpha=.25);fig.tight_layout()
    fig.savefig('docs/assets/background-duration-progression.png',dpi=140);plt.close(fig)
    evidence=dict(date='2026-12-03',short_run=short.as_posix(),long_run=long.as_posix(),
        short_steps=a['steps'],long_steps=b['steps'],elapsed_seconds=b['elapsed_seconds'],
        source_sha256=b['source_sha256'],identical_recorded_targets=True,verified_images=checked,
        frozen_background_unchanged=b['frozen_background_unchanged'],joint_background_changed=b['joint_background_changed'],
        short_metrics=a['metrics'],long_metrics=b['metrics'],checkpoint_metrics=b['checkpoint_metrics'],
        heldout_padded_box_xyxy=box,heldout_padded_box_psnr_db=padded,
        background_only_against_real_empty_reference_psnr_db=empty_metrics,
        limitations=b['limitations'],
        interpretation='Longer training clearly improves background fitting, but reserved-view errors remain large. Frozen-foreground mask PSNR does not improve; long unfrozen control is better. Duration alone does not resolve geometry/ghosting; no temporal claim.')
    Path('docs/evidence/background-duration-2026-12-03.json').write_text(json.dumps(evidence,indent=2)+'\n')
    state=json.loads((long/'execution.json').read_text());state['status']='completed_reviewed'
    state['review_evidence']='docs/evidence/background-duration-2026-12-03.json'
    (long/'execution.json').write_text(json.dumps(state,indent=2)+'\n')
    print('Padded box:',padded)
    print('Empty-reference PSNR:',empty_metrics)
    print('Checked images:',checked,'duration minutes:',b['elapsed_seconds']/60)


if __name__=='__main__':main()
