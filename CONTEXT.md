# Contexto de trabajo — Filtro Sandevistan

Actualizado el 3 de diciembre de 2026.

El usuario confirmó que el MVP original funcionó con su webcam. Esa versión está en el commit `9ac426f`. El [plan](plan.md) documenta la siguiente iteración en las fases 8 a 10. La interfaz y las estelas nuevas ya están implementadas. La prueba con cámara de esta iteración queda pendiente.

## Qué probar primero

En una consola abierta en la raíz del repositorio:

```powershell
.\.venv\Scripts\python.exe -m gesture_filters.app --profile
```

Forma dos L invertidas y mueve cualquiera de los índices. El marco y la cuadrícula deben seguir la selección en modo normal. Mantén el gesto 350 ms para activar el efecto, mueve un brazo o una figura dentro del marco y cruza un borde de la selección. Suelta el gesto para comprobar que el efecto y el marco desaparecen. Variar `--trail-ms 700` o `--trail-ms 1000` permite comparar el alcance. La tecla `D` muestra los puntos de las manos.

## Dónde continuar

- `roi.py` diferencia la selección que se muestra de la región confirmada que puede recibir el efecto. `selection.py` dibuja la cuadrícula después de la composición y dentro del recorte.
- `effects/engine.py` toma muestras originales como máximo 15 veces por segundo, elimina las que exceden la ventana temporal y limita el historial a 18. `effects/sandevistan.py` busca hasta 8 muestras por su marca de tiempo y aplica opacidad y color según su antigüedad.
- El fondo se estima a partir de tres vistas de la región. Los bordes de la figura o los objetos del fondo en movimiento pueden crear contornos adicionales. Si son notorios con la cámara, compara la máscara actual con segmentación de primer plano usando la misma toma y registra el costo de rendimiento.
- La referencia visual adjunta muestra una figura presente nítida y una secuencia de poses pasadas, con tonos cálidos, magenta, azul y cian. Usa esos rasgos para evaluar el parecido con el usuario.
- El [README](README.md) contiene los comandos de instalación y pruebas. Registra FPS, p95, memoria y observaciones del gesto en [docs/validation.md](docs/validation.md). Ejecuta la suite con `.\.venv\Scripts\python.exe -m pytest`.
