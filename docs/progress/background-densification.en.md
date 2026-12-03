# Bounded background densification — 3 December 2026

[Español](background-densification.es.md) · [Previous fixed-count experiment](background-duration.en.md)

**Completed result:** increasing the background from 3,336 to 20,000 Gaussians improves the reserved empty view and the appearance of the static board. The frozen model's added-change error also decreases, supporting an improvement beyond an additive background-error effect. This is still a restricted static result with visible defects. [Measured evidence](../evidence/background-densification-2026-12-03.json).

The owner pointed out that the long-run board looked more recognizable even though some PSNR regions gave an unfavorable ranking. That observation is valid: image PSNR measures pixel error, not board shape. A cleaner environment changes full-image and padded-box scores; imperfect foreground masks can include background and exclude ghost structure. Visual assessment and region definitions must accompany the numbers.

## Controlled protocol

This experiment preserves the six training views, reserved view11, source images, masks, seeds, 282×610 resolution, optimizer settings and 30,000-step budgets from the fixed-count long run. Only background population control changes. The actor retains its original 1,101 Gaussians. The experiment remains one static instant, not animated 4D training.

During empty-scene pretraining, `BackgroundDensifier` accumulates visible screen-space position-gradient magnitudes from **training images only**. From step 500 through 15,000, every 100 steps it selects observed points with mean gradient ≥0.0002 and opacity >0.005. Selection is limited to the strongest 5% of the population per event, at most 1,024 points, and a strict **20,000-point total cap**.

Points whose maximum observed projected radius exceeds 12 pixels are replaced by two smaller Gaussians displaced along their largest rotated scale axis; their scales are divided by 1.6. Smaller points are cloned. Existing Adam moments survive for retained points; new offspring moments start at zero. Growth stops at the cap. This is a bounded adaptation of Gaussian clone/split operations, **not the complete upstream density-control recipe**: there is no pruning or opacity-reset schedule.

The resulting empty environment is then frozen for 30,000 actor steps. An unfrozen control starts from the same pretrained environment and identical actor initialization for another 30,000 steps. Densification is disabled in both actor trials, so background/actor attribution and the freezing comparison remain explicit. Background parameter hashes must remain identical during the frozen phase.

Three GPU tests check preservation of Adam history and continued optimization, split geometry/scale, and growth/visibility bounds. An end-to-end 600-step background smoke run exercised actual gradient collection, growth from 3,336 to 3,677 points and both actor phases. Two CPU tests check cancellation of an additive background error and detection of ghosts outside a small mask by the larger-region change measure.

## Evaluation beyond one PSNR number

The same recorded view, fixed-count and densified renders are shown at full frame and in the same padded board box. The ordinary full-image, approximate-mask and box metrics remain separate. None is treated as a direct board-shape score.

For **frozen** models only, an additional diagnostic compares `(render with actor − render without actor)` against `(recorded replay − real empty reference)`, using mean absolute error in the same padded box. This cancels an additive error shared by the two model-background renders. It still depends on occlusion, colors, shadows and calibration, and it is not a semantic silhouette or independent geometry measurement. For the unfrozen control, the pretrained empty render would not represent its subsequently changed environment, so this subtraction is not used there.

## Completed comparison

The run `outputs/background-densification-20261203-171906-082718Z/` completed all **90,000 steps** in **780.3 seconds of optimization/evaluation**, approximately 13 minutes, plus startup. There were 37 growth events; the 20,000-point cap was reached at step 4,100. No points were added afterwards. Peak PyTorch-allocated memory was **116.2 MiB**, which does not include all driver/process memory; sampled NVIDIA readings were around 230 MiB during the actor trials. Background hashes are exactly unchanged during the frozen trial. The actor count remains 1,101 in both trials.

![Empty-background training progression and Gaussian count](../assets/background-densification-progression.png)

Mean empty-image training PSNR at 30,000 steps rises from **27.89 to 39.30 dB**. More importantly, reserved view11 against its actual empty reference improves **16.47→22.30 dB**, so the benefit is also observed outside the optimization views.

![Recorded / fixed-count frozen / densified frozen / fixed-count joint / densified joint](../assets/background-densification-heldout.jpg)

![Full padded board box in the same order](../assets/background-densification-board.jpg)

| Reserved view11 metric | Fixed frozen | Dense frozen | Fixed joint | Dense joint |
| --- | ---: | ---: | ---: | ---: |
| Full-image PSNR, dB | 16.53 | 22.30 | 17.79 | 21.07 |
| Candidate-mask PSNR, dB | 21.53 | 23.67 | 23.50 | 25.79 |
| Padded-box PSNR, dB | 16.33 | 23.84 | 19.29 | 23.82 |

The frozen-board outline is visually closer to the recording, with less doubled structure, though its edges and fine detail remain imperfect. The dense joint trial scores better within the candidate mask, whereas the dense frozen model scores better globally; the padded-box values are nearly equal. Neither single metric establishes that one model has better physical shape. Bright streaks and inaccurate areas remain elsewhere in the scene.

![Absolute change magnitudes: recorded replay minus empty reference, fixed-count actor contribution, densified actor contribution](../assets/background-densification-added-change.jpg)

The **frozen added-change ROI MAE** decreases **0.03744→0.01695**, approximately **54.7%**, on RGB values normalized to [0,1]. Lower is better for this diagnostic. This supports an improvement in the predicted with/without-board change, beyond a shared additive background offset. It does not mean physical board-shape error decreased by 54.7%; the diagnostic retains color, shadows, occlusion and calibration effects.

The comparison helper checked **56 recorded/rendered PNGs** across both runs, identical recorded targets and seed bytes, equal iteration budgets and exact freeze verification. Twelve checkpoint weight files and twelve previews exist for the densified run. Old comparison canvases were also resized to show their entire padded boxes; this fixes display clipping without changing their metrics or models.

## Limits and next gate

View11 is a repeatedly used validation viewpoint near the training cameras, not an untouched final test. Six training views, approximate masks/poses and low resolution still limit the result. This experiment supports keeping a denser empty model for the proposed temporal extension; it does not demonstrate animated reconstruction, point tracking or board rotations. Before temporal training, inspect consistency at additional airborne instants and retain the same background/actor separation and parameter-hash checks.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -u scripts/long_background_first.py --densify-background
.\.venv\Scripts\python.exe scripts/compare_background_densification.py
```

Each launch gets a fresh `outputs/background-densification-<UTC timestamp>/` directory. Input files and earlier runs are preserved. Logs show point counts, phase progress, estimated time and GPU utilization/memory; checkpoints remain at 2,000 / 7,000 / 15,000 / 30,000 steps per phase. Model weights remain local; code, small previews and measured evidence are published after review.
