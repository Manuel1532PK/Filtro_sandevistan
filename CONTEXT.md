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
