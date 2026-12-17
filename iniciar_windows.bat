@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Ejecuta instalar_windows.bat primero.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" iniciar_app.py
pause
