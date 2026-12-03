# Primera extensión temporal y material del oral — 3 de diciembre de 2026

[English](urgent-temporal.en.md) · [Evidencia medida](../evidence/urgent-temporal-2026-12-03.json)

**Se ejecutó un ensayo temporal corto; el flip sigue reconstruido incorrectamente.** Dos instantes distintos del de referencia mejoran frente a dejar la tabla estática; el principio y el final no. Es una primera implementación, no una animación fiel del truco completo.

Se reutilizan seis cámaras × cinco instantes = **30 imágenes de entrenamiento**, con cinco de view11 reservada. El fondo densificado de 20.000 gaussianas y la tabla estática de 1.101 permanecen congelados. Solo aprende `deform_network` de los autores de 4DGaussians: HexPlane [32,32,32,5], dos escalas y MLP de anchura 64. Cambian posición, escala logarítmica y cuaternión; color y opacidad quedan fijos. Se resta la salida de la red en el tiempo de referencia 0,75 para anclar exactamente ese instante. La rasterización se realiza después de la deformación explícita, evitando aplicarla dos veces. Es una adaptación, no la receta original completa.

Se entrenó durante **3.000 pasos / unos 82 segundos**, más carga y exportación. Se verificaron separación 30/5, parámetros de fondo y referencia sin cambios, y deformación nula en el instante anclado. Se corrigió un desajuste CPU/CUDA creado por el setter AABB original antes de completar `outputs/urgent-temporal-2026-12-03-r1/`.

| Tiempo antes de puntuación | PSNR de máscara temporal | Control estático |
| --- | ---: | ---: |
| −0,85 s | 13,46 dB | 13,56 dB |
| −0,65 s | 14,42 dB | 11,20 dB |
| −0,45 s | 17,06 dB | 12,71 dB |
| −0,25 s, referencia | 23,67 dB | 23,67 dB |
| −0,05 s | 12,80 dB | 14,74 dB |

Media: **16,28 frente a 15,18 dB**. Esto no demuestra movimiento fiel: las máscaras son aproximadas, la forma se distorsiona, la referencia está anclada y los extremos empeoran. View11 es validación reutilizada. La interpolación no tiene verdad terreno entre instantes; no se demuestra seguimiento físico ni medición de rotaciones.

## Material listo

El [informe inglés](urgent-temporal.en.md#ready-for-the-oral) enlaza ocho diapositivas en inglés de unos **6 min 10 s**, PowerPoint editable, guion oral de ocho páginas, ficha francesa de una página y GIFs comparativos. Se explica primero el método y después adquisición/resultados; las funciones acompañan los conceptos. La cocina es la referencia positiva; se distingue el avance estático del resultado temporal incompleto. Se conserva la presentación anterior. Se revisaron PDFs, notas y vídeo incrustado; la reproducción nativa de PowerPoint queda por comprobar por el presentador. No se inició más entrenamiento después de preparar el material.
