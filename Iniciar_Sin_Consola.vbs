Set WshShell = CreateObject("WScript.Shell")
Set files = CreateObject("Scripting.FileSystemObject")
projectFolder = files.GetParentFolderName(WScript.ScriptFullName)
WshShell.CurrentDirectory = projectFolder
WshShell.Run Chr(34) & files.BuildPath(projectFolder, "Iniciar_Ajedrez.bat") & Chr(34), 0, False
