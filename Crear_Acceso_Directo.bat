@echo off
title Creando Acceso Directo de NeuralChess AI
cd /d "%~dp0"

powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_acceso_directo.ps1"

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================================
    echo  [EXITO] Acceso directo 'NeuralChess AI' creado en tu Escritorio!
    echo ========================================================
    echo.
) else (
    echo [!] Hubo un detalle al crear el acceso directo en el escritorio.
)
pause
