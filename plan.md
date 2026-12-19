# Plan de desarrollo — Filtros gestuales en tiempo real

Para continuar, consulta el [plan del filtro Cyberpsychosis](#12-nuevo-filtro--cyberpsychosis) y el [contexto de trabajo](CONTEXT.md).

## 1. Visión y alcance

Crear una aplicación de escritorio que capture la cámara del PC, detecte las manos y permita delimitar una región rectangular mediante los dedos. Dentro de esa región se aplicará un efecto visual inspirado en el Sandevistan de Cyberpunk 2077: estelas temporales, separación cromática y sensación de movimiento acelerado. Fuera de la región, la imagen permanecerá intacta.

El objetivo del MVP es demostrar que la interacción gestual y el procesamiento visual funcionan juntos en tiempo real. No se pretende reproducir exactamente el efecto comercial ni alterar físicamente el tiempo.

### Decisiones iniciales propuestas
- Python 3.11, OpenCV, NumPy y MediaPipe Hand Landmarker, sujeto a una prueba de compatibilidad en el PC objetivo.
- Aplicación local, sin servidor, cuentas ni almacenamiento de video por defecto.
- Dos manos: índice y pulgar de cada mano formando una L; las puntas de los índices representan esquinas opuestas. La geometría de ambas L sirve para validar la intención. Rectángulo alineado con los ejes en el MVP; cuadrado estricto como opción posterior.
- Activación tras mantener el gesto estable durante 350 ms; región dinámica mientras se mantiene el gesto; desactivación al perderlo durante 250 ms. Valores iniciales configurables.
- Cámara espejada para interacción natural; detección, coordenadas y composición deben compartir el mismo sistema de referencia.
- Resolución inicial 640×480, objetivo de 30 FPS; mínimo provisional de 20 FPS en el PC de prueba.

## 2. Arquitectura propuesta

```text
Cámara → Frame espejado → Detector de manos → Reconocedor de gesto
                │                                │
                │                         Controlador de ROI
                ↓                                ↓
         Historial de frames → Motor de efectos → Compositor → Pantalla
```

ROI significa región de interés. El detector entrega landmarks; el reconocedor decide si existe un gesto válido; el controlador estabiliza la región; el motor transforma imágenes; el compositor garantiza que los píxeles externos no cambien. Ningún filtro debe depender directamente de MediaPipe.

```text
project/
├── README.md
├── plan.md
├── pyproject.toml
├── assets/                 # Modelo de manos y documentación de procedencia
├── src/gesture_filters/
│   ├── app.py
│   ├── config.py
│   ├── camera.py
│   ├── tracking.py
│   ├── gestures.py
│   ├── roi.py
│   ├── compositor.py
│   ├── metrics.py
│   └── effects/
│       ├── base.py
│       ├── registry.py
│       └── sandevistan.py
├── tests/
└── docs/
    ├── decisions.md
    └── validation.md
```

Contrato sugerido: `Effect.apply(frame, history, roi, timestamp) -> ndarray` devuelve una región procesada con dimensiones idénticas a la ROI. `reset()` limpia el estado temporal. El compositor es el único responsable de insertar la región procesada en una copia del frame original. El historial contiene frames originales, nunca resultados ya filtrados.

## 3. Fases de implementación

### Fase 0 — Viabilidad técnica y entorno
- [ ] Crear repositorio Git y entorno virtual; comprobar cámara, permisos y versiones de dependencias.
- [ ] Instalar OpenCV, NumPy, MediaPipe y pytest; fijar las versiones que funcionen realmente.
- [ ] Obtener el modelo Hand Landmarker compatible y documentar su origen y licencia.
- [ ] Ejecutar una prueba mínima de cámara y detección de dos manos.
- [ ] Registrar SO, CPU, GPU, resolución y FPS base en `docs/validation.md`.

**Entregable:** entorno reproducible y prueba de viabilidad.
**Puerta de salida:** cámara operativa y detección de dos manos durante 60 segundos sin fallos. Si falla, resolver compatibilidad antes de avanzar; no asumir que las dependencias funcionan.

### Fase 1 — Captura y visualización
- [ ] Implementar apertura, lectura, espejo y cierre seguro de cámara.
- [ ] Manejar cámara ocupada, desconectada o sin permisos; mostrar error comprensible.
- [ ] Mostrar FPS y permitir salida con Esc.
- [ ] Usar reloj monotónico para medir tiempos; evitar colas de frames sin límite.

**Entregable:** visor de cámara estable sin filtros.
**Puerta de salida:** 2 minutos de captura sin bloqueo; cierre libera la cámara; registrar FPS real y errores.

### Fase 2 — Seguimiento de manos
- [ ] Configurar detección de hasta dos manos mediante Hand Landmarker.
- [ ] Convertir landmarks normalizados a píxeles y limitar coordenadas a la imagen.
- [ ] Dibujar landmarks únicamente en modo depuración.
- [ ] Validar manos cruzadas, iluminación moderada, oclusiones y pérdida de seguimiento.
- [ ] Mantener timestamps crecientes y evitar depender del orden de detección de las manos.

**Entregable:** módulo de seguimiento independiente.
**Puerta de salida:** en 20 intentos controlados, detectar ambas manos en al menos 18; documentar distancia e iluminación de prueba. No confundir detección de manos con reconocimiento de gesto.

### Fase 3 — Gesto y región de interés
- [ ] Detectar L mediante ángulos de índice/pulgar y flexión de los otros dedos; normalizar umbrales por tamaño de mano.
- [ ] Verificar que las L sean compatibles con esquinas opuestas del rectángulo; rechazar gestos ambiguos.
- [ ] Calcular `x_min`, `y_min`, `x_max`, `y_max` a partir de las puntas de los índices; limitar al frame.
- [ ] Rechazar regiones degeneradas o menores de 80×80 px a resolución inicial.
- [ ] Suavizar coordenadas mediante EMA; comenzar con alpha=0.35 y ajustar experimentalmente.
- [ ] Implementar estados IDLE → CANDIDATE → ACTIVE → LOST → IDLE; recuperar ACTIVE si el gesto reaparece antes del plazo de pérdida.
- [ ] Mostrar contorno de ROI en modo depuración; no incorporarlo al frame usado para el historial.

**Entregable:** selección gestual estable sin efecto complejo.
**Puerta de salida:** al menos 18/20 activaciones intencionales; máximo 1/20 activaciones accidentales con gestos distintos; desactivación en menos de 500 ms desde la pérdida del gesto. Medir fluctuación de esquinas con manos quietas (meta inicial ≤10 px de desviación estándar).

### Fase 4 — Composición y filtro de prueba
- [ ] Implementar interfaz de efectos y registro por identificador.
- [ ] Crear filtro de prueba en escala de grises o inversión de color.
- [ ] Aplicarlo exclusivamente dentro de la ROI.
- [ ] Validar ROI cerca de bordes, movimiento rápido y dimensiones cambiantes.
- [ ] Añadir transición suave opcional en el borde, siempre hacia el interior de la región.

**Entregable:** primer filtro funcional controlado por gestos.
**Puerta de salida:** pruebas automatizadas confirman igualdad exacta de píxeles fuera de la ROI (antes de overlays de depuración), dimensiones correctas y ausencia de efecto cuando no hay gesto.

### Fase 5 — Efecto Sandevistan
- [ ] Crear buffer circular de frames originales con timestamps (inicio: máximo 12 frames).
- [ ] Implementar estelas temporales combinando la imagen actual con muestras de aproximadamente 70, 140 y 210 ms de antigüedad; elegir por timestamp, no por número fijo de frames.
- [ ] Empezar con pesos 0.65, 0.20, 0.10 y 0.05; renormalizar cuando falten muestras.
- [ ] Añadir tintes cian/verde y separación RGB leve (2–4 px) como parámetros configurables; limitar desplazamientos a la región.
- [ ] Probar realce de movimiento mediante diferencia entre frames; evitar parpadeos intensos.
- [ ] Recortar todos los frames históricos con la ROI actual para evitar incompatibilidad al mover o redimensionar el rectángulo.
- [ ] Limpiar historial/estado al desactivar, cambiar resolución o cambiar efecto; iniciar sin estelas hasta disponer de muestras.
- [ ] Comparar visualmente con una referencia elegida por el usuario; ajustar intensidad sin copiar recursos del juego.

**Entregable:** efecto temporal localizado con parámetros ajustables.
**Puerta de salida:** estelas visibles durante movimiento, imagen estable en reposo, ningún píxel externo modificado, sin residuos al desactivar. Validar también con historial vacío y cámara a FPS variable.

**Limitación:** mezclar frames genera imágenes fantasma, no una separación perfecta de personas y fondo. Si el objetivo artístico exige siluetas independientes o fondo congelado, evaluar segmentación y flujo óptico después del MVP.

### Fase 6 — Rendimiento y robustez
- [ ] Medir tiempo por captura, detección, gesto, efecto y composición; registrar FPS y percentil 95 del tiempo de procesamiento.
- [ ] Ejecutar prueba continua de 10 minutos con activaciones repetidas.
- [ ] Si hay lentitud, reducir resolución de detección, limitar historial y reutilizar buffers antes de añadir concurrencia o GPU.
- [ ] Si se requiere procesamiento asíncrono, usar una cola acotada de último frame y descartar frames obsoletos.
- [ ] Verificar memoria estable, recuperación ante pérdida de manos y cierre seguro.

**Entregable:** informe de rendimiento y ajustes medidos.
**Puerta de salida:** promedio ≥20 FPS, objetivo 30 FPS, sin bloqueos ni crecimiento sostenido de memoria; p95 de procesamiento ≤50 ms como meta inicial. El tiempo de procesamiento no equivale a latencia cámara-pantalla: medir esta última externamente si es necesaria.

### Fase 7 — Interfaz, entrega y extensibilidad
- [ ] Añadir controles de intensidad, selector de efectos y modo depuración.
- [ ] Mantener interfaz sencilla con OpenCV inicialmente; evaluar PySide6 solo si se necesita una GUI más completa.
- [ ] Crear un segundo filtro simple para demostrar que el registro admite extensiones sin modificar el detector ni el controlador de gestos.
- [ ] Documentar instalación, ejecución, controles, solución de errores y privacidad.
- [ ] Preparar demostración y etiquetar versión `v0.1.0` tras aprobar pruebas.

**Entregable:** MVP reproducible y extensible.
**Puerta de salida:** otra persona puede instalar y ejecutar el proyecto siguiendo el README; los dos efectos funcionan con el mismo gesto y compositor.

## 4. Estrategia de pruebas

| Prueba | Tipo | Resultado esperado |
|---|---|---|
| ROI invertida, fuera de límites o pequeña | Unitaria | Normalizar, limitar o rechazar según corresponda |
| Gesto válido, inválido y pérdida temporal | Unitaria con landmarks sintéticos | Transiciones correctas usando timestamps simulados |
| Suavizado de coordenadas | Unitaria | Reduce fluctuación sin salir del frame |
| Composición con ROI móvil | Unitaria con arrays NumPy | Exterior idéntico al original |
| Historial vacío, lleno y reiniciado | Unitaria | Sin excepciones; capacidad acotada |
| Estelas sobre objeto sintético móvil | Unitaria/integración | Rastro visible en posiciones históricas |
| Cámara y manos reales | Manual | Cumple puertas de salida de fases 1–3 |
| Ejecución continua | Rendimiento | Cumple fase 6 |

Usar `pytest` para lógica determinista. No depender de una cámara física para ejecutar pruebas unitarias. Las pruebas manuales deben registrar número de intentos, éxitos, condiciones y fallos. Los umbrales son metas propuestas, no resultados ya obtenidos.

## 5. Riesgos y mitigaciones

| Riesgo | Mitigación |
|---|---|
| MediaPipe incompatible con el entorno | Validar en fase 0 y fijar versiones |
| Activaciones involuntarias | Validación geométrica, permanencia e histéresis |
| ROI temblorosa | EMA y ajuste basado en mediciones |
| Estelas de fondo no deseadas | Máscara de movimiento; segmentación futura si hace falta |
| Bajo rendimiento | Perfilado antes de optimizar; resolución y buffers acotados |
| Efecto distinto de la referencia | Aprobar prototipo visual antes de añadir complejidad |
| Exposición de imágenes personales | Procesamiento local; grabación solo con consentimiento explícito |

## 6. Protocolo para desarrollar con un agente de programación

Ejecutar una fase por vez, en una rama de Git por fase. No solicitar la implementación completa de una sola vez. Antes de cada fase, revisar el estado del repositorio y las dependencias. Después de cada fase, ejecutar pruebas, revisar cambios y completar el registro de validación. No marcar tareas como completadas sin evidencia; no avanzar si falla una puerta de salida. No inventar métricas ni resultados de cámara: las verificaciones físicas requieren participación humana.

Prompt reutilizable:

```text
Actúa como ingeniero senior de visión por computador. Lee plan.md, README.md
 y docs/validation.md si existen. Implementa exclusivamente la fase N.
 Antes de modificar archivos, identifica dependencias, riesgos y criterios de aceptación.
 Mantén separación de responsabilidades y evita dependencias innecesarias.
 Ejecuta pruebas automatizadas disponibles y reporta resultados reales.
 Indica las pruebas manuales que debo ejecutar en mi PC.
 Actualiza el registro de validación con evidencia y limitaciones.
 No avances a la siguiente fase ni marques pruebas manuales como aprobadas
 sin mi confirmación. Presenta los archivos modificados y cambios pendientes.
```

Registro por fase: fecha, versión/commit, entorno, pruebas ejecutadas, resultados medidos, fallos, correcciones, evidencias y decisión (aprobada / bloqueada / pendiente de validación manual).

## 7. Definición de terminado del MVP

- [ ] Cámara local estable y cierre seguro.
- [ ] Gesto de dos manos delimita y actualiza la región.
- [ ] Sandevistan temporal visible únicamente dentro de la región.
- [ ] Desactivación limpia y sin residuos.
- [ ] Pruebas automatizadas aprobadas y validación manual documentada.
- [ ] Rendimiento medido y aceptado en el PC objetivo.
- [ ] Segundo filtro demuestra extensibilidad.
- [ ] README permite reproducir la instalación.

## 8. Evolución posterior (fuera del MVP)

Cuadrado estricto, bloqueo de ROI tras soltar el gesto, selección con una mano, rectángulos rotados, segmentación de personas, flujo óptico, congelación selectiva del fondo, filtros adicionales, cámara virtual para streaming y aceleración GPU. Priorizar según resultados del MVP, no implementarlos anticipadamente.


## 9. Siguiente iteración — Marco de selección y estelas más largas

**Punto de partida.** El usuario probó el MVP con su cámara y confirmó que funciona. La referencia técnica es el commit `9ac426f` de `fase-7-entrega`. El archivo [CONTEXT.md](CONTEXT.md) reúne el contexto para retomar el trabajo.

### Fase 8 — Selección visible con dos L invertidas

- [x] Usar las puntas de los dos índices como esquinas opuestas. Mostrar un marco de selección alineado con la pantalla que se expanda o se contraiga al mover cualquiera de las manos, como al arrastrar con el botón izquierdo. La forma inicial será rectangular, con ancho y alto independientes.
- [x] Mostrar el marco y una cuadrícula tenue como vista previa cuando las dos L sean válidas y tengan el tamaño mínimo. La confirmación del gesto habilita el efecto dentro de esa misma selección. El marco se muestra en la vista normal y la depuración sigue mostrando los puntos de las manos.
- [x] Mantener el seguimiento suave mientras se mueve la selección. Aceptar ambas diagonales y ambos órdenes de detección. Limitar el rectángulo al fotograma y permitir cubrir una zona amplia hasta sus bordes.
- [x] Conservar inicialmente los 350 ms configurables de confirmación. La vista previa debe aparecer al reconocer el gesto. La calibración de la confirmación y las activaciones accidentales se comprueba en la validación manual de la fase 10.
- [x] Dibujar el marco y la cuadrícula después de componer el efecto. Recortar el trazo y el patrón al interior para que los píxeles exteriores sean idénticos incluso con la selección visible en el modo normal.

**Aceptación.** El marco aparece sin pulsar `D`, sigue a ambos índices y funciona al expandirlo o reducirlo cerca de los bordes. Antes de confirmar aparece solo la selección. Tras confirmar aparece el efecto dentro del marco. Al perder el gesto de forma sostenida desaparecen la selección y el efecto, y una nueva activación arranca con historial limpio.

### Fase 9 — Estelas de siluetas con mayor alcance temporal

- [x] Separar el tiempo de confirmación del gesto de la duración de la estela. Las muestras actuales corresponden a 70, 140 y 210 ms. Prototipar una ventana de **850 ms**, ajustable inicialmente entre **700 y 1.000 ms**, con **6 a 8 copias anteriores** cuando haya historial suficiente. El efecto se actualiza por todo el tiempo que se mantiene el gesto.
- [x] Aplicar la referencia visual adjunta en esta conversación. La figura actual se ve nítida al frente. Las copias conservan poses reconocibles en posiciones pasadas y pierden opacidad con la antigüedad. Probar una progresión de tonos cálidos a magenta, azul y cian a lo largo de la estela.
- [x] Componer las copias de la más antigua a la más reciente, recortarlas al marco actual y dar prioridad a la figura presente. Emparejar las muestras por marca de tiempo para que los cambios de FPS mantengan el alcance temporal.
- [x] Evaluar primero máscaras suaves de movimiento por muestra. Si se duplica demasiado fondo o se pierde la forma de la figura, comparar con una máscara de primer plano o segmentación ligera. Probar un fondo estático y otro con movimiento antes de elegir.
- [x] Mantener un historial acotado por tiempo y por cantidad de muestras, con un intervalo mínimo de almacenamiento. Empezar por un intervalo de **60 a 90 ms**, medir memoria y verificar cobertura a FPS variables. Limpiar las muestras al desactivar el efecto, cambiar de efecto o cambiar de resolución.

**Aceptación.** Una figura en movimiento deja varias siluetas separables durante más tiempo que el efecto actual. La figura presente conserva claridad, el fondo quieto permanece estable y el exterior del marco coincide píxel por píxel con la imagen original. Al inicio la estela crece conforme llegan muestras y tras la desactivación desaparece por completo.

### Fase 10 — Comparación visual y rendimiento

- [x] Preparar una comparación del efecto actual y el nuevo con el mismo video local autorizado o la misma escena sintética. Incluir movimientos lentos y rápidos, cambios de dirección, una figura quieta y un movimiento que cruce el borde del marco.
- [x] Automatizar la prueba del marco y la cuadrícula cerca de los bordes, la igualdad exterior, la selección de muestras a FPS variables y el reinicio del historial. Conservar el caso de activación breve y pérdida del gesto.
- [x] Registrar el aspecto de las siluetas, el alcance medido, los FPS, el p95 y la memoria en la prueba sintética.
- [ ] Registrar activaciones accidentales y comprobar el mínimo de 20 FPS y el p95 de 50 ms a 640 × 480 con la cámara real y el efecto activo.
- [ ] Pedir al usuario que valide el gesto, el aspecto y el rendimiento en su cámara. Registrar resultados medidos y ajustes en [docs/validation.md](docs/validation.md).


## 10. Siguiente iteración — Cuadro fijo y estela de 20 siluetas

La base es el commit `d3d2c4d`. El usuario quiere conservar la selección visible y mejorar su estabilidad, su tamaño y la apariencia del efecto. La [referencia visual descrita en el contexto](CONTEXT.md) guía el fondo verde y la densidad de las estelas.

### Fase 11 — Cuadro fijo, gesto tolerante y selección más grande

- [x] Mostrar la cuadrícula como vista previa al reconocer las dos L. Al confirmar el gesto, fijar el cuadro en sus últimas coordenadas suavizadas. Mantenerlo en la misma posición al mover o retirar las manos.
- [x] Añadir una acción explícita de reinicio. Usar la tecla `R` para limpiar el cuadro y su historial. Antes de aceptar otro cuadro, esperar a que se suelte el gesto anterior. Mantener `Esc` para salir.
- [x] Ampliar la tolerancia al ángulo y la inclinación de los dedos, y admitir flexiones naturales del índice y del pulgar. Probar ambas diagonales y distintos tamaños de mano. Mantener la comprobación de dos manos y de esquinas opuestas para evitar bloqueos por gestos parecidos.
- [x] Aumentar la cobertura con un margen alrededor de las esquinas, aplicándolo desde la vista previa. Aplicar **25 % más de ancho y alto**, centrado en la selección, con recorte al límite de la imagen. Conservar el ancho y el alto libres del marco actual. Verificar que una selección grande pueda llegar a los bordes.

**Aceptación.** El cuadro se bloquea con un gesto cómodo, admite ambas diagonales, sigue fijo tras retirar las manos y se puede redefinir con `R`. La cuadrícula queda dentro del marco. Probar 20 gestos intencionales con inclinaciones variadas y 20 poses distintas como control. Las metas iniciales son al menos 18/20 bloqueos intencionales y como máximo 1/20 accidentales.

### Fase 12 — Fondo verde, 20 fotogramas históricos y cinco segundos visibles

- [x] Mantener el efecto activo durante **cinco segundos desde la confirmación**, incluso al retirar las manos. Desvanecerlo durante la parte final y conservar las coordenadas del cuadro hasta que se pulse Redefinir o R. Mantener separado el temporizador del efecto de la duración de la estela.

- [x] Componer un fondo verde luminoso con una transición suave a verde turquesa dentro del cuadro, según la imagen adjunta. Mantener la figura actual nítida por delante de las copias. El exterior del cuadro debe conservar la imagen original píxel por píxel.
- [x] Evaluar una máscara de primer plano que separe la figura del fondo incluso cuando se queda quieta. Aplicar máscaras coherentes a las copias históricas para evitar duplicar el fondo de la cámara y reducir parpadeos en los bordes. Probar con iluminación variable, oclusiones y movimiento detrás de la figura.
- [x] Pasar de ocho a **20 fotogramas históricos distintos**, además del fotograma actual. Dibujar las poses de la más antigua a la más reciente, con opacidad decreciente y una transición de tonos cálidos a violeta, azul y cian.
- [x] Usar una ventana inicial de **1.200 ms** y rediseñar el muestreo por tiempo. El historial actual está limitado a 18 entradas y a 15 muestras por segundo. Guardar suficientes muestras para alcanzar 20 copias a 20 y 30 FPS tras llenar el historial. Con FPS más bajos o durante el arranque, mostrar las muestras disponibles sin repetir poses. Limitar el historial por tiempo, capacidad y memoria. Limpiarlo al reiniciar, cambiar de efecto o cambiar de resolución.

**Aceptación.** En una secuencia con una figura en movimiento se usan hasta 20 poses anteriores distintas. Con la figura quieta, la máscara conserva su silueta sobre el verde y las estelas anteriores se desvanecen. El cuadro permanece fijo durante todo el efecto y el reinicio devuelve la imagen original.

### Fase 13 — Validación visual y de rendimiento

- [x] Demostrar la figura original junto al cuadro verde con hasta 20 copias, cinco segundos visibles y una cuadrícula fija al finalizar. Registrar el número de muestras y comprobar el reinicio en pruebas automatizadas.
- [x] Automatizar los casos de bloqueo y reinicio del cuadro, tolerancia del gesto, expansión cerca de bordes, exterior intacto, figura quieta y selección de 20 muestras distintas. Probar también 20 FPS, 30 FPS y una cadencia irregular.
- [x] Medir FPS, p95 y memoria con el efecto activo a 640 × 480 y con un cuadro amplio. Mantener como metas iniciales 20 FPS y p95 de 50 ms. Documentar los resultados sintéticos y los de cámara en [docs/validation.md](docs/validation.md). El usuario realiza la prueba de cámara.
- [ ] Medir estabilidad del gesto, bordes de la máscara y rendimiento con la webcam. Comparar las versiones de ocho y de 20 copias con una misma grabación autorizada de cámara cuando esté disponible.


## 11. Duración regulable, fondo visible y vida propia de cada silueta

### Fase 14 — Controles y publicación

- [x] Añadir controles de **1 a 60 segundos** para el efecto y de **1 a 20 siluetas**. El próximo cuadro toma esos valores cuando se confirma. El cuadro mantiene su posición y **R** vuelve a preparar la selección.
- [x] Mezclar el verde a turquesa con la toma original, conservando reconocibles los objetos del fondo. Componer las siluetas por encima y recuperar al final la figura actual con su color original. Conservar los píxeles de fuera del cuadro.
- [x] Dar a cada silueta una vida de **cinco segundos** desde su captura y reducir su opacidad conforme envejece. Tomar muestras espaciadas según la cantidad seleccionada, sin reemplazar una silueta antes de que caduque. Al terminar el efecto general o redefinir el cuadro se limpia la estela y su historial.
- [x] Comprobar por separado el temporizador, el vencimiento al quinto segundo, las cantidades elegidas con FPS regulares e irregulares y la visibilidad de los objetos del fondo. Mantener la prueba con webcam como validación manual.
- [ ] Verificar en la webcam el aspecto del tinte con fondos claros y oscuros y la fluidez con 20 siluetas y una duración mayor que cinco segundos.

**Aceptación.** Con ocho segundos de efecto y doce siluetas seleccionadas, el cuadro se mantiene fijo durante la cuenta, se aprecian los objetos detrás del tinte y las poses envejecen durante cinco segundos mientras la sesión siga activa. Al llegar a cero, el marco queda disponible para redefinir y la imagen vuelve a su apariencia normal.


## 12. Nuevo filtro — Cyberpsychosis

### Fase 15 — Prototipo visual en el cuadro fijo

Las dos capturas del usuario muestran ecos desplazados de los ojos y de partes del rostro. En la primera, el cian ilumina los ojos, el magenta marca las copias de los contornos y aparecen acentos verdes sobre sombras azul oscuro. En la segunda dominan el grafito y los grises fríos, con bordes rojos intensos y ojos repetidos. La lectura para este filtro es una imagen que se desdobla alrededor del rostro mientras la toma original permanece reconocible. El material oficial de la serie sirve como referencia estética. [Sitio de Cyberpunk: Edgerunners](https://www.cyberpunk.net/en/edgerunners) · [Montaje oficial de Netflix](https://www.youtube.com/watch?v=h4VJGNNSQnw)

- [x] Construir un efecto localizado en el marco actual de las dos L. Conservar el bloqueo, el temporizador de 1 a 60 segundos y la acción **Redefinir cuadro**. El encuadre sigue fijo aunque se deje de hacer el gesto.
- [x] Probar dos paletas a partir de las capturas. **Neón** usa sombras azul marino, ojos cian, ecos magenta y un acento verde discreto. **Roja** usa sombras grafito, grises fríos y contornos rojo carmesí. Mantener legibles las expresiones y los objetos.
- [x] Separar el efecto en capas. Aplicar primero el color de la escena. Extraer trazos finos de los contornos reales con un umbral ajustable. Superponer uno o dos ecos de los ojos y fragmentos del rostro con máscara suave. Mantener la imagen principal reconocible y suavizar la transición en el borde interior del marco.
- [x] Anclar los ecos a los ojos y rasgos detectados en la toma. Medir desplazamientos como proporción de la distancia entre los ojos y suavizar su movimiento a lo largo del tiempo. Probar pequeñas separaciones cromáticas y cambios suaves de brillo para dar profundidad.
- [x] Si el rostro sale del marco o queda tapado, desvanecer los ecos faciales y mantener el color y los contornos del cuadro. Comprobar que las manos, los lentes y los objetos brillantes puedan verse sin generar ojos falsos.

**Aceptación.** En un primer plano dentro del cuadro se distinguen los ojos reales y sus ecos durante el movimiento; el efecto sigue el rostro sin desplazar el marco. En ausencia de rostro solo quedan las capas de color y contorno. Los píxeles de fuera del cuadro coinciden con la imagen original.

### Fase 16 — Integración y validación

- [x] Registrar `cyberpsychosis` como un filtro independiente. Añadirlo al selector de la ventana y de la consola. Reutilizar el control de intensidad y exponer la paleta elegida para este filtro.
- [x] Se utilizó Face Mesh en modo video, incluido en MediaPipe 0.10.21, para reutilizar el modelo local. Comprobar el modelo, su procedencia y su rendimiento antes de añadirlo. Procesar la geometría facial en memoria, solo cuando el filtro esté activo. Suministrar los puntos al renderizador para que las pruebas de imagen funcionen con puntos sintéticos. [Documentación de Face Landmarker para Python](https://developers.google.com/edge/mediapipe/solutions/vision/face_landmarker?tab=Python)
- [x] Descartar el estado facial al terminar el temporizador, redefinir el cuadro, cambiar la resolución o seleccionar otro filtro. Verificar que el cambio de filtro deja limpio el cuadro y que la cuadrícula y los controles actuales siguen funcionando.
- [x] Preparar una comparación con un rostro original o un video autorizado en ambas paletas. Probar cara centrada, movimiento lateral, giro, oclusión, poca luz y entrada y salida del cuadro. Comprobar el recorte, el exterior intacto y el retorno limpio a la toma normal.
- [x] Medir FPS y p95 con el filtro activo a 640 × 480. Usar como metas iniciales 20 FPS y 50 ms de p95. Registrar las pruebas sintéticas y la prueba manual del usuario en [docs/validation.md](docs/validation.md).

- [ ] Validar en webcam giro, oclusiones, poca luz, comodidad y rendimiento sostenido de toda la aplicación.

## 13. Interfaz Filvistan — Diseño Interferencia

- [x] Aplicar el diseño **Interferencia** elegido por el usuario. Usar **Filvistan** como título de la pantalla de carga y de la ventana principal. Organizar los controles a la izquierda y la vista previa a la derecha, sobre negro azulado con acentos cian.
- [x] Añadir una transición de inicio con desplazamiento lateral, parpadeo tenue y bandas de color desfasadas. Usar la imagen proporcionada cuando esté en `assets/filvistan-splash.png`. Mostrar un monograma de Filvistan cuando falte el archivo.
- [x] Animar la reacción de los botones al pasar el mouse y pulsar. Si Windows tiene desactivados los efectos de animación, mostrar la carga estática y la respuesta visual inmediata de los controles.
- [x] Verificar la transición de inicio, la distribución con el tamaño mínimo de ventana y los controles de reproducción con un video local.

## 14. Cyberpsychosis — Ecos animados y contornos luminosos

- [x] Aumentar a tres pares de ojos duplicados, conservando la textura y los rasgos de la toma.
- [x] Animar de forma continua el desplazamiento lateral y vertical, la escala y la rotación de cada eco, incluso con el rostro quieto.
- [x] Reforzar los bordes de ojos y rostro con contornos nítidos y un halo de luz. En Neón predomina el cian con magenta y verde. En Roja predominan los rojos y grises fríos.
- [x] Mantener las animaciones dentro del cuadro y desvanecer los ecos cuando se pierde el rostro.
- [x] Verificar una secuencia animada con rostro fijo y medir el render a 640 × 480.
- [ ] Validar con la webcam el aspecto final, los giros de cabeza y las oclusiones.

## 15. Cyberpsychosis — Controles interactivos

- [x] Añadir un selector de 0 a 6 pares de ojos duplicados, con tres pares por defecto.
- [x] Añadir un selector de velocidad entre 0,25× y 3×. Conservar la fase temporal acumulada al cambiar la velocidad para evitar saltos.
- [x] Añadir intensidad de contornos entre 0 y 100 %. Aplicar el ajuste a los bordes, halos y contornos de la escena y del rostro.
- [x] Aplicar los cambios en el cuadro activo y mostrar estos controles al seleccionar Cyberpsychosis.
- [x] Comprobar el render con diferentes cantidades, velocidad e intensidad y verificar los controles de la interfaz.
- [ ] Validar el rendimiento sostenido con seis pares en una sesión de webcam.

## 16. Cyberpsychosis — Acabado fotográfico

- [x] Conservar los detalles, el color de piel y la textura de la cámara mediante una gradación moderada y la composición de diferencias a resolución completa.
- [x] Usar hasta ocho muestras recientes de la toma real para los ecos oculares. Mantener visibles las pupilas, las pestañas y la expresión presente.
- [x] Reducir la oscilación, la rotación y el desplazamiento exagerados. Mantener los controles de cantidad, velocidad y contornos.
- [x] Sustituir los trazos faciales geométricos por los bordes detectados en la imagen. Reducir el brillo en el fondo y usar reflejos cromáticos translúcidos.
- [x] Comprobar el historial acotado, la desaparición de los ecos y la composición a 640 × 480.
- [ ] Validar el acabado y el rendimiento sostenido con la webcam en diferentes condiciones de iluminación.

## 17. Cyberpsychosis — Estela ocular por movimiento de cabeza

- [x] Mantener los ecos en las coordenadas históricas cuando la cabeza se desplaza, con una transición continua hacia el movimiento suave alrededor del rostro en reposo.
- [x] Aumentar la separación, opacidad y contraste cromático de las copias. Iluminar los contornos de los ojos con un halo localizado, conservando las texturas de iris y piel.
- [x] Registrar la geometría de cada muestra en la posición detectada de la toma para alinear la máscara con los ojos reales. Atenuar las muestras según su antigüedad.
- [x] Conservar el temporizador y los controles de cantidad, velocidad e intensidad de contornos. Probar la presencia de ecos en la posición anterior de la cabeza y la igualdad del exterior del cuadro.
- [ ] Validar la estela y la fluidez sostenida con webcam, incluyendo movimientos rápidos y seis pares de ecos.

## 18. Cyberpsychosis — Duración y desplazamiento de las estelas

- [x] Añadir **Estela ocular (s)**, de 0,25 a 5 segundos, con 0,6 segundos por defecto. Ajustar la antigüedad de los ecos, su transparencia y la caducidad de sus muestras.
- [x] Añadir **Desplazamiento (%)**, de 0 a 150 %, con 100 % por defecto. Regular la separación y el movimiento suave de los ecos, manteniendo las texturas y las posiciones históricas del rostro.
- [x] Aplicar ambos controles en tiempo real dentro del cuadro fijo. Conservar el desvanecimiento al perder el rostro y la limpieza al terminar el efecto.
- [x] Comprobar la caducidad, la alineación con desplazamiento cero y la distribución de los controles en la ventana.
- [ ] Validar con webcam las duraciones largas, el desplazamiento máximo y la fluidez sostenida.

## 19. Sandevistan — Siluetas animadas y contornos suaves

- [x] Capturar hasta tres fotogramas consecutivos por silueta y reproducirlos en un ciclo continuo de ida y vuelta de 0,75 segundos, con interpolación entre poses.
- [x] Suavizar las transiciones de confianza de la máscara, aislar los colores antes del reescalado y limitar el desfase cromático al interior opaco de la figura.
- [x] Conservar la duración individual de cinco segundos, el límite de veinte siluetas, el cuadro fijo y el fondo verde translúcido.
- [x] Comprobar la animación, caducidad, recorte y ausencia de contaminación del fondo durante el reescalado. Medir el rendimiento con veinte siluetas.
- [ ] Validar en webcam el contorno de cabello, manos y ropa durante movimientos rápidos y en fondos complejos.

## 20. Sandevistan — Animación configurable y posición fija

- [x] Añadir **Velocidad siluetas (×)** de 0 a 3, con 1× por defecto. La posición temporal se conserva al cambiar de velocidad y 0× congela la animación.
- [x] Fijar las coordenadas de cada silueta a los límites de su primera captura. Centrar las poses posteriores y reducirlas si es necesario para mantenerlas dentro de esas coordenadas.
- [x] Añadir **Suavidad bordes (%)** de 0 a 100 %, con 30 % por defecto. Suavizar conjuntamente la transparencia y el color premultiplicado dentro de los límites propios de cada silueta.
- [x] Aplicar ambos ajustes durante el efecto, sin reiniciar el historial ni mover el cuadro confirmado.
- [x] Verificar la pausa, la continuidad temporal, el recorte de las siluetas, la suavidad y la interfaz.
- [ ] Validar con webcam movimientos rápidos, ropa y cabello a los niveles extremos y con las veinte siluetas activas.
