# FMGPT · Contacto

[Video de 23 segundos](../videos/Contacto.mp4) · [Comparación simultánea](../videos/Comparacion-Contacto.mp4) · [Mediciones](pruebas.log)

Abrí `Contacto/project.godot` con Godot 4.7.2 y pulsá F5 para reproducir las tomas calculadas en CPU. El visor interpola los registros de 200 Hz. El reloj del visor indica tiempo de simulación.

| Video | Ejercicio |
| --- | --- |
| 0–6 s | Disputa en carrera, choque de hombros y lucha por el segundo toque, a velocidad real. |
| 6–9 s | Misma jugada con el cálculo de postura de Agilidad a 0,42×. |
| 9–12 s | Nueva postura a 0,42×, con los mismos registros de botines, pelota y choques y la misma cámara. |
| 12–17 s | Control de zancada, frenada y giro a 0,5×. |
| 17–23 s | Segundo duelo a velocidad real, con las posiciones iniciales de Agilidad. |

## Modelo

- El modo optativo `--contact` de Agilidad/play.cpp da al conjunto de hombros un grado de libertad de rotación respecto de la pelvis. El controlador estima la cercanía del rival a 115 ms. La magnitud del impulso normal depende de las palancas de contacto y el momento de inercia elegido (3,9 kg m²). El impulso cambia la velocidad de ambos cuerpos y la velocidad angular de cada torso. Un resorte amortiguado devuelve los hombros hacia la orientación activa.
- El botín inicia el despegue de talón antes y enlaza ese movimiento con la recogida de la pierna. En la reconstrucción, cinco iteraciones de Gauss-Newton ajustan la altura de pelvis dentro de un margen de −32 a +28 mm, condicionado por el alcance de ambas piernas. Se penalizan los cambios bruscos de flexión. Las piernas conservan dos segmentos de 435 mm y los tobillos permanecen en las posiciones de Jolt.
- La zona lumbar y el tórax se orientan por separado. El balanceo de brazo y antebrazo, la elevación del hombro y el repliegue al acercarse un rival tienen respuestas amortiguadas. Un ajuste iterativo separa codos y manos de los brazos y del torso rival. La cámara de la comparación mantiene el mismo encuadre.
- Jolt sigue integrando la pelota a 2000 Hz. El cálculo de postura usa el registro de simulación, incluida la posición de la pelota, y nunca escribe en el estado de la pelota. Los hombros se resuelven en el plano horizontal. La postura final de columna y brazos es una reconstrucción posterior con filtros temporales que usan cuadros futuros. Los brazos no devuelven impulsos al rival. Las distancias de prueba muestrean ejes y no prueban ausencia de intersecciones entre mallas. Estos ejercicios no incluyen caídas.

## Cómo leer los resultados

En `press`, el control comparte la simulación y utiliza el cálculo de postura anterior. Para el azul, el máximo de velocidad angular del torso pasa de 438 a 317 °/s y el máximo entre brazos y antebrazos de 2395 a 911 °/s. En el rojo pasan de 302 a 272 y de 1020 a 825 °/s. La comparación aísla el efecto de la postura. En `duel` y `steady` se compara con los archivos originales de Agilidad. Al cambiar el controlador también pueden cambiar las trayectorias. En la carrera libre el pico de torso queda prácticamente igual (186 a 187 °/s). La velocidad angular por sí sola no mide la naturalidad.

## Regenerar desde Windows

Con las herramientas de FMGPT Dev en PATH y el entorno Python del repositorio listo, ejecutá desde la raíz en PowerShell

```powershell
cmake -S Agilidad -B build/contacto -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/contacto --target play --parallel 4
New-Item -ItemType Directory -Force salida/contacto | Out-Null
Copy-Item Contacto/field.*,Contacto/project.godot salida/contacto/
Push-Location salida/contacto
..\..\.venv\Scripts\python.exe ..\..\Contacto\jugadas.py ..\..\build\contacto\play.exe
..\..\.venv\Scripts\python.exe ..\..\Contacto\verificar.py
Pop-Location
```

Abrí salida/contacto/project.godot para ver los resultados locales. Las referencias se generaron en Linux. Los contactos pueden variar entre compiladores. El generador marca como inesperada una caída en estos tres ejercicios.
