Param(
    [string]$ProjectPath = "../src_py/esocial_collector"
)

Set-Location $PSScriptRoot
Set-Location $ProjectPath

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Arquivo .env criado a partir do .env.example. Ajuste os valores antes de rodar em producao."
}

python -m app.main
