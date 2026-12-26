# Cancha 01

Abrí Cancha.html en Edge o Chrome con aceleración gráfica. Todo funciona localmente. Para regenerarlo desde laboratorio con Node 22, ejecutá `npm ci`, `node test.mjs` y `node build.mjs`.

El lanzamiento comienza después del impacto hipotético. La pelota tiene 430 g y radio de 11 cm. La física avanza a pasos de 1 ms. El aire, el césped y los impactos usan coeficientes tentativos. La colisión con el marco se resuelve por impulsos y corrección de penetración discreta. El ensayo se detiene al cruzar la línea, salir de la zona de prueba o alcanzar 9,5 s simulados. El reloj descarta las demoras superiores a medio segundo por cuadro. Las líneas del campo son referencias visuales. No hay red ni jugadores.

Para comparar el efecto, seleccioná Lateral o Aérea y alterná Recto y Con efecto. Registrá FPS y tiempo real en Windows. Próxima prueba propuesta para el motor definitivo en C++ con MuJoCo o Jolt, medir 1, 2 y 22 cuerpos articulados con contactos y atributos en 50. Comparar el tiempo de física por cuadro con el presupuesto total de 16,67 ms a 60 FPS.
