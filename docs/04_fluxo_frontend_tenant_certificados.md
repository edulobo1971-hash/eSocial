# Fluxo Funcional - Frontend, Tenant, Certificados e Procuracoes

## Visao Geral
A jornada do usuario inicia no frontend React e segue um fluxo seguro:
1. Login ou primeiro acesso.
2. Pre-cadastro via modal.
3. Aprovacao e geracao de token.
4. Ativacao do admin do tenant.
5. Operacao pelo card Certificado e Procuracoes.
6. Habilitacao dos cards de coleta (rubricas, totalizadores, gestao de folha).

## Modal de Primeiro Acesso (Pre-cadastro)
Campos obrigatorios:
- CNPJ
- Nome da Empresa
- Nome do Responsavel
- CPF
- Email corporativo

Regras:
- CNPJ e CPF com validacao de formato e digito.
- Email apenas dominio corporativo (evitar provedores pessoais, conforme politica).
- Um CNPJ nao pode criar tenants duplicados sem regra de aprovacao.

## Convite e Aceite
1. Solicitacao entra como status PENDENTE.
2. Motor de permissao valida se o solicitante pode ser aprovado.
3. Sistema emite token unico com expiracao e envia para o mesmo email corporativo informado no pre-cadastro.
4. Usuario ativa conta com token.
5. Primeiro usuario aprovado do tenant assume papel ADMIN.
6. ADMIN pode convidar novos usuarios.

Operacao temporaria de comunicacao:
- Endereco de resposta: mcap@mcap.com.br.
- Canal atual: Outlook local sincronizado.
- Esta condicao deve ser tratada como transitoria ate a publicacao do servico de email automatizado.

## Tenant e Isolamento
- Toda entidade de negocio deve possuir tenant_id.
- Todas as queries no backend devem filtrar por tenant_id.
- Convites emitidos pelo admin carregam tenant_id de origem.
- Usuarios convidados nao podem alterar tenant de vinculo.

## Card Certificado e Procuracoes
Funcionalidades minimas:
1. Acessar com o certificado digital escolhido.
2. Selecionar a opcao de procuracao por CNPJ.
3. Exibir metadados do certificado escolhido:
   - Subject
   - Issuer
   - Serial Number
   - Validade
4. Executar teste de acesso com procuracao eletronica no CNPJ informado.
5. Registrar ultimo status de autenticacao por tenant.

## Observacao Tecnica Importante
- O frontend comanda a operacao, mas a interacao criptografica e de autenticacao deve ocorrer no backend/servico confiavel.
- Chave privada nao deve sair do repositorio de certificados do Windows.

## Cards de Evolucao (apos Card 1)
1. Card Rubricas
2. Card Totalizadores
3. Card Gestao de Folha
4. Card Auditoria e Reprocessamento

## Critérios de Pronto
- Usuario admin criado com tenant valido.
- Convite e aceite funcionando com token expirável.
- Certificado selecionavel e validado em fluxo real.
- Coleta habilitada somente apos validacao de acesso.
