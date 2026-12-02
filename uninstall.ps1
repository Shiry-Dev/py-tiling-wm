$startup = [Environment]::GetFolderPath('Startup')
Remove-Item "$startup\PythonTilingWM.lnk" -ErrorAction SilentlyContinue
