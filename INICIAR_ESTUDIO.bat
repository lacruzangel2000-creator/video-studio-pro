@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Video Studio Pro - Estudio

if not exist "audio-pipeline\.venv\Scripts\python.exe" (
  echo [ERROR] El estudio no esta instalado todavia.
  echo Ejecuta primero INSTALAR_EN_WINDOWS.bat
  pause
  exit /b 1
)

set "SHARE=N"
set /p SHARE=Compartir tambien por tunel publico para usarlo desde el celular? (S/N): 
set "EXTRA="
if /i "%SHARE%"=="S" set "EXTRA=--share"

"audio-pipeline\.venv\Scripts\python.exe" "tools\launch_studio.py" %EXTRA%
if errorlevel 1 (
  echo.
  echo El estudio se cerro con error. Revisa el mensaje de arriba.
  pause
)
exit /b 0
