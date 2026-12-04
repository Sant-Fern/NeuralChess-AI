@echo off
setlocal
title NeuralChess AI - Lanzador de Escritorio
cd /d "%~dp0"

echo ========================================================
echo         INICIANDO NEURALCHESS AI (ESCRITORIO)
echo ========================================================
echo.

set "PYTHON_CMD="
call :find_python "%~dp0.venv\Scripts\python.exe"
if not defined PYTHON_CMD call :find_python "python"
if not defined PYTHON_CMD call :find_python "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
if not defined PYTHON_CMD call :find_python "%ProgramFiles%\Python311\python.exe"
if not defined PYTHON_CMD (
    echo [ERROR] No se encontro un Python con las dependencias del juego.
    echo Instala las dependencias de requirements.txt antes de usar el juego sin Internet.
    pause
    exit /b 1
)

echo [*] Utilizando interprete: %PYTHON_CMD%
echo [*] Abriendo http://localhost:8000/ en tu navegador...
echo.

"%PYTHON_CMD%" run_desktop.py
if errorlevel 1 (
    pause
    exit /b 1
)

echo.
echo [*] El juego se esta ejecutando. Puedes cerrar esta ventana.
timeout /t 3 >nul
exit /b 0

:find_python
"%~1" -B -c "import fastapi, numpy, uvicorn" >nul 2>nul
if not errorlevel 1 set "PYTHON_CMD=%~1"
exit /b 0
