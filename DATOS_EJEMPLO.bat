@echo off
title GestiTaller - datos de ejemplo
cd /d "%~dp0"
call "%~dp0windows\_venv.bat"
if errorlevel 1 (
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\datos_ejemplo.py"
echo.
pause
