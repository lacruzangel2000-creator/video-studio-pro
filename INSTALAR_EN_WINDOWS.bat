@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"
title Video Studio Pro - Instalador para Windows

echo ==================================================
echo    VIDEO STUDIO PRO - INSTALACION EN WINDOWS
echo ==================================================
echo.

ver | findstr /i "Windows" >nul
if errorlevel 1 (
  echo [ERROR] Este instalador es solo para Windows.
  echo En Linux/macOS sigue las instrucciones de SETUP_WINDOWS.md
  pause
  exit /b 1
)

echo [1/7] Comprobando programas necesarios...
set "MISSING=0"
where node >nul 2>nul
if errorlevel 1 (echo   [FALTA] Node.js 18 o superior   ^-^>  https://nodejs.org  & set "MISSING=1") else (for /f "delims=" %%v in ('node --version') do echo   Node.js %%v OK)
where npm >nul 2>nul
if errorlevel 1 (echo   [FALTA] npm ^(viene con Node.js^)  & set "MISSING=1") else (echo   npm OK)
where python >nul 2>nul
if errorlevel 1 (echo   [FALTA] Python 3.10 o superior  ^-^>  https://www.python.org/downloads/  ^(marca "Add Python to PATH"^)  & set "MISSING=1") else (for /f "delims=" %%v in ('python --version 2^>^&1') do echo   %%v OK)
where ffmpeg >nul 2>nul
if errorlevel 1 (echo   [FALTA] FFmpeg ^(ffmpeg y ffprobe en el PATH^)  ^-^>  https://www.gyan.dev/ffmpeg/builds/  & set "MISSING=1") else (echo   FFmpeg OK)
where ffprobe >nul 2>nul
if errorlevel 1 (echo   [FALTA] ffprobe ^(viene dentro de FFmpeg^)  & set "MISSING=1") else (echo   ffprobe OK)
if "%MISSING%"=="1" (
  echo.
  echo [ERROR] Instala lo que falta, cierra y vuelve a abrir esta ventana, y ejecuta de nuevo el instalador.
  pause
  exit /b 1
)
echo.

echo [2/7] Creando entorno de Python del proyecto...
if not exist "audio-pipeline\.venv\Scripts\python.exe" (
  python -m venv "audio-pipeline\.venv"
  if errorlevel 1 (echo [ERROR] No se pudo crear el entorno de Python. & pause & exit /b 1)
) else (
  echo   Ya existe: audio-pipeline\.venv
)
set "PY=%~dp0audio-pipeline\.venv\Scripts\python.exe"
if not exist "%PY%" (
  echo [ERROR] No se encontro el Python del entorno en audio-pipeline\.venv\Scripts\python.exe
  pause
  exit /b 1
)
echo.

echo [3/7] Instalando librerias de voz, subtitulos y panel web...
echo   ^(No se instala Wan 2.2, LTX ni modelos pesados de video: este estudio usa Remotion 2D/SVG + edge-tts + stable-ts en CPU^)
"%PY%" -m pip install --upgrade pip --quiet
"%PY%" -m pip install -r "audio-pipeline\requirements.txt"
if errorlevel 1 (echo [ERROR] Fallo la instalacion de audio-pipeline. Revisa tu conexion a internet. & pause & exit /b 1)
"%PY%" -m pip install -r "web-studio\requirements.txt"
if errorlevel 1 (echo [ERROR] Fallo la instalacion de web-studio. & pause & exit /b 1)
echo.

echo [4/7] Instalando Remotion y dependencias del render (video-studio)...
pushd "video-studio"
call npm install --no-audit --no-fund
if errorlevel 1 (popd & echo [ERROR] Fallo npm install en video-studio. & pause & exit /b 1)
echo   Preparando navegador interno de Remotion...
call npx remotion browser ensure
popd
echo.

echo [5/7] Creando archivo .env ^(sin cuentas fijas^)...
"%PY%" "tools\setup_env.py"
if errorlevel 1 (echo [ERROR] No se pudo preparar .env. & pause & exit /b 1)
echo.

echo [6/7] Comprobando Ollama (opcional)...
where ollama >nul 2>nul
if errorlevel 1 (
  echo   Ollama no detectado. Es opcional: sin el, usa el modo manual o una clave de IA en .env
) else (
  echo   Ollama detectado. Si tiene modelos, el Director lo usara automaticamente.
)
echo.

echo [7/7] Conector Google Flow Chrome MCP (opcional, desactivado por defecto)...
echo   Permite usar tu propio Chrome con sesion de Google Flow. Solo si lo necesitas.
set "FLOW=N"
if /i "%FLOW_INSTALL%"=="S" set "FLOW=S"
if /i "%FLOW_INSTALL%"=="N" goto flow_done
if /i "%CI%"=="true" goto flow_done
if /i "%AGENT_INSTALL%"=="1" goto flow_done
set /p FLOW=  Instalar conector Google Flow ahora? (S/N): 
:flow_done
if /i "%FLOW%"=="S" (
  where git >nul 2>nul
  if errorlevel 1 (
    echo   [aviso] Git no esta instalado. Descargalo en https://git-scm.com y repite si lo quieres.
  ) else (
    if not exist "integrations\repos\google-flow-browser-mcp" (
      git clone --depth 1 https://github.com/TMSSS05/google-flow-browser-mcp "integrations\repos\google-flow-browser-mcp"
    )
    if exist "integrations\repos\google-flow-browser-mcp\package.json" (
      pushd "integrations\repos\google-flow-browser-mcp"
      call npm install --no-audit --no-fund
      popd
      echo   Conector descargado en integrations\repos\google-flow-browser-mcp
      echo   Para activarlo sigue la seccion "Google Flow MCP" de SETUP_WINDOWS.md
      echo   Alternativa: https://github.com/GTAI-1/flow-mcp ^(ver SETUP_WINDOWS.md^)
    ) else (
      echo   [aviso] No se pudo preparar el conector. Puedes hacerlo manualmente despues ^(ver SETUP_WINDOWS.md^).
    )
  )
) else (
  echo   Omitido. El conector queda desactivado ^(FLOW_MCP_ENABLED=false en .env^).
)
echo.
echo ==================================================
echo    INSTALACION COMPLETA
echo ==================================================
echo  1. Abre el estudio y crea tu cuenta gratis con "Crear cuenta" ^(no hay cuentas fijas^).
echo  2. Haz doble clic en INICIAR_ESTUDIO.bat para abrir el panel.
echo.
pause
exit /b 0
