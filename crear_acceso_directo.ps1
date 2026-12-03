$desktop = "$env:USERPROFILE\Desktop"
if (-not (Test-Path $desktop)) {
    $desktop = "$env:PUBLIC\Desktop"
}
$shortcutPath = "$desktop\NeuralChess AI.lnk"

$ws = New-Object -ComObject WScript.Shell
$shortcut = $ws.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "C:\Users\santi\.gemini\antigravity\scratch\neural-chess-ai\Iniciar_Sin_Consola.vbs"
$shortcut.WorkingDirectory = "C:\Users\santi\.gemini\antigravity\scratch\neural-chess-ai"
$shortcut.Description = "Ajedrez Inteligente con Redes Neuronales"
$shortcut.IconLocation = "shell32.dll,24"
$shortcut.Save()

Write-Output "Acceso directo creado exitosamente en: $shortcutPath"
