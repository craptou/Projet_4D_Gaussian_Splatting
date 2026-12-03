"""Publish measured static-pilot evidence and readable heldout comparisons."""
import json,shutil
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw

def main():
    out=Path('outputs/background-first-2026-12-03')
    report=json.loads((out/'result.json').read_text())
    source=Path('data/processed/true-skate-paired-2026-12-03')
    r=next(r for r in json.loads((source/'manifest.json').read_text())['frames']
           if r['camera_id']=='view11' and r['image_path'].endswith('003.png'))
    mask=np.array(Image.open(source/r['candidate_mask_path']).resize((282,610),Image.Resampling.NEAREST))>0
    y,x=np.where(mask);box=(max(0,int(x.min())-15),max(0,int(y.min())-15),
                            min(282,int(x.max())+16),min(610,int(y.max())+16))
    keys=['recorded','background_only','frozen_background','joint_control']
    sheet=Image.new('RGB',(4*282,610+26),'white');draw=ImageDraw.Draw(sheet)
    detail=Image.new('RGB',(4*300,30+round((box[3]-box[1])*300/(box[2]-box[0]))),'white');dd=ImageDraw.Draw(detail)
    gt=np.array(Image.open(out/'view11-recorded.png'),dtype=float)/255
    boxmetrics={}
    for i,key in enumerate(keys):
        with Image.open(out/f'view11-{key}.png') as im:
            sheet.paste(im,(i*282,26));draw.text((i*282+3,5),key,fill='black')
            crop=im.crop(box);crop.thumbnail((300,320));crop=crop.resize((300,round(crop.height*300/crop.width)))
            detail.paste(crop,(i*300,30));dd.text((i*300+4,6),key,fill='black')
            if key!='recorded':
                arr=np.array(im,dtype=float)/255
                a,b,c,d=box;mse=((arr[b:d,a:c]-gt[b:d,a:c])**2).mean()
                boxmetrics[key]=-10*float(np.log10(mse))
    sheet.save('docs/assets/background-first-heldout.jpg',quality=92)
    detail.save('docs/assets/background-first-board.jpg',quality=92)
    report['heldout_padded_mask_box_xyxy']=box
    report['heldout_padded_box_psnr_db']=boxmetrics
    report['geometry_gate']=json.loads((out/'geometry-gate.json').read_text())
    report['interpretation']='Freezing verified exactly. Small candidate-mask advantage over joint control at one instant; blurred background and approximate geometry/masks prevent a successful reconstruction claim.'
    Path('docs/evidence/background-first-2026-12-03.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Padded-box PSNR:',boxmetrics)
    print('freeze verified:',report['frozen_background_unchanged'])

if __name__=='__main__':main()
