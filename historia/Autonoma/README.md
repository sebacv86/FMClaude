# Conducción autónoma

Abrí project.godot en Godot 4.7.2 y pulsá F5 para ver la toma incluida. El círculo marca el destino de la pelota. La segunda vista repite el mismo registro al 60 % con puntos de la trayectoria pasada. La velocidad indicada es la del jugador y la separación se mide en planta desde su centro hasta la pelota.

## Generar otra jugada en Windows

Usá CMake 3.22 o posterior, Visual Studio 2022 con C++ de escritorio, Python con NumPy y SciPy, y [Jolt Physics 5.3.0](https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0). Ajustá la ruta a la carpeta extraída. Desde PowerShell en esta carpeta, cerrá la reproducción antes de regenerar los CSV.

```powershell
cmake -S . -B build -G "Visual Studio 17 2022" -A x64 -DJOLT_ROOT=C:/JoltPhysics-5.3.0
cmake --build build --config Release --target play --parallel
py -m pip install numpy scipy
.\build\Release\play.exe 30 0
py pose.py
```

Los primeros dos valores son el destino X e Y en metros desde la pelota inicial. Para reproducir el ensayo con interferencia y correr las pruebas independientes, usá

```powershell
.\build\Release\play.exe 30 0 8.16 12
py pose.py
py verificar.py .\build\Release\play.exe
```

Los parámetros opcionales fijan X y velocidad inicial de una segunda pelota que sale desde Y = −8 m a los 3,25 s. Solo el escenario conoce esos parámetros. El jugador arranca orientado al destino. Las decisiones se toman durante la simulación C++ y Godot reproduce el registro después. El video se generó en Linux por CPU. Las diferencias de punto flotante entre compilaciones pueden cambiar los contactos.

## Qué se está probando

- Jolt integra a 2000 Hz. Las pelotas dinámicas de 430 g y radio de 11 cm reciben gravedad, resistencia del aire, par de rodadura y contactos. La pelota blanca carece de restricciones de posesión.
- El controlador revisa cada 25 ms la posición y velocidad de la pelota, estima dónde interceptarla y limita aceleración y giro. Durante la zancada decide si intenta un toque de derecha con unos 130 ms de anticipación. Ambos botines son cápsulas cinemáticas. El resto del cuerpo se reconstruye con cinemática inversa. Hay límites de alcance, pero todavía pueden aparecer deslizamientos o intersecciones. No hay equilibrio dinámico del cuerpo entero ni rivales.
- Se registra pérdida al superar 1,85 m de separación, y recuperación al siguiente contacto con el botín. Llegar exige que la pelota permanezca dentro de 80 cm del objetivo con rapidez horizontal menor a 0,36 m/s durante más de 1,1 s. El ensayo dura hasta 21 s.
- live.csv contiene el estado físico a 200 Hz. pose.py genera run.csv para el visor. events.log corresponde a la toma original. pruebas.log compara el mismo destino con y sin desvío, ocho destinos extra y quince variantes de lanzamiento. La escenografía y cámara están diseñadas para la toma de 30 m sobre el eje X.
