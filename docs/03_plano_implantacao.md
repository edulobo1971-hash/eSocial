# Plano de Implantacao Inicial

## Passo 0 - Porta de Entrada (Frontend + Tenant)
1. Implementar tela de login no frontend React.
2. Implementar modal de primeiro acesso com pre-cadastro:
	- CNPJ
	- Nome da Empresa
	- Nome do Responsavel
	- CPF
	- Email corporativo
3. Criar workflow de convite e aceite:
	- Usuario solicita acesso.
	- Sistema valida permissao.
	- Sistema gera token de ativacao para usuario aprovado e envia para o mesmo email corporativo informado no pre-cadastro.
	- Primeiro aprovado vira admin do tenant.
4. Garantir que novos usuarios criados pelo admin herdem tenant automaticamente.

## Passo 1 - Preparar Ambiente
1. Configurar PostgreSQL.
2. Criar banco e executar scripts em sql/postgres.
3. Definir variaveis em src_py/esocial_collector/.env.

## Premissa Operacional Temporaria de Email
- Endereco de resposta operacional: mcap@mcap.com.br.
- Estado atual: sincronizado no Outlook local.
- Regra temporaria: enquanto nao houver integracao SMTP/API transacional, os retornos e validacoes de fluxo de convite/aceite podem ser operados por esta caixa de email.
- Proxima evolucao: substituir operacao local por envio automatizado no backend com trilha de auditoria.
- Referencia tecnica da evolucao: docs/05_email_transacional_arquitetura.md.
- Guia de virada para SMTP real: docs/06_ativacao_smtp_real.md.

## Passo 2 - Validar Acesso
1. Listar certificados da pasta pessoal do Windows e permitir selecao do certificado na interface.
2. Confirmar acesso por procuracao eletronica no escopo esperado.
3. Registrar evidencias de sucesso/erro por CNPJ.

## Passo 2.1 - Card Certificado/Procuracoes
1. Publicar card inicial no frontend para operar:
	- Selecao de certificado
	- Vinculo de procuracoes
	- Validacao do escopo de acesso
2. Exibir status operacional do acesso antes de habilitar cards de coleta.

## Passo 3 - Rodar MVP
1. Executar coleta de rubricas.
2. Validar persistencia no PostgreSQL.
3. Executar coleta de totalizadores.
4. Executar coleta de gestao de folha (quando endpoint/fluxo for validado).

## Passo 4 - Operacao
1. Agendar execucao (Task Scheduler, cron ou orquestrador).
2. Configurar rotacao de logs.
3. Definir alertas de falha.

## Entregaveis do MVP
- Login com primeiro acesso, convite/aceite e tenant ativo.
- Card Certificado/Procuracoes funcional.
- Coleta de rubricas com upsert no PostgreSQL.
- Coleta de totalizadores com historico por periodo.
- Estrutura pronta para gestao de folha.
- Trilhas de auditoria em arquivo de log.

## Entrega Tecnica Ja Implementada (Email)
- SQL de fila e dead letter criado em sql/postgres/002_email_outbox.sql.
- API com endpoints de enfileiramento e processamento de pendencias em src_py/esocial_api.
- Provider inicial configuravel por variavel de ambiente (stub ou smtp).
- Modulo de convites com heranca de tenant implementado:
	- POST /api/convites (somente admin ativo)
	- POST /api/convites/aceitar
	- SQL: sql/postgres/004_convites_tenant.sql

## Teste Rapido da Porta de Entrada + Email
1. Criar solicitacao de primeiro acesso (POST /api/auth/primeiro-acesso).
2. Aprovar solicitacao (POST /api/auth/primeiro-acesso/{request_id}/aprovar).
3. Processar fila de envio (POST /api/notificacoes/worker/process-pending?limit=20).

Payload exemplo para primeiro acesso:
{
	"cnpj": "12345678000199",
	"company_name": "Empresa Exemplo Ltda",
	"responsible_name": "Nome Responsavel",
	"cpf": "12345678901",
	"corporate_email": "usuario@empresa.com.br"
}

## Pendencias Operacionais (15/07/2026)
- Recuperacao de senha: revisar divergencia percebida em homologacao de UI sobre bloqueio de "mesma senha" no frontend.
- Backend ja possui regra de bloqueio da mesma senha; ao retomar, executar roteiro guiado ponta a ponta na tela para validar UX/mensagens e eliminar qualquer comportamento intermitente.
- Documentacao: criar `RELEASE_NOTES_v0.1.0.md` em linguagem de negocio/comercial para uso posterior.
- Modulo 1: quando dropdown de selecao nao listar certificados, validar endpoint `GET /api/modulo1/certificados` e permissao do cert store do Windows; UI agora exibe erro detalhado e botao de recarga.

## Status Atual do Modulo 1 (15/07/2026)
- Validado: selecao de certificado digital carregada do cert store do Windows.
- Validado: fluxo direto de acesso com certificado escolhido e CNPJ de procuracao informado.
- Validado: retorno operacional no frontend com status, checklist e proximos passos.
- Validado: remocao do JSON bruto da interface principal do modulo.
- Proximo passo: transformar os proximos passos do retorno em orientacoes guiadas por etapa, quando o fluxo de procuracao real for expandido.

## Proximo Módulo a Desenvolver
- Modulo 2: Extração de Dados.
- Objetivo inicial: transformar o acesso validado em coleta e organizacao de dados para as proximas telas e rotinas.
- Foco de implementacao: estruturar a primeira tela de extracao assistida, preparar a base para multiplas funcoes e manter historico por periodo.
- Regra operacional: o período de referência deve ser informado no formato AAAA-MM para qualquer extração.
- Extração real: a base técnica de histórico já existe, mas a coleta real depende de definir a estrutura final de armazenamento e o mapeamento da origem dos dados.
- Dependencia funcional: manter o Modulo 1 como porta de entrada validada para o tenant atual.

## Status de Homologacao - Recuperacao de Senha (15/07/2026)
- Validado: bloqueio de redefinicao com a mesma senha atual.
- Validado: bloqueio de reutilizacao de senha antiga (historico).
- Validado: cooldown de 15 minutos entre redefinicoes sequenciais.
- Validado: eliminacao de erro 500 por colisao de correlation_id no outbox.

## Procedimento Manual (Temporario) e Plano de Descontinuacao
- Estado atual: o modo manual/laboratorio tecnico continua habilitado apenas para suporte de homologacao e contingencia.
- Objetivo: operar exclusivamente pelo fluxo funcional no painel, sem dependencia de acao manual tecnica.

### Criterios para desligar o modo manual
1. Aprovacao de primeiro acesso funcionando pelo painel operacional em uso continuo.
2. Recuperacao de senha validada em cenarios reais sem intervencao tecnica.
3. Convite e aceite de usuario validados ponta a ponta com heranca de tenant.
4. Monitoramento da outbox sem erros criticos por periodo minimo acordado de observacao.

### Acao de fechamento recomendada
1. Ocultar/remover card de aprovacao manual do laboratorio tecnico no frontend.
2. Manter endpoint tecnico apenas para suporte interno, com acesso restrito.
3. Atualizar runbook operacional para equipe de atendimento sem passos manuais.

## Atualizacao de Execucao (15/07/2026 - noite)
- Limpeza geral aplicada no frontend: laboratorio tecnico removido da interface principal.
- Fluxo de aprovacao manual no painel tecnico descontinuado; operacao concentrada no painel operacional.
- Inicio do Modulo 1 no portal:
	- Card operacional "Modulo 1 - Certificado e Procuracoes" publicado no dashboard.
	- Endpoint `GET /api/modulo1/status` publicado.
	- Endpoint `POST /api/modulo1/validar-acesso` publicado para validacao base (alias, thumbprint e CNPJ).
- Proximo passo do Modulo 1: ampliar a validacao para extrair metadados uteis do certificado e refinar a navegacao assistida entre certificado e procuracao.
- Direcionamento atual do produto: iniciar o planejamento e a primeira tela do Modulo 2 no dashboard como proximo bloco visivel para o usuario.
- Atualizacao de direcionamento: o dashboard deve abrir diretamente em Extração de Dados como proxima frente principal, mantendo Certificados recolhido como apoio.
