# FMGPT · Gestos

[Demostración de 30 segundos](../videos/gestos.mp4) · [Comparativa de 10 segundos](../videos/comparativa.mp4)

Abrí project.godot en Godot 4.7.2 y pulsá F5. El visor reproduce los registros a 200 Hz. La simulación y la adaptación de las poses se ejecutan previamente en CPU.

| Tiempo | Movimiento |
|---|---|
| 0–12 s | Recepción de un pase raso y conducción entre cinco conos |
| 12–15 s | Control de izquierda en cámara lenta |
| 15–23 s | Dos tiros libres desde 20 m |
| 23–26 s | Perfil del remate derecho |
| 26–30 s | Estirada, desvío y caída |

La comparativa usa Ambidiestro a la izquierda y Gestos a la derecha, con las mismas cámaras y tiempos. Para el control se volvió a procesar el nuevo ejercicio con el generador anterior. Después de tocar el arquero, la trayectoria puede diferir.

## Qué se simuló

El modo recibe de Agilidad inicia la pelota a 3 m sobre el eje del campo, con una velocidad de (−5, −0,75, 0) m/s. No hay pasador. Desde entonces Jolt integra el movimiento y las colisiones. En la toma pase hubo 11 toques de izquierda y 9 de derecha, una distancia horizontal máxima de 1,14 m entre el centro del jugador y la pelota desde el primer toque hasta los 12 s, y cinco puertas superadas. Los conos son referencias visuales. El ejercicio mide cambios de dirección sin defensor.

El generador identifica los contactos y la dirección del corte en el registro ya simulado. Superpone las orientaciones de torso, brazos y antebrazos en ventanas suaves. Conserva la pelvis, las piernas y los botines del atacante. La adaptación usa información posterior al contacto para la reproducción. El controlador que conduce la pelota no recibe esos datos. Los botines son cinemáticos y la pelota dinámica. La estirada sigue siendo asistida y tiene una segunda pasada de colisiones en Jolt. El arquero observa los primeros 50 ms de vuelo.

## Referencias y reproducción de perfiles

Los perfiles de texto incluyen tiempo relativo en segundos, tres ángulos en radianes y cuatro vectores de dirección. Para regenerarlos opcionalmente, ejecutá `python extraer_gestos.py RUTA` desde una copia de Gestos, con los siguientes archivos en RUTA.

* [CMU](https://mocap.cs.cmu.edu/) y [BVH de cgspeed](https://github.com/una-dinosauria/cmu-mocap/tree/master/data/010). Archivos 10_02.bvh, 10_03.bvh, 10_05.bvh y 10_06.bvh a 120 Hz. Alineación por máxima velocidad del tobillo derecho respecto a la pelvis, aproximación al golpeo. Promedio de cuatro remates y reflexión para la zurda. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.
* [SkillCorner Body Pose](https://github.com/SkillCorner/opendata/tree/master/data/bodypose), [licencia MIT](SkillCorner-LICENSE.txt). Guardar sample_1925299_phase406.jsonl.gz como phase.gz. Son estimaciones desde video a 25 Hz. Los centros 114 y 212 son selecciones aproximadas por proximidad y giro. Se rota el marco del control lateral 90 grados para recibir de frente.
* [Monteiro et al.](https://www.nature.com/articles/s41598-022-21508-6) y [datos de arqueros](https://github.com/rafaellmmonteiro/DataDivingGoalkeepers). Guardar los ensayos 1 a 8 de data/voluntary_01 como g1 a g8. Se usan dos medianas de un solo participante a 400 Hz. El descenso relativo del centro de masa desde el inicio hasta el mínimo fue del 17,4 % y el intervalo restante hasta el fin del registro fue de 0,5275 s. Se trasladan como aproximaciones a la carga de pelvis y el alcance. El fin del registro no identifica necesariamente un contacto con el balón.

## Validación

En las muestras con peso de referencia superior a 0,4, el error angular medio de los cuatro segmentos de brazo respecto al mismo perfil utilizado para ajustarlos pasó de 37,2° a 18,5° en zig y de 49,4° a unos 17° en los dos remates. Es una prueba de ajuste interna. La velocidad angular máxima de torso en zig aumentó de 179 a 200°/s. Queda pendiente evaluar con material independiente, más estilos de carrera, rivales y transiciones de cadera.

El verificador comprueba longitudes, continuidad de pelvis, igualdad de piernas con Ambidiestro, apoyos, separación, recepción, tiros con y sin colisiones de botines, descenso previo a la estirada, desvío y aterrizaje.

En Linux se completaron los cinco conos con ambos pies en 40 de 40 combinaciones de separación y amplitud, con el mismo pase inicial. La mediana de separación máxima entre jugador y pelota desde la recepción hasta el quinto cono fue de 1,136 m en el primer grupo y 1,146 m en el segundo.

## Regeneración en Windows

Con el entorno local activo y en una rama propia basada en origin/codex/gestos, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/gestos -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/gestos --target play --parallel 4
New-Item -ItemType Directory -Force salida/gestos | Out-Null
Copy-Item Gestos/field.*,Gestos/project.godot salida/gestos/
Push-Location salida/gestos
..\..\.venv\Scripts\python.exe ..\..\Gestos\generar.py ..\..\build\gestos\play.exe
..\..\.venv\Scripts\python.exe ..\..\Gestos\verificar.py ..\..\build\gestos\play.exe
..\..\.venv\Scripts\python.exe ..\..\Gestos\evaluar.py ..\..\build\gestos\play.exe
Pop-Location
```

Revisá la reproducción en salida/gestos/project.godot. Puede haber variaciones numéricas respecto de Linux.
