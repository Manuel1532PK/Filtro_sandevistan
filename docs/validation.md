# Validación del MVP

**Fecha:** 3 de diciembre de 2026

**Versión:** `0.1.0.dev0` en la rama `fase-7-entrega`

**Estado:** MVP funcional según la prueba del usuario. Las métricas de cámara quedan pendientes de registro.

## Entorno

| Componente | Entorno |
| --- | --- |
| Sistema operativo | Windows 11 Home Single Language x64, compilación 26300 |
| Procesador | Intel Core 7 240H |
| Gráficos | Intel Graphics y NVIDIA GeForce RTX 5060 Laptop GPU |
| Python | 3.11.9 x64, entorno virtual local |
| Dependencias | MediaPipe 0.10.21, OpenCV 4.11.0.86, NumPy 1.26.4 y pytest 8.4.2 |
| Modelo | Hand Landmarker Full FP16 v1, SHA-256 verificado frente a su tarjeta |
| Captura solicitada | 640×480 a 30 FPS |
| Resolución y FPS de la webcam | Pendientes de la prueba manual |

## Validación automática y estado por fase

| Fase | Evidencia sin webcam | Validación manual pendiente |
| --- | --- | --- |
| 0 · Viabilidad | Dependencias fijadas y `pip check` correcto. Detección de dos manos y 21 puntos por mano en la imagen de muestra de MediaPipe. | Abrir la webcam y detectar dos manos durante 60 segundos. |
| 1 · Captura | Lectura de un AVI sintético de 30 fotogramas a 160×120. Prueba automatizada de liberación para una cámara que no abre. | Captura real continua de dos minutos, salida con Esc y reapertura. |
| 2 · Seguimiento | Se detectaron dos manos en los 90 fotogramas de 640×480 generados a partir de una foto de prueba. | Validar 18/20 intentos, manos cruzadas, iluminación moderada y oclusiones. |
| 3 · Gesto y región | Puntos sintéticos verifican ambos órdenes y orientaciones, bloqueo de L incompatibles, límites, permanencia, EMA y recuperación tras pérdida breve. | Medir activaciones intencionales y accidentales, desviación de las esquinas y tiempo de desactivación. |
| 4 · Composición | Igualdad exacta de píxeles exteriores con región móvil, bordes y tamaños distintos. | Comprobar el visor con movimiento real y cambios de tamaño. |
| 5 · Sandevistan | Estelas visibles en la demostración sintética. Pruebas de muestras por tiempo, imagen estática, historial vacío y reinicios. | Comparar la intensidad y el aspecto con la referencia visual que se elija. |
| 6 · Rendimiento | Perfil de un archivo a 640×480 y prueba de estrés del gesto y del compositor con 18.000 fotogramas. | Ejecutar los diez minutos de cámara con activaciones repetidas y medir FPS, p95 y memoria. |
| 7 · Entrega | Instalación editable, los dos efectos bajo el mismo controlador, demostración reproducible e instrucciones de uso. | Verificar la instalación en otro PC y aprobar las pruebas de cámara antes de etiquetar `v0.1.0`. |

La muestra positiva salió de [los recursos de prueba de MediaPipe](https://storage.googleapis.com/mediapipe-assets/right_hands.jpg). SHA-256 `4b5134daa4cb60465535239535f9f74c2842aba3aa5fd30bf04ef5678f93d87f`. El video de 90 fotogramas repitió la foto para comprobar el modo de video de MediaPipe. Las manos de la foto no activan el gesto de dos L.

## Rendimiento local

- Pruebas automatizadas finales: 14 aprobadas.
- El perfil del archivo de 90 fotogramas a 640×480 obtuvo 43,74 FPS y 23,22 ms p95 con la imagen completa. Con detección a 480 px obtuvo 43,77 FPS y 23,78 ms p95. Ambas ejecuciones detectaron dos manos en los 90 fotogramas. Otra ejecución del mismo archivo antes de esta comparación obtuvo 16,26 FPS y 96,51 ms p95, por lo que se conserva la resolución completa por defecto y el desempeño se debe comprobar con la cámara.
- El ensayo de estrés a 640×480 ejecutó 18.000 fotogramas, 60 activaciones y 14.220 fotogramas activos. El p95 de generación, gesto y composición fue 6,88 ms. El conjunto de trabajo medido cada 1.800 fotogramas pasó de 49,1 a 49,8 MiB. El exterior de la región se comparó en cada ciclo y el historial volvió a vacío al desactivar.

El perfil del archivo mide el procesamiento sin espera de cámara ni presentación en pantalla. La prueba de estrés representa diez minutos a 30 FPS en sus marcas de tiempo y se ejecutó a velocidad de proceso. Inyectó puntos de manos sintéticos para medir permanencia, recuperación y procesamiento con regiones activas.

## Webcam del PC

Durante la fase 0, Windows reportó la ASUS FHD webcam como `CM_PROB_DISABLED` y denegó la habilitación desde la sesión sin privilegios de administrador. DirectShow y Media Foundation devolvieron un error de apertura. Durante las fases 1 a 7 se usaron archivos y datos sintéticos para las pruebas. Las instrucciones y metas de validación manual están en el [README](../README.md).


### Confirmación del usuario

El 3 de diciembre de 2026, el usuario informó que probó el MVP con la webcam y que funciona bien. La confirmación es funcional y cualitativa. Quedan pendientes de registrar la duración, el número de intentos, las condiciones, los FPS y el p95 de su prueba. Las fases 8 a 10 del [plan](../plan.md) recogen las mejoras solicitadas después de esa prueba.

## Iteración del marco y las estelas largas

- Las 18 pruebas automatizadas pasaron. Se verificaron la vista previa sin efecto, el arrastre de la selección, el dibujo y la composición limitados al interior, las muestras con FPS variables, el fondo quieto y el reinicio del historial.
- La comparación animada usa la misma escena para la imagen original, el efecto de 210 ms del commit 9ac426f y el efecto de 850 ms. Incluye movimiento, pausa, cambio de sentido, un detalle de fondo en movimiento y una figura que cruza el marco. La figura presente se distingue de las copias anteriores. Las máscaras de movimiento pueden incluir cambios visibles del fondo.
- En 240 fotogramas sintéticos de 640 × 480 con una selección de 595 × 448, el p95 de efecto, composición y marco fue de 16,80 ms. Se eligieron hasta ocho muestras con un alcance observado de 800 ms. El historial final conservó 13 imágenes (11,43 MiB) y el conjunto de trabajo del proceso pasó de 125,1 a 150,2 MiB durante la pasada, con la escena precargada.
- En el perfil de la aplicación con un video sintético de 150 fotogramas a 640 × 480 se ejecutó MediaPipe y se inyectaron las coordenadas de las manos para mantener activa la región en 139 fotogramas. El resultado fue de 33,39 FPS y 38,92 ms p95 de procesamiento. El perfil mide el costo del procesamiento con el efecto activo. La precisión del gesto y el rendimiento sostenido con webcam quedan pendientes de validación manual.


## Cuadro fijo y efecto de cinco segundos

- Pasaron 25 pruebas automatizadas. Se verificaron las coordenadas fijas durante y después del gesto, la salida del efecto a los 5 s, el reinicio, una inclinación sintética de 48°, el recorte exterior y 20 muestras distintas a 20 y 30 FPS y con intervalos variables.
- En una foto de prueba de MediaPipe, el segmentador mantuvo una figura quieta. La máscara clasificó el 49,6 % de la imagen con opacidad de primer plano ≥245 y el 47,4 % con opacidad de fondo ≤10. Son proporciones de la máscara y no una medición de precisión.
- En una secuencia a 640 × 480 de 175 fotogramas, se ejecutaron los modelos de manos y de primer plano y se inyectó el gesto inicial. La región quedó activa durante 150 fotogramas a 30 FPS nominales de la secuencia, equivalentes a 5 s. Se alcanzaron 20 siluetas y se midieron 27,77 FPS de proceso y 46,84 ms p95 mientras el efecto estaba activo. Quedan pendientes las mediciones sostenidas y las activaciones accidentales con webcam.
- La demostración sintética destaca el degradado verde a turquesa, la figura presente por delante de las copias y la desaparición de la estela al finalizar la cuenta. Revisar contornos de manos y cabello con oclusiones y poca luz en el PC del usuario.


## Duración y cantidad configurables

- Pasaron 29 pruebas automatizadas. Se comprobó un temporizador de nueve segundos, el vencimiento de una silueta justo al quinto segundo, los límites de 7 y 20 copias con distintos FPS y el fondo original visible dentro del marco.
- La interfaz se verificó con un video local. Se cambiaron la duración y la cantidad desde la ventana, se comprobó el estado de los controles y se detuvo la reproducción.
- La demostración usa ocho segundos de efecto y doce siluetas. Los detalles de la estantería y la planta siguen visibles bajo el verde. Queda pendiente verificar con webcam escenas reales de alto contraste, figuras parcialmente ocultas y rendimiento sostenido con 20 siluetas.

## Cyberpsychosis

31 pruebas aprobadas. Se verificó el recorte exterior y la caducidad de los ecos con geometría sintética, y ambas paletas con Face Mesh y una foto local de prueba. A 640 × 480, durante 60 fotogramas por paleta, la detección facial y composición alcanzaron 56,3 FPS y 18,71 ms p95 (Neón), y 57 FPS y 18,64 ms p95 (Roja). Estas mediciones omiten la captura y el detector de manos. El selector y el cambio de paleta se verificaron en Tk. Pendiente validar con webcam.

Cyberpsychosis animado: 31 pruebas aprobadas, incluida la variación con un rostro inmóvil. GIF de 72 fotogramas comprobado. En una prueba de 45 fotogramas a 640 × 480 con Face Mesh y composición, Neón obtuvo 44 FPS y 31,17 ms p95, y Roja 48 FPS y 21,98 ms p95. Las cifras excluyen captura y detector de manos. Falta validar la cámara real.

Acabado fotográfico de Cyberpsychosis: 33 pruebas aprobadas. En una secuencia local de 45 fotogramas a 640 × 480, con desplazamiento simulado de una foto y Face Mesh, Neón obtuvo 33,6 FPS y 43,40 ms p95, y Roja 36,7 FPS y 34,78 ms p95. La medición incluye seguimiento facial y composición del efecto. Pendiente prueba en cámara con detección de manos activa.

Estela ocular: 34 pruebas aprobadas, incluida la comprobación de ojos visibles en la posición anterior de la cabeza. En una demostración de 60 fotogramas con una fotografía desplazada, Face Mesh y composición obtuvieron 24,6 FPS y 56,18 ms p95. Se supera el mínimo de 20 FPS pero queda por alcanzar la meta de p95 de 50 ms en esa ejecución. Pendiente la prueba con cámara y detector de manos.

Duración y desplazamiento ocular: 34 pruebas aprobadas. Se amplió la prueba de movimiento para comprobar la persistencia de ojos históricos con dos segundos de estela, la caducidad al reducir el ajuste a 0,25 segundos y la alineación a desplazamiento cero. La interfaz Tk confirmó ambos valores, la visibilidad de los controles exclusivos de Cyberpsychosis y la distribución de los botones al tamaño mínimo. Pendiente prueba manual con webcam.

Sandevistan animado: 36 pruebas aprobadas, incluidas la interpolación de poses, el cierre del ciclo, la caducidad individual y la eliminación de contaminación del fondo durante el reescalado. En una secuencia de 180 fotogramas a 640 × 480 con una fotografía trasladada, segmentación y composición de veinte siluetas (60 poses almacenadas), los últimos 30 fotogramas alcanzaron 23,6 FPS y 52,03 ms de p95. Queda pendiente alcanzar 50 ms de p95 y realizar la prueba de webcam con detección de manos.

Controles y posición fija de Sandevistan: 37 pruebas aprobadas. Se comprobó que una segunda captura desplazada se alinea dentro del primer marco de la silueta, que 0× congela la fase, que 2× avanza el doble y que modificar la suavidad conserva el historial. La interfaz Tk confirmó los valores y la visibilidad exclusiva de los controles. Con veinte siluetas y sesenta poses a 640 × 480, segmentación y render alcanzaron 26,5 FPS y 53,62 ms de p95 en los últimos 30 de 180 fotogramas. Pendiente llegar a 50 ms de p95 y validar con webcam.
