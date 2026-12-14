$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    throw 'Execute preparar.ps1 primeiro.'
}
& '.\.venv\Scripts\python.exe' -m uvicorn maquina_cafe.main:app --host 127.0.0.1 --port 8000
if ($LASTEXITCODE -ne 0) { throw 'A API não iniciou. Confira .env e a disponibilidade da porta 8000.' }
