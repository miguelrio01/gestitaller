@echo off
rem Uso: servicio.bat <carpeta-servicio> <puerto>
title %1 :%2
cd /d "%~dp0..\%1"
"%~dp0..\.venv\Scripts\python.exe" main.py
echo.
echo El servicio %1 se ha detenido.
pause
