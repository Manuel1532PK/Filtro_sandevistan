# Filtro Sandevistan

Aplicación local de escritorio. Forma un rectángulo con las puntas de los índices para aplicar estelas temporales o escala de grises dentro de la región. En modo normal se conservan los píxeles de fuera del rectángulo.

## Instalación en Windows x64

Si ya tienes el entorno `.venv` en esta carpeta, puedes ir a **Ejecutar**. Para una instalación nueva, usa Python 3.11 con el componente Tcl/Tk incluido. Abre una consola en la raíz del repositorio para la instalación inicial:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-windows.txt
.\.venv\Scripts\python.exe -m pip install --no-deps --editable .
Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile 'assets/hand_landmarker.task'
Get-FileHash -LiteralPath 'assets/hand_landmarker.task'
```

Si tu instalación carece de `py`, usa la ruta completa de Python 3.11 con `-m venv .venv`. Comprueba el hash del modelo en [assets/README.md](assets/README.md).

## Abrir con doble clic

En el Explorador de archivos, abre `Iniciar Filtro Sandevistan.cmd` desde la carpeta del proyecto. Pulsa **Iniciar cámara** o **Abrir video**. Selecciona el efecto, la intensidad o la duración desde la ventana. **Detener** libera la cámara y limpia la vista previa.

Si tu instalación de Python carece de Tkinter, usa **Modificar** en el instalador oficial de Python y añade el componente Tcl/Tk.

## Ejecutar desde PowerShell

```powershell
Set-Location -LiteralPath 'C:\Users\major\OneDrive\Documentos\manuel\GIT\Filtro_Sandevistan'
.\.venv\Scripts\python.exe -m gesture_filters.app
```

El primer comando sitúa la consola en la carpeta del proyecto de este PC. En otra instalación, abre la consola en la raíz del repositorio.

Con la ventana enfocada, sitúa un índice en la esquina superior izquierda apuntando hacia arriba y su pulgar hacia la derecha. Coloca el otro índice en la esquina inferior derecha apuntando hacia abajo y su pulgar hacia la izquierda. Dobla los otros tres dedos de cada mano. Al reconocer las dos L aparece el marco con una cuadrícula tenue. Mantén las manos unos **350 ms** para activar el efecto. Después puedes moverlas para ajustar la selección y soltar el gesto para cerrarla. El tamaño mínimo inicial es **80 × 80 px** a 640 × 480.

| Tecla | Acción |
| --- | --- |
| `1` | Estelas Sandevistan |
| `2` | Escala de grises |
| `+` / `-` | Ajustar intensidad |
| `D` | Mostrar u ocultar los puntos de las manos |
| `Esc` | Cerrar la sesión y liberar la cámara |

La estela usa hasta **850 ms** de historial y hasta **8 copias** de las posiciones anteriores. Ajusta la duración con `--trail-ms 700` hasta `--trail-ms 1000`. La barra de título muestra los FPS, el efecto y el estado de la región. Para cambiar los parámetros iniciales usa `--help`. Por ejemplo, `--effect gris --intensity 0.7 --feather 0` inicia con escala de grises y borde sin transición. Puedes probar un tamaño de detección menor con `--tracking-size 480` manteniendo la resolución de salida.

Si decides usar otra cámara, indica `--camera 1`. Si DirectShow falla con una cámara habilitada, prueba `--backend msmf` y cierra cualquier app que esté usando el dispositivo. El programa procesa las imágenes localmente en memoria y no graba ni transmite el video. El indicador `--gesture-log` guarda un CSV de tiempos y coordenadas solo cuando se solicita.

## Pruebas manuales con cámara

Ejecuta estos comandos únicamente cuando decidas habilitar y usar tu cámara. Las pruebas piden ambas manos en pantalla.

1. **Viabilidad y detección.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.probe`. Muestra las dos manos, enfoca la ventana y pulsa **Espacio**. Mantén ambas visibles durante los 60 segundos. Guarda el resumen con resolución, FPS y cantidad de fotogramas con dos manos.
2. **Captura durante dos minutos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --viewer-only --seconds 120 --profile`. Comprueba que la ventana no se bloquee, que el video aparezca espejado y que puedas volver a abrir la cámara después del cierre. Prueba también una salida con **Esc**.
3. **Gesto y efectos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --debug`. Prueba primero con buena luz y luego con iluminación moderada, manos cruzadas y oclusiones breves. Cuenta por separado 20 intentos de detección de dos manos, 20 activaciones intencionales y 20 gestos diferentes. Las metas son al menos 18/20 detecciones y activaciones, y como máximo 1/20 activaciones accidentales. Prueba los dos efectos, los bordes del cuadro, cambios de tamaño y una pérdida breve del gesto.
4. **Rendimiento durante diez minutos.** Ejecuta `.\.venv\Scripts\python.exe -m gesture_filters.app --seconds 600 --profile`. Activa y desactiva el efecto repetidamente. Conserva el resumen de FPS y p95 y comprueba que el consumo de memoria se estabilice en el Administrador de tareas. Las metas son al menos 20 FPS y un p95 de procesamiento de 50 ms o menos.

Para medir fluctuación y desactivación, añade `--gesture-log "$env:TEMP\sandevistan-gesto.csv"` a la prueba 3. Usa un nombre de archivo nuevo en cada sesión. Con ambas manos quietas, calcula la desviación estándar de cada coordenada durante un tramo `activo` (meta ≤10 px). Para medir la desactivación toma la diferencia de `t_ms` entre el primer estado `perdido` y el siguiente `inactivo` al retirar las manos (meta <500 ms).

## Pruebas y demostración sin cámara

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m gesture_filters.app --video 'C:\ruta\video.mp4' --headless --profile
.\.venv\Scripts\python.exe scripts/demo.py "$env:TEMP\sandevistan-demo.gif"
```

Consulta [la validación por fase](docs/validation.md) y [las decisiones técnicas](docs/decisions.md).
