# FMGPT · Captura

[Ver la comparación](../videos/Captura.mp4) · [Mediciones completas](pruebas.log) · [Regenerar en Windows](DEV.md)

Abrí project.godot en Godot 4.7.2 y pulsá F5. El visor interpola las poses calculadas a 200 Hz. Se ejecuta en CPU sin entrenamiento. Retorno sigue disponible como prototipo de caída y recuperación.

| Tiempo del video | Qué mirar |
| --- | --- |
| 0–5 s | Aceleración desde parado hasta 23,94 km/h, a velocidad real. |
| 5–9 s | Comparación simultánea a 0,37×. El rojo reproduce Contacto y el azul usa Captura. Comparten fase y velocidad. El visor desplaza las figuras lateralmente en pantalla para compararlas. |
| 9–13 s | Frenada, cambio de apoyo y salida a 0,5×. |
| 13–19 s | Primera disputa a velocidad real. Ambos jugadores tocan la pelota. |
| 19–23 s | Repetición del contacto de hombros a 0,32× desde otro ángulo. |

## Cómo interviene la captura

El modo opcional `--capture <directorio>` de Agilidad/play.cpp lee dos perfiles de zancada. Mezcla las curvas según velocidad y fase individual. La influencia cae al frenar, girar, perder estabilidad, prepararse para el choque o acercarse a la pelota. Solo modifica el avance y la altura del pie en vuelo antes de la simulación de contactos. El apoyo y el golpeo tienen prioridad. Jolt integra la pelota sin recibir posiciones objetivo del jugador.

En jugadas.py se calcula el giro y la inclinación lateral desde la línea de los hombros. El filtro conserva parte de la respuesta lenta al giro y al choque. El brazo y el antebrazo se orientan por el arco corto y se aplica la separación de brazos de Contacto. Esta reconstrucción es posterior a la física. Los brazos no aplican fuerzas a la pelota. Los movimientos de los duelos siguen dependiendo sobre todo de Contacto.

## Comparación con registros humanos

Error angular medio en grados frente a tres tomas del sujeto 09, promediadas con igual peso. Se comparan los dos lados a la misma fase durante el segundo 1 al 2 de carrera recta a 4 m/s. Se mide la dirección de los segmentos, la flexión de rodilla y la orientación de la línea de hombros.

| Medida | Contacto | Captura |
| --- | ---: | ---: |
| Brazo | 15,52 | 4,94 |
| Antebrazo | 39,04 | 12,82 |
| Rodilla | 19,75 | 14,17 |
| Giro de hombros | 3,38 | 0,64 |
| Inclinación lateral de hombros | 2,31 | 0,74 |

La toma 09_07 se consultó durante el desarrollo. 09_04 y 09_11 se comprobaron al final. Ninguna alimenta el controlador. Las tres son del mismo corredor que las tomas de ritmo. Esto limita la generalización a otras personas, velocidades y disputas. Los números no equivalen a una nota de realismo.

El verificador compara pelota y tobillos con los registros del motor, mide longitudes y continuidad de la pelvis, comprueba la ausencia de empuje sin apoyo y mide la distancia entre ejes de brazos y torso en dos duelos. No certifica ausencia de penetraciones. La velocidad horizontal de la punta con carga relativa superior a 0,25 queda cerca de cero en recta y giro, pero hay picos breves de hasta 2,97 m/s en las disputas. En press el pie derecho azul recorre 6,67 cm en horizontal durante un apoyo que empieza en 3,58 s. En duel el izquierdo rojo recorre 5,70 cm desde 2,56 s. Queda pendiente resolverlos y medir con capturas de cortes y contactos reales. Estos ejercicios no prueban las caídas ni las incorporaciones.

## Origen de los perfiles

[CMU Graphics Lab Motion Capture Database](https://mocap.cs.cmu.edu/) · [BVH de Bruce Hahne, conversión MotionBuilder](https://github.com/una-dinosauria/cmu-mocap/tree/09a07f54f3bbb58797325f009282d0b2048a2871)

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

Para reproducir las tablas, reuní en un directorio los BVH 09_01 y 09_05 para ritmo, 78_06 para carrera rápida y 09_07, 09_04 y 09_11 para comparación. Desde una carpeta de salida ejecutá `python <ruta-a-Captura>/extraer.py <directorio-bvh>`. No se necesitan los BVH para ejecutar el juego. Se descarta la pose T, se normaliza la longitud de pierna a 0,87 m y se promedian ciclos reflejados con 100 muestras. Las once columnas representan desplazamiento longitudinal y vertical del tobillo respecto de la cadera en metros, flexión de rodilla en radianes, dos vectores tridimensionales de brazo y antebrazo, y giro e inclinación de hombros en radianes.
