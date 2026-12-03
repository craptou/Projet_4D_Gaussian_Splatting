"""Prepare 17 approximately synchronized instants and reviewed candidate masks."""
from concurrent.futures import ThreadPoolExecutor
import argparse,json,hashlib,shutil,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
from static_board_geometry import largest_component

ROOT=Path(__file__).resolve().parents[1]

def foreground(target,background):
    mask=np.abs(target.astype(np.int16)-background.astype(np.int16)).max(2)>25
    mask[:400]=False;mask[1150:]=False
    closed=Image.fromarray(mask.astype(np.uint8)*255).filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))
    component=largest_component(np.array(closed)>0)
    if not component.any():return component
    y,x=np.where(component)
    # Fill enclosed holes inside the chosen component, preserving external background.
    x0=max(0,int(x.min())-1);x1=min(563,int(x.max())+2)
    y0=max(0,int(y.min())-1);y1=min(1218,int(y.max())+2)
    crop=Image.fromarray(component[y0:y1,x0:x1].astype(np.uint8)*255).copy()
    ImageDraw.floodfill(crop,(0,0),128)
    if crop.getpixel((0,0))!=128:raise ValueError('Exterior flood fill failed')
    filled=np.array(crop);component[y0:y1,x0:x1]=filled!=128
    return component

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-masks',action='store_true')
    args=parser.parse_args()
    raw=ROOT/'data/raw/true-skate-paired-2026-12-03'
    previous=ROOT/'data/processed/true-skate-paired-2026-12-03'
    out=ROOT/'data/processed/true-skate-temporal-17-2026-12-03'
    old=None
    if out.exists():
        if not args.refresh_masks:raise ValueError('Preparation already exists; --refresh-masks preserves verified RGB inputs')
        old=json.loads((out/'manifest.json').read_text())
        backup=out/'manifest.before-mask-refresh.json'
        if not backup.exists():shutil.copy2(out/'manifest.json',backup)
    base=json.loads((previous/'manifest.json').read_text())
    static=json.loads((ROOT/'outputs/background-densification-20261203-171906-082718Z/result.json').read_text())
    alignment=json.loads((ROOT/'outputs/paired-sync-2026-12-03/alignment.json').read_text())
    assert alignment['source_sha256']==base['source_sha256']==static['source_sha256']
    names=static['training_cameras']+['view11'];frames=[];counts={};hashes={};warnings=[]
    out.mkdir(parents=True,exist_ok=args.refresh_masks);(out/'review').mkdir(exist_ok=args.refresh_masks)
    times=np.linspace(-.85,-.05,17)
    jobs=[]
    for name in names:
        (out/'images'/name).mkdir(parents=True,exist_ok=args.refresh_masks);(out/'masks'/name).mkdir(parents=True,exist_ok=args.refresh_masks)
        source=next(r for r in base['frames'] if r['camera_id']==name)
        onset=next(c['score_onset_seconds'] for c in alignment['cameras'] if c['id']==name)
        for i,t in enumerate(times):
            path=out/f'images/{name}/{i:03d}.png'
            r=dict(source,image_path=f'images/{name}/{i:03d}.png',candidate_mask_path=f'masks/{name}/{i:03d}.png',
                source_clip_time_seconds=onset+float(t),time_relative_to_score_seconds=float(t),time=i/16,sample_index=i)
            jobs.append((r,path))
    def extract(job):
        r,path=job;name=r['camera_id'];index=r['sample_index']
        if args.refresh_masks:
            if hashlib.sha256(path.read_bytes()).hexdigest()!=old['files_sha256'][r['image_path']]:
                raise ValueError('RGB input changed; refusing mask refresh')
            return r
        if index%4==0:
            shutil.copy2(previous/f'images/{name}/{index//4:03d}.png',path)
        else:
            subprocess.run(['ffmpeg','-nostdin','-v','error','-ss',str(r['source_clip_time_seconds']),
                '-i',str(raw/f'replay/{name}.mp4'),'-frames:v','1','-vf','scale=563:1218','-n',str(path)],check=True)
        return r
    frames=list(ThreadPoolExecutor(max_workers=4).map(extract,jobs))
    for name in names:
        with Image.open(previous/f'background/{name}.png') as im:bg=np.array(im.convert('RGB'))
        values=[];sheet=Image.new('RGB',(5*210,4*300),'white');draw=ImageDraw.Draw(sheet)
        for r in [f for f in frames if f['camera_id']==name]:
            i=r['sample_index'];path=out/r['image_path']
            with Image.open(path) as im:target=np.array(im.convert('RGB'));assert im.size==(563,1218)
            mask=foreground(target,bg);n=int(mask.sum());values.append(n)
            if n<20 or n>30000:warnings.append(dict(camera=name,index=i,pixels=n,reason='Unusually small/large candidate; visual review required'))
            Image.fromarray(mask.astype(np.uint8)*255).save(out/r['candidate_mask_path'])
            visual=target.copy();visual[mask]=(visual[mask]*.5+np.array([255,30,30])*.5).astype(np.uint8)
            crop=Image.fromarray(visual).crop((0,430,563,1150)).resize((210,269))
            sheet.paste(crop,((i%5)*210,(i//5)*300+26));draw.text(((i%5)*210+3,(i//5)*300+4),f'{name} / {r["time_relative_to_score_seconds"]:+.2f}s',fill='black')
            for key in ['image_path','candidate_mask_path']:hashes[r[key]]=hashlib.sha256((out/r[key]).read_bytes()).hexdigest()
        counts[name]=values;sheet.save(out/f'review/{name}-masks.jpg',quality=88)
        print(name,'mask range',min(values),max(values),'17 instants',flush=True)
    assert len(frames)==119 and sum(r['split']=='train' for r in frames)==102
    assert all(r['camera_id']!='view11' for r in frames if r['split']=='train')
    manifest=dict(source_sha256=base['source_sha256'],resolution=[563,1218],frames=frames,
        training_cameras=static['training_cameras'],heldout_camera='view11',sample_count=17,canonical_time=.75,
        canonical_sample_index=12,time_grid_resolution=17,
        mask_method='Paired real-background RGB max difference >25; rows 400:1150; 3x3 closing; largest component; enclosed-hole filling',
        mask_pixels=counts,warnings=warnings,files_sha256=hashes,
        limitations='Approximate alignment inherited from one score event. Candidate masks include shadows and can lose edge-on/dark board parts; no semantic or geometric ground truth. View11 reused for validation, never optimization.')
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print('READY: 102 training + 17 validation frames; warnings:',warnings,flush=True)

if __name__=='__main__':main()
