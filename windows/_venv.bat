@echo off
rem Crea el entorno virtual .venv e instala las dependencias si hace falta
if exist "%~dp0..\.venv\Scripts\python.exe" if exist "%~dp0..\.venv\.instalado" exit /b 0
call "%~dp0_python.bat"
if errorlevel 1 exit /b 1
echo Python encontrado: %PY%
if not exist "%~dp0..\.venv\Scripts\python.exe" (
    echo Creando entorno virtual .venv ^(solo la primera vez^)...
    "%PY%" -m venv "%~dp0..\.venv"
    if errorlevel 1 exit /b 1
)
echo Instalando dependencias ^(solo la primera vez, tarda un poco^)...
"%~dp0..\.venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r "%~dp0..\requirements-dev.txt"
if errorlevel 1 exit /b 1
echo ok> "%~dp0..\.venv\.instalado"
exit /b 0
