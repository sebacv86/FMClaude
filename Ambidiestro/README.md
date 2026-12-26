# FMGPT · Ambidiestro

[Conducción con ambos pies](../videos/dominio.mp4) · [Remates y aterrizaje](../videos/atajada.mp4) · [Pruebas físicas](pruebas.log) · [Pruebas de conducción](evaluacion.log)

Abrí project.godot con Godot 4.7.2. F5 reproduce las dos secuencias. En consola se puede seleccionar `godot --path Ambidiestro -- dominio` o `godot --path Ambidiestro -- atajada`.

## Cómo decide

En el modo opcional `--ambos`, el jugador estima dónde estará la pelota dentro de 200 ms y busca una posición detrás de ella. Al aproximarse cada apoyo, calcula el alcance del pie que queda libre y la velocidad de botín necesaria para cambiar la dirección de la pelota. Puede saltear la oportunidad. El modelo de conducción reduce la velocidad de acercamiento del botín cerca de la pelota. Un contacto accidental también cuenta. La pantalla identifica el último botín detectado por Jolt.

Los conos son referencias visuales sin colisión. Para este ejercicio regular la IA conoce la separación y la amplitud. Usa una curva como guía y apunta 1,5 m por delante, recomputando la dirección desde la pelota real. La curva no desplaza la pelota ni impone posiciones al jugador. No se entrenó una red neuronal. No se probó todavía en recorridos irregulares ni contra oposición en esta batería.

El controlador se ajustó en 20 combinaciones. Se repitió la misma evaluación de Cancha en ellas y en otras 20 con separaciones y amplitudes nuevas. Cada caso dura 16 segundos y se corre una vez por versión. El criterio de Cancha exige alternar el lado de cruce del jugador y de la pelota, con márgenes de paso. La mediana se calcula sobre la distancia horizontal máxima entre los centros de jugador y pelota hasta el quinto cruce del jugador o el fin de la simulación.

| Grupo | Cancha | Ambidiestro |
| --- | ---: | ---: |
| Originales | 5/20 | 20/20 |
| Adicionales | 4/20 | 20/20 |

En la grabación de 3,75 m y amplitud 0,95 m hay 13 contactos de izquierda y 6 de derecha. Los picos de velocidad angular de torso, brazos y rodillas bajan respecto de la toma anterior, pero las trayectorias son distintas. No alcanza para validar realismo humano. El visor reconstruye el contrapeso de brazos y torso antes y después de los toques a partir de los registros. Conserva las [referencias humanas de carrera](../Captura/README.md).

## Contacto y caída

Los remates demuestran un tiro de izquierda y otro de derecha con la misma técnica base reflejada. El ejercicio elige el pie según el lado del objetivo. La pelota de 430 g se coloca en el punto de tiro una vez. Jolt integra gravedad, resistencia, rozamiento y choques a 2000 Hz. El controlador mueve botines cinemáticos, por lo que el balón no frena el gesto como lo haría con una pierna dinámica. La prueba `sin-contacto` omite la aplicación de las poses a los colisionadores de ambos botines del pateador. Se verifican idénticas trayectorias planeadas y desplazamiento de la pelota inferior a una micra en ambos controles.

En Cancha el botín inferior podía elevar todo el esqueleto cuando se corregía la penetración con el piso. Ahora el arquero flexiona las piernas, rota el pecho, apoya el brazo inferior y baja la pierna superior al asentarse. La altura de la pelvis al final pasa de 36,46 a 17,19 cm. La caída usa una trayectoria asistida con gravedad y restricciones geométricas. Las cápsulas del arquero desvían físicamente la pelota, pero él no recibe el impulso de vuelta.

## Regeneración en Windows

Con el entorno local activo y en una rama propia basada en origin/codex/ambidiestro, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/ambidiestro -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/ambidiestro --target play --parallel 4
New-Item -ItemType Directory -Force salida/ambidiestro | Out-Null
Copy-Item Ambidiestro/field.*,Ambidiestro/project.godot salida/ambidiestro/
Push-Location salida/ambidiestro
..\..\.venv\Scripts\python.exe ..\..\Ambidiestro\generar.py ..\..\build\ambidiestro\play.exe
..\..\.venv\Scripts\python.exe ..\..\Ambidiestro\verificar.py ..\..\build\ambidiestro\play.exe
..\..\.venv\Scripts\python.exe ..\..\Ambidiestro\evaluar.py ..\..\build\ambidiestro\play.exe
Pop-Location
```

Revisá la reproducción en salida/ambidiestro/project.godot. Puede haber variaciones numéricas respecto de Linux.
