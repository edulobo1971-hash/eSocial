# Ativacao SMTP Real (Opcao 3)

## Objetivo
Preparar o sistema para enviar e-mails reais (mcap@mcap.com.br) assim que houver credenciais SMTP, sem alterar o fluxo funcional ja implementado.

## Estado Atual
- Fluxo funcional completo: pronto.
- Outbox e worker: prontos.
- Provedor atual: `stub` (nao envia e-mail real).

## O que mudar quando tiver credenciais
No arquivo de ambiente da API (`src_py/esocial_api/.env`):

- `EMAIL_PROVIDER=smtp`
- `EMAIL_FROM_DEFAULT=mcap@mcap.com.br`
- `APPROVAL_INBOX_EMAIL=mcap@mcap.com.br`
- `SMTP_HOST=<host_smtp_real>`
- `SMTP_PORT=<porta>`
- `SMTP_USERNAME=<usuario>`
- `SMTP_PASSWORD=<senha>`
- `SMTP_TLS=true` para STARTTLS (normalmente porta 587)
- `SMTP_SSL=true` para SSL direto (normalmente porta 465)

Regras:
- Nao habilitar `SMTP_TLS=true` e `SMTP_SSL=true` ao mesmo tempo.
- Use apenas um dos modos conforme o provedor.

## Checklist de seguranca
1. Nao versionar credenciais no Git.
2. Validar SPF/DKIM/DMARC do dominio remetente.
3. Limitar acesso ao arquivo `.env`.
4. Monitorar taxa de falha no endpoint do worker.

## Subida da API com SMTP
1. Reiniciar backend.
2. Criar uma solicitacao de primeiro acesso.
3. Processar fila:
   - `POST /api/notificacoes/worker/process-pending?limit=20`
4. Validar status `SENT` em `email_outbox`.

## Verificacao SQL
Consulta util:

```sql
SELECT id, event_type, to_email, status, subject, last_error, sent_at
FROM email_outbox
ORDER BY id DESC
LIMIT 20;
```

## Falhas comuns
- Erro de autenticacao SMTP: usuario/senha invalidos.
- Timeout de conexao: firewall ou porta bloqueada.
- Relay denied: remetente nao autorizado no servidor SMTP.
- Certificado TLS invalido no servidor SMTP.
