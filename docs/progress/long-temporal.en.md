# Long temporal training reviewed — 3 December 2026

[Español](long-temporal.es.md) · [Measured evidence](../evidence/long-temporal-2026-12-03.json) · [Launch protocol](../long-temporal-training.md)

**The network learns time-dependent changes, but the skateboard fragments during the flip and the ending remains incorrect.** This is temporal reconstruction progress, not a faithful animation or physical rotation measurement.

The owner completed **30,000 temporal steps** using six cameras × 17 instants = **102 training images**, with 17 images from reused validation view11. The 20,000-Gaussian environment and 1,101-Gaussian reference board stayed frozen. Only the anchored official 4DGS deformation network learned. Optimization/evaluation/export took **867.8 seconds, approximately 14 min 28 s**, with startup additional. The completed run is `outputs/temporal-long-20261203-180336-536913Z/run/`.

## Actual images and animation

![Recorded / temporal / static reference at five of the 17 observed instants](../assets/long-temporal-observed.jpg)

[Slow comparison at all 17 observed instants](../assets/long-temporal-observed.gif) · [Intermediate render sequence, unvalidated](../assets/long-temporal-interpolation-unvalidated.gif).

The observed comparison is deliberately slowed down: 0.05-second source intervals are displayed for 0.6 seconds. It is not a real-time playback benchmark. The source interval spans **0.8 seconds**. Intermediate rendering does not have target ground truth between supervised instants.

The model changes position and shape with time instead of keeping the board fixed. However, it breaks into disconnected splats at several airborne instants, and the final board is poorly represented. The reference instant at −0.25 s remains recognizable because its deformation is hard-anchored to zero. That reference cannot be counted as independently learned temporal accuracy.

## Measurements and controls

Mean candidate-mask PSNR across the 17 validation frames is **18.35 dB**, versus **14.35 dB** for the same board kept static. All 16 non-reference instants have numerically higher mask PSNR, but the final two improvements are very small; these pixel gains do not establish a correct outline or rotation. The masks are approximate and omit some dark/thin regions. The frozen environment is identical in temporal and static renders, so their differences here come from the actor deformation rather than a separately improved environment.

| Temporal training checkpoint | Mean validation candidate-mask PSNR |
| --- | ---: |
| 2,000 | 16.46 dB |
| 7,000 | 17.53 dB |
| 15,000 | 18.16 dB |
| 30,000 | 18.35 dB |

![Checkpoint progression and temporal versus static scores across time](../assets/long-temporal-progression.png)

The later numerical gains are small. No claim of convergence or sufficient training follows from this curve. The five-instant short trial used different masks and temporal sampling; comparing its mean directly with this run would not isolate training duration.

Runtime checks confirm unchanged background and reference-actor tensors, exact zero reference-time deformation, and source/model fingerprints. Review opened and dimension-checked **51 recorded/rendered PNGs**, read all final metrics and inspected source/temporal/static comparisons. View11 is a nearby, repeatedly used validation camera, not a fresh test. Temporal synchronization and camera estimates remain approximate.

## Oral package updated without replacing the previous version

- [Updated eight English slides, PDF](../../presentations/oral-2026-12-03.final.en.pdf).
- [Updated PowerPoint with notes](../../presentations/oral-2026-12-03.final.en.pptx).
- [Updated English oral script](../../presentations/oral-2026-12-03.final.script.en.pdf).
- [Updated one-page French revision](../../presentations/oral-2026-12-03.final.revision.fr.pdf).

The first seven explanations/results keep the existing structure; the last slide and script now describe the **17-instant, 30,000-step result** instead of the initial 3,000-step trial. The presentation remains about 6 min 10 s. It explicitly calls the flip incorrect. Previous slides, scripts and demo files are preserved. No further training was launched during review.

A useful oral conclusion is: *I obtained a better static scene through background pretraining and densification. I implemented actor-only temporal deformation, but the board is not yet coherent throughout the flip. My next investigation is whether timing, geometry and stronger motion constraints can reduce the fragmentation.* These are proposed causes to investigate, not established explanations.
