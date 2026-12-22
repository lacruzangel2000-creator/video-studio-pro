@echo off
setlocal EnableExtensions
cd /d "%~dp0"
set AGENT_INSTALL=1
set CI=true
if "%FLOW_INSTALL%"=="" set FLOW_INSTALL=N
echo == Video Studio Pro - instalacion automatica Windows (agente) ==
call "%~dp0INSTALAR_EN_WINDOWS.bat"
exit /b %ERRORLEVEL%
