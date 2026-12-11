@echo off
title GestiTaller - borrar datos
cd /d "%~dp0"
echo ============================================================
echo   Se borraran TODOS los datos: usuarios, clientes, vehiculos,
echo   piezas y ordenes. Solo se conservara el administrador, que
echo   se vuelve a crear al arrancar.
echo.
echo   Antes de seguir, CIERRA las ventanas de los servicios.
echo ============================================================
echo.
set /p RESPUESTA=Escribe SI para borrar los datos: 
if /i not "%RESPUESTA%"=="SI" (
    echo No se ha borrado nada.
    pause
    exit /b 0
)
set "FALLO="
for %%S in (auth-service clientes-service ordenes-service) do (
    if exist "%~dp0%%S\data" (
        rmdir /s /q "%~dp0%%S\data"
        if exist "%~dp0%%S\data" set "FALLO=1"
    )
)
if defined FALLO (
    echo.
    echo [ERROR] No se han podido borrar todos los datos. Cierra las ventanas
    echo         de los servicios y vuelve a intentarlo.
) else (
    echo.
    echo Datos borrados. Abre ARRANCAR.bat y despues DATOS_EJEMPLO.bat.
)
pause
