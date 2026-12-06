param([string]$Target = 'start.bat', [switch]$Startup)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$icon = Join-Path $root 'static\nevo.ico'
$shell = New-Object -ComObject WScript.Shell
function Make($folder, $style) {
  $link = $shell.CreateShortcut((Join-Path $folder 'Nevo Space.lnk'))
  $link.TargetPath = Join-Path $root $Target
  $link.WorkingDirectory = $root
  $link.IconLocation = "$icon,0"
  $link.WindowStyle = $style
  $link.Description = 'Start Nevo Space'
  $link.Save()
  Write-Host "Created: $folder\Nevo Space.lnk"
}
Make ([Environment]::GetFolderPath('Desktop')) 1
if ($Startup) { Make ([Environment]::GetFolderPath('Startup')) 7 }
