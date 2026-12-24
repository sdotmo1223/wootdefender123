# make_shortcut.ps1 - put the "Card Filter & Chip Picker" shortcut on this Windows desktop.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File make_shortcut.ps1
# The shortcut runs open_ui.vbs with wscript.exe (starts the server hidden if needed, then
# opens http://127.0.0.1:8765/) and uses card_ui.ico as its icon.
$ErrorActionPreference = 'Stop'
$cardUi = $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$lnkPath = Join-Path $desktop 'Card Filter & Chip Picker.lnk'
$wsh = New-Object -ComObject WScript.Shell
$sc = $wsh.CreateShortcut($lnkPath)
$sc.TargetPath = Join-Path $env:SystemRoot 'System32\wscript.exe'
$sc.Arguments = '"' + (Join-Path $cardUi 'open_ui.vbs') + '"'
$sc.WorkingDirectory = $cardUi
$sc.IconLocation = (Join-Path $cardUi 'card_ui.ico') + ',0'
$sc.Description = 'Open the flip-all card filter and chip picker (http://127.0.0.1:8765/)'
$sc.WindowStyle = 1
$sc.Save()
Write-Output ('Shortcut saved: ' + $lnkPath)
