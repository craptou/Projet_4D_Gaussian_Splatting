"""Stage five approximately aligned instants, new cameras and candidate masks."""
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image,ImageDraw
from static_board_geometry import largest_component


def main():
    raw=Path('data/raw/true-skate-paired-2026-12-03')
    geometry=Path('outputs/paired-geometry-2026-12-03')
    sync=json.loads(Path('outputs/paired-sync-2026-12-03/alignment.json').read_text())
    out=Path('data/processed/true-skate-paired-2026-12-03')
    if out.exists():raise ValueError('Choose a fresh output')
    out.mkdir(parents=True)
    report=json.loads((geometry/'report.json').read_text())
    best=max(report['models'],key=lambda m:m['registered_images'])
    poses={p['name'][:-4]:p['world_to_camera'] for p in json.loads((geometry/f"poses-{best['model_id']}.json").read_text())}
    heldout=json.loads((geometry/'view11-pnp.json').read_text())
    if not heldout['accepted']:raise ValueError('Reserved camera failed quality gate')
    poses['view11']=heldout['world_to_camera']
    intrinsics=[v/2 for v in next(iter(best['cameras'].values()))]
    records=[];mask_counts={}
    names=sorted(poses)
    sheet=Image.new('RGB',(5*210, len(names)*300),'white');draw=ImageDraw.Draw(sheet)
    for row,name in enumerate(names):
        (out/'images'/name).mkdir(parents=True)
        (out/'masks'/name).mkdir(parents=True)
        (out/'background').mkdir(exist_ok=True)
        with Image.open(raw/f'background/{name}.png') as im:bg=im.convert('RGB').resize((563,1218),Image.Resampling.LANCZOS)
        bg.save(out/f'background/{name}.png');reference=np.asarray(bg,dtype=np.int16)
        onset=next(c['score_onset_seconds'] for c in sync['cameras'] if c['id']==name)
        mask_counts[name]=[]
        for index,t in enumerate(sync['inspection_times_relative_to_score']):
            path=out/f'images/{name}/{index:03d}.png'
            subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',str(onset+t),'-i',str(raw/f'replay/{name}.mp4'),
                '-frames:v','1','-vf','scale=563:1218','-n',str(path)],check=True)
            with Image.open(path) as im:target=np.array(im.convert('RGB'))
            mask=np.abs(target.astype(np.int16)-reference).max(2)>35
            mask[:400]=False;mask[1150:]=False
            mask=largest_component(mask)
            Image.fromarray(mask.astype(np.uint8)*255).save(out/f'masks/{name}/{index:03d}.png')
            mask_counts[name].append(int(mask.sum()))
            records.append(dict(camera_id=name,split='test' if name=='view11' else 'train',
                image_path=f'images/{name}/{index:03d}.png',candidate_mask_path=f'masks/{name}/{index:03d}.png',
                source_clip_time_seconds=onset+t,time_relative_to_score_seconds=t,time=index/4,
                intrinsics=intrinsics,world_to_camera=poses[name]))
            visual=target.copy();visual[mask]=(visual[mask]*.45+np.array([255,40,40])*.55).astype(np.uint8)
            crop=Image.fromarray(visual).crop((0,430,563,1150)).resize((210,269))
            sheet.paste(crop,(index*210,row*300+26));draw.text((index*210+3,row*300+5),f'{name} {t:+.2f}s',fill='black')
        print(name,mask_counts[name],flush=True)
    sheet.save(out/'candidate-masks.jpg',quality=90)
    manifest=dict(source_sha256=sync['source_sha256'],resolution=[563,1218],frames=records,
        training_cameras=[n for n in names if n!='view11'],heldout_camera='view11',
        excluded_cameras=['view04','view06','view07'],
        exclusion_reason='Background registration/localization failed support gate; no fabricated poses.',
        masks=dict(method='Max RGB difference >35 against real paired empty reference; rows 400:1150; largest 8-connected component',pixels=mask_counts),
        limitations='Preparation only; approximate one-event synchronization, arbitrary world scale. Candidate masks can include shadows and omit thin/dark board parts. No background pretraining or board reconstruction performed.')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('Prepared',len(records),'images; no training launched',flush=True)


if __name__=='__main__':main()
