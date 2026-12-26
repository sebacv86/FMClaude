# Cancha · Pase y devolución

El archivo Libre.mp4 muestra la simulación seguida de una repetición a 0,32×. Abrir project.godot con Godot 4.7.2 permite ver el mismo ejercicio en bucle con F5. La escena lee motion.csv desde el proyecto.

## Modelo y control

Dos futbolistas de aproximadamente 1,80 m de pie y 74,44 kg, de iguales capacidades, con 13 cuerpos rígidos cada uno. Cada pelvis tiene seis grados de libertad sin apoyo externo y hay 19 ejes articulares controlados por jugador. Cada muslo y cada pierna inferior mide 43,5 cm entre articulaciones. Cabeza de unos 25 cm, ancho de hombros de unos 49 cm y botines de 27,6 cm. La postura flexionada reduce la estatura visible.

plan.py calcula una referencia de pasos y un golpeo por jugador. Calcula ángulos por cinemática inversa y corrige la trayectoria de la pelvis mediante dinámica inversa y un objetivo de centro de presión que se desplaza entre pies. plan.txt contiene posiciones, velocidades, torques y reparto de peso de referencia cada 5 ms.

sim.cpp inicializa la postura una sola vez. A partir de ahí solo aplica torques internos limitados a las articulaciones. Suma correcciones por error de postura y velocidad y una corrección de tobillos por desviación horizontal de pelvis. MuJoCo calcula la evolución a 2000 Hz. Los pies tienen contacto con el suelo por fricción. Las 27 poses mundiales de cada muestra incluyen la pelota y se reproducen en Godot a partir de datos de 200 Hz.

El ejercicio es específico para una posición inicial. La carrera de aproximación se limita a tres pasos cortos. El segundo jugador arranca 0,84 s después del primero. La última recepción es un rebote pasivo contra el pie. No hay búsqueda libre de la pelota, postura adaptativa ante empujones grandes, sistema de atributos ni IA táctica. Las colisiones usan formas simplificadas y contactos blandos. El solapamiento de 2,10 mm corresponde al máximo de pelota contra botín en esta ejecución. El rendimiento en Windows a 60 FPS sigue pendiente de medición.

## Reproducir la física

Se incluyen pitch.xml y plan.txt para compilar sin regenerar el plan. En Linux con g++ y el paquete de Python mujoco 3.3.7 instalado junto con numpy y scipy, ejecutar en esta carpeta

    python plan.py
    MJ=$(MUJOCO_GL=disable python -c 'import mujoco, pathlib; print(pathlib.Path(mujoco.__file__).parent)')
    g++ -O2 -std=c++20 -I"$MJ/include" sim.cpp "$MJ/libmujoco.so.3.3.7" -Wl,-rpath,"$MJ" -o libre
    ./libre > contacts.log
    python verify.py

También se incluye CMakeLists.txt para configurar con -DMJ_ROOT apuntando al SDK de MuJoCo. En Windows colocar mujoco.dll junto al ejecutable. Esta variante no se probó. Cambiar el argumento opcional de libre modifica el desfase del segundo jugador y puede hacerle errar la patada.
