# Pares de fondo vacío y repetición — 3 de diciembre de 2026

[English](paired-capture.en.md) · [Evidencia medida](../evidence/paired-capture-2026-12-03.json)

El autor proporcionó una grabación sin editar de True Skate de **539,83 segundos**, con una superficie clara con motivos y una cara inferior roja. Incluye vistas fijas, períodos sin tabla, menús e intervalos con cámara de seguimiento. Esta adquisición prepara el experimento de aprender primero el fondo; todavía no se ha reconstruido ni entrenado con estos datos nuevos.

## Material recuperado

- **11 puntos de vista emparejados:** un PNG real del fondo vacío y un vídeo fijo de la repetición por vista.
- **11 vídeos adicionales de aproximación**, conservados por separado. La tabla puede entrar en ellos; no son vídeos de fondo vacío.
- **22 vídeos**, con **89,40 segundos / 5.364 fotogramas decodificados**, incluidos **41,70 segundos** de repetición. Ocupan **16,12 MiB**; los PNG son adicionales.
- Encuadre original de **1126 × 2436**, H.264 CRF 18, sin audio. Los 60 FPS de exportación proceden del remuestreo de la grabación de frecuencia variable; no crean observaciones nuevas.

![Fondos vacíos reales encima de las repeticiones correspondientes, primeros cuatro pares](../assets/paired-capture-1.jpg)

[Pares 05–08](../assets/paired-capture-2.jpg) · [Pares 09–11](../assets/paired-capture-3.jpg). Las vistas previas muestran instantes diferentes. Son imágenes del juego capturadas por el autor, no reconstrucciones; los recursos del juego pertenecen a sus respectivos propietarios.

## Extracción y comprobaciones

El detector localizó intervalos sin menú a 10 muestras/segundo. La inspección de las etiquetas de cámara y de una hoja de contacto a 2 FPS permitió identificar vistas fijas, referencias vacías e intervalos de seguimiento. **Un mismo intervalo sin menú puede contener ambos tipos de cámara**; ocultar el HUD no basta para delimitar cada vista.

Las ventanas revisadas en [`configs/paired-capture-2026-12-03.json`](../../configs/paired-capture-2026-12-03.json) están vinculadas al SHA-256 original. [`recover_paired_capture.py`](../../scripts/recover_paired_capture.py) las refina comparándolas con el fondo vacío a 10 FPS. Dentro de una región de fondo a 320 píxeles de ancho, exige una mediana de diferencia absoluta de intensidad ≤1 y un percentil 80 ≤3. Conserva el tramo estable continuo más largo y añade un margen interior de 0,1 segundos en cada extremo. Así se excluyen el seguimiento y la transición de regreso. Los umbrales corresponden a esta grabación.

Cinco comparaciones SIFT por vídeo proporcionan **110 comprobaciones**, cada una con al menos 80 correspondencias. La mediana del desplazamiento no supera **0,361 píxeles de vista previa** y el percentil 90 no supera **0,672 píxeles**. Estas comprobaciones del encuadre en muestras no estiman poses de cámara.

[`validate_paired_capture.py`](../../scripts/validate_paired_capture.py) decodificó íntegramente los 22 vídeos, comprobó dimensiones, número de fotogramas y metadatos de 60 FPS, y detectó **cero fotogramas con el patrón del menú de repetición**. Los 11 PNG originales se abrieron correctamente. El SHA-256 original permanece intacto; la evidencia contiene los tiempos y hashes individuales. Tres pruebas verifican el rechazo de una cámara diferente, la exclusión del seguimiento y la tolerancia de un pequeño objeto móvil.

## Archivos locales y reproducción

Los archivos están en `data/raw/true-skate-paired-2026-12-03/`:

| Ruta | Contenido |
| --- | --- |
| `background/view01.png` … `view11.png` | Referencias vacías inspeccionadas visualmente |
| `replay/view01.mp4` … `view11.mp4` | Vistas fijas de la tabla después del seguimiento |
| `approach/view01.mp4` … `view11.mp4` | Tramos fijos anteriores; la tabla puede entrar durante ellos |
| `review/pairs-1.jpg` … `pairs-3.jpg` | Comparaciones de fondo y repetición |
| `manifest.json` | Tiempos originales, emparejamientos, comprobaciones y límites |

```powershell
.\.venv\Scripts\python.exe scripts/recover_paired_capture.py --export
.\.venv\Scripts\python.exe scripts/validate_paired_capture.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_paired_capture.py -v
```

Para repetir la extracción, elegir un `--output` nuevo; se protegen los archivos y manifiestos existentes. El original, los datasets y los análisis permanecen locales y excluidos de Git. Se publican el código, las ventanas revisadas, la evidencia y vistas previas pequeñas. Se conservan los datasets y modelos anteriores.

## Límites y siguiente comprobación

Se excluyen los controles inferiores, pero **algunos fotogramas conservan el texto del truco y la puntuación**; hay que excluir esos píxeles antes de generar máscaras o entrenar. Cada PNG vacío procede de un fotograma real, sin síntesis ni relleno artificial.

Después hay que estimar las cámaras a partir de estos fondos nuevos, sincronizar la repetición e inspeccionar la cobertura común de la tabla en el aire. Los cambios de cámara pueden eliminar parte del truco; todavía no se ha demostrado una cobertura completa del giro. Los identificadores son independientes de capturas anteriores y no deben reutilizarse sus poses ni divisiones. Luego se podrá evaluar la sustracción de fondos para máscaras, incluidas sombras y compresión, antes de probar el preentrenamiento y la congelación del entorno. La extracción es un resultado de preparación de datos, no una reconstrucción de la tabla.
