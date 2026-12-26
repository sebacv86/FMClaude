# Duelo de conducción 1 contra 1

Abrí project.godot en Godot 4.7.2 y pulsá F5. Incluye la jugada completa de 10 segundos y dos repeticiones a 0,45×. El color del indicador corresponde al último botín que tocó la pelota. Los puntos amarillos muestran las posiciones anteriores de la pelota.

## Simulación

El azul intenta llevar la pelota desde el origen hacia (30, 0) y el rojo busca interceptarla y salir hacia (−5, 0). Ambos usan el mismo controlador. Al detectar a un rival que bloquea el camino, el jugador elige un lado para intentar eludirlo. Calcula una intercepción según el movimiento de la pelota y ajusta la carrera cada 25 ms. La cadencia, distancia y orientación determinan si prepara el próximo toque de derecha. Puede haber choques accidentales con cualquiera de los cuatro botines.

Jolt Physics 5.3.0 integra a 2000 Hz una pelota de 430 g y radio de 11 cm con gravedad, resistencia del aire y rodadura. La pelota no tiene dueño. Ningún cambio de turno ni evento de posesión modifica su velocidad. Las decisiones se ejecutan en C++ mientras se simula la jugada. Godot reproduce el registro a posteriori y Python calcula la postura visual por cinemática inversa.

La locomoción es híbrida. Los botines son cápsulas cinemáticas con límites de velocidad. Los cuerpos frenan, esquivan y mantienen una separación mínima entre centros de 87 cm mediante una corrección simétrica. No hay colisiones físicas de todas las articulaciones, equilibrio dinámico ni garantía de que las mallas nunca se superpongan. El ejercicio tiene duración fija, sin marcador, faltas, límites de banda ni criterio de victoria.

## Otra jugada en Windows

Se necesita CMake 3.22 o posterior, Visual Studio 2022 con herramientas C++, Python, NumPy, SciPy y [Jolt 5.3.0](https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0). Desde PowerShell en esta carpeta, ajustá la ruta a Jolt.

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DJOLT_ROOT=C:/JoltPhysics-5.3.0
cmake --build build --config Release --target play --parallel
py -m pip install numpy scipy
.\build\Release\play.exe 9 4 0.33
py pose.py
py verificar.py .\build\Release\play.exe
```

Los argumentos opcionales son X e Y iniciales del rojo en metros y fase inicial de su zancada en ciclos. El ejecutable sobrescribe live.csv y pose.py genera run.csv. Reiniciá la reproducción en Godot. La versión incluida se probó en Linux con CPU. Los resultados numéricos pueden variar entre compilaciones.

## Cómo leer las pruebas

- events.log conserva los contactos de la toma incluida. Las columnas son tiempo en segundos, equipo (1 azul, 2 rojo), posición XY, velocidad XY antes y después del primer paso de contacto en m/s y botín (1 y 2 azul, 3 y 4 rojo). Se agrupan contactos del mismo equipo separados por menos de 50 ms.
- pruebas.log contiene 42 ejecuciones variando el punto de partida del rojo. Cada fila incluye X, Y, secuencia de equipos que tocaron la pelota, rapidez horizontal máxima de la pelota en m/s y distancia mínima entre centros en metros.
- verificar.py comprueba las muestras a 200 Hz y cuenta contactos consecutivos. Dos contactos pueden ser rebotes. Los conteos no equivalen a posesiones ganadas ni a estadísticas de partido.
