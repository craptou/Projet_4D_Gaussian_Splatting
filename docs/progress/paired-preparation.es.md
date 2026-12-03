# Nueva captura: cámaras y preparación temporal — 3 de diciembre de 2026

[English](paired-preparation.en.md) · [Evidencia medida](../evidence/paired-preparation-2026-12-03.json) · [Extracción](paired-capture.es.md)

**Resultado:** siete cámaras de fondo forman una escena dispersa común. Una octava cámara reservada se localiza por separado contra ese mapa congelado. Se prepararon cinco instantes aproximadamente sincronizados: **35 imágenes de entrenamiento y 5 reservadas**. No se ha iniciado entrenamiento con estos datos.

## Estimación de cámaras

`prepare_paired_geometry.py` utiliza fondos vacíos reales, correspondencias SIFT, emparejamiento exhaustivo, triangulación y ajuste de haces. View11 queda fuera antes del emparejamiento. El modelo compartido SIMPLE_PINHOLE parte de una focal de 2040 píxeles; la optimización estima **844,26 píxeles**, con centro principal fijo en (563,1218). Es una estimación bajo una hipótesis de cámara, no una calibración conocida del juego.

Se registran **7/10 vistas de entrenamiento**, con **556 puntos dispersos** y **0,399 píxeles de error medio de reproyección** a resolución original: vistas01, 02, 03, 05, 08, 09 y 10. La orientación y escala son arbitrarias.

![Escena dispersa y posiciones de cámaras de entrenamiento](../assets/paired-geometry.png)

`localize_fixed_holdout.py` obtiene una pose PnP mediante correspondencias entre píxeles y puntos 3D, manteniendo los hashes del mapa. **View11 supera el criterio: 356/365 inliers, error mediano 0,494 píxeles**. Views04 y 06 carecen de correspondencias inequívocas suficientes; view07 obtiene 18 inliers y no alcanza el mínimo existente de 30. Esas tres poses quedan excluidas. Un error pequeño en el fondo no prueba la geometría de la tabla ni una cobertura independiente: la vista reservada está cerca de otras vistas.

## Sincronización aproximada

`align_paired_capture.py` detecta los dígitos verdes **HARD FLIP / Score 64**, con IoU ≥0,65 respecto a una plantilla binaria normalizada y confirmación en al menos tres de cinco fotogramas. Las 11 vistas contienen el evento en tiempos diferentes. La ventana común anterior al evento comienza a **−0,85 segundos**. Se inspeccionan **−0,85, −0,65, −0,45, −0,25 y −0,05 segundos** respecto a la aparición de la puntuación en cada vídeo.

![Cinco instantes alineados mediante el evento, primeras cuatro vistas](../assets/paired-coverage-1.jpg)

[Vistas05–08](../assets/paired-coverage-2.jpg) · [Vistas09–11](../assets/paired-coverage-3.jpg). Se observa la tabla en el aire y sus distintas caras. Un solo evento permite únicamente una alineación aproximada; siguen sin verificarse la velocidad, el muestreo y los pequeños desfases entre vistas. No demuestra cobertura completa ni sincronización exacta.

## Imágenes y máscaras candidatas

`stage_paired_samples.py` genera `data/processed/true-skate-paired-2026-12-03/`: 40 PNG RGB y 40 máscaras a 563×1218, ocho fondos vacíos, matrices de cámara y un manifiesto con separación entrenamiento/evaluación. Se dividen los nuevos parámetros intrínsecos por dos; no se reutilizan poses anteriores.

Las máscaras aplican diferencia RGB máxima >35 contra el fondo real emparejado, conservan las filas 400:1150 y seleccionan el mayor componente conectado. El texto de puntuación queda fuera de esa región y los instantes preceden al evento. **Las máscaras son imperfectas:** pueden perder zonas oscuras, bordes y ruedas, o incluir sombras. El ejemplo débil inspeccionado es view03 a −0,65s, con solo 124 píxeles. Una máscara no vacía no garantiza calidad.

![Máscaras candidatas sobre las grabaciones; rojo indica píxeles conservados](../assets/paired-candidate-masks.jpg)

El siguiente paso es comprobar la coherencia geométrica en un instante estático de la tabla en el aire y corregir las máscaras antes de entrenar con ellas. Después se podrá aprender el fondo vacío, congelar sus parámetros y optimizar la tabla por separado. Este entrenamiento por etapas todavía no se ha implementado ni ejecutado con la nueva captura.

## Verificación

Se abrieron los 40 pares RGB/máscara y los ocho fondos, comprobando dimensiones, máscaras no vacías, tiempos válidos y separación de evaluación. Pasan seis pruebas de localización y tres de extracción. La decodificación íntegra del vídeo y su integridad se comprobaron durante la [extracción](paired-capture.es.md). Los modelos y datos procesados permanecen locales; se publican vistas previas, evidencia y scripts. Los comandos de reproducción están en el [informe inglés](paired-preparation.en.md#verification-and-reproduction).
