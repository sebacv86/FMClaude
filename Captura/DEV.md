# FMGPT Dev · Validación de Captura en Windows

Trabajá en C:\GitRepo\FMGPT. Revisá AGENTS.md y el estado antes de cambiar de rama. Si hay cambios ajenos preservalos y no los mezcles con esta tarea. Con el árbol limpio y la rama local de validación todavía libre, ejecutá en PowerShell desde la raíz

```powershell
git fetch origin
git switch -c codex/validacion-captura origin/codex/captura
git status -sb
. .\build\entorno.ps1
.\.venv\Scripts\python.exe -m pip check
cmake -S Agilidad -B build/captura -G Ninja -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_COMPILER=clang++
cmake --build build/captura --target play --parallel 4
New-Item -ItemType Directory -Force salida/captura | Out-Null
Copy-Item Captura/field.*,Captura/project.godot salida/captura/
Push-Location salida/captura
..\..\.venv\Scripts\python.exe ..\..\Captura\jugadas.py ..\..\build\captura\play.exe
..\..\.venv\Scripts\python.exe ..\..\Captura\verificar.py
Pop-Location
```

Verificá el resultado de cada paso antes de continuar. Si ya existe la rama revisá su historial y reutilizala solo si corresponde. Si la activación cambia el directorio, volvé a la raíz. Conservá las referencias de Captura sin sobrescribirlas.

1. Abrí salida/captura/project.godot en Godot 4.7.2 y reproducí el ciclo completo con ventana. Medí por separado tiempo de generación y FPS del visor. Indicá si solo pudiste hacer la prueba sin ventana.
2. Compará con Captura/pruebas.log. Revisá el giro del tronco a máxima velocidad, el pie de apoyo durante la frenada, el choque a los 2,885 s de press y los picos de deslizamiento en ambos duelos. Si difieren los contactos respecto de Linux, registrá el primer instante de divergencia sin relajar los umbrales.
3. Devolvé al usuario resultados, ubicación del visor regenerado y cualquier defecto visible. Si corregís algo, validalo y publicalo en tu rama según AGENTS.md. Sin cambios no hace falta un commit. No modifiques main.
