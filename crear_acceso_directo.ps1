$ErrorActionPreference = 'Stop'
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$shortcutPath = Join-Path $desktop 'NeuralChess AI.lnk'
$launcherPath = Join-Path $PSScriptRoot 'Iniciar_Sin_Consola.vbs'

$ws = New-Object -ComObject WScript.Shell
$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $launcherPath
$shortcut.WorkingDirectory = $PSScriptRoot
$shortcut.Description = "Ajedrez Inteligente con Redes Neuronales"
$shortcut.IconLocation = "shell32.dll,24"
$shortcut.Save()

Write-Output "Acceso directo creado exitosamente en: $shortcutPath"
