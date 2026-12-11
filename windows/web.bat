@echo off
title GestiTaller web :8080
cd /d "%~dp0..\web"
"%~dp0..\.venv\Scripts\python.exe" servidor.py
echo.
echo El servidor web se ha detenido.
pause
