# Entrega v0.6.0

Data: 06/12/2026, America/Sao_Paulo. Executor: modelo LLM em uso na sessão.
Base: tag `v0.5.0` (`2a4eb59`). Branch: `feature/v0.6.0-operacoes-avancadas`,
mesclada na main em `060323a` por autorização de Jean. Tag, produção e v0.7.0
dependem de autorização separada.

## Resultado

US-040 a US-047 implementadas: cancelamento integral com decomposição, reembolso ou
justificativa, troca vinculada sem baixa duplicada, inventário completo ou selecionado
com versão capturada, reconferência, bloqueio de reserva e confirmação atômica.
[Matriz por US/CA](matriz-local.md). Contratos: [sales](../../../../apps/sales/README.md)
e [inventory](../../../../apps/inventory/README.md).

Resultado mensurável: retorno repõe somente unidades elegíveis ao custo histórico;
troca gera apenas o complemento como novo recebimento e move apenas unidades novas;
inventário aplica todos os ajustes ou nenhum e nunca aplica contagem de versão antiga.

## Verificações

| Verificação | Comando/procedimento | Resultado |
| --- | --- | --- |
| Ruff | `ruff check .` e `ruff format --check .` | PASS |
| Django | `check` e `makemigrations --check --dry-run` | PASS, sem drift |
| Regressão PostgreSQL 18.7 | `pytest -m "not e2e" --cov --cov-fail-under=80` | 279 PASS; cobertura 92,01% |
| Serviços críticos | `coverage report --include=apps/<módulo>/services.py --fail-under=90` | core 97%; audit/catalog 100%; inventory 92%; sales 90% |
| E2E local | Chromium e Firefox, suíte completa | 90 PASS em 416 s |
| E2E local dos fluxos novos | Chromium, Firefox e WebKit | 4 PASS; WebKit local BLOCKED por dependências de sistema (`sudo playwright install-deps`); CI cobre WebKit |
| Evals | Codex CLI local | inventory 33/33 (100%); sales 28/29 (96,55%) na última execução completa, 0 erro e 0 falso aceite crítico; caso corrigido revalidado 1/1; reexecução final BLOCKED por limite do Codex |

## Banco, operação e segurança

Migrations: `sales.0004`, `inventory.0006`, `inventory.0007` e `inventory.0008`.
Criam cancelamento, vínculo de troca, eventos de reembolso, sessões/contagens de
inventário e os tipos `SALE_RETURN`/`INVENTORY_ADJUSTMENT`. Não há backfill.

Testes usaram PostgreSQL 18.7 isolado em container próprio e dados fictícios. Nenhum
dado real, credencial ou container de produção foi tocado. Sem dependência nova,
microsserviço ou integração externa.

## Limites

Contagem positiva com físico zero exige ajuste de custo prévio. Reembolso parcial de
cancelamento é declarado pelo operador, limitado ao total. Safari físico, iPhone real,
acessibilidade manual, VPN, backup externo, relatórios e produção permanecem futuros.

## Recomendação

APTO PARA REVISÃO HUMANA após E2E e evals registrados.
**Decisão de Jean:** merge autorizado em 06/12/2026; integrado na main em `060323a`.
Tag, produção e v0.7.0 dependem de nova autorização.
