$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$python = (Get-Command pythonw.exe).Source
$startup = [Environment]::GetFolderPath('Startup')
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut("$startup\PythonTilingWM.lnk")
$link.TargetPath = $python
$link.Arguments = "`"$project\main.py`""
$link.WorkingDirectory = $project
$link.Save()
