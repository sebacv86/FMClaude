# Volver a la jugada

Abrí project.godot con Godot 4.7.2 y pulsá F5. Incluye los registros de las tres simulaciones. El montaje dura 19,3 segundos, sin cámara lenta. Cada fragmento es una toma continua y el reloj en pantalla indica el tiempo dentro de su propia simulación.

| Video | Registro | Situación |
| --- | --- | --- |
| 0–5 s | uno, 0–5 s | El rojo frena, tropieza y corrige el paso sin caerse. |
| 5–10 s | dos, 2–7 s | El azul cae hacia adelante. Se incorpora desde el suelo, recoge una rodilla y acelera. |
| 10–19,3 s | tres, 3–12,3 s | El rojo cae de espaldas, se sienta, se levanta y vuelve a disputar la pelota. |

## Qué simula cada componente

- **Jolt Physics 5.3.0** integra la pelota de 430 g y 11 cm de radio a 2000 Hz. Las cápsulas cinemáticas de los botines le transmiten impulsos por contacto. No hay vínculo de posesión. El rival y la pelota siguen moviéndose mientras el jugador está en el suelo.
- **Controlador C++** decide cada 25 ms. La tracción depende de la fase de apoyo. La marcha ajusta la elevación del talón y el alcance de la pierna a velocidad alta. El torso y los hombros intercambian impulsos en el plano horizontal. El modelo estima el paso necesario para recuperar el equilibrio a partir del cambio de velocidad y de la interferencia con el otro pie. Un umbral decide cuándo se pierde el apoyo.
- **MuJoCo 3.3.7** recibe la postura y la velocidad al caer. Simula 13 segmentos con pelvis libre, articulaciones, gravedad y contactos con el suelo en pasos de 1 ms. El rival tiene un volumen de torso móvil que puede desviar al caído.
- **Postura y retorno** en Python. La carrera combina piernas resueltas por cinemática inversa con balanceo de brazos en oposición a las piernas y filtrado de las inclinaciones. El algoritmo espera a que la pelvis se estabilice, distingue si el pecho apunta hacia arriba o hacia abajo y orienta la salida hacia la pelota. Para incorporarse interpola posturas de referencia y corrige apoyos con cinemática inversa. La duración de la incorporación asistida es de 1,325 s boca arriba o 1,51 s boca abajo, además del tiempo de caída y estabilización.
- **Godot** reproduce los registros de 200 Hz. Los indicadores de los tres fragmentos están ajustados a estas tomas.

## Flujo y límites

El prototipo funciona en dos pasadas fuera de línea. La primera obtiene el estado de aterrizaje y calcula dónde y cuándo retomar la marcha. La segunda regenera el encuentro desde el inicio y reactiva el controlador y los botines en Jolt en ese punto. La persecución y los toques posteriores dependen de la situación de juego. Los archivos .plan contienen el cuadro de retorno a 200 Hz, índice de jugador, posición XY y orientación en radianes.

El retorno es asistido. No se simulan los músculos ni el equilibrio dinámico de cuerpo completo al levantarse. Pueden verse deslizamientos y cruces de mallas. Mientras el jugador está caído y se levanta, sus botines se retiran de Jolt. En ese lapso el cuerpo no puede desviar la pelota ni transmitir un choque al rival. Se comprobó que la pelota se mantuvo lejos durante esos intervalos en ambos fragmentos. El flujo admite una primera caída por jugador en estos ejercicios. Repetir caídas y resolver nuevos contactos durante el retorno requeriría acoplar los motores en el mismo bucle.

## Verificación y regeneración en Windows

Para verificar solo las tomas incluidas, instalá NumPy y ejecutá el último comando. Para regenerar se necesitan Python 3.11 o 3.12, CMake 3.22 o posterior, Visual Studio 2022 con C++ y [Jolt 5.3.0](https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0). Ajustá la ruta de Jolt en PowerShell, desde esta carpeta.

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DJOLT_ROOT=C:/JoltPhysics-5.3.0
cmake --build build --config Release --target play --parallel
py -m pip install numpy scipy mujoco==3.3.7
py jugadas.py .\build\Release\play.exe
py verificar.py
```

jugadas.py sobrescribe los tres registros y sus planes. Se probó en Linux con CPU. Otras compilaciones pueden cambiar la secuencia de contactos. El CSV base recoge el controlador y Jolt. El sufijo _run identifica los datos de visualización con la postura final. Los .log de cada jugada incluyen tiempo, equipo, posición de la pelota, velocidad horizontal antes y después del primer paso de contacto y botín. Se agrupan contactos consecutivos del mismo equipo con menos de 50 ms de separación.

verificar.py comprueba la longitud de los segmentos, la continuidad de la pelvis, los registros de caída y retorno, la distancia de los segmentos a la pelota durante la desconexión y los contactos posteriores del rojo. pruebas.log contiene los resultados. Las jugadas se seleccionaron para mostrar los tres comportamientos y no representan tasas de éxito.
