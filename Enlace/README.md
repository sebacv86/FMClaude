# FMGPT · Entrenamiento

Elegí el ejercicio en el menú superior o usá Q y E. Espacio pausa, 1, 2 y 3 cambian la velocidad y la barra inferior permite revisar un contacto. Arrastrá para girar y usá la rueda para acercarte. S, C y F1–F3 son exclusivos del sprint.

1. Sprint de Apoyo. Conservamos la referencia de trote y carrera que el usuario evaluó en 8/10.
2. Zigzag sin pelota entre seis postes.
3. Sprint, frenada y salida en sentido contrario.
4. Regate 1 contra 1 de Cadencia.
5. Tres pases y recepciones entre dos jugadores.
6. Salto y cabezazo ante un centro.
7. Conducción entre cinco conos de Ambidiestro.
8. Tiro libre con arquero de Ambidiestro.
9. El loco configurable en vivo.
10. Partido 5 contra 5 en vivo.

Los primeros ocho ejercicios reproducen simulaciones. Los ejercicios 2 y 3 adaptan las pisadas de Apoyo a recorridos programados con inclinación y giro asistidos. Postes y conos son referencias visuales. En 5 y 6 Jolt resuelve la pelota contra botines o cabeza cinemáticos. Las poses del resto del cuerpo son asistidas. Las tomas 4, 7 y 8 conservan los movimientos de las versiones indicadas.

Para regenerar los siete archivos binarios desde el repositorio completo, compilá Agilidad en Release y ejecutá `python ../entrenar.py /ruta/absoluta/a/play` desde Enlace/salida con el entorno activo. El generador verifica los contactos y repite pases y cabezazo sin contacto como prueba de control. Compará los archivos con los de Enlace antes de reemplazarlos. Cada muestra a 100 Hz contiene 203 valores float32 little-endian, siete por transformación para la pelota y catorce segmentos de cada jugador.

## Proporciones y apoyos

El cabezazo y el loco comparten medidas fijas. La cadera y la base del cuello están separadas por 56 cm. Cada muslo y cada pierna desde la rodilla al tobillo miden 43,5 cm entre articulaciones. En el salto, Jolt calcula el contacto con la cabeza según el desplazamiento de la pelvis, la inclinación del torso y la flexión cervical. El visor reconstruye las articulaciones a partir de las rotaciones entre muestras.

En el loco, el alcance horizontal del tobillo se limita después de amortiguar el movimiento del botín. La pelvis baja según el apoyo más exigente y las rodillas se flexionan para mantener ambas longitudes. El torso acompaña la aceleración y el giro. Los brazos se abren bajo presión. Los apoyos se mantienen durante parte de la zancada si el alcance lo permite.

## El loco · de 2 a 5 en posesión y de 1 a 4 locos

Elegí el ejercicio 09. Los dos selectores inician una ronda al cambiar la cantidad de azules o rojos. La configuración inicial es 4 contra 1. Espacio pausa, 1, 2 y 3 cambian el ritmo, R comienza otra ronda con distinta posición inicial del defensor. T alterna entre la vista general y una cámara cercana que sigue los botines y la pelota. Con 3 podés revisar la acción a un cuarto de velocidad. La barra de tiempo y el retroceso se desactivan en vivo. Los números identifican a los jugadores incluso cuando se intercambian las camisetas.

Los azules buscan conservar la pelota. Cada 200 ms evalúan diez opciones de desmarque cerca de su zona, considerando el espacio entre compañeros, la presión y el riesgo de intercepción. El pasador evalúa distancia, perfil y trayectoria del defensor, adelanta el pase y acorta la preparación bajo presión. El receptor y el rojo calculan dónde pueden llegar al balón. El cálculo evalúa seis puntos de la línea de pase y estima cuánto espacio le queda al defensor para interceptar. El receptor busca llegar de costado y amortigua el balón retrasando el pie. La recepción puede fallar.

Sin pelota, el jugador combina pasos laterales, retrocesos, miradas al marcador y giros hacia la siguiente opción. Con presión intenta interponer el cuerpo. El contacto de hombros se aproxima mediante impulsos horizontales entre dos cuerpos de igual masa que afectan la velocidad y la inclinación del tronco.

El interior es la superficie de recepción preferida. La rodilla acompaña la apertura de la cadera. Ante un pase raso frontal y lento el receptor puede levantar el botín y bajar la suela. La prueba clasifica el último contacto antes del dominio a partir de la posición de la esfera respecto de la caja del botín. Cuenta los controles de todos los jugadores, incluidos los robos. Los contactos de canto o punta pueden quedar en Otros.

Si el receptor encuentra una línea libre, calcula cuándo cruzará la pelota y orienta el botín para jugar de primera. El rótulo indica el toque y los dorsales. El contador suma el pase cuando el destinatario controla después de al menos 1,6 m de recorrido neto y sin desvíos de otros jugadores o de las bandas. Los intentos contabilizados requieren contacto con el botín elegido dentro de 50 ms del instante previsto. Una preparación cancelada o un golpe al aire quedan fuera. En esta versión el destinatario de una primera debe controlar antes de volver a pasar.

Cada décima de segundo los rojos revisan quién presiona. Los demás cubren líneas de pase distintas o el centro. El defensor lee la orientación del rival y la trayectoria de la pelota. El portador puede insinuar otra salida, cargar el peso en un apoyo y proteger con el cuerpo antes de girar.

El rojo tiene que tocar la pelota con un botín y mantenerla cerca durante 160 ms seguidos. Se comprueban distancia de hasta 67 cm al centro del jugador, altura de hasta 25 cm y velocidad relativa de hasta 1,85 m/s. El último azul que tuvo dominio pasa a ser el loco. En una intercepción es el pasador, incluso si acaba de jugar de primera. Si el receptor ya había controlado, pasa a ser el receptor. Un desvío solo no cuenta. El panel muestra pases completados, racha actual y cambios de rol.

Godot 4.7.2 ejecuta Jolt a 120 Hz dentro del visor. La pelota de 430 g tiene dinámica libre y colisiona con el piso, las bandas, la red y los botines cinemáticos. La cancha de entrenamiento tiene bandas con base inclinada. Si la pelota queda frenada en la pendiente sin dueño durante 420 ms, los jugadores cercanos retiran los botines y vuelven a disputar después de 520 ms. La gravedad y los contactos resuelven la salida. La locomoción y la pose son asistidas, con separación entre jugadores por dirección de carrera. La IA usa reglas y predicción. El ejercicio no simula choques de cuerpo completo.

Para medir cinco rondas de un minuto desde la raíz ejecutá `godot --headless --path Enlace --fixed-fps 30 --script res://prueba_loco.gd`. Agregá `-- --larga` al final para una ronda continua de cuatro minutos. Se comprueban las uniones y escalas de los cinco jugadores en cada paso físico, con una tolerancia de 0,02 mm para las uniones. Los resultados pueden variar entre plataformas. La prueba corta del actualizador también verifica roles, reinicio, pausa y el comportamiento ante un toque fugaz.

## Sprint · Apoyo

En Windows usá [Actualizar.cmd](../windows/visor/README.md) para recibir esta versión. Las funciones nuevas requieren el binario --apoyo. Los ZIP anteriores conservan su versión original.

### Windows portátil para el sprint

Extraé todo el ZIP. Abrí Abrir.cmd desde la carpeta extraída. Incluye Godot, el motor C++ con Jolt, Python y los datos necesarios para el ejercicio. Todo se ejecuta en tu equipo. No requiere instalar dependencias ni conectarse a internet.

Probá F3, después S y 3. Vas a ver la carrera a 25 km/h en bucle a un cuarto de velocidad. Arrastrá con el botón izquierdo para ver al jugador desde atrás, de frente o de perfil. Usá la rueda para acercarte.

| Control | Acción |
|---|---|
| F1, F2, F3 | Recalcular el primer tramo rápido a 18, 21 o 25 km/h |
| S | Alternar entre la serie completa y el tramo rápido de 2,65 a 4,35 s |
| Espacio | Pausar o continuar |
| Barra inferior | Elegir el instante y pausar |
| Flechas izquierda y derecha | Retroceder o avanzar 5 ms |
| 1, 2, 3 | Velocidad normal, mitad o cuarto |
| V | Alternar vista de perfil y frontal |
| C | Comparar ambos controladores a la velocidad elegida. Volvé a pulsar para ver sólo Apoyo |
| R, H, Esc | Reiniciar el tramo, ocultar la ayuda o salir |

Al abrir, Godot reproduce una carrera calculada previamente. Con F1–F3 se ejecuta otra simulación de ocho segundos en segundo plano. Se calculan la física y la pose de toda la serie antes de reproducirla. La segunda aceleración siempre apunta a 19,8 km/h. El visor guarda la última serie local en los datos de usuario de Godot. Cada nueva sesión comienza con la referencia original.

C muestra Enlace en rojo y Apoyo en azul. F1, F2 y F3 recalculan ambas versiones. Las velocidades en pantalla corresponden a cada simulación en km/h. El visor centra ambos jugadores en horizontal para comparar las poses. Usá la vista individual para observar el contacto con el piso.

## Modelo

El modo --apoyo se limita a la carrera recta sin pelota. A 2000 Hz calcula cinco activaciones aproximadas por pierna para cuádriceps, glúteos, pantorrilla, flexores de cadera e isquiotibiales. El retraso entre activación y relajación, la carga, la fase y una pequeña diferencia fija entre lados modulan el apoyo y el vuelo del pie. El registro extiende las 168 columnas de Impulso con estas diez activaciones.

A 200 Hz, la extensión de una pierna y la flexión de la contraria modulan la pelvis, el giro lumbar y el braceo. El tórax responde al movimiento de los muslos con retardo. La posición de cada botín viene del motor y se conserva al reconstruir el cuerpo. Los botines siguen siendo cinemáticos. Son señales aproximadas y poses asistidas, sin modelo anatómico completo de músculos, tendones y torques. La independencia de la pelota se conserva en los otros ejercicios.

En sprint el botín viaja en una curva de Bézier de grado diez. Parte de la última punta apoyada y se orienta hacia la próxima pisada. Sus tangentes compensan la velocidad de avance a ritmo estable. Durante los cambios de ritmo el controlador recalcula el objetivo. En tierra se acorta el apoyo rápido y se retrasa el giro sobre la punta. Los resultados dependen de un modelo de carga y de trayectorias guiadas.

| Serie de referencia | Enlace | Apoyo |
|---|---:|---:|
| Velocidad media de sprint | 23,91 km/h | 23,92 km/h |
| Diferencia media de flexión de rodilla en trote | 7,70° | 7,66° |
| Diferencia media de flexión de rodilla en sprint | 22,19° | 18,06° |
| Aceleración vertical de pelvis visual, P99 | 22,52 m/s² | 19,10 m/s² |
| Velocidad angular de rodilla, P95 | 892 °/s | 823 °/s |
| Pico de velocidad angular de rodilla | 1417 °/s | 1193 °/s |
| Correlación de giros de pelvis y tórax en sprint | −0,62 | −0,64 |

La correlación indica mayor contrarrotación. Por sí sola no demuestra realismo. Las diferencias absolutas de flexión usan ciclos CMU 35_18 y 143_42 por fase entre 1 y 2 s y entre 3,2 y 4,1 s. La referencia rápida es más lenta que la prueba y se usó en el ajuste, lo que limita la interpretación. La diferencia media de altura de los tobillos a medio ciclo de distancia fue 5,0 mm. La asimetría es una decisión de modelado.

El ensayo adicional velocidades.py verifica las dos piernas en las tres consignas del visor. A 25 km/h el percentil 95 de velocidad angular de rodilla entre 3,35 y 4,10 s pasó de 1086 a 950 °/s. Al repetir a 18,47 km/h para comparar con el segundo ciclo de CMU 143_42 a velocidad similar, la diferencia media de flexión pasó de 13,69° a 13,11°. Son pruebas de desarrollo. La naturalidad visual sigue requiriendo evaluación humana.

The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.

## Desarrollo en Windows desde el repositorio

Con el entorno activo, en PowerShell desde la raíz del repositorio

```powershell
cmake -S Agilidad -B build/enlace -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/enlace --target play --parallel 4
New-Item -ItemType Directory -Force salida/enlace | Out-Null
Push-Location salida/enlace
..\..\.venv\Scripts\python.exe ..\..\Enlace\generar.py ..\..\build\enlace\play.exe
..\..\.venv\Scripts\python.exe ..\..\Enlace\verificar.py
..\..\.venv\Scripts\python.exe ..\..\Enlace\velocidades.py ..\..\build\enlace\play.exe
Pop-Location
godot --headless --path Enlace --script res://prueba.gd
godot --path Enlace
```

Con Godot 4.7.2 también se puede abrir Enlace/project.godot y pulsar F5. Para habilitar F1–F3 desde el repositorio deben existir .venv y el binario en build/enlace. Abrir.cmd corresponde al paquete portátil.

Probá las 16 combinaciones y los cambios de rol con `godot --headless --path Enlace --fixed-fps 30 --script res://prueba_formatos.gd`.

## Partido · 5 contra 5

Elegí el ejercicio 10 o usá Q desde el sprint. También podés ejecutar `godot --path Enlace -- --partido` o reemplazar `--partido` por `--loco` para la ronda. T acerca la cámara a la pelota y R reinicia el encuentro desde el centro con variaciones en las posiciones iniciales de las alas.

**A reinicia el partido en ataque y pone el marcador en cero.** Alterna entre siete posiciones de partida. El delantero arranca cerca del área con la pelota quieta y un rival que lo persigue. La IA toma las decisiones y el juego continúa después del remate. Podés usar 2 o 3 para ver el contacto en cámara lenta.

Cada equipo tiene cuatro jugadores de campo y un arquero. La cancha mide 42 × 25 m y los arcos 3 × 2 m. Se mantienen los equipos cuando cambia la posesión. Un defensor presiona y los otros se ubican entre sus marcas y el arco. Cada 200 ms el equipo reparte profundidad, amplitud y cobertura según la posición prevista de la pelota. La elección favorece mantener el carril anterior y evita ocupar el espacio de otro compañero. Después de un pase lateral el pasador puede continuar la carrera. El defensor que queda tapado por el cuerpo del rival intenta rodearlo y puede retroceder antes de volver a entrar. En los choques de hombros el impulso influye en la orientación del tronco, los brazos y el siguiente apoyo.

El portador elige entre adelantar el pase al desmarque, dar un toque corto hacia el espacio o preparar el remate. El arquero lee la velocidad de la pelota y estima el punto de cruce con su posición. Si decide tirarse, se compromete con ese lado. La estirada, la caída y la incorporación son poses asistidas con huesos de longitud fija. Jolt resuelve los desvíos contra cajas aproximadas en torso, antebrazos y manos, piernas y botines. Para tiros rasos frontales el arquero puede bajar ambas manos, cerrar los guantes y recoger la pelota. La séptima posición de A empieza por el centro, con el defensor desplazado. La pelota parte quieta. La decisión de tirarse, recoger o seguir de pie depende de la trayectoria observada. La postura está asistida y Jolt resuelve el contacto con las superficies de los dos guantes. Al abrirlos el arquero deja la pelota para jugar con el pie. Los atributos individuales y las faltas quedan fuera de esta prueba.

Jolt resuelve los contactos de la pelota durante la jugada. Al salir por completo o entrar al arco se hace una pausa de 1,25 s y se coloca una nueva pelota para el saque. Los reinicios y la colocación de los jugadores son simplificados. El partido es continuo, sin faltas ni final por tiempo.

Ejecutá `godot --headless --path Enlace --fixed-fps 30 --script res://prueba_partido.gd` para simular dos minutos y comprobar equipos, uniones, cruces del arco y saques de ambos lados.

Ejecutá `godot --headless --path Enlace --fixed-fps 30 --script res://prueba_estiradas.gd` para comprobar ambos arcos. Los primeros ocho casos fijan una velocidad inicial sólo en el ensayo para aislar la respuesta a tiros rasos laterales, centrales y desviados. Los siguientes seis usan A y el contacto del delantero con una pelota inicialmente quieta. Las trayectorias y los resultados pueden variar entre sistemas.

El pasador considera la salida que le quedaría al receptor, un apoyo corto bajo presión y la posibilidad de devolver al jugador que continuó la carrera. El rematador elige pie, ajusta el desplazamiento lateral del apoyo y deja margen respecto del palo.

Ejecutá `godot --headless --path Enlace --fixed-fps 30 --script res://prueba_recepcion.gd`. Primero ensaya tiros rasos de 12 m/s hacia ambos arcos, mide la penetración de la esfera en los guantes y comprueba la suelta. Después mide la proyección horizontal del primer remate cinco pasos físicos después del contacto en los seis ataques originales. El séptimo usa una salida central para observar la recogida en juego. Son escenarios de regresión y no estiman una probabilidad de gol.
