# DieselGodSuite Pro - Automated Windows Installer
$ErrorActionPreference = "Stop"
Write-Host "=== DieselGodSuite Pro: Windows Setup ===" -ForegroundColor Cyan

if (-not (Get-Command "python" -ErrorAction SilentlyContinue)) {
    Write-Host "[ERROR] Python was not found!" -ForegroundColor Red
    Write-Host "Please download Python 3.10+ from https://python.org" -ForegroundColor Yellow
    Write-Host "CRITICAL: Check the 'Add python.exe to PATH' box at the bottom of the installer!" -ForegroundColor Yellow
    Read-Host "Press Enter to exit..."
    exit 1
}

Write-Host "[1/4] Creating isolated Python virtual environment..." -ForegroundColor Green
if (-not (Test-Path "venv")) {
    python -m venv venv
}

Write-Host "[2/4] Installing GUI, CAN, and Serial libraries..." -ForegroundColor Green
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\pip.exe install PySide6 python-can cantools pyserial google-genai rich

if ((Test-Path "pack_db.py") -and (-not (Test-Path "diag.db"))) {
    Write-Host "[3/4] Building offline diagnostic database..." -ForegroundColor Green
    .\venv\Scripts\python.exe pack_db.py
}

Write-Host "[4/4] Creating one-click launcher (Run_DieselGodSuite.bat)..." -ForegroundColor Green
$batContent = @"
@echo off
cd /d "%~dp0"
call venv\Scripts\activate.bat
python app.py
pause
"@
Set-Content -Path "Run_DieselGodSuite.bat" -Value $batContent

Write-Host "`n[SUCCESS] Setup complete! Double-click 'Run_DieselGodSuite.bat' to start." -ForegroundColor Cyan
Read-Host "Press Enter to close..."
