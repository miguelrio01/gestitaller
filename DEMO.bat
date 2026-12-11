@echo off
title GestiTaller - demo
cd /d "%~dp0"
call "%~dp0windows\_venv.bat"
if errorlevel 1 (
    pause
    exit /b 1
)
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\demo_flujo.py"
echo.
pause
