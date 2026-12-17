@echo off
cd /d "%~dp0"
py -3.12 -m venv .venv
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements_pc.txt
if errorlevel 1 goto error
echo Instalacion terminada. Ejecuta iniciar_windows.bat.
pause
exit /b 0
:error
echo No se pudo completar la instalacion. Revisa Python 3.12 de 64 bits e Internet.
pause
exit /b 1
