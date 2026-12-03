"""Export reviewed fixed-camera passages and real empty background stills.

The review JSON is specific to a source hash. Pixel comparisons refine camera
return boundaries; SIFT checks compare each passage to its empty reference.
Neither check estimates camera poses or synchronizes replay time.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw
import pycolmap


def stable_runs(flags):
    """Return half-open runs, keeping gaps as exclusions rather than bridging."""
    values = np.asarray(flags, dtype=bool)
    edges = np.diff(np.r_[False, values, False].astype(int))
    return list(zip(np.flatnonzero(edges == 1).tolist(),
                    np.flatnonzero(edges == -1).tolist()))


def decode_gray(source, start, duration=None):
    command = ['ffmpeg', '-nostdin', '-v', 'error', '-hwaccel', 'cuda',
               '-ss', str(start), '-i', str(source)]
    if duration is None:
        command += ['-frames:v', '1', '-vf', 'scale=320:692']
    else:
        command += ['-t', str(duration), '-vf', 'fps=10,scale=320:692']
    command += ['-an', '-pix_fmt', 'gray', '-f', 'rawvideo', 'pipe:1']
    raw = subprocess.check_output(command)
    return np.frombuffer(raw, np.uint8).reshape(-1, 692, 320)


def refine(source, bounds, reference):
    start, end = bounds
    frames = decode_gray(source, start, end-start)
    delta = np.abs(frames[:, 100:590].astype(np.int16)-reference[100:590])
    med = np.median(delta, axis=(1, 2))
    p80 = np.percentile(delta, 80, axis=(1, 2))
    # A board changes a small fraction of the image. A moving background does not.
    runs = stable_runs((med <= 1) & (p80 <= 3))
    if not runs:
        raise ValueError(f'No stable segment inside {bounds}')
    first, last = max(runs, key=lambda pair: pair[1]-pair[0])
    # fps=10 output samples represent bins. Keep another full analysis bin at
    # both ends, then quantize inward to the 60 FPS export grid.
    a = math.ceil((start+first/10+.1)*60-1e-6)/60
    b = math.floor((min(end, start+last/10)-.1)*60+1e-6)/60
    if b-a < 1:
        raise ValueError(f'Usable segment too short: {a}, {b}')
    return dict(source_start_seconds=a, source_end_seconds=b,
                duration_seconds=round(b-a, 6), frames=round((b-a)*60),
                analysis_sample_count=len(frames),
                stable_analysis_run=[first, last],
                max_median_difference=float(med[first:last].max()),
                max_p80_difference=float(p80[first:last].max()))


def recover(review_path, output, export):
    review = json.loads(review_path.read_text(encoding='utf-8'))
    source = Path(review['source'])
    with source.open('rb') as stream:
        fingerprint = hashlib.file_digest(stream, 'sha256').hexdigest()
    if fingerprint != review['source_sha256']:
        raise ValueError('The video does not match the reviewed source hash')
    if (output/'manifest.json').exists():
        raise ValueError('Choose a fresh output directory; existing manifest found')
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error',
        '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
        '-of', 'json', str(source)]))['streams'][0]
    if [probe['width'], probe['height']] != [1126, 2436]:
        raise ValueError('The reviewed UI and comparison regions require 1126x2436')
    for directory in ['background', 'approach', 'replay', 'review']:
        (output/directory).mkdir(parents=True, exist_ok=True)
    extraction = pycolmap.FeatureExtractionOptions(num_threads=2, max_image_size=1100)
    extraction.sift.max_num_features = 2048
    extractor = pycolmap.FeatureExtractor.create(extraction, pycolmap.Device.cpu)
    matcher = pycolmap.FeatureMatcher.create(
        pycolmap.FeatureMatchingOptions(num_threads=2), pycolmap.Device.cpu)

    def features(gray):
        keypoints, descriptors = extractor.extract_from_uint8_array(
            np.ascontiguousarray(gray[100:590]))
        return np.array([[p.x, p.y] for p in keypoints]), descriptors

    def compare(a, b):
        matches = np.asarray(matcher.match(pycolmap.FeatureKeypoints(), a[1],
                                          pycolmap.FeatureKeypoints(), b[1]))
        if len(matches) < 80:
            raise ValueError(f'Not enough background matches: {len(matches)}')
        displacement = np.linalg.norm(a[0][matches[:, 0]]-b[0][matches[:, 1]], axis=1)
        result = dict(matches=len(matches), median_pixels=float(np.median(displacement)),
                      p90_pixels=float(np.percentile(displacement, 90)))
        result['consistent'] = result['median_pixels'] <= .5 and result['p90_pixels'] <= 2
        if not result['consistent']:
            raise ValueError(f'Background moved: {result}')
        return result

    pairs = []
    for reviewed in review['pairs']:
        name = reviewed['id']
        reference = decode_gray(source, reviewed['background_time'])[0]
        anchor = features(reference)
        pair = dict(id=name, background_time_seconds=reviewed['background_time'],
                    background=f'background/{name}.png', background_visually_reviewed_empty=True)
        for role in ['approach', 'replay']:
            passage = refine(source, reviewed[role], reference)
            times = np.linspace(passage['source_start_seconds']+.05,
                                passage['source_end_seconds']-.05, 5)
            checks = []
            for time in times:
                gray = decode_gray(source, time)[0]
                checks.append(dict(source_time_seconds=float(time),
                                   **compare(anchor, features(gray))))
            passage.update(path=f'{role}/{name}.mp4', reference_checks=checks)
            pair[role] = passage
            print(f'{name} {role}: {passage["source_start_seconds"]:.2f} - '
                  f'{passage["source_end_seconds"]:.2f}s; five background checks passed', flush=True)
        # Preview the board early in the recovered action passage, before landing.
        preview_time = pair['replay']['source_start_seconds']+.35
        for label, time in [('background', reviewed['background_time']), ('replay', preview_time)]:
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(time),
                '-i', str(source), '-frames:v', '1', '-vf', 'scale=320:692',
                '-q:v', '2', '-n', str(output/'review'/f'{name}-{label}.jpg')], check=True)
        pair['preview_time_seconds'] = preview_time
        if export:
            subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-ss',
                str(reviewed['background_time']), '-i', str(source), '-frames:v', '1',
                '-n', str(output/pair['background'])], check=True)
            for role in ['approach', 'replay']:
                passage = pair[role]
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-hwaccel', 'cuda',
                    '-ss', str(passage['source_start_seconds']), '-i', str(source),
                    '-map', '0:v:0', '-an', '-vf', 'fps=60', '-frames:v', str(passage['frames']),
                    '-c:v', 'libx264', '-preset', 'fast', '-crf', '18', '-threads', '2',
                    '-movflags', '+faststart', '-n', str(output/passage['path'])], check=True)
            print(f'{name}: full-resolution background and two clips exported', flush=True)
        pairs.append(pair)
        # Leave progress recoverable if a later extraction fails.
        (output/'progress.json').write_text(json.dumps(pairs, indent=2)+'\n', encoding='utf-8')
    report = dict(source=source.name, source_sha256=fingerprint,
        source_resolution=[1126, 2436], review=str(review_path), export_fps=60,
        export_timing='60 FPS resampling of variable-rate footage; no added observations',
        method='Visually reviewed windows, 10 FPS pixel comparison to real empty reference, '
               'inward 0.1s margins, five SIFT comparisons per exported passage',
        comparison_region_xywh=[0, 100, 320, 490], comparison_resolution=[320, 692],
        pixel_thresholds=dict(median=1, p80=3),
        pairs=pairs, exported=export,
        limitations=['Replay controls and intervening following shots excluded.',
            'Score/trick overlays remain in some replay frames; exclude their pixels before training.',
            'Approach clips can contain the board. Only the selected background PNG is an empty reference.',
            'Camera calibration, replay synchronization, and reconstruction remain to be validated.',
            'Five sampled SIFT checks support fixed framing; they are not recovered camera poses.'])
    (output/'manifest.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    # Separate sheets keep previews readable without altering exported raw frames.
    for offset in range(0, len(pairs), 4):
        sheet = Image.new('RGB', (4*320, 728*2), 'white')
        draw = ImageDraw.Draw(sheet)
        for column, pair in enumerate(pairs[offset:offset+4]):
            for row, label in enumerate(['background', 'replay']):
                with Image.open(output/'review'/f'{pair["id"]}-{label}.jpg') as image:
                    sheet.paste(image, (column*320, row*728+30))
                draw.text((column*320+5, row*728+6), pair['id']+' / '+label, fill='black')
        sheet.save(output/'review'/f'pairs-{offset//4+1}.jpg', quality=90)
    print(f'Complete: {len(pairs)} pairs; exported={export}; {output}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', type=Path, default=Path('configs/paired-capture-2026-12-03.json'))
    parser.add_argument('--output', type=Path, default=Path('data/raw/true-skate-paired-2026-12-03'))
    parser.add_argument('--export', action='store_true')
    args = parser.parse_args()
    recover(args.review, args.output, args.export)
