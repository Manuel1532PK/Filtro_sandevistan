# Contexto de trabajo — Filtro Sandevistan

Actualizado el 4 de diciembre de 2026.

La aplicación se abre con `Iniciar Filtro Sandevistan.cmd` o con el acceso directo existente. La ventana y la consola comparten el procesamiento en `src/gesture_filters/pipeline.py`. El repositorio remoto es [Filtro Sandevistan en GitHub](https://github.com/Manuel1532PK/Filtro_sandevistan).

## Uso actual

1. En la ventana, elige **Duración (s)** entre 1 y 60 y **Siluetas** entre 1 y 20. Los valores de inicio son 5 segundos y 20 siluetas. Los cambios de estos dos controles se aplican al siguiente cuadro.
2. Forma dos L invertidas. Al confirmar el gesto se fijan las cuatro coordenadas. La cuenta visible indica cuánto tiempo queda de efecto.
3. El fondo original conserva sus objetos con un tinte verde a turquesa. La figura presente mantiene su color y nitidez sobre las estelas. Cada copia se desvanece a lo largo de cinco segundos mientras el efecto siga activo.
4. Cuando termina el temporizador se limpia la estela. El marco sigue fijo hasta pulsar **Redefinir cuadro** o **R**. Suelta el gesto anterior antes de definir otro.

## Implementación y validación

- `roi.py` guarda el plazo de la selección al confirmar el gesto. `gui.py` aplica duración y cantidad al siguiente cuadro.
- `effects/green.py` programa una captura histórica cada cinco segundos divididos entre la cantidad seleccionada, hasta ocupar los espacios disponibles. Cada captura conserva su tiempo de caducidad. El degradado se mezcla con la toma original y se aplica el detalle de la estela dentro del marco.
- Las fases 11 a 14 del [plan](plan.md) documentan esta iteración. Consulta [docs/validation.md](docs/validation.md) para ver las comprobaciones locales. El usuario valida en su cámara la respuesta del gesto y los contornos de las figuras en fondos complejos.


## Próximo filtro — Cyberpsychosis

Planificado en las fases 15 y 16 de [plan.md](plan.md). La base funcional anterior al filtro es el commit `9e6a521` en `main`.

- Las dos capturas del usuario definen la referencia visual. La primera muestra ojos cian y ecos de contorno magenta con acentos verdes sobre azul oscuro. La segunda muestra ojos repetidos y bordes rojos sobre sombras grafito. El prototipo buscará ecos faciales pequeños y localizados que acompañen a los rasgos de la toma.
- Reutilizar el cuadro fijo, el temporizador y el control de intensidad. Probar las paletas **Neón** y **Roja**. Cuando el rostro deje de detectarse, los ecos se desvanecen y el tinte y los contornos siguen dentro del cuadro.
- Puntos de integración: `src/gesture_filters/effects/registry.py` para registrar el filtro, `pipeline.py` para entregar la geometría facial, `selection.py` para el marco y `gui.py` y `app.py` para los controles. La primera tarea es prototipar el efecto con puntos faciales sintéticos y medirlo antes de incorporar el seguimiento real.
- Referencias consultadas: [CD PROJEKT RED y TRIGGER](https://www.cyberpunk.net/en/edgerunners), [montaje oficial de Netflix](https://www.youtube.com/watch?v=h4VJGNNSQnw) y [guía oficial de MediaPipe Face Landmarker](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python).


## Interfaz aprobada

El usuario eligió **Interferencia** y el título **Filvistan**. La aplicación conserva el nombre del repositorio y los accesos anteriores. La pantalla de carga se implementa en `src/gesture_filters/startup.py` y el tema en `appearance.py`. La imagen suministrada está en `assets/filvistan-splash.png` en la instalación local. Los clones sin ese archivo muestran un monograma de respaldo.

Cyberpsychosis está integrado en el selector con las paletas Neón y Roja. Face Mesh se carga al activar el filtro y se libera al cambiar de efecto o terminar el temporizador. Queda pendiente la validación manual con webcam.

Cyberpsychosis anima tres pares de ecos oculares y sus contornos luminosos a partir del tiempo de sesión, incluso cuando los puntos faciales permanecen quietos. Se conserva el recorte y la lógica de las paletas Neón y Roja. La prueba manual con webcam queda pendiente.

Los controles de Cyberpsychosis permiten elegir de 0 a 6 pares de ecos, velocidad de 0,25× a 3× e intensidad de contorno de 0 a 100 %. Se aplican al cuadro activo y el ajuste de velocidad mantiene la fase de animación.

Cyberpsychosis ahora utiliza muestras recientes de la imagen real, ecos oculares fotográficos, contornos derivados de la toma y movimiento suave. El historial admite ocho muestras y se limpia al perder el rostro. Los ajustes de interfaz existentes siguen aplicándose al efecto.

La estela de Cyberpsychosis conserva las posiciones históricas de los ojos cuando la cabeza se desplaza. En reposo mantiene la animación suave. Los ecos tienen mayor opacidad, contornos oculares iluminados y textura real.

## Cyberpsychosis — Ajustes de estela ocular

La fase 18 del plan incorpora **Estela ocular (s)** (0,25–5 s, inicial 0,6 s) y **Desplazamiento (%)** (0–150 %, inicial 100 %). Ambos se actualizan durante el cuadro activo desde la interfaz. El historial de ojos admite hasta 80 muestras a intervalos de al menos 65 ms; se descartan según el tiempo elegido y se atenúan los ecos y sus contornos según su antigüedad. El desplazamiento regula la separación histórica y la oscilación localizada. La textura proviene de la cámara. La duración requiere que el efecto y el seguimiento facial permanezcan activos. Pendiente validación manual con webcam.

## Sandevistan — Siluetas con animación

La fase 19 sustituye las poses congeladas por secuencias de hasta tres fotogramas reales, interpoladas en un ciclo de 0,75 segundos. Se utiliza alfa premultiplicado para reducir la mezcla del fondo en los bordes al redimensionar. El desfase cromático se limita a píxeles opacos y la máscara de segmentación emplea una transición de confianza suave. Se mantiene la vida de cinco segundos y el máximo de veinte siluetas. Pendiente validación visual en webcam.

## Sandevistan — Controles de animación y posición fija

La fase 20 añade velocidad de siluetas de 0× a 3× (1× inicial) y suavidad de bordes de 0 a 100 % (30 % inicial). Cada silueta conserva los límites de su captura inicial y reproduce las poses posteriores alineadas dentro de esos límites. La fase de animación se acumula con la velocidad elegida. Los cambios de velocidad y suavidad son independientes de la configuración de captura y no reinician las siluetas. El marco de selección sigue fijo hasta redefinirlo. Pendiente validación manual con webcam.
