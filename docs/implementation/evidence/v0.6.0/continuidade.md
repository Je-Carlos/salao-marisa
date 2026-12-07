# Continuidade v0.6.0

Base: tag `v0.5.0` (`2a4eb59`). Branch: `feature/v0.6.0-operacoes-avancadas`.

## Escopo

US-040 a 047, autorizadas por Jean em 06/12/2026. Design em
`docs/superpowers/specs/2026-12-06-v060-operacoes-avancadas-design.md`; plano em
`docs/superpowers/plans/2026-12-06-v060-operacoes-avancadas.md`.

## Registro de execução

- Modelos `SaleCancellationItem`, campos de cancelamento e `replacement_of`; modelo
  `InventorySession` e `InventoryCount`.
- Migrations `sales.0004`, `inventory.0006` e `inventory.0007`.
- Serviços de cancelamento, troca, retorno/baixa sem reserva e inventário.
- UI de cancelamento, troca, lista/início/contagem/confirmação/cancelamento de
  inventário; menu e histórico atualizados.
- Decisões de execução registradas em `docs/17-pendencias-e-revisoes.md`.

## Validação

- Ruff, formato, Django check e migrations sem drift: PASS.
- Regressão não-E2E: 289 passed após as correções da revisão independente, cobertura
  total acima de 80%; serviços críticos acima de 90%.
- E2E completo em Chromium e Firefox: 90 passed em 416 s. Fluxos novos revalidados
  em Chromium e Firefox após o ajuste de tipo; WebKit local bloqueado por
  dependências de sistema e coberto pela CI.
- Evals: inventory 33/33 (100%); sales 28/29 (96,55%) na última execução completa,
  0 erro e 0 falso aceite crítico. O caso `sales-below-cost-review` foi corrigido e
  passou isolado (1/1); a reexecução final da suíte sales ficou BLOCKED por limite de
  uso do Codex. Detalhes em `eval-results.json`.

## Próxima ação

Merge autorizado por Jean e integrado na main em `060323a`; tag, produção e v0.7.0
seguem pendentes de autorização separada.
