@echo off
setlocal
chcp 65001 >nul
title Conversor de Imagens
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
set "UV_LINK_MODE=copy"

where uv >nul 2>&1
if errorlevel 1 goto :instalar
uv sync --frozen --no-dev --inexact --check >nul 2>&1
if errorlevel 1 goto :instalar
goto :iniciar

:instalar
echo Ambiente ainda nao preparado. Iniciando a instalacao...
echo.
call "%~dp0Instalar.bat" /auto
if errorlevel 1 exit /b 1
echo.

:iniciar
title Conversor de Imagens
echo ================================================
echo   Conversor de Imagens
echo ================================================
echo.
echo O navegador vai abrir em http://127.0.0.1:8000
echo Use o Google Chrome ou o Microsoft Edge.
echo.
echo Para encerrar o programa, feche esta janela.
echo.
uv run --frozen --no-sync conversa-imagens
pause
