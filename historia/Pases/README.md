# Cancha • Pases

Abrí project.godot en Godot 4.7.2 y pulsá F5 para ver los primeros 6,45 s y la repetición. El video ya incluye ambas vistas. Godot interpola las muestras de motion.csv a 200 Hz. La simulación se ejecuta por separado en C++20 con MuJoCo 3.3.7 a 2000 Hz.

Con el SDK de MuJoCo descomprimido en MJ_ROOT, compilá desde esta carpeta en Linux con estos comandos. En Windows se puede usar CMake con la ruta al SDK y colocar mujoco.dll junto al ejecutable. La prueba se hizo en Linux con g++.

    python model.py
    g++ -O2 -std=c++20 -I"$MJ_ROOT/include" sim.cpp "$MJ_ROOT/lib/libmujoco.so.3.3.7" -Wl,-rpath,"$MJ_ROOT/lib" -o pases
    ./pases > contacts.log
    python verify.py

Si se usa el paquete Python de MuJoCo, la biblioteca está directamente en MJ_ROOT. model.py regenera pitch.xml. verify.py comprueba reposo inicial, alternancia e inversión de la velocidad longitudinal. El ejecutable acepta opcionalmente anticipación en segundos y ángulo de compensación del tobillo en radianes. Cambiar estos parámetros puede romper el intercambio.

La pelota parte quieta y libre. El controlador de la pierna derecha acciona cadera, rodilla y tobillo según distancia y velocidad de llegada. El saque inicial se dispara por tiempo. Los dos usan los mismos parámetros sin atributos diferenciados. La pelvis y el apoyo están anclados, y el torso y los brazos son visuales. No hay control de equilibrio, desplazamiento, aerodinámica ni entrenamiento automático. El contacto blando permite hasta 9,76 mm de solapamiento medido entre pelota y botín en esta ejecución. Las dimensiones y los materiales siguen sin calibración experimental.
