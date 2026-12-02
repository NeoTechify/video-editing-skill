# Windows bootstrap: makes sure Python exists, then runs the cross-platform installer.
# usage (PowerShell, from the repo folder):  powershell -ExecutionPolicy Bypass -File setup\install.ps1 [-Yes]
param([switch]$Yes)
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "Python not found. Installing Python 3.12 with winget..."
    winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
    Write-Host "Open a NEW PowerShell window and run this script again (PATH changed)."
    exit 1
}
$args2 = @("$PSScriptRoot\install.py")
if ($Yes) { $args2 += "--yes" }
python @args2
