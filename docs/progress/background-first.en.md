# Empty-background pretraining and freezing — 3 December 2026

[Español](background-first.es.md) · [Measured evidence](../evidence/background-first-2026-12-03.json)

## Plan and scope

1. Check the new camera estimates against the board at one airborne instant; initialize board Gaussians using training views only.
2. Fit the empty environment from real background images.
3. Freeze every environment parameter and optimize additional board Gaussians.
4. Compare against the reserved view and an otherwise identical control that allows the environment to change.

All four steps were executed. This is a **static feasibility experiment at −0.25 seconds before scoring**, before adding temporal deformation. It uses the pinned 4DGaussians coarse Gaussian renderer with a small fixed population. It is not a full 4D reconstruction or an upstream training recipe.

## Inputs and geometric gate

The previous seven-camera background map has low image residuals, but that alone does not verify board geometry. An all-view centroid triangulation produced large discrepancies. A training-only pair-consensus diagnostic identified a point within 20 pixels of the mask centroid in six views: **01, 02, 03, 08, 09 and 10**. View05 misses by **124.4 pixels** and is excluded from this experiment. This diagnostic is approximate: differently projected mask centroids need not be the projection of the same physical point.

The six training silhouettes initialize an approximate board volume with **1,101 samples**. No held-out pixels contribute to its shape, color or selection. Background initialization uses 556 training-map points, each copied six times with small seeded spatial jitter: **3,336 Gaussians**. A uniform world scale of four preserves projections and keeps board seeds beyond the renderer's near cutoff. View11 remains reserved; its pixels are used only for evaluation. Pose localization against the frozen map was performed in the preceding preparation stage.

## Executed protocol

| Stage | Images / initialization | Steps | Parameters updated |
| --- | --- | ---: | --- |
| Empty environment | Six real empty images | 2,000 | Background position, scale, quaternion, opacity, degree-zero SH color |
| Frozen environment + board | Six recorded images at the chosen instant | 1,500 | Board attributes only |
| Unfrozen control | Same pretrained background and identical initial board | 1,500 | Background and board attributes |

The two board trials use the same camera order, masks, initial attributes, Adam learning rates and full-image L1 + 0.2 × candidate-mask L1. The control tests freezing after pretraining; it is not a comparison against training from scratch. Resolution is **282×610**. There is no densification, pruning or deformation network. The fixed small population keeps this first diagnostic bounded, but limits environment fidelity.

**Freezing is verified exactly:** SHA-256 hashes of all background tensors—positions, scales, rotations, opacity and color—are identical before and after the frozen trial. Background tensors have gradients disabled and are absent from its optimizer. In the unfrozen control, hashes change. Checkpoints are saved separately. The complete optimization and evaluation took **25.5 seconds**, excluding runtime startup, on the RTX 4050 Laptop GPU.

## Reserved-view result

![Recorded image, background only, frozen background plus board, unfrozen control](../assets/background-first-heldout.jpg)

![Same order, enlarged around the reserved-view board](../assets/background-first-board.jpg)

| View11 metric | Empty model only | Frozen background + board | Unfrozen control |
| --- | ---: | ---: | ---: |
| Full-image PSNR | 13.37 dB | 13.37 dB | 14.09 dB |
| Candidate-mask PSNR, 271 pixels | 13.98 dB | 21.89 dB | 20.85 dB |
| Mask bounding box + 15-pixel margin PSNR | 21.35 dB | 21.54 dB | 21.40 dB |

**Interpretation:** adding the board improves the small foreground region, and freezing has a modest advantage over this control there. The advantage is only **0.14 dB in the larger box**. The board is partially recognizable, but ghosting/additional structure remains, and the background is severely blurred. This does **not** establish a successful reconstruction or general superiority of freezing. The small, imperfect mask can miss exactly the pixels where artifacts occur. The reserved viewpoint is also near training viewpoints.

## What this resolves and what remains

The proposed separation is implemented and works mechanically: real empty-image pretraining, new actor population, actual parameter freezing and controlled evaluation. This differs from the earlier experiment that only made the environment invariant with respect to time while still allowing its parameters to train.

The next useful gate is stronger static geometry and silhouette consistency, together with a better empty-environment fit, before temporal training. More iterations alone cannot establish correct camera geometry, mask completeness or synchronization. No motion, point tracking, rotation measurement or full-flip reconstruction is demonstrated here.

Local outputs and tensor checkpoints are in `outputs/background-first-2026-12-03/`. Source recordings and earlier experiments are preserved. Scripts, evidence and small comparison images are published; models remain local and ignored by Git.

## Reproduction

Use the existing prepared capture, Windows helper environment and installed WSL GPU environment. Run from the repository root with a fresh experiment directory:

```powershell
.\.venv\Scripts\python.exe scripts/prepare_background_first.py
$taskLinuxPath = (wsl -d Ubuntu-22.04 -- wslpath -a (Get-Location).Path).Trim()
wsl -d Ubuntu-22.04 -- /opt/skate4d/venv/bin/python -u "$taskLinuxPath/scripts/train_background_first.py"
.\.venv\Scripts\python.exe scripts/evaluate_background_first.py
```

The preparer refuses an existing experiment directory; completed training is protected against rerun. Raw results include step-wise progress, exact parameter hashes and per-view metrics. Training contains assertions for train/test separation, positive seed depth and exact background preservation. All 28 rendered/recorded images were opened and dimension-checked after execution.
