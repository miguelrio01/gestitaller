@echo off
title GestiTaller - Docker
cd /d "%~dp0"
docker info >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Docker no esta en marcha. Abre Docker Desktop, espera a que
    echo         ponga "Engine running" y vuelve a ejecutar este archivo.
    pause
    exit /b 1
)
echo Construyendo y arrancando contenedores ^(la primera vez tarda unos minutos^)...
docker compose up --build -d --wait
if errorlevel 1 (
    echo.
    echo Algo ha fallado. Estado de los contenedores:
    docker compose ps -a
    echo.
    echo Si el puerto 8080 o 5001-5003 esta ocupado, cierra las ventanas de ARRANCAR.bat.
    echo Para ver el detalle del error: docker compose logs
    pause
    exit /b 1
)
rem El gateway recarga su configuracion por si ha cambiado nginx.conf
docker compose restart gateway >nul
docker compose ps
start "" http://localhost:8080/
echo.
echo  Listo. Aplicacion web en http://localhost:8080
echo  Para probar el flujo completo: doble clic en DEMO.bat
echo  Para parar: doble clic en PARAR_DOCKER.bat
echo.
pause
