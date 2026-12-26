# Cancha · Velocidad y reacción

Sprint.mp4 contiene dos pruebas y una comparación. Godot 4.7.2 reproduce las trayectorias guardadas con F5. El video se exportó a 1280 × 720 y 30 FPS. El montaje final en paralelo se hace con FFmpeg.

## 01 · Carrera lanzada

El modelo comienza corriendo. sprint.py usa la geometría, masas, momentos de inercia y articulaciones del humanoide de MuJoCo. Optimiza la trayectoria del cuerpo completo y las reacciones del césped por colocación directa, con CasADi e IPOPT. La malla de 149 instantes tiene intervalos de 30 ms. Las ecuaciones de Lagrange se discretizan con diferencias centradas. Las seis ecuaciones de la pelvis libre exigen equilibrio dinámico y las otras 21 dan torques articulares acotados. El calendario de apoyos, la trayectoria y los ritmos deseados son referencias del ejercicio. Hay restricciones de fricción, orientación y permanencia de la punta del botín en los apoyos. El talón puede elevarse. El contacto y la separación de las piernas son aproximados.

Esta prueba calcula una maniobra completa sin pelota fuera de línea. No es una prueba de seguimiento de esos torques con mj_step ni demuestra estabilidad ante empujones. view.py interpola las coordenadas articulares, reconstruye las poses de los 13 segmentos con la cinemática de MuJoCo y mide la velocidad horizontal del centro de masa. El indicador suaviza la velocidad con una ventana gaussiana de sigma 60 ms. La malla incluye un intervalo inicial y otro final de margen.

## 02 · Pelota desviada

La prueba reactiva conserva el trote de la versión anterior. Se simula en C++ con MuJoCo 3.3.7 a 2000 Hz. Un poste cilíndrico desvía la pelota por contacto. La referencia de encuentro inicial ignora el poste. Cada 50 ms se estima el punto de llegada a partir de posición, velocidad y desaceleración por rodadura. El controlador mezcla seis referencias de pasos y torques según el error longitudinal y lateral. Los ajustes se filtran y la corrección de equilibrio sigue activa. Solo se aplican torques internos al jugador. No se modifica el estado de la pelota tras el lanzamiento. El aro indica una predicción y no afecta la física.

La respuesta está limitada a un corredor de intercepción y a un tiempo de llegada aproximado de 4,45 s. Los seis planes cubren variaciones de −30 a +15,5 cm en x y de −22,5 a 0 cm en y. Se satura la corrección fuera de ese rango. No se incluye una política general de persecución. El período de 50 ms es de tiempo simulado. El renderizado está separado del controlador.

trial0 no tiene poste. trial1 incluye el poste y la corrección. trial2 usa el mismo poste y desactiva únicamente el ajuste de la referencia. En los registros de cada prueba, v es la velocidad longitudinal de la pelota. target1.csv contiene tiempo, pronóstico x e y, pesos objetivo x e y y pesos efectivos. sweep.log registra ocho ensayos con desvíos a ambos lados de la trayectoria. Son variaciones pequeñas del mismo ejercicio.

## Reproducción

Se incluye move.npy con el resultado de la optimización. No es necesario resolverla de nuevo para abrir la escena. En Linux, con g++ y Python 3.12 más numpy, scipy, casadi 3.8.2 y mujoco 3.3.7, ejecutar desde la carpeta del proyecto

    python view.py
    for i in 0 1 2 3 4 5; do python plan.py 1.52 "$i"; done
    sh trials.sh
    sh sweep.sh >sweep.log
    python verify.py
    sh movie.sh /tmp

Para recalcular la primera trayectoria, ejecutar python sprint.py antes de view.py. La solución es numérica y depende de la versión de IPOPT. verify.py mide los residuos en los nodos interiores, torques, apoyos, velocidades, giro y respuesta al desvío. Las pruebas se hicieron en Linux. El rendimiento en Windows y la simulación simultánea de múltiples jugadores no están validados.

## Alcance de la validación

El optimizador se detuvo a las 75 iteraciones sin certificar un óptimo. El máximo residuo no escalado de las restricciones fue 3,79 × 10⁻⁵. Las pruebas independientes sobre las muestras interiores dieron residuos de fuerza inferiores a 0,012 N y torques dentro de los límites del modelo. El informe de ejecución está en solver.log. Estos umbrales solo describen la solución discreta, sin validación contra movimiento humano medido.

La interpolación cúbica original entre muestras de 30 ms producía hasta 13,43 mm de solapamiento del botín con el suelo. interpolate.py compensa el exceso en las poses de visualización mediante flexión geométrica de las rodillas y ajustes de cadera y tobillo. No mueve la pelvis ni la pelota. El chequeo de las poses de visualización a 200 Hz con limits.py encuentra menos de 0,001 mm en los colisionadores. Es una corrección visual de la carrera calculada. No modifica el ejercicio con pelota ni garantiza ausencia de intersecciones en los polígonos de la ropa o entre muestras.
