# Viabilidade Tecnica - Coleta eSocial com Certificado Digital e Procuracao Eletronica

## Objetivo do Projeto
Implementar uma solucao para acessar o ambiente eSocial com certificado digital e procuracao eletronica para:
1. Baixar tabela de rubricas enviadas pelo empregador e persistir em PostgreSQL.
2. Baixar totalizadores.
3. Baixar informacoes de gestao de folha.

## Conclusao Executiva
A pretensao do projeto e viavel, com risco moderado a alto dependendo do tipo de certificado e do canal de acesso disponivel.

- Viabilidade geral: Alta (com certificado A1 e canal oficial/API).
- Viabilidade com automacao de portal web: Media (depende de mudancas de layout, captcha, MFA e politicas do orgao).
- Viabilidade com certificado A3 (token/cartao): Media a Baixa para automacao headless.

## Premissas Criticas
- A empresa possui autorizacao juridica para uso da procuracao eletronica.
- O acesso e dados sao tratados conforme LGPD e normativos fiscais/trabalhistas.
- Existe definicao clara de ambiente (producao/restrito) e escopo de CNPJ/CPF.
- O formato de extracao (API oficial, download de arquivos, ou portal) sera confirmado.
- Certificado esta no repositorio de certificados do Windows (CurrentUser\\My) e deve haver selecao explicita quando houver mais de um certificado elegivel.
- As operacoes serao comandadas por frontend React, com backend responsavel por autorizacao e isolamento por tenant.

## Analise por Objetivo

### 1) Rubricas -> PostgreSQL
- Complexidade: Media.
- Viabilidade: Alta.
- Dependencias:
  - Modelo de dados bem definido para historico de rubricas.
  - Estrategia de idempotencia (upsert por chave de negocio).
  - Auditoria de coleta (timestamp, origem, hash de arquivo).

### 2) Totalizadores
- Complexidade: Media.
- Viabilidade: Alta (se endpoint/arquivo estiver disponivel de forma estavel).
- Dependencias:
  - Mapeamento do tipo de totalizador e granularidade por periodo.
  - Controle de versoes de layout do retorno.

### 3) Gestao de Folha
- Complexidade: Media a Alta.
- Viabilidade: Media.
- Dependencias:
  - Confirmar se os dados estao no mesmo canal/escopo de autenticacao.
  - Validar limites de consulta por periodo/empresa.

## Riscos Principais
1. Mudancas no fluxo de autenticacao e selecao de certificado.
2. Restricoes anti-bot (captcha, desafio adicional, bloqueios temporarios).
3. Diferencas entre procuracao ativa e escopo real de acesso aos dados.
4. Inconsistencias de layout de resposta entre periodos.
5. Certificado A3 dificultando execucao automatizada sem interacao humana.
6. Escolha incorreta de certificado quando houver cadeias semelhantes no Windows Store.
7. Falha de isolamento entre empresas sem modelo de tenant forte no backend.

## Recomendacao Tecnica
1. Priorizar integracao por canal oficial e contratos estaveis de dados.
2. Tratar automacao de portal como contingencia, nao como primeira opcao.
3. Iniciar com MVP focado em rubricas e totalizadores com trilha de auditoria.
4. Implantar observabilidade desde o inicio (logs estruturados e metricas de coleta).
5. Implementar frontend React orientado a cards para evolucao incremental dos modulos de coleta.
6. Implementar modelo multi-tenant com heranca de tenant para usuarios convidados.

## Decisao Arquitetural Recomendada
- Concordancia: Sim, a abordagem com frontend React + workflow de convite/aceite + tenant e a mais confiavel para escalar o produto.
- Motivo tecnico:
  - Permite governanca de acesso antes da coleta.
  - Evita mistura de dados entre empresas.
  - Facilita evolucao por cards (certificados/procuracoes, rubricas, totalizadores, gestao de folha).
- Diretriz de seguranca:
  - O frontend nunca acessa certificado diretamente para assinar/chamar servicos fiscais; ele apenas comanda a acao.
  - A selecao de certificado no Windows e feita em componente backend/desktop-agent confiavel, com retorno apenas de metadados ao frontend.

## Roadmap Sugerido
1. Fase 0: Descoberta tecnica e juridica (acesso, escopo, compliance).
2. Fase 1: MVP Rubricas (coleta, parser, persistencia, reprocessamento).
3. Fase 2: Totalizadores (coleta incremental, reconciliacao por periodo).
4. Fase 3: Gestao de folha (camada especifica de extracao e validacoes).
5. Fase 4: Hardening (retry, monitoramento, alertas, seguranca).

## Criterios de Go/No-Go
- Go:
  - Acesso consistente com certificado/procuracao.
  - Contrato de dados minimamente estavel.
  - Taxa de sucesso de coleta >= 95% no piloto.
- No-Go:
  - Acesso dependente de interacoes manuais frequentes.
  - Bloqueios recorrentes sem alternativa oficial.
  - Impossibilidade de garantir rastreabilidade dos dados.
