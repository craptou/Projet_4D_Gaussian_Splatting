# Preentrenamiento y congelación del fondo — 3 de diciembre de 2026

[English](background-first.en.md) · [Evidencia medida](../evidence/background-first-2026-12-03.json)

## Plan ejecutado

1. Comprobar la geometría de la tabla en un instante e inicializarla solo con vistas de entrenamiento.
2. Aprender el entorno a partir de fondos vacíos reales.
3. Congelar todos sus parámetros y optimizar gaussianas adicionales para la tabla.
4. Comparar con la vista reservada y un control que permite modificar el fondo.

Se ejecutaron las cuatro etapas. Es una **prueba estática a −0,25 segundos de la puntuación**, previa a la deformación temporal. Utiliza el renderizador gaussiano coarse de 4DGaussians, con población pequeña y fija. No es una reconstrucción 4D completa ni la receta original de entrenamiento.

## Geometría y protocolo

Un error pequeño del fondo no garantiza la geometría de la tabla. La triangulación de todos los centroides produjo discrepancias grandes. Un diagnóstico por consenso de pares identifica seis vistas con error de centroide inferior a 20 píxeles: **01, 02, 03, 08, 09 y 10**. View05 se excluye por un error de **124,4 píxeles**. Los centroides de siluetas no representan necesariamente un mismo punto físico, por lo que el diagnóstico es aproximado.

Las seis siluetas de entrenamiento generan **1.101 semillas de tabla**. Los 556 puntos del mapa se copian seis veces con pequeñas perturbaciones reproducibles para inicializar **3.336 gaussianas de fondo**. Una escala uniforme de cuatro conserva las proyecciones y evita el recorte cercano. View11 queda reservada y no interviene en la selección, inicialización ni optimización. Su pose se localizó contra el mapa congelado durante la preparación anterior.

| Etapa | Pasos | Parámetros optimizados |
| --- | ---: | --- |
| Seis fondos vacíos reales | 2.000 | Posición, escala, rotación, opacidad y color del entorno |
| Fondo congelado + tabla | 1.500 | Solo atributos de la tabla |
| Control sin congelación | 1.500 | Atributos del fondo y de la tabla |

Los dos ensayos de tabla parten del mismo fondo preentrenado y la misma tabla inicial, con idéntico orden de cámaras, máscaras, tasas de aprendizaje y pérdida L1 completa + 0,2 × L1 en la máscara candidata. El control evalúa la congelación después del preentrenamiento; no compara con aprendizaje desde cero. Resolución: **282×610**, color SH de grado cero, sin densificación, poda ni deformación. Esta simplificación limita la calidad del fondo.

**La congelación se verifica exactamente:** los hashes SHA-256 de posición, escala, rotación, opacidad y color del fondo son idénticos antes y después. Sus tensores tienen gradientes desactivados y no pertenecen al optimizador de la tabla. En el control, los hashes cambian. Se guardan checkpoints separados. Optimización y evaluación tardan **25,5 segundos**, sin contar el inicio del entorno, en la RTX 4050 Laptop.

## Resultado reservado

![Grabación, fondo solo, fondo congelado con tabla y control sin congelación](../assets/background-first-heldout.jpg)

![Ampliación alrededor de la tabla, mismo orden](../assets/background-first-board.jpg)

| Métrica de view11 | Fondo solo | Fondo congelado + tabla | Control |
| --- | ---: | ---: | ---: |
| PSNR de imagen completa | 13,37 dB | 13,37 dB | 14,09 dB |
| PSNR en máscara candidata, 271 píxeles | 13,98 dB | 21,89 dB | 20,85 dB |
| PSNR en caja de máscara + margen de 15 píxeles | 21,35 dB | 21,54 dB | 21,40 dB |

Añadir la tabla mejora su pequeña región candidata. La congelación presenta una ventaja modesta frente a este control: **solo 0,14 dB en la caja ampliada**. La tabla se reconoce parcialmente, pero quedan estructuras fantasma y el fondo está muy borroso. No demuestra una reconstrucción exitosa ni la superioridad general de congelar. La máscara imperfecta puede omitir precisamente los artefactos; además, la vista reservada está cerca de otras vistas.

## Conclusión experimental y reproducción

La separación propuesta está implementada: preentrenamiento con fondos reales, población adicional de tabla, congelación efectiva y comparación controlada. A diferencia del ensayo anterior de invariancia temporal, aquí los parámetros del fondo dejan realmente de aprender.

Antes de entrenar movimiento hay que mejorar la coherencia geométrica y las siluetas, y obtener un fondo estático más fiel. Más iteraciones por sí solas no prueban cámaras, máscaras ni sincronización correctas. No se demuestra movimiento, seguimiento, medición de rotaciones ni reconstrucción completa del flip.

Los resultados y checkpoints locales están en `outputs/background-first-2026-12-03/`; se conservan grabaciones y experimentos anteriores. Se publican scripts, evidencia e imágenes pequeñas. Los comandos están en el [informe inglés](background-first.en.md#reproduction). El entrenamiento comprueba separación de evaluación, profundidad positiva e invariancia exacta del fondo. Se abrieron las 28 imágenes registradas/renderizadas y se comprobaron sus dimensiones.
