# First temporal extension and oral package — 3 December 2026

[Español](urgent-temporal.es.md) · [Measured evidence](../evidence/urgent-temporal-2026-12-03.json)

**A short temporal experiment was executed; the flip remains incorrectly reconstructed.** Two non-reference instants improve over keeping the board static, while the start and end do not. This is a first implementation/result, not a successful full-trick animation.

The urgent trial uses existing data: six training cameras × five instants = **30 training images**, plus five images from reserved view11. It reuses the densified 20,000-Gaussian background and 1,101-Gaussian static board, both frozen. Only the authors' `deform_network` from the pinned 4DGaussians source learns. Its small HexPlane grid uses [32,32,32,5], two spatial scales and a width-64 MLP. Position, log-scale and quaternion change with time; opacity/color and canonical attributes stay fixed. The network output at the reference time 0.75 is subtracted to anchor that instant exactly. Rasterization runs after this explicit deformation, so the coarse renderer branch avoids deforming twice. This is an adapted actor-only trial, not the full upstream training recipe.

Training took **3,000 steps / approximately 82 seconds**; loading, rendering and exporting are additional. Runtime assertions verified 30/5 split separation, unchanged background/reference-actor parameters and zero reference-time deformation. The initial startup attempt hit the upstream AABB setter's CPU/CUDA device mismatch; moving the network back to CUDA after setting the AABB resolved it. The completed run is `outputs/urgent-temporal-2026-12-03-r1/`.

| Time before score | Temporal candidate-mask PSNR | Static control |
| --- | ---: | ---: |
| −0.85 s | 13.46 dB | 13.56 dB |
| −0.65 s | 14.42 dB | 11.20 dB |
| −0.45 s | 17.06 dB | 12.71 dB |
| −0.25 s, reference | 23.67 dB | 23.67 dB |
| −0.05 s | 12.80 dB | 14.74 dB |

The mean is **16.28 versus 15.18 dB**, but this does not establish faithful motion: masks are approximate, the board is visibly distorted, the reference instant is constrained and the endpoints regress. Reused view11 is validation, not a fresh final test. Interpolation between five supervised instants has no target ground truth here. No physical point tracking or rotation measurement is demonstrated.

## Ready for the oral

- [Eight English slides, PDF](../../presentations/oral-2026-12-03.en.pdf), about **6 min 10 s**.
- [Editable PowerPoint with notes](../../presentations/oral-2026-12-03.en.pptx).
- [English oral script, eight pages](../../presentations/oral-2026-12-03.script.en.pdf).
- [French revision sheet, one page](../../presentations/oral-2026-12-03.revision.fr.pdf).
- [Recorded / temporal / static demo at observed times](../../presentations/oral-2026-12-03-assets/temporal-observed.gif).
- [Interpolation demo, explicitly unvalidated](../../presentations/oral-2026-12-03-assets/temporal-interpolation-unvalidated.gif).

The shorter deck explains camera recovery, projection, Gaussians and time before acquisition/results. Actual function links accompany the concepts. The kitchen reference remains a positive controlled-data example; the own-data slides distinguish static progress from the incomplete temporal result. The previous presentation is preserved. The presentation builder resolves function links against real source. PDFs were rendered for inspection; slide count, speaker notes and embedded kitchen video were checked. Native PowerPoint playback remains to be checked by the presenter.

Rebuild with `scripts/build_urgent_oral.py`. The GPU trial is `scripts/urgent_temporal_pilot.py`; choose a fresh `--output` for another run. No further optimization was launched after preparing the oral package.
