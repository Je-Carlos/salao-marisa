# Continuidade v0.4.0

Base: 693e50c, main/tag v0.3.0. Branch de trabalho: feature/v0.4.0-estoque.
Código concluído e publicado em 43e2fab, complemento de regressão 456121d.
Correção de sincronização do teste WebKit em f94d24f, após primeira CI.

## Escopo e decisões

Implementação autorizada por Jean em 01/12/2026, após aprovação do plano da sessão. US-019 e US-021–028. Total da linha em centavos como valor incorporado; compensação ao custo médio atual; devolução limitada à compra líquida de origem; correções integrais/parciais. Regras e sequência em ../../v0.4.0-estoque.md.

## Registro de execução

- Criada branch de implementação após autorização de acesso ao Git.
- Backend de estoque e interface concluídos, com contratos em `apps/inventory/README.md`.
- Acrescentada suite sintética de inventory e execução noturna; casos catálogo adaptados para saldo inicial opcional e rollback.
- Acrescentado snapshot estático de inventory; não substitui testes reais.
- Versionamento candidato 0.4.0, sem tag ou aceite humano da entrega.

## Validação

PostgreSQL 18.7: 184 testes não-E2E PASS, cobertura 94,26%; inventory.services 93,58%.
Gate: 37 PASS, 1,833s com startup. Ruff/Django/checkdeploy/drift aprovados.
Build e smoke repetidos com estoque sintético: PASS, inclusive recriação,
privilégios, histórico/auditoria e restore isolado. Volumes preservados.
Chromium/Firefox locais: 50 PASS. WebKit local: 25 erros de setup por dependências
ausentes no Fedora; a CI Ubuntu de `f94d24f` passou integralmente nos três engines.

Evidências completas: `relatorio.md`, `matriz-local.md`, `auditoria.md`, `checklist.md`.
Evals: 64 casos com 100% de concordância, zero erro/falso aceite crítico; serviço
noturno instalado executado com sucesso, timer ativo. Primeira CI expôs corrida
E2E WebKit; espera explícita de URL adicionada, sem sleeps/retries.
CI `f94d24f` aprovada integralmente nos três engines. Merge autorizado por Jean e
integrado na main em `63b7293`; tag `v0.4.0` criada e publicada. Produção e v0.5.0
seguem não autorizados.

Reservas reais, vendas, trocas, inventários completos e relatórios permanecem futuros. Soma de reservas reais NOT_RUN até v0.5. Safari físico na homologação.

## Próxima ação

Fechar registro da CI, publicar evidências e apresentar candidata
para aceite humano. Sem merge/tag/produção nem avanço à v0.5.
Os containers preexistentes não foram alterados. Somente o serviço de evals do
usuário foi atualizado para incluir inventory, com daemon-reload sem sudo.
Reinício de desenvolvimento, se autorizado: `./scripts/migrate.sh`, depois
`docker compose up -d --build app proxy backup`.
