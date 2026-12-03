# Experimento estático de duración completado — 3 de diciembre de 2026

[English](background-duration.en.md) · [Evidencia medida](../evidence/background-duration-2026-12-03.json) · [Ensayo corto](background-first.es.md)

**Entrenar más mejora considerablemente el entorno, pero no resuelve la reconstrucción.** La tabla con fondo congelado se estanca; el control largo sin congelación obtiene mejor resultado dentro de la máscara reservada. Persisten artefactos alrededor de la tabla y la caja ampliada produce una clasificación diferente de la máscara pequeña.

## Ejecución y verificación

El autor ejecutó `outputs/background-duration-20261203-170015-509534Z/`: **30.000 pasos de fondo + 30.000 de tabla con fondo congelado + 30.000 de control sin congelar**. Optimización y evaluación tardaron **564,5 segundos, unos 9 min 25 s**, sin inicio del entorno. Se adopta el presupuesto de iteraciones original, no toda su configuración.

Las imágenes, cámaras, semillas y comprobación geométrica coinciden con el ensayo corto; los PNG de referencia son idénticos píxel a píxel. Se mantienen 282×610, 3.336 gaussianas de fondo, 1.101 de tabla y color de grado cero, sin densificación ni deformación temporal. Se conservan seis cámaras de entrenamiento y view11 reservada. Aumentan tanto la duración del fondo como la de la tabla; los resultados finales no aíslan exclusivamente la duración de la tabla.

Se abrieron y verificaron las dimensiones de las **56 imágenes registradas/renderizadas** de ambos ensayos. El largo contiene **12 archivos de pesos intermedios y 12 vistas previas**, además de los resultados finales. Los hashes del fondo permanecen idénticos durante la etapa congelada; cambian en el control. Su estado local es `completed_reviewed`.

## Progreso del entorno

| Pasos del fondo vacío | PSNR medio de entrenamiento contra fondos vacíos |
| --- | ---: |
| 2.000 | 20,21 dB |
| 7.000 | 23,55 dB |
| 15.000 | 26,08 dB |
| 30.000 | 27,89 dB |

En view11 reservada, el PSNR del fondo contra su **referencia vacía real** aumenta de **13,42 a 16,47 dB**. Estos valores se calculan con PNG de 8 bits; las mediciones de entrenamiento se calculan directamente con tensores. Persiste una diferencia grande entre aprendizaje y evaluación.

![Progreso de entrenamiento; cada etapa empieza con un modelo y objetivo diferentes](../assets/background-duration-progression.png)

El fondo todavía mejora de 15.000 a 30.000 pasos; no se demuestra convergencia. El PSNR completo de entrenamiento de la etapa congelada cambia solo de 27,75 a 27,85 dB entre 2.000 y 30.000 pasos de tabla. Como esta ocupa pocos píxeles, eso no prueba la convergencia del primer plano.

## Vista reservada

![Grabación / corto congelado / largo congelado / corto conjunto / largo conjunto](../assets/background-duration-heldout.jpg)

![Ampliación de la tabla, mismo orden](../assets/background-duration-board.jpg)

| Métrica de view11, dB | Corto congelado | Largo congelado | Corto conjunto | Largo conjunto |
| --- | ---: | ---: | ---: | ---: |
| PSNR completo | 13,37 | 16,53 | 14,09 | 17,79 |
| PSNR de máscara candidata, 271 píxeles | 21,89 | 21,53 | 20,85 | 23,50 |
| PSNR de caja + margen de 15 píxeles | 21,54 | 16,33 | 21,40 | 19,29 |

Un PSNR mayor es mejor para la región correspondiente. La caja es idéntica entre ensayos e incluye entorno y artefactos. Una máscara pequeña puede omitir estructuras fantasma fuera de sus límites. El control largo muestra una tabla más reconocible, pero sigue teniendo defectos; el entorno contiene zonas borrosas, deformaciones y manchas brillantes. Mejorar globalmente no significa mejorar cada región.

## Interpretación

La preocupación del autor sobre un entrenamiento insuficiente estaba justificada: el ensayo corto subestimaba cuánto podía aprender el fondo. Sin embargo, **la duración por sí sola no consigue una reconstrucción estática fiel**, y la pequeña ventaja inicial de congelar no se mantiene en la máscara del ensayo largo. Es una escena, un instante y una cámara reservada cercana; no establece una superioridad general.

El siguiente control debería mejorar la representación del fondo, por ejemplo con densificación y un límite de puntos, comprobando también cámaras y vistas reservadas. Congelar un entorno imperfecto fija sus errores. Siguen pendientes máscaras, poses y sincronización. Más iteraciones pueden ayudar en algunas zonas, pero pasar directamente al flip completo dificultaría identificar la causa.

No se inició entrenamiento durante la revisión. El ensayo sigue siendo estático, sin animación 4D, seguimiento ni medición de rotaciones. Se conservan los modelos e informes anteriores. El script `scripts/compare_background_duration.py` reproduce la comparación; los comandos están en el [informe inglés](background-duration.en.md).
