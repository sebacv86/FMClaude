# FMGPT

[Actualizar y abrir el visor local en Windows](windows/visor/README.md)

[Entrenamiento · diez ejercicios con El loco configurable y partido 5 contra 5 en vivo](Enlace/README.md)

[Impulso · transferencia de peso y cambios de ritmo](Impulso/README.md) · [Video comparativo](videos/impulso.mp4)

[Zancada · trote y sprint sin pelota](Zancada/README.md) · [Video comparativo](videos/zancada.mp4)

[Cadencia · frenadas, aceleración y uno contra uno](Cadencia/README.md) · [Video](videos/cadencia.mp4)

[Pisada · motion matching y duelos](Pisada/README.md) · [Video](videos/pisada.mp4)

[Gestos · recepción, cortes, remates y estiradas](Gestos/README.md) · [Video](videos/gestos.mp4) · [Antes y después](videos/comparativa.mp4)

[Ambidiestro · conducción, remates y aterrizaje](Ambidiestro/README.md)

[Cancha · trote, sprint, tiros libres, zigzag y disputas](Cancha/README.md)

[Perfil · apoyos, giros y disputas](Perfil/README.md) · [Video de 23 segundos](videos/Perfil.mp4)

[Captura · carrera con referencias humanas](Captura/README.md) · [Video de 23 segundos](videos/Captura.mp4) · [Validación en Windows](Captura/DEV.md)

[Contacto · torso, brazos y rodillas](Contacto/README.md) · [Video de 23 segundos](videos/Contacto.mp4)

[Agilidad · carrera, frenada y giro](Agilidad/README.md) · [Video de 27 segundos](videos/Agilidad.mp4)

[Experimento de biodinámica](Biodinamica/README.md) · [Comparación en video](videos/Biodinamica.mp4)

Motor experimental de fútbol en 3D. La versión actual es **Retorno**, un duelo 1 contra 1 con pelota independiente, carrera, pérdida de equilibrio, caída y vuelta a la jugada.

[Video de Retorno](videos/Retorno.mp4) · [Cómo funciona](Retorno/README.md) · [Pruebas](Retorno/pruebas.log)

## Windows x64

[**Descargar FMGPT para Windows x64**](https://github.com/sebacv86/FMGPT/archive/refs/heads/windows-x64.zip)

Extraé el ZIP entero, ejecutá **Preparar.cmd** una vez y esperá a que se abra el visor. El lanzador une las cuatro partes y comprueba la integridad del paquete. En la carpeta FMGPT-Windows, **Abrir.cmd** muestra las jugadas guardadas y **Simular.cmd** recalcula las tres por CPU.

[Ver los archivos de la distribución](https://github.com/sebacv86/FMGPT/tree/windows-x64)

Para ejecutar desde este repositorio, abrí Retorno/project.godot en Godot 4.7.2 y pulsá F5. La reproducción usa los datos incluidos. Para compilar desde cero usá Visual Studio 2022 con desarrollo de escritorio C++, CMake 3.22 o posterior y Python 3.12 de 64 bits. Jolt 5.3.0 está incluido en terceros/Jolt. Desde PowerShell en la raíz del proyecto ejecutá

```powershell
cmake -S Retorno -B build -G "Visual Studio 17 2022" -A x64
cmake --build build --config Release --target play --parallel 4
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Push-Location Retorno
..\.venv\Scripts\python.exe verificar.py
Pop-Location
```

Para generar datos nuevos sin modificar los archivos del repositorio ejecutá desde la raíz

```powershell
New-Item -ItemType Directory -Force salida
Copy-Item Retorno\field.gd,Retorno\field.tscn,Retorno\project.godot salida
Set-Location salida
..\.venv\Scripts\python.exe ..\Retorno\jugadas.py ..\build\Release\play.exe
..\.venv\Scripts\python.exe ..\Retorno\verificar.py
```

Abrí salida/project.godot. El controlador y la pelota se calculan en C++ con Jolt. MuJoCo calcula las caídas. La incorporación es asistida y el visor reproduce las jugadas después del cálculo. Durante la caída y la incorporación, el jugador no interactúa con la pelota. El archivo de pruebas comprueba la separación en las tomas elegidas.

## Historial

Se importaron las etapas conservadas en la sesión, con un commit por etapa. Cada directorio mantiene sus datos y requisitos originales. Los binarios temporales de Linux, dependencias instaladas y ZIP duplicados quedaron fuera.

| Carpeta | Contenido |
| --- | --- |
| historia/laboratorio y [Cancha.html](historia/Cancha.html) | Prototipo web |
| historia/Pases, Libre, Carrera y Sprint | Pases, cuerpo libre y desplazamientos |
| historia/Conduccion y Autonoma | Conducción, desvío y recuperación |
| historia/Duelo y Regate | Rival, amague y choque de hombros |
| historia/Peso | Apoyo y dinámica de las caídas |
| Retorno | Versión actual |
| videos | Diez demostraciones MP4 |

El código de Jolt conserva su licencia en terceros/Jolt/LICENSE. Para los prototipos históricos comprobá el README de cada carpeta antes de regenerarlos.
