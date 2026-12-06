# Continuidade v0.5.0

Base: tag `v0.4.0` (`010603a`). Branch: `feature/v0.5.0-vendas`.

## Escopo e decisões

US-020 e US-029–039, autorizadas em 06/12/2026. Decisões 1A (maiores restos),
2A (bloqueio com reserva), 3A (PROTECT por histórico) e 4A (confirmação abaixo do
custo vinculada a ator/valores/versão). Detalhes no roteiro da versão.

## Registro de execução

- Modelos e serviços de vendas/reservas, migrations e triggers criados.
- Interface UI-020–026, histórico, rascunhos, pagamentos e revisão.
- Ciclo de vida de produto e reposição; reconciliação inclui reservas.
- Testes de serviços, integridade, UI, migrações, concorrência e E2E.
- Smoke Compose passa a criar venda concluída e validar restauração.

## Validação

- PostgreSQL 18.7: 241 testes não-E2E PASS; cobertura total 92,61%;
  sales/services 91%, inventory/services 92%, core 97%, audit/catalog 100%.
- Gate: 40 PASS em 1,019 s. Ruff, Django, checkdeploy e migrations sem drift: PASS.
- Chromium/Firefox: 86 E2E PASS. CI Ubuntu `eefdd7c`: PASS em 10m29s, incluindo WebKit e smoke.
- Build e smoke Compose: PASS, incluindo reserva/venda, privilégios e restore.
- Evals: harness Codex **BLOCKED** por limite de uso; validação substituída pelo modelo atual com revisão de engenharia, QA de browser e 241 testes determinísticos. Sem pontuação de eval.

## Próxima ação

Merge autorizado por Jean e integrado na main em `ab17a06`; tag `v0.5.0` criada e publicada. Produção e v0.6.0
seguem pendentes. Reinício de desenvolvimento, se autorizado:
`./scripts/migrate.sh` e `docker compose up -d --build app proxy backup`.
