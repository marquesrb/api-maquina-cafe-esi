$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
if (-not (Test-Path -LiteralPath '.venv\Scripts\python.exe')) {
    $pythonLocal = Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'
    if (Test-Path -LiteralPath $pythonLocal) {
        & $pythonLocal -m venv .venv
    } else {
        py -3 -m venv .venv
    }
    if ($LASTEXITCODE -ne 0) { throw 'Instale Python 3.12 ou superior e execute novamente.' }
}
& '.\.venv\Scripts\python.exe' -m pip install -c requirements.lock -e '.[dev]'
if ($LASTEXITCODE -ne 0) { throw 'Falha na instalação das dependências.' }
if (-not (Test-Path -LiteralPath '.env')) {
    Copy-Item -LiteralPath '.env.example' -Destination '.env'
}
Write-Host 'Ambiente preparado. Edite .env e execute iniciar.ps1.'
