# FMGPT · Pisada

[Video](../videos/pisada.mp4) · Abrí project.godot con Godot 4.7.2 y pulsá F5. Las cuatro jugadas se calcularon en CPU y el visor reproduce sus registros. La barra superior indica el último contacto, incluso si la pelota ya quedó suelta.

| Tiempo | Qué mirar |
|---|---|
| 0–5 s | Apoyo y cambio de dirección entre conos |
| 5–10 s | El rojo corta el toque y el azul recupera |
| 10–16 s | El mismo cruce desde el otro lado a 0,46× |
| 16–22 s | El defensor intercepta la salida |
| 22–30 s | Variante anticipada. El azul sale por el lateral y vuelve a acelerar |

## Selección y física

El banco contiene seis zancadas de cuerpo completo a 100 muestras por ciclo. Son cuatro carreras rectas y dos tramos de giro de las capturas CMU 16_35, 16_51, 16_53, 09_01, 09_04 y 09_11. El filtro descartó 78_06. El archivo pasos.txt contiene velocidad, giro, posición sagital del tobillo, flexión y desplazamiento lateral de rodilla por pierna, tres ángulos de torso y cuatro direcciones de brazo. Para reconstruirlo opcionalmente, ejecutá banco.py con el directorio que contiene los siete [BVH](https://github.com/una-dinosauria/cmu-mocap/tree/master/data). The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

Cada 50 ms el motor C++ compara 66 candidatos por jugador, con fase de apoyo cercana a la actual, posiciones de los pies, velocidad, giro solicitado, previsión a 0,28 ciclos y penalización por discontinuidad. Interpola el resultado y modifica la trayectoria del pie libre antes de resolver los contactos. El apoyo y el gesto de golpeo tienen prioridad. Jolt integra la pelota independientemente. Los botines siguen siendo cinemáticos.

En el registro a 200 Hz, las columnas 108 y 134 desde cero identifican la zancada de cada jugador, seguidas por sus 25 valores filtrados. Python usa esos datos para adaptar altura de pelvis, orientar las rodillas por cinemática inversa y coordinar torso y brazos con los gestos de contacto. Esta parte ocurre después de simular. La cabeza y la zona lumbar dependen del controlador de postura. No hay simulación muscular completa. Las carreras CMU se combinan con las [referencias de fútbol de Gestos](../Gestos/README.md), bajo sus respectivos términos.

## Pruebas

Las 36 combinaciones de posición inicial del defensor se repiten por variante durante 6,25 segundos. Se considera salida si en alguna muestra el azul supera en X al rojo por más de 1 m, está a menos de 1,30 m de la pelota, fue el último en tocarla y la pelota superó los 3 m en X. El criterio admite recuperaciones y ventajas breves. Se registra caída si al menos uno de los jugadores activa el estado de caída. La muestra de video se eligió entre ensayos sin caídas porque este generador todavía no reconstruye el levantamiento.

| Configuración | Salidas | Jugadas con caída |
|---|---:|---:|
| Gestos con el controlador anterior | 4 | 8 |
| Pisada agresiva | 4 | 16 |
| Pisada con anticipación de choques | 1 | 7 |

La IA del atacante elige el lado según el desplazamiento lateral proyectado del defensor. La persecución del defensor utiliza 175 ms de retardo en la observación de la pelota, con colisiones en tiempo real. El segundo modo añade frenado y evasión según la distancia mínima prevista. Las comparaciones incluyen cambios de IA y de locomoción. No se puede atribuir el resultado solo al selector.

El verificador mide el recorrido horizontal de la punta del botín con carga superior a 0,25 en dos muestras consecutivas. Entre 205 apoyos registrados el máximo fue de 2,27 mm. En el zigzag la velocidad angular máxima de rodilla pasó de 968 a 1029 grados/s, y el defensor alcanzó 1852 en una disputa. Queda pendiente suavizar esas transiciones y ampliar las referencias de pasos laterales y frenado.
## Regeneración en Windows

Con el entorno local activo y en una rama propia basada en origin/codex/pisada, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/pisada -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/pisada --target play --parallel 4
New-Item -ItemType Directory -Force salida/pisada | Out-Null
Copy-Item Pisada/field.*,Pisada/project.godot salida/pisada/
Push-Location salida/pisada
..\..\.venv\Scripts\python.exe ..\..\Pisada\generar.py ..\..\build\pisada\play.exe
..\..\.venv\Scripts\python.exe ..\..\Pisada\verificar.py ..\..\build\pisada\play.exe
..\..\.venv\Scripts\python.exe ..\..\Pisada\duelos.py ..\..\build\pisada\play.exe
Pop-Location
```

Revisá la reproducción en salida/pisada/project.godot. Puede haber variaciones numéricas respecto de Linux.
