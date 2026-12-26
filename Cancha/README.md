# FMGPT · Cancha

Abrí project.godot en Godot 4.7.2 y pulsá F5. El ciclo dura 38 segundos. Para ver un ejercicio por separado usá por ejemplo `godot --path Cancha -- zig` desde la raíz.

| Opción | Grabación | Qué se mide |
| --- | --- | --- |
| ritmo | [Trote y aceleración](../videos/ritmo.mp4) | 12,06 a 24,95 km/h en recta sin pelota visible |
| zig | [Conducción](../videos/zig.mp4) | Cinco conos a 3,75 m, 13 toques en los 13 segundos mostrados |
| pulso | [Disputa](../videos/pulso.mp4) | Presión entre brazos y torso, con repetición a 0,28× |
| arco | [Tres tiros libres](../videos/arco.mp4) | Desde 20 m, sin barrera, a 0,65×. Dos goles y un desvío |

## Decisiones y física

Agilidad/play.cpp incorpora el modo opcional `--cancha`. Mantiene la pelota dinámica de Jolt a 2000 Hz y los [perfiles humanos de Captura](../Captura/README.md). Los registros están a 200 Hz. El visor solo interpola. Los botines siguen siendo cinemáticos.

- La respuesta lateral del brazo se aproxima con un punto de contacto por brazo contra el pecho rival, un resorte y un amortiguador. El impulso se aplica con signo opuesto a cada jugador y afecta el giro del que apoya el brazo. Las columnas 100 a 107 guardan compresión en metros y fuerza en newtons por brazo. La reconstrucción posterior de codos, hombros y manos usa esa señal y la fase del paso. No son articulaciones dinámicas completas. Las manos de campo todavía no chocan con la pelota.
- En el zigzag se alternan objetivos laterales y se estima la posición de la pelota a 190 ms. El jugador intenta colocarse detrás y reduce la velocidad objetivo del toque. Puede equivocarse. Los conos son referencias visuales sin colisionador. Se verifica que pie y pelota no atraviesen sus posiciones en la toma. Todos los golpes intencionales salen del pie derecho.
- En los tiros libres se eligen el ángulo y la altura del botín. La pierna de apoyo carga antes del remate y el empeine acelera a través del punto de contacto. Se usa la misma carrera de aproximación en los tres intentos. El vuelo incluye gravedad y resistencia, sin efecto Magnus.
- El arquero calcula su alcance con los primeros 50 ms de vuelo y reacciona a los 180 ms. Una primera simulación proporciona la observación. La segunda incluye sus cápsulas cinemáticas en Jolt. El arquero tiene una estirada procedural y no recibe el impulso de vuelta. El contacto del segundo remate invierte la velocidad longitudinal de la pelota. Las pruebas alteran todas las observaciones posteriores para comprobar que no cambie la estirada.

## Evaluación de la IA

[Resultados de la grilla](evaluacion.log) · [Pruebas de movimiento y pelota](pruebas.log)

La política actual es heurística. El ensayo cruza cinco separaciones entre conos con cuatro amplitudes del objetivo. Se cuenta el primer cruce de cada plano por la pelota y por el jugador, ambos por el lado correcto con 25 cm de margen. Se exige que el centro de la pelota quede a 24 cm o más del cono. Se detiene el conteo en el primer fallo. La versión inicial supera 5 de 20 recorridos y promedia 2,95 conos. La toma publicada se eligió entre los aciertos. Es una grilla de desarrollo, no una muestra independiente.

La siguiente comparación debería variar posición inicial, velocidad, pie hábil y error de observación en escenarios reservados. Medir éxito, tiempo, pérdidas, distancia de recuperación y empuje sin apoyo antes de aceptar una política. El primer cambio propuesto es puntuar varios toques posibles por control recuperable, espacio y tiempo hasta el próximo objetivo. Para juego colectivo agregar pases, coberturas y presión en 2 contra 1 y 3 contra 3 antes de ampliar a 11 contra 11.

## Validación local

En Windows, desde una rama propia basada en origin/codex/cancha con el entorno de FMGPT Dev activo, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/cancha -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/cancha --target play --parallel 4
New-Item -ItemType Directory -Force salida/cancha | Out-Null
Copy-Item Cancha/field.*,Cancha/project.godot salida/cancha/
Push-Location salida/cancha
..\..\.venv\Scripts\python.exe ..\..\Cancha\generar.py ..\..\build\cancha\play.exe
..\..\.venv\Scripts\python.exe ..\..\Cancha\verificar.py
..\..\.venv\Scripts\python.exe ..\..\Cancha\evaluar.py ..\..\build\cancha\play.exe
Pop-Location
```

Abrí salida/cancha/project.godot para evaluar la regeneración en Windows. Informá diferencias de contacto entre compiladores. Conservá las referencias originales y main.
