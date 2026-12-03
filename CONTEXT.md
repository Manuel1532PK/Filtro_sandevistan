# Contexto de trabajo — Filtro Sandevistan

**Actualizado el 3 de diciembre de 2026.**

El usuario probó el MVP con su webcam y reportó que funciona bien. La base del código está en `fase-7-entrega`, commit `9ac426f`. El [plan de desarrollo](plan.md) conserva las fases iniciales y agrega las fases 8 a 10 para la siguiente iteración. Las métricas de la prueba del usuario quedan pendientes de registro.

## Próxima tarea

Implementar primero la fase 8 del plan. Con dos L invertidas, las puntas de los índices forman las esquinas de un marco rectangular, como una selección por arrastre. Mostrar la cuadrícula tenue desde que el gesto es válido y el efecto cuando se confirma. El marco se dibuja dentro del rectángulo y debe verse sin activar la depuración. La palabra «cuadrado» se interpreta inicialmente como el marco de selección del escritorio, con ancho y alto libres.

La fase 9 amplía la memoria visual de la estela. La captura adjunta en la conversación muestra una figura nítida al frente y varias copias de poses pasadas, de tonos cálidos cerca de la figura y violetas, azules y cian hacia el extremo. Usar esa progresión, la separación de las copias y su pérdida de opacidad como criterio visual.

## Datos para retomar

- `src/gesture_filters/gestures.py` reconoce la orientación de las L. `roi.py` suaviza las esquinas y decide cuándo hay una región activa. `app.py` controla la vista y dibuja el contorno actual en depuración.
- `src/gesture_filters/config.py` fija 350 ms de confirmación y 250 ms de tolerancia al perder el gesto. Son tiempos de interacción. En `effects/sandevistan.py` las muestras llegan hasta 210 ms y en `effects/engine.py` el historial admite hasta 12 fotogramas.
- La propuesta de la siguiente iteración es una ventana de estela de 850 ms y 6 a 8 copias visibles cuando haya muestras suficientes. Los valores se ajustarán con la comparación visual y las mediciones.
- El procesado es local. Mantener el exterior de la selección idéntico al fotograma original y limitar la memoria del historial. Para la comprobación automática, usar datos sintéticos o un video local autorizado. El usuario realiza las pruebas de cámara.
- Desde la raíz, lanzar las pruebas con `.\.venv\Scripts\python.exe -m pytest`. El [README](README.md) contiene los comandos manuales y [docs/validation.md](docs/validation.md) describe la evidencia acumulada.
