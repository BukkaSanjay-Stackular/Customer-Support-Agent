$ErrorActionPreference = 'Stop'

# Activate venv if present
if (Test-Path '.\.venv\Scripts\Activate.ps1') {
  . .\.venv\Scripts\Activate.ps1
}

python -m uvicorn app.main:app --reload
