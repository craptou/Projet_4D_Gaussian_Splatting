# Long actor-only temporal training

[English temporal pilot](progress/urgent-temporal.en.md) · [Ensayo temporal previo](progress/urgent-temporal.es.md)

## Prepared outside the launch command

`scripts/prepare_long_temporal.py` has already prepared **17 instants**, spaced by 0.05 seconds from −0.85 to −0.05 seconds relative to the score event. The six accepted cameras provide **102 training images**, and view11 provides **17 validation images**. The original five sampled instants are copied byte-for-byte into the denser sequence. New intermediate RGB frames come from the fixed replay clips. Alignment is inherited from the single score event and remains approximate, not frame-perfect ground truth.

The local dataset is `data/processed/true-skate-temporal-17-2026-12-03/`. Images and masks are 563×1218; the worker resizes to 282×610 with corresponding camera fields of view unchanged. All 238 image/mask files have hashes in the manifest. Camera poses, splits and empty references come from the existing preparation; no new SfM run is needed.

Candidate masks use paired-background max RGB difference >25, rows 400:1150, 3×3 closing, largest connected component and enclosed-hole filling. The first hole-filling implementation silently failed on a read-only Pillow array and filled bounding rectangles instead. This was caught visually and corrected using a writable image copy and an exterior-fill assertion **before the final dataset was accepted**. Three focused tests cover preservation of the exterior, filling an enclosed hole and preserving diagonal shapes instead of rectangles. Masks were regenerated with RGB hashes unchanged. Current mask areas range from 163 to 13,378 pixels; none is empty. Seven overview sheets were reviewed, including detailed checks of edge-on view03 and reserved view11.

These masks are improved candidates, not semantic ground truth: some thin edges, dark regions or wheels remain missing and shadows can enter. They are used to weight image loss, not to claim exact geometry. Mask settings differ from the five-time pilot, so final scores are not a pure duration comparison.

[Reviewed 17-instant mask example, including edge-on board views](assets/temporal-17-masks-view03.jpg).

## Run from Windows PowerShell

```powershell
.\.venv\Scripts\python.exe -u scripts/long_temporal_work.py
```

The launcher uses the existing WSL Ubuntu-22.04 CUDA environment. It checks prepared file hashes, dimensions, masks and GPU availability without installing packages. It reads the installed upstream optimization budget: **30,000 steps**. This is one temporal phase, not three static phases. The owner has completed the long run; [reviewed results and updated oral files](progress/long-temporal.en.md) are available. The board still fragments during motion.

The existing densified background (20,000 Gaussians) and reference board (1,101) remain frozen. Only the official 4DGaussians deformation network learns actor position, scale and quaternion changes. A small [32,32,32,17] HexPlane grid with spatial scales [1,2] is anchored at time 0.75, which corresponds to the already trained −0.25-second reference. Appearance/opacity remain fixed. Learning rates decay exponentially from 0.0005/0.0016 to one tenth over the run. This is a controlled actor-only adaptation, not all upstream default settings.

Progress includes steps, percentage, elapsed time, measured remaining-time estimate, loss and NVIDIA utilization/memory, plus a 15-second heartbeat. Initial wall-time estimate is **15–25 minutes**, inferred from the short GPU trial and subject to measured speed; initial loading/exporting are additional. No full-run timing or quality guarantee is implied.

Each launch creates `outputs/temporal-long-<UTC timestamp>/`:

| Output | Content |
| --- | --- |
| `execution.json` | Launch status, budget and source-manifest hash |
| `logs/` | GPU preflight and complete training log |
| `run/progress.json` | Latest progress / ETA / GPU reading |
| `run/checkpoints/step-*.pt` | Network, Adam state, completed step, sampler state and input fingerprints |
| `run/checkpoints/preview-*.png` | Intermediate validation-camera preview |
| `run/report.json` | Per-time temporal/static comparison, checkpoint measurements and freeze checks |
| `run/observed-times.gif` | Recorded / temporal / static at all 17 observed instants |
| `run/interpolation-unvalidated.gif` | Intermediate render sequence without target-ground-truth validation |

Checkpoints are written atomically every **2,000 steps**, additionally at 7,000 / 15,000 / 30,000. Background and reference-actor hashes must remain unchanged. Validation is reused view11, never an optimizer input. Intermediate validation measurements are diagnostic; the script does not select a best checkpoint using them.

## Stop, resume and optional checks

`Ctrl+C` stops only the matching Linux worker for that run. Resume from a completed checkpoint into a fresh output folder:

```powershell
.\.venv\Scripts\python.exe -u scripts/long_temporal_work.py --resume "outputs\temporal-long-<timestamp>\run\checkpoints\step-014000.pt"
```

Resume continues toward the original 30,000-step total and refuses mismatched prepared data, reference models or step budgets. A partially written `.tmp` file is not a checkpoint.

```powershell
# Input/GPU preflight without training:
.\.venv\Scripts\python.exe scripts/long_temporal_work.py --check-only
# Four-step complete GPU test, with two-step checkpoint interval:
.\.venv\Scripts\python.exe scripts/long_temporal_work.py --smoke-test
```

A complete four-step test and a continuation from step two were executed successfully on the corrected dataset. They verified 102/17 loading, backward propagation, checkpoint writing/loading, unchanged reference tensors, exact canonical anchoring, GIF exports and reporting. They are execution tests, not reconstruction results. [Preparation and launcher evidence](evidence/long-temporal-preparation-2026-12-03.json).

## Español

La preparación ya está hecha fuera del comando: **17 instantes, 102 imágenes de entrenamiento y 17 reservadas**, con máscaras candidatas corregidas y revisadas. Ejecutar desde PowerShell:

```powershell
.\.venv\Scripts\python.exe -u scripts/long_temporal_work.py
```

Se entrenan **30.000 pasos temporales**, conservando el fondo densificado y la tabla de referencia congelados. Solo aprende la red oficial de deformación adaptada a la tabla. Se muestran progreso, tiempo estimado, pérdida y GPU; no se reinstalan dependencias. Hay checkpoints reanudables cada 2.000 pasos y también a 7.000/15.000/30.000. `--resume` continúa el presupuesto original con los mismos datos y modelos. El autor completó el ensayo largo; véanse los [resultados revisados](progress/long-temporal.es.md). La sincronización y las máscaras siguen siendo aproximadas y la interpolación no implica una animación fiel ni rotaciones medidas.
