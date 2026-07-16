# Arquitetura e Organizacao de Pastas

## Estrutura Proposta

- docs/: documentos de negocio, viabilidade e operacao.
- src_frontend/portal_react/: frontend React para login, cards e fluxos guiados.
- src_py/esocial_api/: API de autenticacao, convites, tenant e controle de acesso.
- src_py/esocial_collector/: codigo Python do coletor.
- sql/postgres/: scripts SQL versionados para PostgreSQL.
- storage/raw/: arquivos brutos baixados por dominio de dados.
- storage/processed/: artefatos transformados.
- storage/logs/: logs de execucao e auditoria.
- scripts/: utilitarios operacionais (PowerShell, batch, etc.).

## Convencoes
1. Nenhum arquivo solto na raiz sem necessidade tecnica.
2. Cada tipo de artefato fica em pasta dedicada.
3. Dados brutos nao devem ser sobrescritos sem versionamento.
4. Erros de coleta devem gerar log com contexto minimo:
   - empresa
   - periodo
   - tipo de dado
   - motivo de falha

## Arquivos Permitidos na Raiz
- `package.json`: scripts de orquestracao do workspace (atalhos para o frontend).
- `CHANGELOG.md`: historico de mudancas consolidado do projeto.
- `.gitignore` e `.gitattributes`: metadados tecnicos de versionamento.
- `.venv/`: ambiente local de desenvolvimento (nao versionado).

## Dominios de Armazenamento
- storage/raw/rubricas/: downloads da tabela de rubricas.
- storage/raw/totalizadores/: downloads de totalizadores.
- storage/raw/gestao_folha/: downloads de dados de folha.

## Seguranca
- Segredos em variaveis de ambiente.
- Certificados e senhas fora do repositorio.
- Logs sem dados sensiveis em claro.

## Frontend e Acesso
- Frontend React concentra a jornada de entrada:
   - Login
   - Modal de primeiro acesso (pre-cadastro)
   - Acompanhamento de convite/aceite
   - Cards por modulo
- Card inicial recomendado:
   - Certificado e Procuracoes

## Modelo de Tenant
- Cada empresa possui um tenant unico.
- Usuario que inicia o pre-cadastro aprovado vira admin do tenant.
- Usuarios convidados herdam automaticamente o tenant do admin emissor.
- Todas as consultas e gravacoes devem carregar tenant_id no backend.
