# First-time setup on Windows: creates .venv and installs the libraries.
# Run from VS Code: Terminal > Run Task > "1. Setup (first time only)"
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Python not found. Install Python 3.11+ from https://www.python.org (tick 'Add python.exe to PATH')." -ForegroundColor Red
    exit 1
}
if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "Git not found. Install Git for Windows from https://git-scm.com/download/win" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment .venv ..."
    python -m venv .venv
}
& .venv\Scripts\python.exe -m pip install --upgrade pip
& .venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Write-Host ""
Write-Host "Setup done. Next: Run Task '2. Get latest data from GitHub'." -ForegroundColor Green
Write-Host "For the historical analysis later: .venv\Scripts\pip install -r historical\requirements.txt"
