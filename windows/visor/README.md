# Visor local de FMGPT

Extraé la carpeta de accesos completa una sola vez. Mantené los archivos juntos. Se necesita el entorno de FMGPT Dev ya preparado en C:\GitRepo\FMGPT, con acceso de Git al repositorio privado. Si la ruta cambia, definí FMGPT_REPO. El lanzador carga build\entorno.ps1 si existe. Usa .venv\Scripts\python.exe, Git, CMake, Ninja, clang++ de LLVM-MinGW y Godot 4.7.2. Si Godot está fuera del PATH, definí FMGPT_GODOT con la ruta de su ejecutable.

- **Actualizar.cmd** consulta la rama codex/visor-local en origin. Compila los cambios en Release, regenera las carreras, valida las poses y comprueba F1, F2 y F3 antes de activar la versión y abrirla. La primera compilación incluye Jolt. Las siguientes reutilizan la caché.
- **Abrir.cmd** abre la última versión aprobada por las pruebas sin consultar GitHub. Funciona sin conexión tras la primera actualización.
- **F3, S, 3** permite ver el sprint a 25 km/h a un cuarto de velocidad. C compara con Impulso. Cada cálculo cubre ocho segundos antes de reproducirse.

Los accesos no instalan servicios ni temporizadores. Sólo se descarga código al pedir la actualización. Se ejecuta el código del canal de confianza con los permisos del usuario. No se cambia de rama, no se mezcla con el trabajo local y no se modifica main. Los archivos de cada versión quedan en build/visor junto al puntero activo.txt. Si las pruebas fallan, usá Abrir.cmd y compartí el error con FMGPT Dev.

## Para FMGPT Dev

Para instalar los accesos desde Git sin cambiar la rama local, ejecutá una vez en PowerShell dentro del repositorio.

```powershell
git fetch --no-tags origin refs/heads/codex/visor-local:refs/remotes/origin/codex/visor-local
git archive --format=zip -o build/accesos.zip origin/codex/visor-local windows/visor
Expand-Archive -LiteralPath build/accesos.zip -DestinationPath build/accesos
Start-Process .\build\accesos\windows\visor\Actualizar.cmd
```

Para verificar desde una consola con el entorno activo, usá .venv\Scripts\python.exe build\accesos\windows\visor\visor.py actualizar --sin-abrir. Comprobá que muestra Visor OK y la revisión activada. Los dos accesos se pueden anclar mediante accesos directos del escritorio.

## Publicar

El canal codex/visor-local sigue la línea de Enlace. Cada mejora se desarrolla en su propia rama desde el canal actualizado. Al publicar una versión validada para el visor, avanzá el canal únicamente por avance rápido y confirmá la revisión remota. No fuerces cambios de historia. El lanzador actual espera la estructura de Enlace y Agilidad. Si cambia ese contrato, distribuí también la actualización de los accesos. Las pruebas unitarias se ejecutan con python windows/visor/test_visor.py.
