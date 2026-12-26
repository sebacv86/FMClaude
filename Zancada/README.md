# FMGPT · Zancada

[Video de 26 segundos a 48 fps](../videos/zancada.mp4)

Abrí project.godot en Godot 4.7.2 y pulsá F5. El visor utiliza las cuatro tomas ya calculadas en CPU.

| Tiempo | Qué mirar |
|---|---|
| 0–4 s | Trote a 11,2 km/h |
| 4–10 s | Aceleración, sprint, frenada y nueva salida |
| 10–14 s | Trote a 0,48× |
| 14–18 s | Sprint de perfil a 0,40× |
| 18–22 s | Trote comparado a 1× |
| 22–26 s | Sprint comparado a 1× |

Los dos últimos planos muestran Cadencia en rojo y Zancada en azul. Son simulaciones independientes con la misma orden de velocidad y el mismo reloj. Las velocidades físicas y los instantes de frenada pueden diferir. El visor centra ambas pelvis a una distancia horizontal constante para comparar la acción de las piernas. Para juzgar el contacto con el suelo usá los planos individuales.

## Corrección

En Cadencia, lejos de la pelota el límite horizontal del botín era de 6,95 m/s. Durante un sprint a unos 6,6 m/s, el pie libre apenas podía alcanzar a la cadera. En el tramo de velocidad estable ambos tobillos permanecían detrás del cuerpo.

El modo --zancada se limita al ejercicio sin pelota en línea recta. Calcula cada apoyo en coordenadas del campo. El talón sube sobre la punta del botín y una curva cúbica lleva el pie hacia atrás, arriba y adelante antes de recogerlo para aterrizar. Las curvas de trote y sprint se interpolan según la velocidad. Los objetivos de zancada dependen de la velocidad física y la frecuencia del paso. Se conserva el límite de seguridad de 21 m/s del motor en el pie libre. No se fuerza al botín a alcanzar esa velocidad.

El motor C++ calcula los botines cinemáticos y la tracción con el modelo de apoyo de FMGPT. La geometría del resto del cuerpo se resuelve después. La altura de la pelvis se limita con ambas piernas de 87 cm. Se sincronizan rotación del torso, inclinación, mirada y balanceo de los brazos con la fase del paso. El braceo usa el promedio de cinco ciclos de [Cadencia](../Cadencia/README.md). El nuevo gesto es una adaptación procedural. No hay simulación muscular completa ni cambios en los regates o el balón.

## Comprobaciones

El intervalo de comparación a velocidad estable va de 1,125 a 2,195 segundos. El avance es el promedio del punto más adelantado de cada tobillo relativo al centro de pelvis. El pico angular incluye el arranque y la frenada de toda la toma de ocho segundos.

| Medición | Cadencia | Zancada |
|---|---:|---:|
| Velocidad de trote | 11,16 km/h | 11,16 km/h |
| Avance de tobillo en trote | +26,4 cm | +29,8 cm |
| Velocidad de sprint | 23,62 km/h | 23,74 km/h |
| Avance de tobillo en sprint | −38,0 cm | +42,4 cm |
| Pico angular de rodilla en trote | 881 °/s | 889 °/s |
| Pico angular de rodilla en sprint | 1737 °/s | 1494 °/s |

Como diagnóstico adicional se mide la diferencia media por fase frente a las curvas CMU 35_18 y 143_42 del banco de Cadencia. En trote la diferencia de flexión de rodilla bajó de 12,21° a 8,32°. En sprint aumentó de 25,95° a 27,45°. La referencia rápida promedia 5,20 m/s y el jugador simulado corre a unos 6,60 m/s. La diferencia de velocidad limita esta comparación. Son referencias de desarrollo. Falta una evaluación independiente a igual velocidad.

Se comprueban la continuidad de pelvis y antebrazos, la longitud de los segmentos, el apoyo de la punta del botín, la ausencia de tracción sin carga y la igualdad de las poses de botines con el registro de física. El sprint rojo reproduce el archivo original de Cadencia. El trote anterior se generó con el controlador de Cadencia y la misma consigna nueva de 3,1 m/s.

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Regeneración en Windows

Con el entorno de FMGPT activo desde la raíz del repositorio, en PowerShell

```powershell
cmake -S Agilidad -B build/zancada -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/zancada --target play --parallel 4
New-Item -ItemType Directory -Force salida/zancada | Out-Null
Copy-Item Zancada/field.*,Zancada/project.godot salida/zancada/
Push-Location salida/zancada
..\..\.venv\Scripts\python.exe ..\..\Zancada\generar.py ..\..\build\zancada\play.exe
..\..\.venv\Scripts\python.exe ..\..\Zancada\verificar.py
Pop-Location
```

Se validó en Linux. Pueden existir pequeñas diferencias numéricas entre plataformas.
