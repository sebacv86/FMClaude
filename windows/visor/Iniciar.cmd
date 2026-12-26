@echo off
setlocal
if not defined FMGPT_REPO set "FMGPT_REPO=C:\GitRepo\FMGPT"
set "FMGPT_SCRIPT=%~dp0visor.py"
set "FMGPT_ACCION=%~1"
cd /d "%FMGPT_REPO%" || goto fallo
powershell.exe -NoProfile -Command "$ErrorActionPreference='Stop'; if(Test-Path -LiteralPath '.\build\entorno.ps1'){. .\build\entorno.ps1}; Set-Location -LiteralPath $env:FMGPT_REPO; if(-not $env:FMGPT_GODOT){$g=Get-Command godot.exe,godot4.exe,Godot_v4*.exe -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1; if($g){$env:FMGPT_GODOT=$g.Source}}; & '.\.venv\Scripts\python.exe' $env:FMGPT_SCRIPT $env:FMGPT_ACCION; exit $LASTEXITCODE"
if errorlevel 1 goto fallo
exit /b 0
:fallo
echo FMGPT no pudo completar la operacion. Conserva el mensaje para FMGPT Dev.
pause
exit /b 1
