@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "MUJOCO_GL=disable"
set "OPENBLAS_NUM_THREADS=1"
echo Generando nuevas jugadas con Jolt y MuJoCo. Espera unos segundos...
if not exist salida mkdir salida
cd salida || goto fallo
"..\python\python.exe" "..\Retorno\jugadas.py" "..\motor\play.exe" || goto fallo
copy /y "..\Retorno\field.gd" . >nul || goto fallo
copy /y "..\Retorno\field.tscn" . >nul || goto fallo
copy /y "..\Retorno\project.godot" . >nul || goto fallo
"..\python\python.exe" "..\Retorno\verificar.py" > pruebas.txt 2>&1
if errorlevel 1 (
 echo Los contactos difieren de la referencia Linux. Revisa salida\pruebas.txt.
 pause
)
if /I "%~1"=="--test" (
  "%~dp0motor\Godot.exe" --headless --path "%~dp0salida" --quit-after 3
  if errorlevel 1 exit /b 1
  exit /b 0
)
start "" "%~dp0motor\Godot.exe" --path "%~dp0salida"
exit /b 0
:fallo
echo No se pudo generar la simulacion. Revisa el mensaje anterior.
pause
exit /b 1
