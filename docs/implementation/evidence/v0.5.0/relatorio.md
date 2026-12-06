# Entrega v0.5.0

Data: 06/12/2026, America/Sao_Paulo. Executor: OpenCode com Codex CLI local nos evals.
Base: tag `v0.4.0` (`010603a`). Branch: `feature/v0.5.0-vendas`, mesclada na main em
`ab17a06` por autorização de Jean e identificada pela tag anotada `v0.5.0`.
Produção e v0.6.0 continuam pendentes de autorização separada.

## Resultado

US-020 e US-029–039 implementadas: rascunhos com reserva persistente, edição e
descarte, descontos, pagamentos, finalização atômica com baixa e custo histórico,
data comercial anterior, histórico, reposição e ciclo de vida de produto.
[Matriz por US/CA](matriz-local.md). Contratos:
[sales](../../../../apps/sales/README.md) e [inventory](../../../../apps/inventory/README.md).

Resultado mensurável: F/R/A reconciliados com reservas ativas; conclusão consome
somente a reserva própria e grava venda, itens, pagamento, evento e movimento no
mesmo commit; nenhuma duplicação em reenvio; nenhuma venda acima do livre.

## Verificações

| Verificação | Comando/procedimento | Resultado |
| --- | --- | --- |
| Ruff | `ruff check .` e `ruff format --check .` | PASS |
| Django | `check`, `makemigrations --check --dry-run`, produção `check --deploy` | PASS, sem drift |
| Gate local | `pytest -m gate --no-cov -q` | 40 PASS em 1,019 s |
| Regressão PostgreSQL 18.7 | `pytest -m "not e2e" --cov --cov-fail-under=80` | 241 PASS; cobertura 92,61% |
| Serviços críticos | `coverage report` por `services.py` | core 97%; audit/catalog 100%; inventory 92%; sales 91% |
| E2E local | Chromium e Firefox | 86 PASS; WebKit depende da CI Ubuntu |
| Build/Compose | `docker compose build` e `./scripts/compose-smoke.sh` | PASS; venda/reserva preservadas após recriação e restore isolado |
| Evals | Codex `gpt-6.2-astra` | **BLOCKED** no harness por limite de uso; validação substituída pelo modelo atual (revisão + QA + 241 testes), sem pontuação de eval. `eval-results.json` |
| CI Ubuntu | [Quality de eefdd7c](https://github.com/Je-Carlos/salao-marisa/actions/runs/47693965064) | PASS completo em 10m29s: Ruff, migrations, 241 testes PostgreSQL, cobertura crítica, E2E Chromium/Firefox/WebKit, build, check --deploy e smoke Compose |

Cobertura sobre `apps` com as exclusões do pyproject. Não foi reduzido limiar nem
removido teste. E2E: 18 combinações por engine para vendas (3 temas x 6 resoluções),
mais estoque, catálogo e autenticação. WebKit não comprova Safari físico.

## Banco, operação e segurança

Migrations novas: `sales.0001`–`0003` e `inventory.0005`. Criam vendas, itens,
pagamentos, eventos, reservas, sequência de venda, movimento `SALE`, constraints e
triggers de imutabilidade. Não há backfill nem dados reais.

Testes usaram apenas o PostgreSQL isolado `marisa-v040-tests` e o projeto Compose
`marisa-v040-smoke`, com credenciais fictícias fora do Git. Os containers
`salao-marisa-*` preexistentes não foram migrados nem reiniciados. O restore ocorre
em banco novo `restore_*`, com hash e grants reaplicados apenas nesse banco. Volumes
e histórico sintético não são apagados.

Sem dependência nova de produção, SPA, microsserviço ou integração externa.
Autenticação, CSRF, Decimal, locks, idempotência e auditoria preservados.
Arquivos brutos: `/tmp/opencode/marisa-v050/` (`non-e2e.log`, `e2e.log`,
`coverage.json`, `compose-build.log`, `compose-smoke.log`, `progress.log`).

## Auditoria, evals e limites

[Achados e correções](auditoria.md): formulários dinâmicos, versão como texto,
ordem de locks, token abaixo do custo, reconciliação de reservas e exclusão de
produto. Nenhum teste foi enfraquecido. [QA de browser](qa.md) e
[revisão de engenharia](revisao-engenharia.md) registram os fluxos explorados e as
correções de fronteira.

Evals: 29 casos de vendas e snapshot `actual-sales` no Codex CLI local. A primeira
tentativa foi interrompida pelo limite de uso do Codex; nenhum resultado foi
inventado. O reteste e a execução noturna são registrados em `eval-results.json`.

Permanecem futuros: cancelamentos/trocas/inventários (v0.6), relatórios (v0.7),
administração/segurança operacional (v0.8), homologação física, Safari, VPN, backup
externo e produção. Acessibilidade manual não é substituída por E2E.

## Atualização no ambiente autorizado

Nenhum restart de produção foi feito. Para revisar a branch não é necessário
reiniciar. Quando autorizado a aplicar no desenvolvimento, com credenciais
administrativas carregadas:

```sh
./scripts/migrate.sh
docker compose up -d --build app proxy backup
```

Não apagar volumes. Produção exige autorização separada.

**Recomendação:** APTO PARA REVISÃO HUMANA, com ressalva: o harness de evals via
Codex não executou; a validação foi feita pelo modelo atual (revisão + QA + testes).
**Decisão de Jean:** merge autorizado em 06/12/2026; integrado na main em `ab17a06`.
Tag anotada `v0.5.0` criada e publicada. Produção e v0.6.0 dependem de nova autorização.
