# Modelo de manos

Se utiliza **MediaPipe Hand Landmarker (Full)**, versión 1 con pesos FP16. El archivo `hand_landmarker.task` contiene un detector de palmas y un modelo de 21 puntos por mano.

- [Descarga oficial de Google](https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task)
- [Tarjeta del modelo enlazada por Google](https://huggingface.co/litert-community/MediaPipe-HandLandmarker-Full), con licencia Apache 2.0 y SHA-256 del archivo
- SHA-256 `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1`

El binario se descarga al preparar el entorno y se excluye de Git.

La imagen de inicio local se busca en `assets/filvistan-splash.png`. Ese archivo se excluye de Git.
