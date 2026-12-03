# Entrenamiento temporal largo revisado — 3 de diciembre de 2026

[English](long-temporal.en.md) · [Evidencia medida](../evidence/long-temporal-2026-12-03.json) · [Protocolo](../long-temporal-training.md)

**La red aprende cambios temporales, pero la tabla se fragmenta durante el flip y el final sigue siendo incorrecto.** Es un avance temporal, no una animación fiel ni una medición física de rotación.

El autor completó **30.000 pasos** con seis cámaras × 17 instantes = **102 imágenes de entrenamiento**, y 17 de view11 reservada. El entorno de 20.000 gaussianas y la referencia de tabla de 1.101 permanecen congelados; solo aprende la red oficial 4DGS adaptada y anclada. Optimización, evaluación y exportación tardaron **867,8 segundos, unos 14 min 28 s**, más inicio. Archivos locales: `outputs/temporal-long-20261203-180336-536913Z/run/`.

![Grabación / temporal / control estático en cinco instantes observados](../assets/long-temporal-observed.jpg)

[Comparación lenta de los 17 instantes](../assets/long-temporal-observed.gif) · [Interpolación sin validación](../assets/long-temporal-interpolation-unvalidated.gif). La comparación ralentiza intervalos reales de 0,05 s a 0,6 s de visualización; no mide rendimiento en tiempo real. La captura cubre **0,8 segundos**.

La tabla cambia de posición y forma, pero se divide en splats desconectados y se representa mal al final. El instante −0,25 s se conserva por el anclaje de deformación cero; no demuestra por sí mismo aprendizaje temporal correcto.

## Métricas y límites

El PSNR medio de máscara candidata es **18,35 dB**, frente a **14,35 dB** para la misma tabla estática. Los 16 instantes fuera de la referencia mejoran numéricamente, pero las dos últimas diferencias son muy pequeñas. No prueba un contorno ni giro fiel: las máscaras son aproximadas. El entorno es idéntico entre renders temporal y estático, por lo que la comparación no se explica por un fondo entrenado de forma diferente.

| Pasos | PSNR medio de máscara reservada |
| --- | ---: |
| 2.000 | 16,46 dB |
| 7.000 | 17,53 dB |
| 15.000 | 18,16 dB |
| 30.000 | 18,35 dB |

![Progreso y comparación temporal/estática por instante](../assets/long-temporal-progression.png)

Las ganancias finales son pequeñas, sin demostrar convergencia. El ensayo previo de cinco instantes utilizaba otras máscaras y muestreo; comparar sus medias directamente no aísla duración. Se verificaron referencias sin cambios y anclaje exacto, y se abrieron **51 PNG**. View11 es validación cercana y reutilizada; cámaras y sincronización siguen siendo aproximadas.

## Material actualizado del oral

El [informe inglés](long-temporal.en.md#oral-package-updated-without-replacing-the-previous-version) enlaza diapositivas inglesas PDF/PowerPoint, guion y ficha francesa actualizados. Se mantienen ocho diapositivas y unos 6 min 10 s. La última describe 17 instantes y 30.000 pasos, indicando que el flip sigue incorrecto. Se conservan los archivos anteriores. No se lanzó más entrenamiento.

Conclusión defendible: el preentrenamiento y la densificación mejoran la escena estática; la deformación temporal está implementada, pero falta coherencia de la tabla durante el giro. La influencia de sincronización, geometría y restricciones de movimiento sigue siendo una investigación pendiente.
