@echo off
setlocal
cd /d "%~dp0"
set "OPENBLAS_NUM_THREADS=1"
start "" "%~dp0motor\Godot.exe" --path "%~dp0Enlace"
