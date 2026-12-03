# Filtro Sandevistan

Proyecto de escritorio para aplicar un efecto visual temporal dentro de un rectángulo delimitado con las manos. La fase 0 prepara el entorno y comprueba que OpenCV pueda capturar la cámara y MediaPipe pueda detectar dos manos. El [plan](plan.md) describe las fases de gestos y filtros.

## Instalación en Windows x64

Desde la raíz del repositorio, con Python 3.11 instalado:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --require-hashes -r requirements-windows.txt
.\.venv\Scripts\python.exe -m pip install --no-deps --editable .
Invoke-WebRequest -Uri 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task' -OutFile 'assets/hand_landmarker.task'
Get-FileHash -LiteralPath 'assets/hand_landmarker.task'
```

Si tu instalación no incluye el lanzador `py`, crea el entorno con la ruta completa de `python.exe` de Python 3.11 y los mismos argumentos `-m venv .venv`.

Comprueba que el hash del modelo coincida con el publicado en [assets/README.md](assets/README.md).

## Prueba de viabilidad

```powershell
.\.venv\Scripts\python.exe -m gesture_filters.probe
```

Con ambas manos visibles, enfoca la ventana y pulsa **Espacio** para medir durante 60 segundos. La consola informa la resolución real, los FPS y cuántos fotogramas tuvieron dos manos detectadas. **Esc** cancela. Para aprobar esta fase, conserva el resumen de los 60 segundos y comprueba que detectó dos manos durante toda la medición.

Si Windows indica que la webcam está deshabilitada, habilítala en el Administrador de dispositivos. Si otro programa la está usando, ciérralo antes de ejecutar la prueba. Para otra cámara usa `--camera 1` y para probar Media Foundation usa `--backend msmf`.

Todas las imágenes se procesan localmente en RAM. La aplicación no graba ni transmite la imagen de la cámara.

### Comprobaciones sin webcam

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m gesture_filters.probe --image 'C:\ruta\dos-manos.jpg'
```

La opción `--image` informa cuántas manos y puntos por mano detectó en un archivo local. El [registro de validación](docs/validation.md) documenta los resultados de esta fase.
