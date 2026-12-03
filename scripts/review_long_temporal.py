"""Publish completed temporal validation with visual controls and provenance checks."""
import json,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def main():
    folder=Path('outputs/temporal-long-20261203-180336-536913Z');run=folder/'run'
    r=json.loads((run/'report.json').read_text());assert r['steps']==30000
    assert r['background_unchanged'] and r['actor_reference_unchanged'] and r['anchor_max_error']==0
    rows=r['metrics'];assert len(rows)==17 and r['training_images']==102
    temporal=np.array([v['temporal']['mask_psnr_db'] for v in rows]);static=np.array([v['static_control']['mask_psnr_db'] for v in rows])
    visual=Image.new('RGB',(3*180,5*324),'white');draw=ImageDraw.Draw(visual)
    checked=0
    for i in range(17):
        for name in ['Recorded','Temporal','Static-control']:
            with Image.open(run/f'{i:02d}-{name}.png') as im:im.load();assert im.size==(282,610);checked+=1
    for row,i in enumerate([0,4,8,12,16]):
        for col,name in enumerate(['Recorded','Temporal','Static-control']):
            with Image.open(run/f'{i:02d}-{name}.png') as im:
                crop=im.crop((100,250,240,480));crop=crop.resize((180,round(230*180/140)))
                # A taller canvas preserves the whole crop and labels.
                visual.paste(crop,(col*180,row*324+24))
            draw.text((col*180+3,row*324+3),f'{name} {rows[i]["relative_seconds"]:+.2f}s',fill='black')
    visual.save('docs/assets/long-temporal-observed.jpg',quality=92)
    shutil.copy2(run/'observed-times.gif','docs/assets/long-temporal-observed.gif')
    shutil.copy2(run/'interpolation-unvalidated.gif','docs/assets/long-temporal-interpolation-unvalidated.gif')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(1,2,figsize=(11,4.3))
    cp=r['checkpoint_metrics']
    axes[0].plot([v['step'] for v in cp],[np.mean([t['mask_psnr_db'] for t in v['validation']]) for v in cp],marker='o')
    axes[0].set(xlabel='Training steps',ylabel='Mean candidate-mask PSNR (dB)',title='Reused validation camera')
    times=[v['relative_seconds'] for v in rows]
    axes[1].plot(times,temporal,label='Temporal');axes[1].plot(times,static,label='Static control')
    axes[1].set(xlabel='Time relative to score (s)',ylabel='Candidate-mask PSNR (dB)');axes[1].legend()
    for ax in axes:ax.grid(alpha=.25)
    fig.tight_layout();fig.savefig('docs/assets/long-temporal-progression.png',dpi=140);plt.close(fig)
    r.update(run=run.as_posix(),reviewed_images=checked,mean_candidate_mask_psnr_db=dict(temporal=float(temporal.mean()),static=float(static.mean())),
        improved_nonreference_instants=int(((temporal-static)>.001).sum()),
        canonical_comparison='Reference instant is hard-anchored, so equal scores there are expected.',
        interpretation='Movement is learned but the board fragments and endpoints remain incorrect. Numeric candidate-mask improvements are not faithful shape/rotation reconstruction. No new training was launched during review.')
    Path('docs/evidence/long-temporal-2026-12-03.json').write_text(json.dumps(r,indent=2)+'\n')
    state=json.loads((folder/'execution.json').read_text());state['status']='completed_reviewed'
    (folder/'execution.json').write_text(json.dumps(state,indent=2)+'\n')
    print('Reviewed',checked,'images; seconds',r['elapsed_seconds'],'mask means',r['mean_candidate_mask_psnr_db'])

if __name__=='__main__':main()
