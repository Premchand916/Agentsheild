#!/usr/bin/env bash

# AgentShield Unix Setup Script
set -euo pipefail

echo "============================================="
echo "   AgentShield Installation & Setup (Unix)   "
echo "============================================="

# 1. Check Python Version
if ! command -v python3 &> /dev/null; then
    echo "Error: python3 is not installed." >&2
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
REQUIRED_VERSION="3.12"

echo "Detected Python version: $PYTHON_VERSION"

# Perform basic comparison (3.12+)
if [ "$(echo -e "$PYTHON_VERSION\n$REQUIRED_VERSION" | sort -V | head -n1)" != "$REQUIRED_VERSION" ]; then
    echo "Warning: AgentShield recommends Python $REQUIRED_VERSION or higher."
fi

# 2. Setup Virtual Environment
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment in .venv..."
    python3 -m venv .venv
else
    echo "Virtual environment already exists."
fi

# Activate virtual environment
source .venv/bin/activate

# 3. Upgrade pip and install package/dependencies
echo "Installing/upgrading package dependencies..."
pip install --upgrade pip
pip install -e .

# 4. Copy Environment Template
if [ ! -f ".env" ]; then
    echo "Creating .env file from .env.example..."
    cp .env.example .env
else
    echo ".env file already exists. Skipping copy."
fi

# 5. Create Default Policy Directory
mkdir -p policies/rego

echo "============================================="
echo "Setup Completed Successfully!"
echo "To activate your environment: source .venv/bin/activate"
echo "To start the server: uvicorn src.agentshield.main:app --host 127.0.0.1 --port 8340 --reload"
echo "============================================="
