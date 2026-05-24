# AgentShield PowerShell Setup Script

Write-Host "=============================================" -ForegroundColor Cyan
Write-Host "   AgentShield Installation & Setup (Win)    " -ForegroundColor Cyan
Write-Host "=============================================" -ForegroundColor Cyan

# 1. Check Python Version
if (-not (Get-Command "python" -ErrorAction SilentlyContinue)) {
    Write-Error "Error: python is not installed or not in PATH."
    Exit 1
}

$pythonVersion = python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")'
Write-Host "Detected Python version: $pythonVersion"

# 2. Setup Virtual Environment
if (-not (Test-Path ".venv")) {
    Write-Host "Creating virtual environment in .venv..."
    python -m venv .venv
} else {
    Write-Host "Virtual environment already exists."
}

# 3. Upgrade pip and install package/dependencies
Write-Host "Installing dependencies..."
& .venv\Scripts\pip.exe install --upgrade pip
& .venv\Scripts\pip.exe install -e .

# 4. Copy Environment Template
if (-not (Test-Path ".env")) {
    Write-Host "Creating .env file from .env.example..."
    Copy-Item ".env.example" ".env"
} else {
    Write-Host ".env file already exists. Skipping copy."
}

# 5. Create Default Policy Directory
New-Item -ItemType Directory -Force -Path "policies\rego" | Out-Null

Write-Host "=============================================" -ForegroundColor Green
Write-Host "Setup Completed Successfully!" -ForegroundColor Green
Write-Host "To activate your environment: .\.venv\Scripts\Activate.ps1" -ForegroundColor Green
Write-Host "To start the server: uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340 --reload" -ForegroundColor Green
Write-Host "=============================================" -ForegroundColor Green
