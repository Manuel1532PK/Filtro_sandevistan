# Validación de la fase 0

**Fecha:** 3 de diciembre de 2026

**Versión:** `0.1.0.dev0`, rama `fase-0-viabilidad`

**Estado:** bloqueada para aprobación por la webcam deshabilitada.

| Componente | Entorno |
| --- | --- |
| Sistema operativo | Windows 11 Home Single Language x64, compilación 26300 |
| Procesador | Intel Core 7 240H |
| Gráficos | Intel Graphics y NVIDIA GeForce RTX 5060 Laptop GPU |
| Python | 3.11.9 x64, entorno virtual local con el instalador firmado de Python Software Foundation |
| Dependencias directas | MediaPipe 0.10.21, OpenCV 4.11.0.86, NumPy 1.26.4 y pytest 8.4.2 |
| Modelo | Hand Landmarker Full FP16 v1, SHA-256 verificado frente a la tarjeta del modelo |
| Resolución y FPS solicitados | 640×480 a 30 FPS |
| Resolución y FPS reales | Sin medir, la cámara no entregó fotogramas |

## Resultados

| Prueba | Resultado observado |
| --- | --- |
| Consistencia del entorno | `pip check` informó que todas las dependencias son compatibles. |
| Pruebas automatizadas | 2 aprobadas. Carga del modelo con imagen vacía y liberación de una captura que no abre. |
| Inferencia sin cámara | 2 manos de 21 puntos cada una en la imagen de muestra de MediaPipe (720×382). |
| Captura física | La webcam ASUS FHD aparece como `CM_PROB_DISABLED`. OpenCV devolvió un error de apertura con DirectShow y Media Foundation. |
| Habilitación del dispositivo | Windows devolvió «Acceso denegado» desde la sesión sin privilegios de administrador. |
| Detección en vivo durante 60 segundos | Pendiente de habilitar la webcam y ejecutar la prueba con ambas manos visibles. |

La muestra positiva se descargó de [los recursos de prueba de MediaPipe](https://storage.googleapis.com/mediapipe-assets/right_hands.jpg). SHA-256 `4b5134daa4cb60465535239535f9f74c2842aba3aa5fd30bf04ef5678f93d87f`. La prueba sobre una imagen confirma la inferencia y el número de puntos.

## Aprobación pendiente

Ejecutar el diagnóstico del [README](../README.md) con la webcam habilitada. Registrar resolución real, FPS, fotogramas con dos manos y fallos de lectura. Aprobar la fase cuando se completen los 60 segundos de captura y detección continua de dos manos.
