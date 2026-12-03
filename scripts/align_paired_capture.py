"""Measure the score-64 UI event and inspect common pre-score replay coverage."""
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image,ImageDraw
from check_fixed_events import signature, FILTER, SIZE


def main():
    raw=Path('data/raw/true-skate-paired-2026-12-03')
    out=Path('outputs/paired-sync-2026-12-03')
    if out.exists():raise ValueError('Choose a fresh output')
    out.mkdir(parents=True)
    manifest=json.loads((raw/'manifest.json').read_text())
    def frames(path):
        data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(path),'-vf',FILTER,
            '-an','-pix_fmt','rgb24','-f','rawvideo','pipe:1'])
        return [signature(data[i:i+SIZE]) for i in range(0,len(data),SIZE)]
    reference=frames(raw/'replay/view01.mp4')
    # Source contact sheets establish that this is HARD FLIP / Score 64.
    valid=[s for s in reference[len(reference)//2:] if s is not None]
    if not valid:raise ValueError('No score template')
    template=valid[len(valid)//2]
    records=[]
    for pair in manifest['pairs']:
        values=reference if pair['id']=='view01' else frames(raw/pair['replay']['path'])
        ious=[0. if v is None else float((v&template).sum()/max(1,(v|template).sum())) for v in values]
        active=[v>=.65 for v in ious]
        candidates=[i for i in range(len(active)-4) if active[i] and sum(active[i:i+5])>=3]
        if not candidates:raise ValueError('Missing score onset '+pair['id'])
        onset=candidates[0]
        if onset==0:raise ValueError('Score already visible at clip start '+pair['id'])
        records.append(dict(id=pair['id'],score_onset_frame=onset,score_onset_seconds=onset/60,
            frames=len(values),template_iou=ious))
        print(pair['id'],'score onset',onset,'frames',flush=True)
    common_start=max(-r['score_onset_seconds'] for r in records)+.05
    times=np.linspace(common_start,-.05,5).tolist()
    report=dict(source_sha256=manifest['source_sha256'],fps=60,score='HARD FLIP / Score 64',
        method='Score green-digit mask IoU >=0.65, confirmed in >=3/5 frames; one event, constant shift only',
        cameras=records,common_pre_score_start_seconds=common_start,inspection_times_relative_to_score=times,
        limitations='Single UI event is approximate synchronization, not frame-perfect simulation ground truth. Inspect board poses across views before training; camera transitions may remove early flip frames.')
    (out/'alignment.json').write_text(json.dumps(report,indent=2)+'\n')
    for offset in range(0,len(records),4):
        sheet=Image.new('RGB',(5*220,4*505),'white');draw=ImageDraw.Draw(sheet)
        for row,r in enumerate(records[offset:offset+4]):
            for col,t in enumerate(times):
                dest=out/f"{r['id']}-{col}.jpg"
                subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',str(r['score_onset_seconds']+t),
                    '-i',str(raw/f"replay/{r['id']}.mp4"),'-frames:v','1','-vf','scale=220:476','-q:v','2','-n',str(dest)],check=True)
                with Image.open(dest) as im:sheet.paste(im,(col*220,row*505+26))
                draw.text((col*220+4,row*505+5),f"{r['id']} / {t:+.3f}s",fill='black')
        sheet.save(out/f'coverage-{offset//4+1}.jpg',quality=90)
    print('Common pre-score interval:',common_start,'to 0 seconds',flush=True)


if __name__=='__main__':main()
