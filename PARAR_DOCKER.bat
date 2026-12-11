@echo off
cd /d "%~dp0"
docker compose down
echo Contenedores parados. Los datos se conservan.
pause
