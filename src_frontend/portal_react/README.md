# Frontend React - Portal eSocial

Esta pasta contem o frontend React que comandara as acoes do sistema via cards.

## Modulos previstos
- auth: login, primeiro acesso, convite e aceite.
- certificados: selecao de certificado e procuracoes.
- cards: dashboard de evolucao funcional.

## Observacao
A implementacao completa do app React sera feita na proxima fase, preservando esta organizacao.

## Tela de Teste Ja Disponivel
Foi criada uma tela funcional de validacao do backend com cards para:
1. Primeiro acesso.
2. Aprovacao do primeiro acesso.
3. Convite de usuario.
4. Aceite de convite.
5. Processamento da fila de e-mail.

## Como Executar
1. Na pasta src_frontend/portal_react, instalar dependencias:
	- npm install
2. Criar .env a partir de .env.example e ajustar VITE_API_BASE_URL se necessario.
3. Subir em modo desenvolvimento:
	- npm run dev
4. Abrir no navegador:
	- http://localhost:5174

## Dependencia do Backend
Para os cards funcionarem, a API deve estar em execucao na porta configurada (padrao atual: 8003).
