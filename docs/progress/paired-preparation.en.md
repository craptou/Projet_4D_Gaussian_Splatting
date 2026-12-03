# New capture: camera estimation and temporal preparation — 3 December 2026

[Español](paired-preparation.es.md) · [Measured evidence](../evidence/paired-preparation-2026-12-03.json) · [Capture extraction](paired-capture.en.md)

**Result:** seven background cameras form a common sparse scene. A separately reserved eighth camera passes localization against that frozen map. Five approximately aligned instants are prepared, giving **35 training images and 5 reserved images**. No training has been launched on this dataset.

## Camera estimation

`prepare_paired_geometry.py` uses the actual empty backgrounds, SIFT correspondences, exhaustive matching, triangulation and bundle adjustment. View11 is excluded before feature matching. Shared SIMPLE_PINHOLE intrinsics start at focal length 2040 pixels; optimization estimates **844.26 pixels**, with principal point fixed at (563,1218). This is an estimate under a camera-model assumption, not known game calibration.

The mapper registers **7/10 training views**, with **556 sparse points** and **0.399-pixel mean reprojection error** at native resolution. Registered views are 01, 02, 03, 05, 08, 09 and 10. The estimated world has arbitrary orientation and scale.

![Sparse scene and estimated training-camera positions](../assets/paired-geometry.png)

The existing `localize_fixed_holdout.py` matches held-out pixels to map points and estimates a PnP pose while preserving map hashes. **View11 passes: 356/365 inliers, median error 0.494 pixels**. Views04 and 06 have insufficient unambiguous correspondences; view07 reaches only 18 inliers and fails the existing 30-inlier gate. These three poses are excluded rather than invented. A small background residual does not establish correct board geometry or independent viewpoint coverage; the reserved viewpoint is near other captured views.

## Approximate replay alignment

`align_paired_capture.py` detects the green **HARD FLIP / Score 64** digits, matching a normalized binary template at IoU ≥0.65 with confirmation in at least three of five frames. All 11 clips contain the event, at different offsets. Their common pre-score window starts at **−0.85 seconds**. Inspection times are **−0.85, −0.65, −0.45, −0.25 and −0.05 seconds** relative to each clip's score onset.

![Five event-aligned instants in the first four recorded views](../assets/paired-coverage-1.jpg)

[Views05–08](../assets/paired-coverage-2.jpg) · [Views09–11](../assets/paired-coverage-3.jpg). The airborne board and its changing faces are visible in the inspected views. This single-event shift is approximate; capture timing, motion speed and small inter-view phase errors remain unverified. It does not establish complete trick coverage or frame-perfect synchronization.

## Prepared images and candidate masks

`stage_paired_samples.py` creates `data/processed/true-skate-paired-2026-12-03/`, with 40 RGB PNGs and 40 candidate masks at 563×1218, eight empty-background references, camera matrices and an explicit train/test manifest. New estimated intrinsics are scaled by two for this resolution. No old camera poses are reused.

Masks threshold maximum RGB difference from each paired real background at >35, retain rows 400:1150 and select the largest connected component. Score text is outside this region; all selected times precede score onset. **The masks are imperfect:** dark areas and thin edge-on surfaces can disappear, wheels can be omitted, and shadows can remain. The weakest inspected example is view03 at −0.65s, with only 124 pixels. Nonempty masks are not a quality guarantee.

![Candidate masks over recorded images; red marks retained pixels](../assets/paired-candidate-masks.jpg)

The next gate is a static, airborne-instant geometric consistency check and mask correction before any foreground-guided training. Then the proposed controlled experiment can learn the empty background, freeze its parameters and optimize the board separately. This staged training remains unimplemented/unrun on the new capture.

## Verification and reproduction

The 40 RGB/mask pairs and eight references were opened and checked for dimensions, nonempty masks, valid source times and train/test separation. Six localization tests and three extraction tests pass. Full raw-video decoding and source integrity were checked during [extraction](paired-capture.en.md). Models, databases and processed images remain local; small previews, evidence and helpers are published.

```powershell
.\.venv\Scripts\python.exe scripts/prepare_paired_geometry.py
.\.venv\Scripts\python.exe scripts/align_paired_capture.py
.\.venv\Scripts\python.exe -c "from PIL import Image; Image.new('L',(1126,2436),255).save('outputs/paired-geometry-2026-12-03/background-mask.png')"
.\.venv\Scripts\python.exe scripts/localize_fixed_holdout.py --reference outputs/paired-geometry-2026-12-03 --output outputs/paired-geometry-2026-12-03/view11-pnp.json --query-id view11 --model-id 0
.\.venv\Scripts\python.exe scripts/stage_paired_samples.py
```

Run from the repository root; scripts require fresh output directories. The three failed localization attempts used the same PnP command with the corresponding view ID and output filename; none was added to the map or processed training split.
