# Contexto de trabajo — Filtro Sandevistan

Actualizado el 4 de diciembre de 2026.

La base implementada está en el commit `d3d2c4d`. El usuario indicó que le gusta la selección con cuadrícula y pidió que se quede fija, que admita gestos menos exactos y que cubra un área mayor. También pidió un fondo verde dentro del cuadro y una estela de 20 fotogramas históricos. Las fases 11 a 13 del [plan](plan.md) detallan los cambios.

La ventana de escritorio se abre con el lanzador `Iniciar Filtro Sandevistan.cmd`. La ventana y la consola comparten el procesamiento de vídeo en `src/gesture_filters/pipeline.py`.

## Próxima tarea

Implementar la fase 11. Mostrar la cuadrícula durante la vista previa y fijar la región al confirmar las dos L. El cuadro permanece al soltar las manos. La tecla `R` y el aumento inicial de 25 % son propuestas para validar. Se conserva la forma rectangular del marco actual, con ancho y alto libres. Después, implementar el fondo verde y las 20 siluetas históricas de la fase 12.

La imagen adjunta muestra un fondo verde luminoso que se acerca al turquesa y una figura actual nítida delante de muchas poses anteriores. Las copias pasan de tonos cálidos a violeta, azul y cian. Estos rasgos orientan la comparación visual.

## Datos para retomar

- `src/gesture_filters/gestures.py` comprueba la geometría de las L. `config.py` define el tamaño mínimo y los tiempos de activación y pérdida. `roi.py` gestiona la vista previa y la región activa. `selection.py` dibuja el marco dentro del cuadro.
- `src/gesture_filters/effects/sandevistan.py` compone hasta ocho copias con una ventana inicial de 850 ms. `effects/engine.py` limita el historial a 18 entradas y a 15 muestras por segundo. La fase 12 requiere cambiar ese muestreo y evaluar una máscara de figura que funcione en reposo.
- La base pasó 18 pruebas automatizadas. El perfil sintético anterior registró 33,39 FPS y 38,92 ms p95 a 640 × 480. Usar esas mediciones como referencia y registrar las nuevas en [docs/validation.md](docs/validation.md).
- El procesamiento es local. El usuario realiza las pruebas con la cámara. Las pruebas automáticas usan fotogramas y puntos sintéticos. Los comandos están en el [README](README.md).
