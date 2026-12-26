@echo off
setlocal
cd /d "%~dp0"
start "" "%~dp0motor\Godot.exe" --path "%~dp0Retorno"
