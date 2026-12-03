"""Fully decode exported paired footage and record counts, hashes and UI checks."""
from concurrent.futures import ThreadPoolExecutor
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def validate(root, evidence):
    manifest = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
    if not manifest['exported']:
        raise ValueError('No exported footage to validate')

    def clip(passage):
        path = root/passage['path']
        probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error',
            '-select_streams', 'v:0', '-show_entries',
            'stream=width,height,r_frame_rate,nb_frames', '-of', 'json', str(path)]))['streams'][0]
        raw = subprocess.check_output(['ffmpeg', '-nostdin', '-v', 'error',
            '-threads', '2', '-i', str(path), '-vf',
            'crop=1000:280:64:2128,scale=250:70:flags=area', '-an',
            '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1'])
        frames = np.frombuffer(raw, np.uint8).reshape(-1, 70, 250, 3).astype(np.int16)
        back, share = frames[:, 35:55, 5:70], frames[:, 35:55, 95:160]
        red = ((back[:, :, :, 0] > back[:, :, :, 1]+35) &
               (back[:, :, :, 0] > back[:, :, :, 2]+35)).mean(axis=(1, 2))
        teal = ((share[:, :, :, 1] > share[:, :, :, 0]+35) &
                (share[:, :, :, 2] > share[:, :, :, 0]+25)).mean(axis=(1, 2))
        menu_frames = int(((red > .4) & (teal > .4)).sum())
        if len(frames) != passage['frames'] or int(probe['nb_frames']) != len(frames):
            raise ValueError(f'Unexpected decoded frame count: {path}')
        if [probe['width'], probe['height']] != [1126, 2436] or probe['r_frame_rate'] != '60/1':
            raise ValueError(f'Unexpected dimensions/rate: {path}')
        if menu_frames:
            raise ValueError(f'Replay controls detected in {path}')
        checks = passage['reference_checks']
        result = dict(path=passage['path'], sha256=digest(path), bytes=path.stat().st_size,
            frames=len(frames), duration_seconds=passage['duration_seconds'],
            source_start_seconds=passage['source_start_seconds'],
            source_end_seconds=passage['source_end_seconds'],
            replay_menu_frames=menu_frames,
            reference_checks=len(checks),
            max_reference_median_pixels=max(c['median_pixels'] for c in checks),
            max_reference_p90_pixels=max(c['p90_pixels'] for c in checks))
        print(f'Verified {passage["path"]}: {len(frames)} frames, no replay controls', flush=True)
        return result

    passages = [pair[role] for pair in manifest['pairs'] for role in ['approach', 'replay']]
    clips = list(ThreadPoolExecutor(max_workers=3).map(clip, passages))
    backgrounds = []
    for pair in manifest['pairs']:
        path = root/pair['background']
        with Image.open(path) as image:
            image.load()
            if image.size != (1126, 2436):
                raise ValueError(f'Unexpected background dimensions: {path}')
        backgrounds.append(dict(id=pair['id'], path=pair['background'], sha256=digest(path),
            source_time_seconds=pair['background_time_seconds'],
            visually_reviewed_empty=pair['background_visually_reviewed_empty']))
    source_unchanged = digest(Path(manifest['source'])) == manifest['source_sha256']
    if not source_unchanged:
        raise ValueError('Original recording changed')
    result = dict(date='2026-12-03', stage='Paired capture extraction, before calibration/training',
        source=manifest['source'], source_sha256=manifest['source_sha256'],
        source_unchanged=source_unchanged, pair_count=len(backgrounds),
        clip_count=len(clips), total_decoded_frames=sum(c['frames'] for c in clips),
        total_duration_seconds=round(sum(c['duration_seconds'] for c in clips), 6),
        total_clip_bytes=sum(c['bytes'] for c in clips),
        resolution=[1126, 2436], export_fps=60, method=manifest['method'],
        reference_check_resolution=manifest['comparison_resolution'],
        backgrounds=backgrounds, clips=clips, limitations=manifest['limitations'])
    evidence.parent.mkdir(parents=True, exist_ok=True)
    evidence.write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(f'Complete: {len(backgrounds)} backgrounds and {len(clips)} clips; {evidence}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('data/raw/true-skate-paired-2026-12-03'))
    parser.add_argument('--evidence', type=Path,
                        default=Path('docs/evidence/paired-capture-2026-12-03.json'))
    args = parser.parse_args()
    validate(args.root, args.evidence)
