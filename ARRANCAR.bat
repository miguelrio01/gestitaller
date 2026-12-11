@echo off
title GestiTaller - arranque
cd /d "%~dp0"
echo ============================================
echo   GestiTaller - arranque sin Docker
echo ============================================
echo.

call "%~dp0windows\_venv.bat"
if errorlevel 1 goto error

echo Arrancando los tres microservicios en ventanas separadas...
start "" "%~dp0windows\servicio.bat" auth-service 5001
start "" "%~dp0windows\servicio.bat" clientes-service 5002
start "" "%~dp0windows\servicio.bat" ordenes-service 5003

echo Esperando a que arranquen...
timeout /t 4 /nobreak >nul
start "" "%~dp0windows\web.bat"

echo.
echo  Listo. Se abrira el navegador con la aplicacion:
echo    Aplicacion web    http://localhost:8080
echo    Documentacion API http://localhost:8080/docs.html
echo.
echo  Microservicios:
echo    auth-service      http://localhost:5001
echo    clientes-service  http://localhost:5002
echo    ordenes-service   http://localhost:5003
echo.
echo  Para probar el flujo completo: doble clic en DEMO.bat
echo  Para pararlo todo: cierra las cuatro ventanas que se han abierto.
echo.
pause
exit /b 0

:error
echo.
echo Algo ha fallado. Revisa el mensaje de arriba.
pause
exit /b 1
