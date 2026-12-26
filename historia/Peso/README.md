# Peso, apoyos y caídas

Abrí project.godot con Godot 4.7.2 y pulsá F5 para ver la película de 23 segundos. Ya incluye las simulaciones. El visor reproduce fragmentos de tres duelos distintos, con dos repeticiones a 0,4×. El color al lado de la velocidad identifica al jugador seguido.

| Video | Jugada | Qué observar |
| --- | --- | --- |
| 0–5 s | uno | El rojo acelera, frena, gira y recupera el paso después de un tropiezo. |
| 5–9 s | dos | El azul pierde el apoyo durante el cruce, abre los brazos y cae. |
| 9–13,5 s | dos | Repetición de la misma caída desde otra cámara. |
| 13,5–18,5 s | tres | El rojo llega en carrera, choca con el azul y cae de espaldas. |
| 18,5–23 s | tres | Repetición del choque a menor velocidad. |

## Cómo se genera el movimiento

1. **Jolt y controlador en C++.** La pelota dinámica de 430 g y radio de 11 cm conserva su propia trayectoria. La mueven los contactos, la gravedad y las resistencias al movimiento. Cuatro botines cinemáticos pueden golpearla. El controlador toma decisiones a 40 Hz y el paso de física es de 0,5 ms. La tracción horizontal disponible depende de la fase de apoyo de la zancada. El cambio de aceleración está limitado. El torso y los dos hombros se representan con discos que intercambian impulsos horizontales entre jugadores de 76 kg.
2. **Equilibrio.** Un estimador calcula la distancia adicional de apoyo necesaria tras una perturbación de velocidad, usando una altura de referencia de 0,91 m y la gravedad. La carga sobre el pie cambia cuánto puede corregir el jugador. El controlador también acumula las desviaciones de los botines al cruzarse. Si pierde estabilidad, acorta y acelera la zancada, ensancha el apoyo y suspende el golpe intencional. Cuando la corrección supera el alcance disponible o se combina con un bloqueo importante del pie, se registra la caída. Son reglas calibradas para el prototipo, sin validación biomecánica experimental.
3. **Postura y dinámica articulada.** pose.py usa cinemática inversa para resolver rodillas y apoyos. Ajusta pelvis, inclinación del tronco, balanceo y apertura de brazos según la aceleración, el giro y el desequilibrio. Al perder el apoyo, caida.py inicializa en MuJoCo un cuerpo de 13 segmentos con pelvis libre, articulaciones limitadas, gravedad, fricción y contactos con el piso. Usa la postura del instante de pérdida, la velocidad horizontal y una estimación del giro causado por el impacto. Las articulaciones tienen elasticidad y amortiguación. Los brazos intentan amortiguar el golpe y luego se relajan. MuJoCo integra en pasos de 1 ms.
4. **Visualización.** Godot lee los resultados a 200 muestras por segundo y renderiza a 30 fps. Las decisiones se producen durante la simulación y los tiempos del montaje se aplican después. Las muestras de cámara lenta salen del mismo registro.

## Alcance y limitaciones

El modelo es híbrido. De pie, el jugador sigue usando una marcha procedural. La pérdida de equilibrio depende de umbrales y los pies pueden deslizarse. No se simulan músculos individuales ni se garantiza que las mallas nunca se crucen.

Al caer, se retiran los botines de ese jugador del mundo Jolt. MuJoCo recibe el estado inicial y un volumen móvil del torso rival que puede desviar al jugador caído. La reacción no se devuelve a Jolt ni al rival. El jugador en el piso todavía no puede desviar la pelota o levantarse. En las dos caídas seleccionadas, verificar.py comprueba la distancia de la pelota a cada segmento con volúmenes envolventes a 200 Hz. Esta verificación solo cubre los fragmentos del video.

Las tres condiciones iniciales se eligieron para ilustrar comportamientos diferentes. No son una muestra estadística de la frecuencia de lesiones, faltas o caídas.

## Regenerar en Windows

Hace falta CMake 3.22 o posterior, Visual Studio 2022 con herramientas C++, Python 3.11 o 3.12 y [Jolt Physics 5.3.0](https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0). Ajustá la ruta a Jolt en PowerShell. Para verificar solo las tomas incluidas basta NumPy y el último comando.

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DJOLT_ROOT=C:/JoltPhysics-5.3.0
cmake --build build --config Release --target play --parallel
py -m pip install numpy scipy mujoco==3.3.7
py jugadas.py .\build\Release\play.exe
py verificar.py
```

jugadas.py regenera y sobrescribe las tres tomas. El ejecutable acepta X e Y iniciales del rojo en metros, y opcionalmente la fase inicial de su zancada. Los CSV base contienen el registro de C++ previo a la reconstrucción, y los archivos que terminan en _run.csv contienen las poses finales. Después de la pérdida de apoyo, usá las poses finales para conocer la posición del jugador caído. Los archivos .log de cada jugada registran los contactos con la pelota. pruebas.log resume las verificaciones. La compilación y el render se probaron en Linux por CPU. Cambios de compilador o plataforma pueden variar la secuencia de contactos.
