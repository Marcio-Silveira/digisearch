@echo off
echo ==========================================
echo   DigiSearch - Base de Erros Digifarma
echo ==========================================
echo.
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado.
    echo Baixe em: https://python.org/downloads
    pause
    exit
)
echo Instalando dependencias...
pip install flask werkzeug -q
echo.
echo Iniciando DigiSearch...
echo Acesse: http://localhost:5199
echo Pressione CTRL+C para encerrar.
echo.
cd /d "%~dp0"
start "" http://localhost:5199
python app.py
pause
