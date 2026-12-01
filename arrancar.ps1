# Arranque de Tribal en Windows: un solo comando abre la ventana y la cierra
# con ESC o con la X. Comprueba el entorno, crea data/, reanuda la partida si
# existe data/world.db y propaga el codigo de salida de `tribal run`.

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)

function Fallar([string] $mensaje) {
    Write-Host "error: $mensaje" -ForegroundColor Red
    exit 2
}

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Fallar "no encuentro 'uv'. Instalalo con 'winget install astral-sh.uv' o desde https://docs.astral.sh/uv/"
}
if (-not (Test-Path ".venv")) {
    Write-Host "creando .venv con uv sync..."
    & uv sync
    if ($LASTEXITCODE -ne 0) {
        Fallar "uv sync fallo con codigo $LASTEXITCODE"
    }
}
New-Item -ItemType Directory -Force -Path "data" | Out-Null

$db = Join-Path (Get-Location) "data\world.db"
if ($args | Where-Object { $_ -eq "--fresh" -or $_ -eq "--resume" }) {
    # Ya eligio el usuario: se pasa tal cual. Anadir el otro modo los dejaria
    # juntos, y `--fresh` y `--resume` son excluyentes para la CLI.
    $modo = @()
    Write-Host "modo elegido en los argumentos"
} elseif (Test-Path $db) {
    $modo = @("--resume")
    Write-Host "reanudando la partida guardada en data\world.db"
} else {
    $modo = @("--fresh")
    Write-Host "empezando una partida nueva en data\world.db"
}
Write-Host "ESC o cerrar la ventana para salir."

& uv run python -m tribal run $modo @args
exit $LASTEXITCODE
