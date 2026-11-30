Set-Location "$PSScriptRoot\..\backend"
if (!(Test-Path ".venv")) { python -m venv .venv }
& ".\.venv\Scripts\Activate.ps1"
python -m pip install -r requirements-dev.txt
pytest -q
