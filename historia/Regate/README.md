# Regate y disputa lateral

Abrí project.godot en Godot 4.7.2 y pulsá F5. Las tres simulaciones ya están incluidas. El video dura 20 segundos. La velocidad del indicador corresponde a la pelota. El último toque se identifica por el color del equipo. La placa ámbar se mantiene hasta 90 ms después de que se registró un impulso entre hombros. Los puntos amarillos en cámara lenta marcan la trayectoria pasada de la pelota.

## Montaje del video

Se eligieron tres ejemplos con diferentes posiciones iniciales del rojo. El azul empieza en el mismo lugar y busca avanzar hacia (30, 0). El rojo intenta cerrar la trayectoria y salir hacia (−5, 0). El montaje usa fragmentos de simulaciones de diez segundos cada una. Las repeticiones leen los mismos datos.

| Video | Datos | Intervalo simulado | Acción |
| --- | --- | --- | --- |
| 0–4 s | uno | 0–4 s | El azul carga el peso hacia un lado y toca hacia el otro. El rojo alcanza la pelota y el azul vuelve a tocarla. |
| 4–8 s | uno | 1,23–3,03 s | Repetición a 0,45× |
| 8–12 s | dos | 5,92–9,92 s | El azul sale de la disputa y encadena cinco toques. |
| 12–16 s | tres | 5,88–9,88 s | El rojo conduce bajo presión lateral. El azul le disputa la pelota. |
| 16–20 s | tres | 6,39–8,27 s | Repetición a 0,47× |

## Modelo físico

Jolt Physics 5.3.0 simula a 2000 Hz la pelota de 430 g y 11 cm de radio, los contactos con el suelo y las cuatro cápsulas cinemáticas de los botines. La pelota tiene gravedad, resistencia aerodinámica y resistencia a la rodadura. El controlador modifica los pasos y el movimiento de los pies. No fija la pelota a un jugador ni le asigna velocidades de salida.

El controlador revisa la situación 40 veces por segundo. El azul elige el lado del regate según la posición del rival. Al detectar el bloqueo, desplaza la carrera y gira la cadera en el sentido del amague antes de intentar cortar al lado opuesto. La maniobra tiene una duración parametrizada y depende de que el siguiente apoyo permita el toque. Si lo presionan de costado intenta interponer el cuerpo y orientar el toque hacia afuera. El rojo anticipa la intercepción usando el movimiento de la pelota y la orientación y velocidad lateral del azul.

El contacto de torso y hombros usa un modelo propio en el plano horizontal. Cada jugador tiene 76 kg y tres discos, uno central y dos laterales que giran con él. El cálculo considera la velocidad relativa de ambos puntos, aplica cambios de cantidad de movimiento iguales y opuestos y limita la fricción lateral. Corrige penetraciones residuales en las posiciones de los centros. El movimiento propuesto de los botines se ajusta antes de enviarlo a Jolt para reducir cruces.

La locomoción sigue siendo híbrida. La inclinación del tronco, la flexión de piernas y los brazos se reconstruyen en pose.py con cinemática inversa y reglas de animación. El choque no simula el equilibrio del esqueleto, caídas, fuerzas musculares ni colisiones de cada extremidad. Puede haber deslizamientos y cruces de mallas, en especial de brazos y piernas. Los toques intencionados se preparan con la derecha. Ambos pies pueden desviar la pelota. No se evalúan faltas, posesión ni resultados de un partido.

## Reproducción en Windows

Para generar los datos desde cero, instalá CMake 3.22 o posterior, Visual Studio 2022 con herramientas de C++, Python y [Jolt 5.3.0](https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0). Ajustá la ruta de Jolt en PowerShell y ejecutá desde esta carpeta.

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DJOLT_ROOT=C:/JoltPhysics-5.3.0
cmake --build build --config Release --target play --parallel
py -m pip install numpy scipy
py jugadas.py .\build\Release\play.exe
py verificar.py
```

jugadas.py sobrescribe las tres tomas y sus registros. Las coordenadas iniciales del rojo son (10, 4), (19, 1.5) y (12, −2) en metros. Para una prueba adicional, el ejecutable acepta X, Y y una fase de paso opcional en ciclos, y escribe live.csv. El render se hizo por CPU en Linux. Las diferencias de punto flotante entre compilaciones pueden modificar las jugadas.

## Verificación

verificar.py funciona también sobre los archivos incluidos. Cada CSV base contiene 200 muestras por segundo. Las cuatro columnas finales son el amague filtrado, la protección filtrada, el impulso normal acumulado en el cuerpo y la parte correspondiente a hombro contra hombro en N·s. Cada archivo .log de jugada registra tiempo, jugador, posición XY, velocidad XY antes y después del primer paso del contacto y número de botín. El primer toque y los contactos separados por más de 50 ms o con cambio de equipo se cuentan por separado.

La prueba compara las cápsulas de los botines rivales en las muestras del video usando 17 puntos por eje y un margen por discretización. También revisa la separación de centros, el orden de los movimientos, la secuencia de toques y la presencia de impulsos laterales con orientaciones parecidas. Estos resultados describen las tres jugadas seleccionadas. No garantizan una tasa de éxito en situaciones nuevas.
