# skate-trick-4dgs

### Repetición de trucos de skate desde puntos de vista libres mediante 4D Gaussian Splatting

[English](README.md) · [Español](README.es.md) · **Último corte: 3 de diciembre de 2026**

**Repositorio:** [craptou/Projet_4D_Gaussian_Splatting](https://github.com/craptou/Projet_4D_Gaussian_Splatting) · Publicado el 19 de noviembre de 2026 · Rama `main`.

**Presentación actual — 10–12 minutos:** [Diapositivas / PDF](presentations/project-story-2026-12-03.en.pdf) · [PowerPoint editable](presentations/project-story-2026-12-03.en.pptx). Dieciséis diapositivas inglesas: referencia de cocina, Gaussian Splatting y cámaras; después adquisición, máscaras, geometría, métodos alternativos, congelación/densificación, resultados temporales y nuevas vistas. Los enlaces de demostración abren las animaciones en GitHub.

**Último resultado de True Skate — grabación / reconstrucción temporal / control estático**

![Comparación animada de la grabación de True Skate, la reconstrucción temporal aprendida y la tabla estática de referencia](docs/assets/long-temporal-observed.gif)

*Comparación ralentizada de 17 instantes observados tras 30.000 pasos temporales. El fondo permanece congelado. La tabla se mueve, pero todavía se fragmenta durante el giro; es una reconstrucción incompleta. [Resultados y límites](docs/progress/long-temporal.es.md).*

**Nuevos puntos de vista virtuales — cámara móvil, tiempo fijo frente a tiempo variable**

![Una cámara virtual se mueve por la escena reconstruida: tiempo fijo a la izquierda y tiempo variable a la derecha](docs/assets/virtual-camera-comparison.gif)

*Ambos paneles usan el mismo nuevo recorrido de cámara 3D. Izquierda: un instante congelado. Derecha: avanza la repetición. Recorte de la acción; persisten defectos visibles. No hay imágenes reales de referencia para estas poses. [MP4 comparativo](docs/assets/virtual-camera-comparison.mp4) · Vídeos completos: [instante fijo](docs/assets/virtual-camera-static.mp4), [tiempo variable](docs/assets/virtual-camera-motion.mp4).*

**Ensayo temporal largo revisado — 3 de diciembre:** [resultados](docs/progress/long-temporal.es.md) · [comparación lenta](docs/assets/long-temporal-observed.gif). El autor completó 30.000 pasos en 17 instantes con fondo congelado. Se aprende movimiento, pero la tabla se fragmenta y el flip sigue incorrecto. [PDF actualizado](presentations/oral-2026-12-03.final.en.pdf) · [PowerPoint](presentations/oral-2026-12-03.final.en.pptx) · [Guion inglés](presentations/oral-2026-12-03.final.script.en.pdf) · [Ficha francesa](presentations/oral-2026-12-03.final.revision.fr.pdf). Se conservan las versiones anteriores.

**Material del oral — 3 de diciembre:** [8 diapositivas inglesas / PDF](presentations/oral-2026-12-03.en.pdf) · [PowerPoint](presentations/oral-2026-12-03.en.pptx) · [Guion inglés](presentations/oral-2026-12-03.script.en.pdf) · [Ficha francesa](presentations/oral-2026-12-03.revision.fr.pdf). Unos 6 min 10 s, con resultados estáticos actuales y el [primer ensayo temporal incompleto](docs/progress/urgent-temporal.es.md). Se entrenó la red 4DGS solo para la tabla en cinco instantes; todavía no recupera un flip fiel.

**Densificación completada — 3 de diciembre:** [experimento controlado y resultados](docs/progress/background-densification.es.md). Mismo presupuesto de 90.000 pasos; fondo de 3.336→20.000 puntos, tabla de 1.101. El PSNR vacío reservado mejora 16,47→22,30 dB; la tabla congelada muestra menos duplicación y disminuye el error del cambio con/sin tabla. [Grabación / población fija / densificada](docs/assets/background-densification-board.jpg). Persisten defectos; es un instante estático, no reconstrucción 4D animada.

**Ensayo estático largo completado — 3 de diciembre:** [resultados revisados](docs/progress/background-duration.es.md) · [comando y seguimiento](docs/long-background-training.md). El autor ejecutó 30.000 pasos por etapa, 90.000 en total, en unos 9 min 25 s. Mejora el entorno, pero se estanca la máscara de tabla congelada; el control largo sin congelación es mejor en esa región. Persisten artefactos en la caja ampliada. [Comparación de tabla](docs/assets/background-duration-board.jpg). La animación temporal será una etapa posterior.

**Experimento nuevo — 3 de diciembre:** [preentrenamiento del fondo y congelación efectiva](docs/progress/background-first.es.md). Prueba estática ejecutada con seis vistas de entrenamiento, view11 reservada y un control sin congelación. Los tensores del fondo congelado permanecen idénticos. PSNR de máscara: 21,89 frente a 20,85 dB; la ventaja en la caja ampliada es solo 0,14 dB. Persisten estructuras fantasma y un entorno borroso. [Comparación de tabla](docs/assets/background-first-board.jpg). Sin reconstrucción temporal demostrada.

**Preparación nueva — 3 de diciembre:** [cámaras, sincronización aproximada y máscaras candidatas](docs/progress/paired-preparation.es.md). Se registran siete cámaras de entrenamiento; view11 reservada supera PnP contra el mapa congelado. Cinco instantes proporcionan 35 imágenes de entrenamiento y 5 reservadas. Se excluyen tres poses débiles. Faltan comprobar la coherencia geométrica y corregir máscaras de zonas oscuras o estrechas antes de entrenar.

**Datos nuevos — 3 de diciembre:** [11 pares de fondo vacío y repetición fija](docs/progress/paired-capture.es.md) recuperados de la captura con tabla de motivos. Se excluyen los intervalos de seguimiento; se verificaron 22 vídeos y 11 imágenes de fondo. [Pares grabados](docs/assets/paired-capture-1.jpg). Faltan la calibración, la sincronización y la cobertura aérea antes del experimento de aprender primero el entorno.

¿Puede una única repetición guardada de un truco de skate, grabada desde varios puntos de vista móviles, convertirse en una representación 3D dinámica que permita generar vistas nuevas?

**Presentación — 26 de noviembre:** [diapositivas en inglés, PDF](presentations/progress-2026-11-26.en.pdf) · [PowerPoint editable con notas](presentations/progress-2026-11-26.en.pptx) · [guion oral claro, PDF](presentations/progress-2026-11-26.script.en.pdf) · [texto inglés y enlaces a funciones](presentations/progress-2026-11-26.en.md). Doce diapositivas para unos diez minutos: funcionamiento primero, adquisición y resultados después. Representación gaussiana, render y entrenamiento se explican por separado. Las funciones acompañan los conceptos y se muestran los experimentos de máscaras ya realizados. [Guía de preparación en francés](presentations/preparation-2026-11-26.fr.md).

**Último experimento — comparación con entradas comunes:** [4DGS y Dynamic3DGaussians adaptado](docs/progress/dynamic-comparison.es.md) usan las mismas 110 imágenes de entrenamiento, diez instantes, semillas sin entrenar y view20 reservada. Dynamic reconstruye mejor la tabla inicial, pero la pierde después; ninguno recupera fielmente el movimiento aéreo. [Comparaciones reales](docs/assets/dynamic-comparison-validation.gif) · [Ampliaciones](docs/assets/dynamic-comparison-validation.jpg). Sin entrenamiento en ejecución; seguimiento físico y rotaciones sin validar.

**Experimento anterior — fondo invariable en el tiempo, 24 de noviembre:** [prueba controlada y resultados bilingües](docs/progress/actor-only.es.md). Mismas entradas y presupuesto de 6.000 pasos; solo los descendientes de semillas de la tabla reciben deformación temporal. Los cambios no deseados en píxeles estables de validación disminuyen unas **13 veces**, pero empeora la región cambiante en tiempos observados e intermedios. La tabla en el aire sigue siendo incorrecta pese a mejorar el PSNR completo. [Grabación / modelo anterior / modelo restringido](docs/assets/actor-only-validation.gif) · [Ampliaciones](docs/assets/actor-only-validation.jpg). Próxima prueba propuesta: más instantes de la captura existente. No hay entrenamiento en ejecución.

**Experimento anterior — un modelo temporal compartido, 24 de noviembre:** [piloto 4D, control de duración y evaluación](docs/progress/joint-temporal.es.md). Los tres instantes entrenan ahora un modelo. A 6.000 pasos mejora el ajuste observado, pero la tabla central está deformada; los siete tiempos intermedios apenas superan al control congelado y el fondo varía demasiado. Es un primer intento medido, no un truco reconstruido fielmente. [Referencias / modelo temporal / tiempo congelado](docs/assets/joint-three-validation.gif) · [Modelos estáticos y checkpoints conjuntos](docs/assets/joint-three-validation.jpg).

**Corte anterior — tres instantes estáticos, 24 de noviembre:** [comparación bilingüe y evidencia](docs/progress/multi-instant.es.md). Dos ajustes con escala segura amplían el instante anterior. La tabla es reconocible en view20 de validación a **−0,85 / −0,60 / −0,40 s** respecto a la puntuación. Son modelos estáticos independientes; el siguiente experimento es un modelo temporal conjunto. [Comparación de tres instantes](docs/assets/multi-instant-validation.jpg) · [Tres pares de instantáneas](docs/assets/multi-instant-snapshots.gif).

**Corrección anterior — recorte cercano, 24 de noviembre:** [auditoría, corrección y resultados bilingües](docs/progress/near-clip-fix.es.md). Nuestra normalización colocaba casi todas las semillas de la tabla dentro del corte CUDA en view20 de validación. Una escala uniforme segura conserva la proyección y evita el corte. Con el mismo presupuesto estático de 2.000 pasos, **la tabla es reconocible en view20**: PSNR aproximado del deck **15,75 → 22,91 dB**, PSNR completo **26,72 → 28,92 dB**. [Ampliaciones antes/después](docs/assets/near-clip-board.jpg). Es un instante y un subconjunto de 14 vistas; movimiento y tres vistas excluidas siguen sin resolverse.

**Corte anterior — un instante estático, 24 de noviembre:** [resultados bilingües y comprobaciones geométricas](docs/progress/static-board.es.md). Un ajuste restringido a 14 vistas hace reconocible la tabla en imágenes de entrenamiento inspeccionadas, pero falla en view20 reservada. Se excluyen tres vistas incoherentes de esta optimización; 13 siluetas aportan una inicialización volumétrica aproximada. Un segundo control de apariencia con geometría fija no resuelve el fallo. [Ampliaciones de la tabla](docs/assets/static-board-detail.jpg) · [Volumen inicial proyectado](docs/assets/static-board-hull.jpg). Movimiento desactivado: no es una reconstrucción 4D exitosa.

**Experimento anterior — ponderación del primer plano, 24 de noviembre:** [prueba controlada e informe bilingüe](docs/progress/foreground-trial.es.md). Mismos datos, cámaras, inicialización y presupuesto de 5.000 pasos; término adicional de error del primer plano en 13 imágenes de entrenamiento view19. El PSNR enmascarado de entrenamiento sube **11,79 → 25,18 dB**, pero aparece una mancha oscura amplia y el PSNR completo reservado baja **27,05 → 25,70 dB**. Es un diagnóstico, no una reconstrucción exitosa de la tabla. [Comparación de entrenamiento](docs/assets/foreground-trial-training.gif) · [Comparación reservada](docs/assets/foreground-trial-validation.gif). Siguiente prueba propuesta: revisar geometría de la tabla en un instante fijo desde varios ángulos antes de añadir movimiento.

Este es el **proyecto final de Computer Vision**. Estudia esa pregunta con grabaciones de True Skate y la [implementación oficial de 4DGaussians](https://github.com/hustvl/4DGaussians). La tarea de visión estima cámaras y estructura a partir de imágenes; generar vistas nuevas es la etapa directa de síntesis. **Etapa actual: se entrenaron modelos temporales conjuntos, un control de duración y un experimento de invariancia del fondo. La restricción mejora la estabilidad del fondo, pero forma e interpolación de la tabla siguen sin resolverse. Se conservan las mejores referencias estáticas y la demo DyNeRF. Las poses móviles y tres ángulos fijos problemáticos siguen como trabajo pendiente separado.**

**Referencia — nueva captura entrenada el 24 de noviembre:** [prueba completa, comparaciones y límites](docs/progress/clean-pilot.es.md). De 18 replays activos se registran 17 cámaras de entrenamiento y se reserva view20. Tras 200 pasos gruesos + 5.000 finos, el PSNR reservado mejora de 22,53 a 27,05 dB entre los checkpoints finos de 2.000 y 5.000. El fondo mejora; **la tabla sigue sin reconocerse**. view18 sin tabla permite evaluar el primer plano de view19: el modelo apenas supera al fondo vacío en los píxeles candidatos de la tabla. [Ver comparación](docs/assets/clean-pilot-comparison.gif) · [Recuperación y selección](docs/progress/clean-capture.es.md).

**24 de noviembre — primer intento dinámico de True Skate:** [resultados, análisis del fallo y reproducción](docs/progress/fixed-dynamic-pilot.es.md): 8 vistas de entrenamiento, una reservada y 13 instantes en 0,4 segundos. Entrenamiento: 200 pasos coarse + 2000 fine en 85,92 s. Fondo borroso y tabla no recuperada; el control con tiempo fijo es ligeramente mejor en imágenes completas de la vista reservada. [Animación de entrada/modelo](docs/assets/fixed-pilot-comparison.gif).

**24 de noviembre — experimento de inicialización ejecutado por el responsable:** [resultados y diagnóstico temporal](docs/progress/resampling-result.es.md). Remuestrear 1.115 puntos hasta 8.920 no recuperó la tabla. El PSNR reservado cambia +0,172 dB, pero empeoran SSIM y PSNR de la región cambiante. El render también varía en zonas estables del objetivo. [Animación de tres columnas](docs/assets/resampling-comparison.gif). [Lanzador de inicialización](docs/progress/next-initialization.es.md).

**24 de noviembre — entrenamiento más largo completado por el responsable:** [progresión y comparaciones](docs/progress/duration-result.es.md). En cam08 de entrenamiento, el PSNR sube 18,80 → 24,01 → 25,86 dB a los 2.000 / 5.000 / 10.000 pasos. cam13 reservada alcanza su máximo a los 5.000 (16,43 dB) y después baja (15,73 dB); la tabla sigue sin ser reconocible. [Curvas](docs/assets/duration-progression.png) · [Animación de cuatro columnas](docs/assets/duration-comparison.gif) · [Lanzador](docs/progress/duration-control.es.md). Más optimización mejora la apariencia de entrenamiento; siguen sin resolverse generalización y movimiento de la tabla.

**24 de noviembre — prueba de geometría fija:** [12/12 vistas de entrenamiento registradas](docs/progress/fixed-geometry.es.md), 1.355 puntos dispersos, error medio de 0,562 px; cam13 reservada antes de la reconstrucción. Prueba del fondo estático; falta reconstruir la tabla y entrenar True Skate.

**23 de noviembre — nueva captura con cámaras fijas:** [recuperación automática y comprobaciones](docs/progress/fixed-capture.es.md): 14 clips × 10,65 s, 13 vistas candidatas distintas tras una probable repetición. Todos los archivos se decodificaron correctamente. Falta comprobar visibilidad de la tabla, sincronización de la acción y calibración. Es un conjunto distinto de la grabación anterior con cámaras móviles.

## Para revisar el proyecto

**Ver la escena 4D de referencia DyNeRF:** [visor local y dos demostraciones](docs/progress/4d-demonstration.es.md). [Animar tiempo con cámara fija](docs/assets/4d-demo-time.mp4) o [congelar tiempo y mover cámara](docs/assets/4d-demo-view.mp4). El visor calcula vistas/tiempos independientes con el modelo GPU. Reconstrucción frontal parcial de aproximadamente un segundo.

**Recorrido grabado aportado por el responsable — 27 segundos:** [ver/descargar el MP4](docs/assets/4d-viewer-recording.mp4). Se ven la interfaz, el tiempo animado y los cambios manuales del punto de vista virtual. Puede consultarse sin instalar el entorno GPU.

[![Grabación del visor 4D interactivo; pulsar para ver/descargar](docs/assets/4d-viewer-recording.jpg)](docs/assets/4d-viewer-recording.mp4)

| Cámara fija, tiempo avanza | Tiempo congelado, cámara se mueve |
|---|---|
| ![Movimiento con cámara fija](docs/assets/4d-demo-time.gif) | ![Cambio de vista con tiempo fijo](docs/assets/4d-demo-view.gif) |

Animaciones visibles directamente en GitHub: renders grabados del modelo, reducidos para mostrarlos. La evaluación numérica usa los PNG originales. El **código del visor en directo está en este repositorio**, pero GitHub no ejecuta su servidor Python/CUDA. La interacción requiere modelo y GPU locales; [instrucciones](docs/progress/4d-demonstration.es.md#visor-local).

**Último resultado — 20 de noviembre:** [prueba limitada de calidad DyNeRF](docs/progress/quality-pilot.es.md), 200 pasos coarse + 3000 fine en **5 min 25 s**. En 30 imágenes de validación reservadas: **14,96 dB / 0,687** a **24,98 dB / 0,879** (PSNR/SSIM), con grados de color coherentes al recargar. Escena reconocible, errores de color/desenfoque; unos 255 MiB de resultados y 16 GiB libres. True Skate y seguimiento físico pendientes.

**GPU local — 20 de noviembre:** [prueba DyNeRF superada en la RTX 4050](docs/progress/local-gpu.es.md): extensiones CUDA, cargador, 2 pasos coarse + 10 fine, modelo guardado y 30 pares render/objetivo reservados. Entrenamiento: 25,52 s; renderizado: 17,09 s. Imágenes muy borrosas; calidad útil y entrenamiento True Skate pendientes.

**Actualización del 20 de noviembre:** [Preparación de referencia DyNeRF](docs/progress/dynerf.es.md): vídeos reales calibrados y localización de una cámara reservada. [Abrir el cuaderno Colab](https://colab.research.google.com/github/craptou/Projet_4D_Gaussian_Splatting/blob/main/notebooks/dynerf_reference.ipynb) para la siguiente prueba GPU. Geometría CPU comprobada; entrenamiento/renderizado Colab **sin ejecutar**. Las diapositivas/informe anteriores corresponden al corte del 18 de noviembre.

| Material | English | Español |
|---|---|---|
| Demostración 4D: tiempo/vista independientes y clips | [Read](docs/progress/4d-demonstration.en.md) | [Leer](docs/progress/4d-demonstration.es.md) |
| Calidad DyNeRF: antes/después, métricas de validación y corrección de recarga | [Read](docs/progress/quality-pilot.en.md) | [Leer](docs/progress/quality-pilot.es.md) |
| Referencia DyNeRF: resultados CPU y ejecución Colab propuesta | [Read](docs/progress/dynerf.en.md) | [Leer](docs/progress/dynerf.es.md) |
| Relación con el curso y páginas del PDF aportado | [Read](docs/progress/course-alignment.en.md) | [Leer](docs/progress/course-alignment.es.md) |
| Último experimento: poses completas, reintentos y controles | [Read](docs/progress/fullrate.en.md) | [Leer](docs/progress/fullrate.es.md) |
| Informe de avance: métodos, resultados y limitaciones | [Read](docs/progress/report.en.md) | [Leer](docs/progress/report.es.md) |
| Presentación — 12 diapositivas | [PDF](presentations/progress.en.pdf) · [PowerPoint](presentations/progress.en.pptx) | [PDF](presentations/progress.es.pdf) · [PowerPoint](presentations/progress.es.pptx) |
| Guion y notas para la presentación | [Read](presentations/progress.en.md) | [Leer](presentations/progress.es.md) |
| Bitácora fechada y evidencias | [Read](docs/progress/work-log.en.md) | [Leer](docs/progress/work-log.es.md) |
| Hitos, riesgos y próximos criterios de aceptación | [Read](docs/progress/roadmap.en.md) | [Leer](docs/progress/roadmap.es.md) |

La bitácora utiliza commits reales y resultados observados. Los apuntes **apuntes del curso** se vinculan con cámaras/proyección, muestreo, renderizado y trayectorias. El responsable indica que el seguimiento se califica. En el PDF no se encontró rúbrica del proyecto final, pesos de nota ni fecha de entrega; la hoja de ruta distingue propuestas de validación y requisitos oficiales.

## Resultados demostrados

| Evidencia | Resultado verificado | Interpretación |
|---|---|---|
| Grabación original | 118,63 s; 720 × 1280; 30 FPS | Una repetición guardada, grabada desde puntos de vista sucesivos |
| Segmentación automática | 26 pasajes candidatos; 109 imágenes por clip | No demuestra que existan 26 ángulos distintos |
| Evento común de puntuación | Detectado en 26/26 vistas; diferencia ≤1 imagen | Alineación de un evento, no de toda la repetición |
| Prueba de poses mediante SfM | **175/175 imágenes**, 25 pasajes, un modelo | Siete imágenes por pasaje; cam07 excluida |
| Localización completa | **2725/2725 poses**, 109 imágenes por cada uno de 25 pasajes | 175 referencias conservadas + 2550 estimaciones visuales; sin interpolación |
| Geometría del fondo | **8767 puntos**, 8377 compartidos entre pasajes | Fondo estático disperso, no el skate en movimiento |
| Error medio de reproyección | **0,473 px** | Ajuste a observaciones conservadas, no calidad de vistas nuevas |
| Estadístico de las nuevas poses | **0,592 px** de promedio de errores medios por imagen | Distinto del ajuste disperso; 132 estimaciones tienen menos de 50 inliers |
| Verificación de herramientas | **25 pruebas superadas** | PnP sintético con outliers, FFmpeg y exclusión de la vista de prueba |

[Corte legible por máquina](docs/evidence/checkpoint-2026-11-18.json) · [Experimento técnico de poses, en inglés](docs/pose-pilot-2026-11-18.md)

[Corte de poses completas](docs/evidence/fullrate-2026-11-18.json) · [Cobertura y movimiento](docs/assets/fullrate-quality.es.png)

![Fondo disperso y trayectorias muestreadas: escala arbitraria, no una reconstrucción 4D](docs/assets/geometry-and-trajectories.es.png)

*Fondo disperso y desplazamiento recuperado de los centros de cámara. La escala es arbitraria. Es un diagnóstico de SfM, no una vista nueva renderizada.*

## Flujo de trabajo y límite actual

```mermaid
flowchart LR
 A[Repetición guardada de True Skate] --> B[26 pasajes candidatos]
 B --> C[Recorte y controles de sincronización]
 C --> D[SfM del fondo: referencias muestreadas]
 D --> E[Localización visual de todas las imágenes]
 E -. siguiente .-> V[Validación de cámaras y cargador]
 V -.-> F[Optimización de Gaussianas 4D]
 F -.-> G[Vista nueva en un instante elegido]
 G -.-> H[Evaluación con cam07 reservada]
```

La cámara **se mueve durante cada repetición**. MultipleView reutiliza una sola pose por secuencia; utilizarlo sin cambios impondría un modelo incorrecto. El mapa SfM permite ahora localizar todas las imágenes de entrenamiento; 31 imágenes difíciles se recuperaron en reintentos documentados. Todavía hace falta validar un adaptador por imagen. Véase el [análisis del código original, en inglés](docs/moving-camera-plan.md).

![Seis puntos de vista en dos instantes comunes](docs/assets/replay-comparison.jpg)

*Captura aportada por el responsable del proyecto: seis vistas en los fotogramas 73 y 109. Estas pequeñas ilustraciones del juego explican el método; no son imágenes reconstruidas.*

## Lo que aún falta demostrar

- Hay cobertura completa, pero no poses reales conocidas; 132 estimaciones con soporte menor requieren revisión. cam07 aún no está localizada.
- Los parámetros intrínsecos, la escala arbitraria y las imágenes de movimiento rápido requieren más controles.
- La prueba reducida de compatibilidad DyNeRF funciona; reproducción oficial completa, calidad útil y entrenamiento/renderizado True Skate pendientes.
- Todavía no se han medido PSNR, SSIM ni LPIPS en la vista reservada.

El proyecto envuelve código de investigación existente; no propone un algoritmo 4DGS nuevo. Las contribuciones actuales son la preparación de capturas, las comprobaciones, los scripts experimentales y las evidencias documentadas. Se utilizó asistencia de IA para programación y documentación; Git registra los artefactos resultantes, sin atribuir autoría manual a cada línea.

## Reproducir e inspeccionar

```powershell
git submodule update --init --recursive
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[sfm]"
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Los vídeos originales, modelos y bases de datos se excluyen de Git. Las pruebas utilizan vídeos sintéticos. Se versionan figuras pequeñas y un resumen de métricas sin rutas personales para revisar las evidencias sin descargar la grabación. Repetir el experimento real requiere además la grabación del responsable, identificada mediante SHA-256 en el corte.

[Desarrollo, en inglés](docs/development.en.md) · [Comandos, en inglés](docs/pose-pilot-2026-11-18.md) · [Entorno, en inglés](environment/README.md) · [Mantenimiento del seguimiento](docs/progress/README.md)

## Dependencia y referencias

Submódulo oficial: `third_party/4DGaussians`, fijado en `843d5ac636c37e4b611242287754f3d4ed150144` el 19 de octubre de 2026. La licencia raíz del código original es Apache-2.0; se mantienen los avisos particulares de los archivos y dependencias.

Wu et al., **4D Gaussian Splatting for Real-Time Dynamic Scene Rendering**, CVPR 2024, pp. 20310–20320. [Artículo](https://arxiv.org/abs/2310.08528) · [Repositorio oficial](https://github.com/hustvl/4DGaussians) · [COLMAP / PyCOLMAP](https://colmap.github.io/pycolmap/index.html). La guía de desarrollo incluye la cita bibliográfica.
