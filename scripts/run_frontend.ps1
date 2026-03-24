$ErrorActionPreference = 'Stop'

if (Test-Path '.\.venv\Scripts\Activate.ps1') {
  . .\.venv\Scripts\Activate.ps1
}

python -m streamlit run frontend/streamlit_app.py
