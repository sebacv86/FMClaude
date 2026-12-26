# FMGPT · Agilidad

[Video de 27 segundos](../videos/Agilidad.mp4) · [Mediciones](pruebas.log)

Abrí `Agilidad/project.godot` en Godot 4.7.2 y pulsá F5. Godot reproduce las simulaciones guardadas a 200 Hz. Los tiempos del visor corresponden a cada ejercicio.

| Segundo de inicio | Qué observar |
|---|---|
| 0 | Circuito completo a velocidad real, dos giros de 90° y parada entre conos. |
| 7,25 | Comparación a 0,27×. Rojo usa el controlador y la postura de Biodinámica 1. Azul usa Agilidad. Se alinean las posiciones horizontales de pelvis para comparar el gesto. |
| 10,25 | Primer giro a 0,37×. Los indicadores muestran la carga estimada en cada pie. |
| 14,25 | Vista frontal a 0,43×. Se aplica un impulso de prueba lateral a los 1,25 s del ejercicio. |
| 17,25 | Duelo autónomo a velocidad real, con pelota de Jolt y seis contactos en la ejecución de referencia. |
| 23,50 | Última frenada a 0,49×. |

## Qué cambió

El circuito tiene tres destinos, en metros, (10, −4), (10, 4) y (21, 4). El corredor comienza en (−1,23, −4). El controlador decide cada 25 ms. La velocidad de entrada depende de la distancia restante, un margen de anticipación de 140 ms y la velocidad admisible de salida. La pierna exterior amplía la base de apoyo y contribuye más al impulso transversal. La aceleración sigue limitada por el agarre y la carga estimada en cada botín. La suela deja de girar antes de cargar el peso. Al salir, el talón se eleva alrededor del antepié.

La rodilla sigue la orientación del botín y la cadera. La pelvis anticipa los límites de extensión mediante una envolvente de 200 ms para amortiguar saltos verticales. La mirada sigue la salida de la curva en el circuito y la pelota en el duelo. El torso gira parcialmente hacia la salida, mientras los hombros contrarrotan con la cadera. Los brazos se abren de forma asimétrica para equilibrar el giro.

Los parámetros de carrera recta combinan el modelo anterior con la cadencia y la fracción del ciclo en apoyo de la [tabla 1 de Journal of Experimental Biology, 2023](https://doi.org/10.1242/jeb.246437). A 7 m/s la referencia registra 3,80 pasos/s y 161 ms de apoyo. Durante un tramo corto a unos 6,65 m/s el modelo registra 3,70 pasos/s y unos 150–155 ms de carga. La preparación del giro sigue el principio de repartir la desaceleración y el cambio de orientación entre pasos, estudiado en futbolistas por [Havens y Sigward](https://pubmed.ncbi.nlm.nih.gov/25149902/). Son referencias para el diseño. No se usó captura de movimiento ni se validó clínicamente el modelo.

## Comparación reproducible

Las ejecuciones `old` y `route` reciben los mismos destinos y un incremento lateral de velocidad de 0,90 m/s a los 1,25 s, equivalente a un impulso de 72 N·s para 80 kg. La primera usa el algoritmo de marcha anterior y un seguidor de destinos sin la anticipación nueva. Las dos calculan su propia trayectoria. El exceso de giro mide la mayor distancia recorrida más allá de la línea del cono en el eje de entrada antes del destino siguiente.

| Medida con impulso | Anterior | Agilidad |
|---|---:|---:|
| Velocidad máxima | 25,24 km/h | 24,55 km/h |
| Exceso del primer giro | 131 cm | 66 cm |
| Exceso del segundo giro | 146 cm | 63 cm |
| Distancia final al objetivo | 10,3 cm | 4,9 cm |
| Pico vertical de la pelvis | 2,54 m/s | 1,04 m/s |
| Pico de velocidad angular de rodilla | 2951 °/s | 1973 °/s |

En el control sin impulso (`steady`) el siguiente apoyo izquierdo llega a 1,57 s. Con el impulso llega a 1,52 s y cambia de lugar. En el duelo se mide más deslizamiento de puntera durante el apoyo plano del azul que en el circuito, 15,13 frente a 0,15 mm/s de media. El criterio de apoyo plano usa dos muestras consecutivas con tobillo por debajo de 84 mm y velocidad del corredor superior a 1 m/s.

El motor es híbrido. La locomoción es un controlador planar con pies cinemáticos y postura reconstruida por cinemática inversa. El filtrado de postura usa muestras futuras durante el procesamiento de la repetición. El empujón es una perturbación externa controlada. La pelota se mueve por contactos y fuerzas en Jolt a 2000 Hz. Estas pruebas se concentran en recuperar el equilibrio de pie. Si una ejecución produce una caída, el generador de estos ejercicios la marca como inesperada. Para probar caída y retorno se conserva el experimento [Biodinámica](../Biodinamica/README.md). El circuito y el duelo son ejercicios separados.

## Regeneración en Windows

Desde la raíz del repositorio en PowerShell, con el entorno de FMGPT Dev activo, CMake, Ninja, LLVM-MinGW y las dependencias de Python instaladas, ejecutá

```powershell
cmake -S Agilidad -B build/agilidad -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/agilidad --target play --parallel 4
New-Item -ItemType Directory -Force salida/agilidad | Out-Null
Copy-Item Agilidad/field.*,Agilidad/project.godot salida/agilidad/
Push-Location salida/agilidad
..\..\.venv\Scripts\python.exe ..\..\Agilidad\jugadas.py ..\..\build\agilidad\play.exe
..\..\.venv\Scripts\python.exe ..\..\Agilidad\verificar.py
Pop-Location
```

Abrí `salida/agilidad/project.godot` para ver la nueva ejecución. Las referencias incluidas se generaron en Linux por CPU. Las diferencias de compilador pueden afectar el resultado de las disputas.
