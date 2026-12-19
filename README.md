# Filvistan

Aplicación local de escritorio. Forma un rectángulo con las puntas de los índices para aplicar estelas temporales o escala de grises dentro de la región. En modo normal se conservan los píxeles de fuera del rectángulo.

## Instalación en Windows x64

Si ya tienes el entorno `.venv` en esta carpeta, puedes ir a **Abrir con doble clic**. Para una instalación nueva, usa Python 3.11 con el componente Tcl/Tk incluido. Abre una consola en la raíz del repositorio para la instalación inicial:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-windows.txt
.\.venv\Scripts\python.exe -m pip install --no-deps --editable .
Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile 'assets/hand_landmarker.task'
Get-FileHash -LiteralPath 'assets/hand_landmarker.task'
```

Si tu instalación carece de `py`, usa la ruta completa de Python 3.11 con `-m venv .venv`. Comprueba el hash del modelo en [assets/README.md](assets/README.md).

## Abrir con doble clic

En el Explorador de archivos, abre `Iniciar Filtro Sandevistan.cmd` desde la carpeta del proyecto. Pulsa **Iniciar cámara** o **Abrir video**. Elige el efecto, la intensidad, la duración (1 a 60 segundos) y la cantidad de siluetas (1 a 20). La duración y la cantidad se aplican al próximo cuadro. **Detener** libera la cámara y limpia la vista previa.

La pantalla de inicio muestra el tema Interferencia. Para usar una imagen local en otra instalación, guarda un PNG como `assets/filvistan-splash.png`. Cuando no hay una imagen en esa ubicación, Filvistan muestra su monograma.

Si tu instalación de Python carece de Tkinter, usa **Modificar** en el instalador oficial de Python y añade el componente Tcl/Tk.

## Ejecutar desde PowerShell

```powershell
.\.venv\Scripts\python.exe -m gesture_filters.app
```

Ejecuta el comando desde la raíz del repositorio.

Con la ventana enfocada, sitúa un índice en la esquina superior izquierda apuntando hacia arriba y su pulgar hacia la derecha. Coloca el otro índice en la esquina inferior derecha apuntando hacia abajo y su pulgar hacia la izquierda. Dobla los otros tres dedos de cada mano. Al reconocer las dos L aparece el marco con una cuadrícula tenue. Mantén las manos unos **350 ms** para activar el efecto. El cuadro queda fijo y el efecto dura **cinco segundos por defecto**, aunque retires las manos. Después queda el marco. Para volver a dibujarlo, usa **Redefinir cuadro** o la tecla **R** y suelta el gesto anterior. El marco crece un **25 %** en ancho y alto desde la vista previa, hasta el borde de la imagen.

| Tecla | Acción |
| --- | --- |
| `1` | Estelas Sandevistan |
| `2` | Escala de grises |
| `+` / `-` | Ajustar intensidad |
| `D` | Mostrar u ocultar los puntos de las manos |
| `R` | Redefinir el cuadro y borrar la estela |
| `Esc` | Cerrar la sesión y liberar la cámara |

La estela mantiene **cada silueta durante cinco segundos**, con un máximo simultáneo configurable. Al acabar el tiempo general se limpia la estela. Para ver todo el ciclo de las copias, elige una duración del efecto superior a cinco segundos. El verde se mezcla con el fondo original y conserva sus detalles. En la consola usa `--effect-seconds 8 --silhouettes 12` para ajustar ambos valores.

Cada silueta de Sandevistan reproduce hasta tres fotogramas de la cámara en una animación suave mientras permanece visible. Los contornos se mezclan con el fondo con una máscara de transición gradual y el desfase cromático se limita al interior de las figuras.

En la interfaz de Sandevistan, **Velocidad siluetas (×)** permite congelar la animación con 0× o acelerarla hasta 3×. **Suavidad bordes (%)** regula la transición del contorno de 0 a 100 %. Cada silueta conserva la posición de su primera captura y anima las poses dentro de esa región durante el tiempo que permanece visible.



Si decides usar otra cámara, indica `--camera 1`. Si DirectShow falla con una cámara habilitada, prueba `--backend msmf` y cierra cualquier app que esté usando el dispositivo. El programa procesa las imágenes localmente en memoria y no graba ni transmite el video. El indicador `--gesture-log` guarda un CSV de tiempos y coordenadas solo cuando se solicita.

## Pruebas manuales con cámara

Ejecuta estos comandos únicamente cuando decidas habilitar y usar tu cámara. Las pruebas piden ambas manos en pantalla.

1. **Viabilidad y detección.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.probe`. Muestra las dos manos, enfoca la ventana y pulsa **Espacio**. Mantén ambas visibles durante los 60 segundos. Guarda el resumen con resolución, FPS y cantidad de fotogramas con dos manos.
2. **Captura durante dos minutos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --viewer-only --seconds 120 --profile`. Comprueba que la ventana no se bloquee, que el video aparezca espejado y que puedas volver a abrir la cámara después del cierre. Prueba también una salida con **Esc**.
3. **Gesto y efectos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --debug`. Prueba primero con buena luz y luego con iluminación moderada, manos cruzadas y oclusiones breves. Cuenta por separado 20 intentos de detección de dos manos, 20 activaciones intencionales y 20 gestos diferentes. Las metas son al menos 18/20 detecciones y activaciones, y como máximo 1/20 activaciones accidentales. Prueba los dos efectos, una selección amplia, retirar las manos durante la cuenta y redefinir el cuadro con R.
4. **Rendimiento durante diez minutos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --seconds 600 --profile`. Activa y desactiva el efecto repetidamente. Conserva el resumen de FPS y p95 y comprueba que el consumo de memoria se estabilice en el Administrador de tareas. Las metas son al menos 20 FPS y un p95 de procesamiento de 50 ms o menos.

Para medir el bloqueo, añade --gesture-log "$env:TEMP\sandevistan-gesto.csv" y comprueba que las cuatro coordenadas se mantengan fijas durante todo el tramo activo. Mide el tiempo desde el primer fotograma activo hasta el primer estado fijado. Usa un archivo nuevo para cada sesión.

## Pruebas y demostración sin cámara

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m gesture_filters.app --video 'C:\ruta\video.mp4' --headless --profile
.\.venv\Scripts\python.exe scripts/demo.py "$env:TEMP\sandevistan-demo.gif"
```

Consulta [la validación por fase](docs/validation.md) y [las decisiones técnicas](docs/decisions.md).

## Cyberpsychosis

Elige Cyberpsychosis y selecciona la paleta Neón o Roja. Usa el mismo cuadro fijo, intensidad y temporizador. En consola, usa --effect cyberpsychosis --palette roja, o las teclas 3 y P para elegir el filtro y alternar paleta.

En Cyberpsychosis, los controles Pares de ojos, Velocidad e Intensidad de contornos permiten ajustar el resultado en tiempo real.

- **Estela ocular (s)** permite elegir entre 0,25 y 5 segundos (0,6 s al iniciar).
- **Desplazamiento (%)** permite ajustar la separación y el movimiento de los ecos entre 0 y 150 % (100 % al iniciar).

Los cambios son inmediatos mientras el efecto sigue activo y se detecta el rostro. Los ecos se desvanecen gradualmente y conservan la textura del ojo capturada por la cámara.
