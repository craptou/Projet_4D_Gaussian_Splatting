# Longer static training with live progress

[English experiment report](progress/background-first.en.md) · [Informe español](progress/background-first.es.md)

From Windows PowerShell at the repository root:

```powershell
.\.venv\Scripts\python.exe -u scripts/long_background_first.py
```

The launcher reads `OptimizationParams.iterations` from the installed, pinned `third_party/4DGaussians/arguments/__init__.py`: **30,000**. It applies that budget separately to:

1. Empty-background pretraining: 30,000 steps.
2. Board optimization with the background frozen: 30,000 steps.
3. Otherwise matched control with the background allowed to change: 30,000 steps.

Total: **90,000 steps**. This is the agreed longer **static** experiment, before implementing temporal board training. Other settings remain those of the short pilot: 282×610, fixed Gaussian counts, degree-zero color, no densification. Only the iteration budget comes from upstream defaults; this does not apply the full upstream configuration. The separate upstream `coarse_iterations=3000` setting describes its coarse/fine training schedule and is not an additional phase in this custom static experiment.

The subsequent [bounded densification experiment](progress/background-densification.en.md) uses the same launcher with `--densify-background`. That option adds background points during empty-scene learning, up to 20,000; the default command above keeps the fixed-count duration control.

Each launch creates a fresh `outputs/background-duration-<UTC timestamp>/` directory. Existing results are preserved. It uses the installed WSL Ubuntu-22.04 environment and GPU; no dependencies are reinstalled.

Progress includes stage and overall step counts, stage percentage, elapsed optimization time, estimated remaining stage/total time, current loss and NVIDIA GPU utilization/memory. Remaining times are estimates that adapt to measured speed; they exclude initial environment startup and may change between phases. A heartbeat appears every 15 seconds while the worker starts or runs without output. Losses on individual cameras fluctuate; averaged training PSNR at checkpoints is more suitable for judging progress.

At 2,000 / 7,000 / 15,000 / 30,000 steps in each phase, the worker saves parameter tensors, a reserved-camera preview and mean full-image training PSNR. These intermediate weights do not include optimizer state and are not automatic resume points. The final render comparison and metrics include the reserved view, excluded from optimization. Exact background hashes must remain unchanged during the frozen stage.

| Output | Purpose |
| --- | --- |
| `logs/preflight.log` | Existing GPU/environment check |
| `logs/training.log` | Complete worker output |
| `execution.json` | Launch parameters and completion/interruption status |
| `progress.json` | Most recent progress measurement |
| `checkpoints/` | Intermediate weights, previews; training PSNR in final report |
| `result.json` | Per-view metrics, timings, hashes and checkpoint progression |
| `comparison.jpg` | Recorded / empty-only / frozen / unfrozen, for each view |

Use `Ctrl+C` to stop; the launcher signals only the matching Linux worker in this run directory. Completed checkpoint files remain. Rerunning the command starts a new experiment; there is no automatic resume.

Optional checks:

```powershell
# Check inputs and existing GPU environment without training:
.\.venv\Scripts\python.exe scripts/long_background_first.py --check-only
# Exercise the complete pipeline with just two steps per phase:
.\.venv\Scripts\python.exe scripts/long_background_first.py --smoke-test
```

The full-pipeline smoke check was executed successfully; it is not a meaningful reconstruction result. Progress counters, GPU telemetry, three checkpoint/preview pairs, exact background freezing and Linux-worker termination were checked. [Validation evidence](evidence/long-background-launcher-check.json). The owner subsequently completed the long experiment; [reviewed results and comparisons](progress/background-duration.en.md) are available. The assistant did not launch another long run during review.

## Español

Ejecutar el mismo comando desde PowerShell en la raíz del repositorio. Se realizan **30.000 pasos por etapa**, 90.000 en total: fondo vacío, tabla con fondo congelado y control sin congelación. Es todavía el ensayo estático, sin animación 4D ni densificación. Solo se toma del código original el presupuesto de pasos; el resto conserva los ajustes del ensayo corto.

Se muestran progreso, pérdida, tiempo transcurrido, estimación restante y uso de GPU. Se conservan logs, checkpoints a 2.000/7.000/15.000/30.000 pasos y la comparación final en una carpeta nueva por ejecución. `Ctrl+C` detiene el worker correspondiente; no hay reanudación automática. No se reinstalan paquetes. El autor ya completó el ensayo largo; véanse los [resultados revisados](progress/background-duration.es.md).
