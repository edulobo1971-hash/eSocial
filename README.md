# eSocial Workspace

Mapa rapido da raiz do projeto para evitar arquivos sem identificacao.

## Estrutura da raiz
- `docs/`: documentacao funcional, tecnica e operacional.
- `src_frontend/`: aplicacoes frontend (React em `portal_react`).
- `src_py/`: backend API e coletor Python.
- `sql/`: scripts SQL versionados.
- `scripts/`: utilitarios operacionais e diagnostico.
- `storage/`: dados temporarios, brutos e artefatos de processo.

## Arquivos tecnicos permitidos na raiz
- `package.json`: atalho de scripts de workspace para frontend (`start`, `dev`, `build`).
- `CHANGELOG.md`: historico consolidado de mudancas do projeto.
- `.gitignore`, `.gitattributes`: controle de versionamento.

## Regra pratica
Se um novo arquivo nao for tecnico de workspace, ele deve ser criado em uma pasta de dominio (`docs`, `scripts`, `sql`, `src_frontend`, `src_py`, `storage`).
