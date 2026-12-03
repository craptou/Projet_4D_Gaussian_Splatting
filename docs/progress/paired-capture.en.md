# Empty-background / replay pairs — 3 December 2026

[Español](paired-capture.es.md) · [Measured evidence](../evidence/paired-capture-2026-12-03.json)

The owner supplied a **539.83-second** unedited True Skate recording with a light patterned deck surface and a red underside. It includes fixed views, empty-scene periods, replay menus and intervening following-camera shots. This acquisition prepares the proposed background-first experiment; no reconstruction or training has been run on these new data.

## Recovered material

- **11 paired viewpoints:** a real empty-background PNG and a fixed replay video per view.
- **11 additional approach videos**, kept separately. The board can enter these clips; they are not empty-background footage.
- **22 videos**, totaling **89.40 seconds / 5,364 decoded frames**, including **41.70 seconds** of replay footage. Videos occupy **16.12 MiB**; PNGs are additional.
- Original **1126 × 2436** framing, H.264 CRF 18, no audio. Constant 60 FPS exports resample the variable-rate recording; they do not create new observations.

![Real empty backgrounds above matching replay views, first four pairs](../assets/paired-capture-1.jpg)

[Pairs 05–08](../assets/paired-capture-2.jpg) · [Pairs 09–11](../assets/paired-capture-3.jpg). Preview instants differ between views. These are owner-recorded gameplay images, not reconstructions; game assets belong to their respective owners.

## Extraction and checks

The menu detector located hidden-menu intervals at 10 samples/second. Visual inspection of camera-mode menus and a 2 FPS contact sheet identified fixed passages, empty reference instants and following-camera interludes. **One hidden-menu interval can contain both camera types**, so hiding the HUD alone is insufficient for segmentation.

The reviewed windows in [`configs/paired-capture-2026-12-03.json`](../../configs/paired-capture-2026-12-03.json) are bound to the source SHA-256. [`recover_paired_capture.py`](../../scripts/recover_paired_capture.py) refines them against the empty reference at 10 FPS. Within a background region at 320-pixel preview width, median absolute grayscale difference must be ≤1 and the 80th percentile ≤3. The longest uninterrupted stable run is retained, with a further 0.1-second inward margin at each end. This excludes following shots and camera-return transitions. Thresholds are specific to this recording.

Five SIFT comparisons per retained clip provide **110 background checks**, each with at least 80 matches. Across all checks, median displacement is at most **0.361 preview pixels** and the 90th percentile at most **0.672 pixels**. These sampled framing checks do not estimate camera poses.

[`validate_paired_capture.py`](../../scripts/validate_paired_capture.py) fully decoded all 22 videos, checked dimensions, frame counts and 60 FPS metadata, and detected **zero frames with the replay-control menu pattern**. All 11 full-resolution PNGs loaded successfully. The original SHA-256 is unchanged; source timestamps and individual file hashes are in the evidence JSON. Three focused tests cover rejection of a changed camera, exclusion of a following-shot gap and tolerance of a small moving foreground.

## Local files and reproduction

All exports are in `data/raw/true-skate-paired-2026-12-03/`:

| Path | Content |
| --- | --- |
| `background/view01.png` … `view11.png` | Visually inspected empty-scene references |
| `replay/view01.mp4` … `view11.mp4` | Fixed board views after the following-camera passage |
| `approach/view01.mp4` … `view11.mp4` | Earlier fixed passages; the board can arrive during these clips |
| `review/pairs-1.jpg` … `pairs-3.jpg` | Empty / replay contact sheets |
| `manifest.json` | Source ranges, pairing, checks and limitations |

```powershell
.\.venv\Scripts\python.exe scripts/recover_paired_capture.py --export
.\.venv\Scripts\python.exe scripts/validate_paired_capture.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_paired_capture.py -v
```

For repeated extraction, choose a fresh `--output`; existing manifests/media are protected against overwrite. Original footage, datasets and analysis traces remain local and ignored by Git. Code, reviewed windows, compact evidence and small previews are published. Older datasets and models are preserved.

## Limits and next gate

The lower controls are absent, but **trick/score text remains in some frames**; exclude those pixels before masks or training. Each empty PNG is a real frame, not an inpainted or synthesized background.

Next: estimate cameras from these new backgrounds, align replay time and inspect common airborne-board coverage. Camera switches may remove part of the trick, so complete flip coverage remains unverified. New view IDs are independent of earlier captures; previous poses and splits must not be reused. Then assess background subtraction for masks, accounting for shadows/compression, before testing background pretraining and freezing. Successful extraction is a data-preparation result, not evidence of successful board reconstruction.
