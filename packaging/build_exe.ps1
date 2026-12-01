#requires -Version 5.1
# Construye dist/Tribal/Tribal.exe (onedir) desde un clon del repo.
# Uso:  powershell -ExecutionPolicy Bypass -File packaging\build_exe.ps1

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "Falta .venv: ejecuta 'uv sync' (o 'make install') antes de construir."
}

if (Test-Path build) { Remove-Item build -Recurse -Force }
if (Test-Path dist) { Remove-Item dist -Recurse -Force }

uv pip install --python $python -r packaging\requirements-build.txt
& (Join-Path $root ".venv\Scripts\pyinstaller.exe") packaging\tribal.spec --noconfirm --clean

$exe = Join-Path $root "dist\Tribal\Tribal.exe"
if (-not (Test-Path $exe)) { throw "No se genero $exe" }

& $exe --version
$mib = [math]::Round((Get-ChildItem (Split-Path $exe) -Recurse -File |
    Measure-Object -Property Length -Sum).Sum / 1MB, 1)
Write-Host "OK: $exe ($mib MiB en dist\Tribal)"
