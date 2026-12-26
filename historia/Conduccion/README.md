# Cancha · Conducción con Jolt

La toma continua dura 10,7 s. Después se repiten los últimos dos segundos a 0,335×. Abrí project.godot en Godot 4.7.2 para reproducir la toma con F5. La escena usa run.csv y result.csv. El contador muestra el avance longitudinal de la pelota hasta el remate. La velocidad corresponde a la pelvis del jugador suavizada en el tiempo y pasa a la pelota al rematar. El indicador de toque permanece iluminado 130 ms para que se vea.

## Modelo

Jolt Physics 5.3.0 calcula la pelota como esfera dinámica libre de 430 g y 11 cm de radio. Hay gravedad, resistencia cuadrática del aire, fricción, par de resistencia a la rodadura, suelo, postes, travesaño y superficies rígidas aproximadas para la red. Los coeficientes son experimentales. El giro aerodinámico y la deformación de la red no están modelados.

course.txt fija tiempos y objetivos de entrenamiento. El planificador C++ ensaya distintos movimientos de botín en copias del mundo para aproximar los toques y apuntar al arco. gait.py enlaza las pisadas y los golpes. En la ejecución definitiva replay crea una pelota nueva en reposo y avanza 21 600 pasos de 0,5 ms sin reasignarle la posición, velocidad ni orientación. Solo los dos botines cinemáticos reciben poses y velocidades programadas. Los contactos de Jolt determinan la trayectoria final. La cinemática inversa de pose.py reconstruye las piernas según la pelvis y los tobillos. El tren superior es procedural. En esta prueba el cuerpo no recibe el impulso opuesto del choque y el jugador no improvisa ante obstáculos. Jolt y Godot trabajan por separado. La escena visualiza un registro a 200 Hz.

## Comprobaciones

verify.py mide los datos de la jugada, el cruce completo de la línea y dos ejecuciones de control. Sin contactos la pelota permanece quieta. Retirando los botines tras cinco toques se frena por sí sola en x = 17,07 m. En ball.csv las columnas son tiempo, posición xyz, cuaternión wxyz, velocidad xyz, velocidad angular xyz, contacto con botín (0 ninguno, 1 izquierdo, 2 derecho) y contacto acumulado con el fondo de red. verified.log y contacts.log contienen las mediciones.

## Regenerar en Linux

Usé GCC 14, CMake, Ninja, Python con numpy y scipy, Godot 4.7.2 y FFmpeg. JOLT_ROOT debe apuntar al código fuente descomprimido de https://github.com/jrouwe/JoltPhysics/releases/tag/v5.3.0. No se necesita una GPU de entrenamiento. Variaciones del compilador o de la precisión pueden cambiar el contacto de un toque posterior.

    cmake -S . -B build -G Ninja -DJOLT_ROOT="$JOLT_ROOT" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
    cmake --build build -j4
    build/play > design.log
    python gait.py
    build/play run > contacts.log
    build/play run 1
    build/play run 2
    python pose.py
    python verify.py
    godot --audio-driver Dummy --fixed-fps 30 --write-movie jugada.avi --quit-after 501
    ffmpeg -i jugada.avi -an -pix_fmt yuv420p -c:v libx264 -crf 15 -movflags +faststart Conduccion.mp4
