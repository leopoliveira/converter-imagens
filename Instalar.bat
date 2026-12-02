@echo off
setlocal
chcp 65001 >nul
title Conversor de Imagens - Instalacao
cd /d "%~dp0"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
set "UV_LINK_MODE=copy"

echo ================================================
echo   Conversor de Imagens - Instalacao
echo ================================================
echo.

where uv >nul 2>&1
if errorlevel 1 (
    echo [1/2] Instalando o gerenciador "uv"...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
    where uv >nul 2>&1
    if errorlevel 1 goto :erro_uv
) else (
    echo [1/2] Gerenciador "uv" ja instalado.
)

echo [2/2] Preparando o ambiente. Na primeira vez pode levar alguns minutos...
uv sync --frozen --no-dev --inexact
if errorlevel 1 goto :erro_sync

echo.
echo Instalacao concluida com sucesso!
if /i "%~1"=="/auto" exit /b 0
echo Agora use o arquivo Iniciar.bat para abrir o programa.
echo.
pause
exit /b 0

:erro_uv
echo.
echo ERRO: nao foi possivel instalar o "uv".
echo Verifique sua conexao com a internet e tente novamente.
echo.
pause
exit /b 1

:erro_sync
echo.
echo ERRO: nao foi possivel preparar o ambiente.
echo Verifique sua conexao com a internet e tente novamente.
echo.
pause
exit /b 1
