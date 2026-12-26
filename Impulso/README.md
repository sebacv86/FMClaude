# FMGPT · Impulso

[Ver los 22 segundos de la prueba](../videos/impulso.mp4)

Abrí project.godot con Godot 4.7.2 y pulsá F5. Las tomas están precalculadas en CPU. El proyecto de reproducción solo requiere los dos archivos con sufijo _run.csv además del proyecto, la escena y el script del visor.

| Tiempo | Plano |
|---|---|
| 0–8 s | Salida, trote, aceleración, sprint, frenada, segunda salida y desaceleración a paso lento |
| 8–12 s | Vista casi frontal del trote y la aceleración a media velocidad |
| 12–16 s | Frenada y segunda salida de perfil a media velocidad |
| 16–22 s | Zancada en rojo e Impulso en azul a velocidad real |

Las órdenes de velocidad y el reloj son comunes. Cada versión elige sus apoyos y alcanza velocidades ligeramente distintas. Para el plano doble se centran las dos pelvis por separado en horizontal. Juzgá el contacto con el suelo en los primeros tres planos.

## Qué se simula

En Agilidad, el modo --impulso se limita al ejercicio en línea recta sin pelota. Se modula la duración del apoyo, se anticipa la recuperación del talón y se limita la rapidez de cambio de la aceleración. La diferencia de velocidad solicitada y real activa una inclinación con inercia. La frenada ensancha el apoyo y baja la altura de referencia.

A 2000 Hz, el controlador estima la carga según la fase y la distancia de la suela al suelo. Una masa vertical con precarga activa, resorte y amortiguación responde a la carga. En vuelo actúa la gravedad. La asimetría de las fuerzas de apoyo desplaza lateralmente la pelvis con retardo. La carga es una estimación del controlador, sin mediciones de plataforma de fuerza. Los botines siguen siendo cinemáticos. Se mantiene el tratamiento de la pelota en Jolt.

El esqueleto se reconstruye a 200 Hz. Para conservar piernas de 87 cm se ajusta la altura de la pelvis con una ventana temporal que incluye muestras futuras. El visor conserva las poses de los dos botines. La rotación de la cadera, la compensación del torso y el braceo combinan señales del controlador y cinco ciclos de [Cadencia](../Cadencia/README.md). Falta validar contra atletas a igual velocidad. Es un modelo reducido con asistencia de pose, sin fibras musculares individuales ni control autónomo del equilibrio de cuerpo completo.

## Mediciones de los ocho segundos

| Variable | Zancada | Impulso |
|---|---:|---:|
| Trote medio de 1 a 2 s | 10,98 km/h | 10,97 km/h |
| Sprint medio de 3,2 a 4,1 s | 23,94 km/h | 23,91 km/h |
| Aceleración vertical absoluta de pelvis visual, percentil 99 | 95,77 m/s² | 28,61 m/s² |
| Velocidad angular absoluta de flexión de rodilla, percentil 95 | 955 °/s | 886 °/s |
| Pico de velocidad angular de rodilla | 1476 °/s | 1446 °/s |
| Diferencia media de flexión con CMU en trote | 8,72° | 8,12° |
| Diferencia media de flexión con CMU en sprint | 27,70° | 25,61° |
| Apoyos con carga superior al 25 % del peso | 27 | 27 |

Las diferencias de flexión son absolutas, medidas por fase en las dos rodillas frente a CMU 35_18 y 143_42 en las mismas ventanas que las velocidades. Se usaron estas referencias para ajustar el movimiento. El ciclo rápido de referencia promedia 5,20 m/s frente a 6,64 m/s en la simulación, lo cual limita la comparación.

El percentil 99 de la aceleración mide cambios bruscos en la posición reconstruida por diferencias finitas. No equivale a la fuerza sobre el atleta. La deriva horizontal acumulada de la punta fue inferior a 1 mm por apoyo en las dos versiones. El verificador contrasta el cambio de velocidad vertical con el impulso integrado en los diez subpasos entre muestras para detectar incluso contactos breves.

El registro serie.csv amplía las 160 columnas de Zancada. Desde el índice 160 se guardan altura y velocidad vertical de la masa, desplazamiento lateral, inclinación normalizada, activación filtrada, estimación elástica, consigna de velocidad e integral acumulada de carga normal relativa al peso.

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Regeneración en Windows

Con el entorno de FMGPT activo desde la raíz del repositorio, en PowerShell

```powershell
cmake -S Agilidad -B build/impulso -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/impulso --target play --parallel 4
New-Item -ItemType Directory -Force salida/impulso | Out-Null
Copy-Item Impulso/field.*,Impulso/project.godot salida/impulso/
Push-Location salida/impulso
..\..\.venv\Scripts\python.exe ..\..\Impulso\generar.py ..\..\build\impulso\play.exe
..\..\.venv\Scripts\python.exe ..\..\Impulso\verificar.py
Pop-Location
```

Se validó en Linux. Pueden existir pequeñas diferencias numéricas entre plataformas.
