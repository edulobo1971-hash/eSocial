$ErrorActionPreference = 'Stop'

$root = 'c:\Dev-esocial\eSocial'
Set-Location $root

$allowed = @(
  '.git',
  '.venv',
  'docs',
  'scripts',
  'sql',
  'src_frontend',
  'src_py',
  'storage',
  '.gitignore',
  '.gitattributes',
  'package.json',
  'README.md',
  'CHANGELOG.md'
)

$items = Get-ChildItem -Force | Select-Object -ExpandProperty Name
$unexpected = $items | Where-Object { $_ -notin $allowed } | Sort-Object

if (-not $unexpected -or $unexpected.Count -eq 0) {
  Write-Output 'OK: Nenhum item fora do padrao na raiz.'
  exit 0
}

Write-Output 'ATENCAO: Itens fora do padrao na raiz:'
$unexpected | ForEach-Object { Write-Output (" - " + $_) }
exit 1
