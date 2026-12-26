param([string]$Python = "py", [string]$Model = "qwen2.5:3b")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\backend")
if (-not (Test-Path ".venv")) { & $Python -3.11 -m venv .venv }
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw "Ollama not found. Install from https://ollama.com/download"
}
$models = & ollama list
if ($models -notmatch [regex]::Escape($Model)) { & ollama pull $Model }
$env:OLLAMA_MODEL = $Model
& .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
