@echo off
chcp 65001 >nul
title Conversor de Imagens
cd /d "%~dp0"

where uv >nul 2>&1
if errorlevel 1 (
    echo O programa "uv" nao foi encontrado.
    echo Instale-o abrindo o PowerShell e executando:
    echo.
    echo     powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    echo.
    echo Depois feche esta janela e abra o Iniciar.bat novamente.
    pause
    exit /b 1
)

echo Preparando o ambiente, aguarde...
uv sync --quiet
if errorlevel 1 (
    echo Falha ao preparar o ambiente.
    pause
    exit /b 1
)

echo.
echo Servidor iniciado. O navegador vai abrir em http://127.0.0.1:8000
echo Use o Google Chrome ou o Microsoft Edge.
echo Para encerrar, feche esta janela.
echo.
uv run conversa-imagens
pause
