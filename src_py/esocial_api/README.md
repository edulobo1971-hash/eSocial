# API eSocial - Auth e Tenant

Esta pasta contem a API responsavel por:
- autenticacao
- convites
- tenancy
- gestao de usuarios
- orquestracao segura para modulo de certificado/procuracao

A API aplica isolamento por tenant para todo acesso a dados.

## Execucao Local
1. Criar ambiente virtual e instalar dependencias do pyproject.toml.
2. Copiar .env.example para .env.
3. Ajustar DATABASE_URL e EMAIL_PROVIDER.
4. Subir API:
	- PowerShell: scripts/run_esocial_api.ps1
	- Ou diretamente: uvicorn app.main:app --host 0.0.0.0 --port 8002 --reload

## Endpoints Entregues (Notificacoes)
- GET /health
- POST /api/auth/primeiro-acesso
- POST /api/auth/primeiro-acesso/{request_id}/aprovar
- POST /api/convites
- POST /api/convites/aceitar
- POST /api/notificacoes/token-ativacao
- POST /api/notificacoes/worker/process-pending?limit=20

## Regra de Negocio Aplicada
- O token e enfileirado para o mesmo email corporativo informado no pre-cadastro.
- O payload de auditoria salva apenas token mascarado e hash do token.
- Status de processamento: PENDING, RETRY, SENT e FAILED.

## SMTP Real
- Para ativar envio real, consultar: docs/06_ativacao_smtp_real.md

## Fluxo Minimo de Teste
1. Criar solicitacao de primeiro acesso.
2. Aprovar solicitacao para gerar tenant/admin e enfileirar token.
3. Processar pendencias do worker para realizar o envio.
4. Criar convite com admin_user_id e processar envio.
5. Aceitar convite com token para criar usuario no mesmo tenant do admin.
