# FMGPT · Biodinámica

[Video de 20 segundos](../videos/Biodinamica.mp4). Abrí `Biodinamica/project.godot` en Godot 4.7.2 y pulsá F5. Las repeticiones incluidas se calcularon en Linux por CPU.

| Tiempo del video | Ejercicio |
|---|---|
| 0–4 s | Defensor en Retorno a la izquierda y Biodinámica a la derecha, a 0,4×. Se alinean las posiciones horizontales de la pelvis para comparar las zancadas. |
| 4–8,5 s | Conducción, cambio de ritmo y disputa a velocidad real. El indicador de apoyo corresponde al azul. |
| 8,5–12,5 s | Frenada y giro en una segunda disputa a 0,5×. |
| 12,5–15,5 s | La pelota rebota en la tibia derecha del rojo antes de su caída. Cámara lenta a 0,32×. |
| 15,5–20 s | El azul cae, se incorpora y vuelve a tocar la pelota en otra jugada a velocidad real. |

## Modelo

El controlador calcula la altura de la cápsula de cada botín sobre el césped. La carga normal estimada por fase de zancada se atenúa hasta cero a 4 mm del piso. La tracción disponible depende de esa carga con un coeficiente de 0,92. Sin carga no hay propulsión voluntaria. Un choque todavía puede cambiar la velocidad. La huella conserva su orientación durante el apoyo y el talón se levanta pivotando sobre el antepié. El paso alcanza una posición calculada con la velocidad, la aceleración y el desequilibrio.

La postura usa integración vertical filtrada de la carga estimada, límites de alcance de la pierna, caída lateral de pelvis y contrarrotación de hombros según la separación real de los pies. Las rodillas se resuelven por cinemática inversa. Es una aproximación híbrida. La carrera no procede de músculos simulados y la incorporación sigue asistida.

Jolt 5.3.0 integra la pelota a 2000 Hz. Al detectar una caída se calcula la postura con MuJoCo 3.3.7 y se exportan las 13 cápsulas por jugador. En una nueva simulación, Jolt interpola esas poses de 200 Hz desde 240 ms antes de caer hasta el retorno. Los botines normales siguen activos hasta la caída y se sustituyen entonces por los de la postura articulada. Las pasadas se repiten hasta que la diferencia máxima por componente de posición y cuaternión es inferior a 0,002, con un límite de 12 intentos. Se muestra la postura usada para las colisiones. Ninguna pasada corrige la pelota por posesión.

La transferencia es cinemática y en un sentido. El golpe de la pelota no retroalimenta las articulaciones de MuJoCo. Fuera de esa ventana solo los botines interactúan con la pelota. Cada ejercicio abarca 6,25 s y admite una caída por jugador. Es un experimento por pasadas para dos jugadores, todavía sin simulación corporal completa en tiempo real.

## Medición

Las tres primeras condiciones iniciales son las mismas que en Retorno. Se miden ambos jugadores en los primeros 6,25 s de cada ensayo. Se excluyen caídas, velocidades del jugador de 1 m/s o menos y cuadros donde la altura del tobillo alcanza 84 mm en cualquiera de las dos muestras consecutivas. La puntera se mide en el extremo delantero del eje de la cápsula. El conjunto de intervalos cambia al cambiar la marcha.

| Media por intervalo de 5 ms | Retorno | Biodinámica |
|---|---:|---:|
| Intervalos de apoyo plano | 4051 | 3185 |
| Giro absoluto del botín | 75,71 °/s | 0,11 °/s |
| Deslizamiento del tobillo | 4,70 cm/s | 1,44 cm/s |
| Deslizamiento de puntera | 22,25 cm/s | 1,38 cm/s |

En el tercer ensayo, la primera colisión de tibia ocurre a los 3,00 s. La diferencia de posición de la pelota a los 4 s frente al control sin las cápsulas extra es de 2,10 m, incluido el toque posterior del botín. La penetración máxima muestreada en esa tibia durante la transición es de 1,81 mm. El cuarto ensayo agrega la recuperación seguida de un toque del azul a los 6,195 s. El pico de velocidad del azul en esta toma alcanza 26,23 km/h. Los resultados pueden variar entre compiladores.

## Regenerar en Windows

Desde PowerShell en la raíz con CMake, Ninja, LLVM-MinGW y el entorno Python del proyecto disponibles, ejecutá lo siguiente. La generación escribe en salida/bio y preserva las tomas de referencia.

```powershell
cmake -S Biodinamica -B build/bio -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/bio --target play --parallel 4
New-Item -ItemType Directory -Force salida/bio | Out-Null
Copy-Item Biodinamica/field.*,Biodinamica/project.godot salida/bio/
Push-Location salida/bio
..\..\.venv\Scripts\python.exe ..\..\Biodinamica\jugadas.py ..\..\build\bio\play.exe
..\..\.venv\Scripts\python.exe ..\..\Biodinamica\verificar.py
Pop-Location
```

Abrí salida/bio/project.godot para revisar las jugadas nuevas. Los registros originales de Retorno se usan como referencia. El verificador compara la pelota con la salida de Jolt, comprueba longitudes y continuidad, límites de tracción, separación en caídas, retorno a la disputa y métricas de deslizamiento.
