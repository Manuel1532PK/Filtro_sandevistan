# Contexto de trabajo — Filtro Sandevistan

Actualizado el 4 de diciembre de 2026.

La aplicación se abre con `Iniciar Filtro Sandevistan.cmd` o con el acceso directo existente. La ventana y la consola comparten el procesamiento en `src/gesture_filters/pipeline.py`.

## Cómo funciona ahora

1. Al reconocer dos L invertidas aparece una cuadrícula. El marco amplía su ancho y su alto un 25 %, dentro de los límites de la imagen.
2. Al confirmar el gesto, se fijan las cuatro coordenadas. El efecto dura cinco segundos y se desvanece al final, aunque se retiren las manos. La estela usa otra ventana, de 1.200 ms por defecto, para mezclar hasta 20 fotogramas anteriores.
3. La figura actual aparece nítida sobre un degradado verde a turquesa. Las poses anteriores conservan su forma con una progresión de tonos cálidos, magenta, azul y cian.
4. Al terminar el efecto, el marco sigue fijo. El botón **Redefinir cuadro** o la tecla **R** libera la selección y borra el historial. Si aún se mantiene el gesto anterior, hay que soltarlo antes de definir otro.

## Dónde continuar

- `roi.py` almacena las coordenadas bloqueadas y la hora de fin. `gestures.py` admite mayor inclinación y flexión en ambas manos sin quitar la comprobación de esquinas opuestas.
- `segmentation.py` usa la máscara local de figura de MediaPipe. `effects/green.py` guarda muestras recortadas con máscara y compone una estela por marcas de tiempo.
- El [plan](plan.md) recoge la ejecución de las fases 11 a 13. El [README](README.md) explica el uso y [docs/validation.md](docs/validation.md) distingue el perfil local de la validación física pendiente.
- Probar en webcam la tasa de activaciones accidentales, la constancia del marco, las oclusiones de la persona y el seguimiento con fondo ocupado. El usuario realiza las pruebas físicas.
