@echo off
title NeuralChess AI - Lanzador de Escritorio
cd /d "%~dp0"

echo ========================================================
echo         INICIANDO NEURALCHESS AI (ESCRITORIO)
echo ========================================================
echo.

where python >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
    if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set "PYTHON_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    ) else if exist "%ProgramFiles%\Python311\python.exe" (
        set "PYTHON_CMD=%ProgramFiles%\Python311\python.exe"
    ) else (
        echo [ERROR] No se encontro Python en el sistema.
        echo Por favor instale Python 3.10 o superior.
        pause
        exit /b 1
    )
) else (
    set "PYTHON_CMD=python"
)

echo [*] Utilizando interprete: %PYTHON_CMD%
echo [*] Abriendo aplicacion en modo ventana independiente...
echo.

"%PYTHON_CMD%" run_desktop.py

echo.
echo [*] El juego se esta ejecutando. Puedes cerrar esta ventana.
timeout /t 3 >nul
exit
