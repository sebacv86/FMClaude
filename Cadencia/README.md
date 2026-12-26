# FMGPT · Cadencia

[Video](../videos/cadencia.mp4) · [Resultados por duelo](resultados.csv) · [Origen de cada zancada](indice.txt)

Abrí project.godot en Godot 4.7.2 y pulsá F5. El visor reproduce una simulación calculada en CPU. La etiqueta de color indica el último jugador que tocó la pelota y en la carrera indica velocidad.

| Segundos | Toma |
|---|---|
| 0–6 | Sprint, frenada y nueva aceleración |
| 6–10 | Repetición lateral a 0,44× |
| 10–15 | Recorte del atacante y salida |
| 15–19 | Repetición del cruce a 0,44× |
| 19–24 | Intercepción, recuperación y pérdida |
| 24–30 | Duelo del grupo de reserva |

## Cambios en el motor

El modo --cadencia compara 108 ciclos de cuerpo completo en 11 fases próximas cada 50 ms. Considera posición de botines, velocidad, giro, variación de velocidad y continuidad. Usa la tendencia del ciclo entre las muestras 12 y 87 para evitar confundir la vuelta al inicio con una aceleración. Se seleccionaron 78 ciclos distintos en las cinco simulaciones guardadas, incluido el zigzag de control.

El planificador proyecta el movimiento lateral del defensor 0,48 s, elige una salida, inicia un amague y cambia el ritmo del toque. Ambos jugadores anticipan posibles choques. El defensor conserva los 175 ms de demora perceptiva de Pisada. Los cambios afectan a ambos jugadores, así que la comparación mide el sistema completo.

Los botines cinemáticos afectan a la pelota mediante contacto en Jolt. El nuevo límite de velocidad actúa en el desplazamiento del botín. La pelota se integra independientemente. Python adapta pelvis, rodillas y brazos después de la simulación y penaliza flexiones de rodilla muy rápidas. El banco cubre carreras y giros humanos y se combina con los gestos de fútbol de [Gestos](../Gestos/README.md). No se midieron regates completos contra un rival en laboratorio.

## Comparación reproducible

En cada una de 72 condiciones se probaron ambos controladores durante 6,25 s. Se probaron parámetros sobre las primeras 36 y se reservaron otras 36 con distintas posiciones y fase de zancada. Cada resultado se cuenta una sola vez por jugada.

| Grupo | Controlador | Salida | Sostenida | Alguna caída |
|---|---|---:|---:|---:|
| Ajuste | Pisada | 4 | 2 | 16 |
| Ajuste | Cadencia | 24 | 17 | 12 |
| Reserva | Pisada | 8 | 2 | 16 |
| Reserva | Cadencia | 12 | 9 | 14 |

Salida exige superar al rival por más de un metro en X, ser el último en tocar la pelota, tenerla a menos de 1,30 m y que haya avanzado más de 3 m. Sostenida exige 41 muestras consecutivas a 200 Hz y ninguna caída de los dos jugadores en todo el ensayo. Puede haber una recuperación previa. Las tomas de video son ejemplos seleccionados sin caídas. El generador de poses todavía no incorpora el levantamiento de Retorno.

En carrera se registraron 23,7 km/h, una reducción hasta 3,5 km/h y otra aceleración hasta 24,1 km/h. El pico angular de rodilla durante la carrera fue de 1737 grados/s. En el zigzag bajó de 1029 a 802 grados/s, aunque la deriva máxima de la punta del botín con carga superior a 0,25 subió de 2,19 a 7,13 mm. El peor apoyo fue el derecho entre 13,355 y 13,595 s. Las cifras de rodilla se calculan con las distancias entre cadera y tobillo y dos segmentos de 43,5 cm.

## Procedencia

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

Se revisaron 93 archivos [CMU en BVH de cgspeed](https://github.com/una-dinosauria/cmu-mocap/tree/master/data) a 120 Hz. De ellos, 73 aportaron ciclos válidos. Para regenerar el banco opcionalmente, reuní los archivos de fuentes.txt en una carpeta y ejecutá desde Cadencia en una copia de trabajo

```text
python banco.py RUTA_BVH > indice.txt
```

El índice informa por fila el archivo, inicio, fin excluido, velocidad media en m/s, giro medio en rad/s y cambio de velocidad en m/s. Se conserva el orden de fuentes.txt. Para la simulación basta el banco derivado pasos.txt.

## Regeneración en Windows

Con el entorno local activo y en una rama propia basada en origin/codex/cadencia, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/cadencia -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/cadencia --target play --parallel 4
New-Item -ItemType Directory -Force salida/cadencia | Out-Null
Copy-Item Cadencia/field.*,Cadencia/project.godot salida/cadencia/
Push-Location salida/cadencia
..\..\.venv\Scripts\python.exe ..\..\Cadencia\generar.py ..\..\build\cadencia\play.exe
..\..\.venv\Scripts\python.exe ..\..\Cadencia\verificar.py ..\..\build\cadencia\play.exe
..\..\.venv\Scripts\python.exe ..\..\Cadencia\duelos.py ..\..\build\cadencia\play.exe
Pop-Location
```

Revisá la reproducción en salida/cadencia/project.godot. Puede haber variaciones numéricas respecto de Linux.
