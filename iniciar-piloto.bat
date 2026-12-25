@echo off
cd /d "%~dp0"
py -3 app.py
if errorlevel 1 (
  echo No se pudo iniciar Aylin. Comprueba Python 3 y la configuracion.
  pause
)
