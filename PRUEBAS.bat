@echo off
title GestiTaller - pruebas
cd /d "%~dp0"
call "%~dp0windows\_venv.bat"
if errorlevel 1 (
    pause
    exit /b 1
)
for %%S in (auth-service clientes-service ordenes-service) do (
    echo.
    echo ===== %%S =====
    pushd "%~dp0%%S"
    "%~dp0.venv\Scripts\python.exe" -m pytest -q
    popd
)
echo.
pause
