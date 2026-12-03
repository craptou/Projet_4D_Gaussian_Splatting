# Densificación limitada del fondo — 3 de diciembre de 2026

[English](background-densification.en.md) · [Ensayo anterior con población fija](background-duration.es.md)

**Resultado completado:** aumentar el fondo de 3.336 a 20.000 gaussianas mejora la vista vacía reservada y la apariencia de la tabla estática. También disminuye el error del cambio con/sin tabla del modelo congelado, más allá de un error aditivo del fondo. Sigue siendo un resultado estático limitado y con defectos visibles. [Evidencia medida](../evidence/background-densification-2026-12-03.json).

El autor observó que la tabla del entrenamiento largo parecía más reconocible, aunque ciertas regiones de PSNR daban una clasificación desfavorable. La observación es válida: el PSNR mide error de píxeles, no forma de la tabla. Mejorar el entorno cambia los resultados completos y de la caja ampliada; las máscaras imperfectas pueden incluir fondo y omitir artefactos. Hay que acompañar las métricas con imágenes y regiones bien definidas.

## Protocolo controlado

Se conservan las seis vistas de entrenamiento, view11 reservada, imágenes, máscaras, semillas, resolución 282×610, optimizadores y presupuestos de 30.000 pasos del ensayo largo. Solo cambia el control de población del fondo. La tabla mantiene 1.101 gaussianas. Es un instante estático, no entrenamiento temporal 4D.

Durante el aprendizaje del fondo vacío, `BackgroundDensifier` acumula gradientes de posición proyectada de puntos visibles, solo con imágenes de entrenamiento. Desde el paso 500 hasta 15.000, cada 100 pasos selecciona puntos observados con gradiente medio ≥0,0002 y opacidad >0,005. Por evento se limita al 5% con mayor gradiente, como máximo 1.024 puntos, y a un **tope total de 20.000**.

Los puntos con radio proyectado observado >12 píxeles se reemplazan por dos gaussianas más pequeñas, desplazadas según su eje rotado de mayor escala; se divide su escala por 1,6. Los pequeños se clonan. Se conservan los momentos Adam de los puntos retenidos y se inicializan a cero los de los nuevos. Es una adaptación limitada de clonación/división, **no la receta original completa**: no hay poda ni reinicio de opacidad.

Después se congela el fondo y se optimiza la tabla durante 30.000 pasos. Un control sin congelación parte del mismo fondo preentrenado y la misma tabla inicial durante otros 30.000. No se densifica en estas dos etapas. Los hashes del fondo deben permanecer idénticos durante la etapa congelada.

Tres pruebas GPU verifican momentos Adam y continuidad de optimización, geometría de división y límites de crecimiento/visibilidad. Una prueba completa de 600 pasos de fondo ejercita la recogida real de gradientes, el crecimiento de 3.336 a 3.677 puntos y las dos etapas de tabla. Dos pruebas CPU verifican cancelación de error aditivo del fondo y detección de estructuras fantasma fuera de una máscara pequeña.

## Evaluación

Se comparan la grabación y los dos modelos a imagen completa y en la misma caja ampliada de la tabla. Se separan métricas completas, de máscara aproximada y de caja; ninguna mide directamente la forma.

Solo para modelos **congelados**, se compara `(render con tabla − render sin tabla)` con `(repetición grabada − referencia vacía real)`, mediante error absoluto medio en la misma caja. Esto cancela un error aditivo compartido por los dos fondos renderizados, pero sigue dependiendo de oclusión, colores, sombras y calibración. No es una silueta semántica ni geometría independiente. No se aplica al control sin congelación porque su fondo cambia después del preentrenamiento.

## Comparación completada

La ejecución `outputs/background-densification-20261203-171906-082718Z/` completó **90.000 pasos** en **780,3 segundos de optimización/evaluación**, unos 13 minutos más inicio. Hubo 37 eventos de crecimiento y se alcanzó el tope de 20.000 puntos en el paso 4.100. El pico de memoria asignada por PyTorch fue **116,2 MiB**, sin toda la memoria del proceso/controlador; NVIDIA indicó alrededor de 230 MiB durante las etapas de tabla. Los hashes del fondo permanecen idénticos en la etapa congelada. La tabla conserva 1.101 gaussianas.

![Progreso de aprendizaje del fondo y número de gaussianas](../assets/background-densification-progression.png)

El PSNR medio del entrenamiento de fondo a 30.000 pasos aumenta **27,89→39,30 dB**. En view11 reservada, contra su referencia vacía real, aumenta **16,47→22,30 dB**: el beneficio también aparece fuera de las imágenes optimizadas.

![Grabación / fijo congelado / densificado congelado / fijo conjunto / densificado conjunto](../assets/background-densification-heldout.jpg)

![Caja ampliada completa de la tabla, mismo orden](../assets/background-densification-board.jpg)

| Métrica de view11 | Fijo congelado | Denso congelado | Fijo conjunto | Denso conjunto |
| --- | ---: | ---: | ---: | ---: |
| PSNR completo, dB | 16,53 | 22,30 | 17,79 | 21,07 |
| PSNR de máscara candidata, dB | 21,53 | 23,67 | 23,50 | 25,79 |
| PSNR de caja ampliada, dB | 16,33 | 23,84 | 19,29 | 23,82 |

El contorno de la tabla congelada se parece más a la grabación y hay menos estructura duplicada, pero siguen fallando bordes y detalles. El control denso conjunto puntúa mejor en la máscara; el denso congelado puntúa mejor globalmente y las cajas están casi empatadas. Ninguna métrica aislada determina la calidad física de la forma. Persisten manchas brillantes y errores en otras partes de la escena.

![Magnitudes del cambio: grabación menos fondo real, contribución de tabla fija y contribución densificada](../assets/background-densification-added-change.jpg)

El **MAE del cambio añadido congelado** baja **0,03744→0,01695**, aproximadamente **54,7%**, con RGB en [0,1]. Menor es mejor. Esto respalda una mejora del cambio con/sin tabla más allá de un desplazamiento aditivo del fondo; no significa que el error físico de forma disminuya un 54,7%. Siguen influyendo color, sombras, oclusión y calibración.

Se verificaron **56 PNG**, referencias idénticas, semillas iguales, presupuestos de pasos iguales y congelación exacta. Hay doce pesos intermedios y doce vistas previas. También se corrigió la altura de los lienzos de comparación anteriores para mostrar completas sus cajas; no cambian métricas ni modelos.

## Límites y siguiente comprobación

View11 es una vista de validación reutilizada y cercana al entrenamiento, no una prueba final intacta. Persisten límites por seis vistas, máscaras/poses aproximadas y baja resolución. El resultado apoya conservar un fondo más denso para la extensión temporal, pero no demuestra animación, seguimiento ni rotaciones. Antes, inspeccionar otros instantes aéreos y conservar separación de poblaciones y comprobaciones de hashes.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -u scripts/long_background_first.py --densify-background
.\.venv\Scripts\python.exe scripts/compare_background_densification.py
```

Cada lanzamiento crea `outputs/background-densification-<marca UTC>/`, conservando datos y ensayos anteriores. Los logs muestran puntos, progreso, estimaciones y GPU; hay checkpoints a 2.000/7.000/15.000/30.000 pasos por etapa. Los pesos permanecen locales; se publican código, vistas previas y evidencia después de la revisión.
