# Carrera · Intercepción de una pelota cruzada

Abrí project.godot en Godot 4.7.2 y pulsá F5. Se reproducen dos ensayos independientes y una repetición del segundo a 0,36×. Cada ensayo usa un jugador libre con 13 segmentos, 21 ejes articulares controlados y una pelota de 430 g. Los dos colores distinguen los ensayos. Los conos y las líneas son marcas visuales.

## Física y control

plan.py predice dónde estará la pelota a los 4,45 segundos a partir de su velocidad inicial de rodadura con una simulación de MuJoCo. Reparte la corrección lateral y longitudinal entre las tres últimas pisadas. La longitud de paso aumenta para trotar y se acorta antes de patear. Los ángulos de cadera y los apoyos orientados permiten doblar durante la aproximación. El planificador resuelve iterativamente una referencia de centro de presión y altura del centro de masa, y estima los torques por dinámica inversa. Las fuerzas de referencia sirven para calcular los torques. No se aplican al cuerpo en la simulación.

sim.cpp inicializa la pelota y la postura una vez. Luego aplica torques articulares con límites, corrigiendo a 2 kHz las desviaciones del equilibrio y la orientación de la pierna en vuelo. El único contacto con el entorno físico es el césped. La gravedad, la fricción y los contactos entre cuerpos se resuelven con MuJoCo 3.3.7. Godot interpola las poses registradas a 200 Hz. Los ficheros de apoyo contienen tiempo, cantidad de contactos del jugador con el campo y velocidad horizontal de pelvis en m/s. En los logs, v indica solo la componente longitudinal de la velocidad de la pelota. Su velocidad inicial es transversal.

El plan se calcula antes de cada intento con una hora de encuentro y una curva de aproximación prefijadas. No hay persecución en línea de desvíos, carrera de máxima velocidad, IA táctica ni calibración biomecánica contra capturas humanas. El trote tiene apoyos breves adicionales al aterrizar. Los contactos son blandos y la penetración máxima medida entre botín y pelota fue de 1,76 mm. No se midieron FPS en Windows.

## Reproducir desde fuentes

En Linux con g++, Python, numpy, scipy y mujoco==3.3.7, ejecutar desde esta carpeta

    MJ=$(MUJOCO_GL=disable python -c 'import mujoco, pathlib; print(pathlib.Path(mujoco.__file__).parent)')
    g++ -O2 -std=c++20 -I"$MJ/include" sim.cpp "$MJ/libmujoco.so.3.3.7" -Wl,-rpath,"$MJ" -o carrera
    python generate.py
    python verify.py

generate.py genera ambas referencias, ejecuta el binario y guarda resultados separados. El último plan queda en plan.txt. Para repetir el control con la trayectoria roja y la velocidad azul, cambiar speed.txt a 1.47 y ejecutar ./carrera sin regenerar plan.txt. El jugador deja pasar la oportunidad de remate y solo roza la pelota después. El archivo control.log contiene esa medición. Para regenerar el video en Godot con pantalla disponible y FFmpeg

    godot --audio-driver Dummy --fixed-fps 30 --write-movie toma.avi --quit-after 459
    ffmpeg -i toma.avi -an -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags faststart Carrera.mp4
