# Run from any working directory. Changes affect this process only.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$parkPython = Join-Path $PSScriptRoot '.venv-local\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $parkPython)) {
    $parkPython = Join-Path $PSScriptRoot 'venv\Scripts\python.exe'
}
if (-not (Test-Path -LiteralPath $parkPython)) {
    $parkPython = (Get-Command python -ErrorAction Stop).Source
}
# Conda-derived venvs need the base runtime's OpenSSL DLL directory on PATH.
$parkBase = & $parkPython -c 'import sys; print(sys.base_prefix)'
if ($LASTEXITCODE -ne 0) { throw 'Python runtime check failed.' }
$parkDll = Join-Path $parkBase 'Library\bin'
if (Test-Path -LiteralPath $parkDll) { $env:PATH = "$parkDll;$env:PATH" }
if (-not (Test-Path -LiteralPath 'frontend\dist\index.html')) {
    throw 'Build the frontend first: cd frontend; npm ci; npm run build'
}
& $parkPython run.py local
exit $LASTEXITCODE
