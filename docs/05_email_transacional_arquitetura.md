# Arquitetura de Email Transacional

## Objetivo
Substituir a operacao manual via Outlook local por envio automatizado de e-mails de convite/aceite e token, com confiabilidade, auditoria e isolamento por tenant.

## Escopo Inicial
- Envio de token de ativacao para o mesmo email corporativo do pre-cadastro.
- Envio de convite para usuarios criados pelo admin.
- Registro completo de tentativas, status e erros.

## Requisitos Funcionais
1. O token deve ser enviado apenas para o email corporativo cadastrado na solicitacao.
2. O remetente padrao sera mcap@mcap.com.br (enquanto vigente na operacao).
3. Cada envio deve armazenar:
   - tenant_id
   - destinatario
   - assunto
   - template
   - correlation_id
   - status
   - erro (quando houver)
4. O sistema deve permitir reenvio controlado.

## Requisitos Nao Funcionais
- Idempotencia por correlation_id.
- Retry exponencial com limite de tentativas.
- Dead letter para mensagens que ultrapassarem o limite.
- Logs estruturados sem expor token em claro.
- Tempo maximo alvo de entrega: 60 segundos apos solicitacao.

## Padrao Proposto
Outbox Pattern com worker assíncrono:
1. API grava evento na tabela de outbox no mesmo commit da operacao de negocio.
2. Worker consulta pendencias e envia via provedor SMTP/API.
3. Worker atualiza status para SENT, RETRY ou FAILED.
4. Falhas definitivas vao para dead letter e geram alerta.

## Fluxo de Envio
1. Usuario conclui pre-cadastro ou admin emite convite.
2. API valida email e tenant.
3. API cria token com expiracao.
4. API persiste evento de email na outbox.
5. Worker processa fila.
6. Provider envia mensagem.
7. Status e auditoria sao atualizados.

## Politica de Retry
- Tentativa 1: imediata.
- Tentativa 2: +30s.
- Tentativa 3: +2min.
- Tentativa 4: +10min.
- Apos limite: status FAILED e envio para dead letter.

## Seguranca
- Nunca persistir token em texto puro no corpo de auditoria.
- Armazenar hash do token para verificacao.
- Habilitar SPF/DKIM/DMARC no dominio remetente.
- Segredos de provedor em variaveis de ambiente.

## Observabilidade
- Metricas:
  - taxa de entrega
  - tempo medio de entrega
  - taxa de falha por tenant
  - reenvios
- Logs:
  - correlation_id
  - tenant_id
  - message_id do provider

## Plano de Migracao do Outlook Local
1. Fase A: sombra (API grava outbox, envio ainda manual em contingencia).
2. Fase B: envio automatico para tenants piloto.
3. Fase C: desligar fluxo manual e manter contingencia documentada.

## Criterios de Pronto
- Envio automatico de token e convite em producao.
- Auditoria completa por tenant.
- Retry e dead letter ativos.
- Sem dependencia operacional do Outlook local para fluxo padrao.
