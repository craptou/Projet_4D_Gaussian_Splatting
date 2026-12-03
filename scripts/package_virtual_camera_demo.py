"""Encode virtual-view renders for the repository README, without changing slides."""
import hashlib,json,subprocess
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont


def main():
    root=Path(__file__).resolve().parents[1]
    out=root/'outputs/virtual-camera-2026-12-03'
    report=json.loads((out/'render-report.json').read_text())
    presentation=out/'presentation';presentation.mkdir(exist_ok=False)
    font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23)
    for i in range(report['frames']):
        with Image.open(out/'comparison'/f'{i:04d}.png') as im:
            frame=Image.new('RGB',(1128,720),'#f4f7f8')
            frame.paste(im.crop((0,400,1128,1040)),(0,80))
        draw=ImageDraw.Draw(frame)
        draw.text((12,8),'Frozen instant + moving camera',font=font,fill='#007c78')
        draw.text((576,8),'Moving time + same camera',font=font,fill='#007c78')
        draw.text((12,42),'Action crop. Synthetic viewpoints; reconstruction defects remain.',font=font,fill='#18343f')
        frame.save(presentation/f'{i:04d}.png')
    assets=root/'docs/assets'
    videos=[]
    for role in ['static','motion','presentation']:
        name='comparison' if role=='presentation' else role
        path=assets/f'virtual-camera-{name}.mp4'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-framerate','20','-i',str(out/role/'%04d.png'),
            '-frames:v','120','-an','-c:v','libx264','-preset','fast','-crf','20','-threads','2',
            '-pix_fmt','yuv420p','-movflags','+faststart','-n',str(path)],check=True)
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
            '-show_entries','stream=width,height,nb_frames,r_frame_rate','-of','json',str(path)]))['streams'][0]
        assert int(probe['nb_frames'])==120 and probe['r_frame_rate']=='20/1'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-i',str(path),'-f','null','-'],check=True)
        videos.append(dict(path=path.relative_to(root).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),**probe))
    gif=assets/'virtual-camera-comparison.gif'
    subprocess.run(['ffmpeg','-nostdin','-v','error','-framerate','20','-i',str(presentation/'%04d.png'),
        '-filter_complex','fps=8,scale=640:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96:stats_mode=diff[p];[b][p]paletteuse=dither=bayer:bayer_scale=5',
        '-loop','0','-n',str(gif)],check=True)
    poster=assets/'virtual-camera-poster.jpg'
    Image.open(presentation/'0000.png').save(poster,quality=92)
    poses=[np.array(r['world_to_camera']) for r in report['cameras']]
    records=json.loads((root/'data/processed/true-skate-temporal-17-2026-12-03/manifest.json').read_text())['frames']
    known={r['camera_id']:np.array(r['world_to_camera']) for r in records}
    centers=[-p[:,:3].T@p[:,3] for p in poses]
    known_centers=[-p[:,:3].T@p[:,3] for p in known.values()]
    nearest=min(float(np.linalg.norm(a-b)) for a in centers for b in known_centers)
    assert nearest>1e-4
    report.update(encoded_videos=videos,gif=gif.relative_to(root).as_posix(),
        nearest_known_camera_center_distance_arbitrary_units=nearest,
        presentation_crop_in_labeled_panel_xyxy=[0,400,564,1040],
        interpretation='New 3D camera poses rendered from the learned scene, not a 2D pan/crop of recorded footage. Small path, no ground truth and visible artifacts; optional presentation crop, full frames available.')
    (root/'docs/evidence/virtual-camera-2026-12-03.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Ready: three 6-second MP4s and README GIF. Minimum new-camera distance:',nearest)

if __name__=='__main__':main()
