Param(
    [string]$ProjectPath = "../src_py/esocial_api"
)

Set-Location $PSScriptRoot
Set-Location $ProjectPath

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Arquivo .env criado a partir do .env.example. Ajuste os valores antes de rodar."
}

uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload
