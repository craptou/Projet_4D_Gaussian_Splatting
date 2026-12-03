# Static duration experiment completed — 3 December 2026

[Español](background-duration.es.md) · [Measured evidence](../evidence/background-duration-2026-12-03.json) · [Short experiment](background-first.en.md)

**Longer training improves the environment substantially, but does not resolve the reconstruction.** The frozen-board result stagnates; the long unfrozen control performs better inside the reserved-view candidate mask. Around the board, substantial artifacts remain and a larger evaluation box gives a different ranking from the small mask.

## Completed run and checks

The owner executed `outputs/background-duration-20261203-170015-509534Z/`: **30,000 empty-background steps + 30,000 frozen-board steps + 30,000 unfrozen-control steps**. Optimization/evaluation took **564.5 seconds, approximately 9 min 25 s**, excluding environment startup. This uses the upstream iteration budget, not the entire upstream training configuration.

Images, cameras, seed files and geometry gate match the short trial. Recorded target PNGs are pixel-identical. Resolution remains 282×610, with 3,336 background and 1,101 actor Gaussians, degree-zero color, no densification or temporal deformation. Six training cameras and reserved view11 are unchanged. Both background-pretraining and board-training durations increase, so final short/long differences cannot be attributed solely to board training time.

All **56 recorded/rendered images** across the two runs were opened and dimension-checked. The long run has **12 intermediate weight files and 12 preview images**, plus final checkpoints and metrics. Its reported background hashes are identical before/after the frozen phase; the unfrozen control changes background parameters. The local launch status is now `completed_reviewed`.

## Environment progression

| Empty-background training steps | Mean training PSNR against empty images |
| --- | ---: |
| 2,000 | 20.21 dB |
| 7,000 | 23.55 dB |
| 15,000 | 26.08 dB |
| 30,000 | 27.89 dB |

On reserved view11, background-only PSNR against its **real empty reference** rises from **13.42 to 16.47 dB**. These values are computed from saved 8-bit PNGs and the resized empty reference; the checkpoint training values are computed directly from tensors. The large remaining gap between training and reserved quality limits any generalization claim.

![Training progress by phase; phases start from different model states and targets](../assets/background-duration-progression.png)

The environment phase is still improving between 15,000 and 30,000 steps; no convergence is established. The frozen model's full-image training PSNR changes only 27.75→27.85 dB between 2,000 and 30,000 actor steps. Because the board occupies little image area, that curve alone does not establish foreground convergence.

## Reserved-view comparison

![Recorded / short frozen / long frozen / short joint / long joint](../assets/background-duration-heldout.jpg)

![Enlarged reserved-view board in the same order](../assets/background-duration-board.jpg)

| View11 metric | Short frozen | Long frozen | Short joint | Long joint |
| --- | ---: | ---: | ---: | ---: |
| Full-image PSNR | 13.37 | 16.53 | 14.09 | 17.79 |
| Candidate-mask PSNR, 271 pixels | 21.89 | 21.53 | 20.85 | 23.50 |
| Mask box + 15-pixel margin PSNR | 21.54 | 16.33 | 21.40 | 19.29 |

All PSNR values are in dB; higher is better for that specific region. The larger box is identical in all trials and includes surrounding environment and artifacts. Metrics inside the small, approximate mask can overlook ghost structure outside it. The long joint board is visually more recognizable than its frozen counterpart, but both still show defects and the environment contains blurred/distorted regions and bright streaks. Full-image progress does not imply that every local area improves.

## Interpretation and next experiment

The owner's concern about insufficient training was justified: the short run underestimated how well the empty environment could fit. However, **duration alone has not produced a faithful static reconstruction**, and the small short-run advantage of freezing does not persist in the long candidate-mask comparison. This is one scene, one instant and one nearby reserved camera; it does not establish a general ranking between methods.

The next controlled test should improve the empty-background representation, for example by enabling densification with a bounded point budget, while checking camera consistency and held-out renders. Freezing an imperfect environment locks its errors into the actor trial. Mask quality and pose/time consistency also remain unresolved. Further training may still help some regions, but jumping to longer full-flip optimization would not distinguish these causes.

No new training was started during review. This remains static; animated 4D training, tracking and rotation measurements are not demonstrated. Earlier datasets, models and short-run evidence are preserved.

Reproduce this review from the repository root:

```powershell
.\.venv\Scripts\python.exe scripts/compare_background_duration.py --run outputs/background-duration-20261203-170015-509534Z
```

The helper validates inputs, publishes the comparisons/evidence and marks the reviewed local run complete. Without `--run`, it selects the latest completed non-smoke duration run.
