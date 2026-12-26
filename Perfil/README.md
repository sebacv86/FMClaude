# FMGPT · Perfil

[Video](../videos/Perfil.mp4) · [Pruebas](pruebas.log) · [16 condiciones adicionales por versión](barrido.log)

Abrí Perfil/project.godot con Godot 4.7.2 y pulsá F5. El visor reproduce tres simulaciones precalculadas en CPU a partir de registros de 200 Hz. El reloj indica tiempo de cada jugada.

| Tiempo en el video | Ejercicio |
| --- | --- |
| 0–6 s | Conducción y presión a velocidad real. Ambos llegan a tocar la pelota. |
| 6–10 s | Repetición del giro y la disputa desde otro ángulo a 0,36×. |
| 10–15 s | Dos cambios de dirección en carrera a velocidad real. |
| 15–19 s | Primer giro a 0,41×. Mirá cómo baja la cadera antes de salir. |
| 19–23 s | Segunda disputa con salida diagonal a 0,56×. |

## Modelo

El modo opcional `--perfil` de Agilidad/play.cpp usa las [referencias de carrera de Captura](../Captura/README.md). Estima la posición relativa de la pelota a 220 ms y ajusta la frecuencia del paso, la separación de los pies y el vuelo del botín. La frenada y la aceleración lateral también activan estos ajustes. El defensor orienta el cuerpo hacia la pelota al desplazarse de costado. Ante una aproximación frontal, ambos estiman la distancia de frenado y buscan una salida lateral.

La punta del pie sirve de pivote durante el apoyo. Cuando se cruzan los botines, el que soporta menos peso cede más. La presión cae al acercarse al límite de extensión horizontal de la pierna. Los botines son cinemáticos. La pelota es un cuerpo dinámico independiente en Jolt. No se corrige su trayectoria por posesión. Las columnas 97 y 98 del CSV crudo, contando desde cero, registran el ajuste de cada jugador. La 99 guarda el desplazamiento defensivo lateral normalizado.

En la reconstrucción posterior se flexionan las rodillas al bajar la pelvis, el brazo cercano protege el torso y el opuesto compensa el giro. La inclinación responde a la carga y al impulso de hombros. Los brazos no ejercen fuerza sobre la pelota. Las separaciones se verifican sobre muestras, sin garantía de ausencia de cruces en todos los instantes.

## Qué se midió

En el circuito entre 1,65 y 4,35 s, la frecuencia media estimada por la fase subió de 3,74 a 4,12 pasos/s. En el segundo giro pasó de 24,44 a 8,96 km/h y volvió a 22,13 km/h. Las muestras se toman 750 ms antes y después del punto más cercano al cono.

En los dos duelos de referencia, el máximo recorrido horizontal de la punta durante un apoyo con carga relativa superior a 0,25 bajó de 6,67 a 0,96 cm. Mismas posiciones iniciales, jugadas diferentes. La pelota alcanzó 16,77 m/s en la primera disputa. Queda por calibrar la potencia de esos rechaces.

El barrido cruza cuatro distancias y cuatro fases de zancada del defensor. La mediana del máximo por duelo bajó de 2,52 a 0,14 cm y el peor caso de 49,08 a 0,84 cm. Se mide hasta la primera caída, con 5 caídas en Captura y 1 en Perfil. Los tiempos totales observados difieren. Se usó el barrido para ajustar la descarga, por lo que no constituye validación independiente. Falta comparar con giros y disputas de futbolistas reales. Las tomas principales no incluyen caídas ni recuperación.

## FMGPT Dev en Windows

Desde un árbol limpio, trabajá en una rama propia basada en origin/codex/perfil. Con el entorno local activo, ejecutá en PowerShell desde la raíz

```powershell
cmake -S Agilidad -B build/perfil -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/perfil --target play --parallel 4
New-Item -ItemType Directory -Force salida/perfil | Out-Null
Copy-Item Perfil/field.*,Perfil/project.godot salida/perfil/
Push-Location salida/perfil
..\..\.venv\Scripts\python.exe ..\..\Perfil\generar.py ..\..\build\perfil\play.exe
..\..\.venv\Scripts\python.exe ..\..\Perfil\verificar.py
..\..\.venv\Scripts\python.exe ..\..\Perfil\barrido.py ..\..\build\perfil\play.exe
Pop-Location
```

Revisá salida/perfil/project.godot con ventana. Reportá diferencias frente a Linux, especialmente contactos, deslizamientos y velocidad de salida de la pelota. No sobrescribas las referencias ni modifiques main.
