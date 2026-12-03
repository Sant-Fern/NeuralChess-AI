@echo off
title Creando Acceso Directo de NeuralChess AI
cd /d "%~dp0"

powershell -ExecutionPolicy Bypass -Command "$ws = New-Object -ComObject WScript.Shell; $desktop = [System.Environment]::GetFolderPath('Desktop'); $shortcut = $ws.CreateShortcut(\"$desktop\NeuralChess AI.lnk\"); $shortcut.TargetPath = \"$PSScriptRoot\Iniciar_Sin_Consola.vbs\"; $shortcut.WorkingDirectory = \"$PSScriptRoot\"; $shortcut.Description = \"Ajedrez Inteligente con Redes Neuronales\"; $shortcut.Save()"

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
