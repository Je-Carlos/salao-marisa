# Entrega v0.7.0

Data: 07/12/2026, America/Sao_Paulo. Executor: modelo LLM em uso na sessão.
Base: main `c406e71`. Branch: `feature/v0.7.0-relatorios`.
Merge, tag e produção dependem de autorização separada.

## Resultado

US-048 a US-054 implementadas no app `reports`, somente leitura. Dashboard em `/`,
central em `/relatorios/`, 10 relatórios de estoque, 8 comerciais, 7 indicadores de
estoque, 10 comerciais, 8 gráficos Chart.js local, 9 filtros de período e export CSV/XLSX.
[Matriz por US/CA](matriz-local.md). Contrato: [reports](../../../../apps/reports/README.md).

Resultado mensurável: relatórios usam snapshots históricos, canceladas saem do período
original e entram pela data do evento, margem consolidada usa totais, e export entrega
todas as linhas filtradas com fórmulas neutralizadas.

## Verificações

| Verificação | Comando/procedimento | Resultado |
| --- | --- | --- |
| Ruff | `ruff check .` e `ruff format --check .` | PASS |
| Django | `check` e `makemigrations --check --dry-run` | PASS, sem drift |
| Regressão PostgreSQL 18.7 | `pytest -m "not e2e" --cov --cov-fail-under=80` | 316 PASS; cobertura 92% |
| Cobertura reports | `coverage report --include="apps/reports/*"` | 91% |
| E2E local | Chromium e Firefox, suíte completa | 94 PASS em 444 s |
| Evals | Codex CLI local, 7 casos | PASS, 100%, zero erro e zero falso aceite crítico |

## Banco e operação

Nenhuma migration ou entidade nova. Nenhum backfill. Testes usaram PostgreSQL 18.7
isolado e dados fictícios. Sem dependência de API externa; OpenPyXL adicionado e Chart.js
vendorizado com licença.

## Limites

Relatórios carregam o conjunto filtrado em memória e não paginam; adequado ao volume do
salão, a revisar se o dataset crescer. CSV usa BOM e `;` para Excel regional. WebKit e
download em iPhone físico dependem da CI/homologação.

## Recomendação

**Decisão de Jean:** merge autorizado em 07/12/2026; integrado na main em `8aca0e1`.
Tag e produção dependem de nova autorização.
