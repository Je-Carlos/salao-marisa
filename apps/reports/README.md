# Relatórios v0.7.0

App somente leitura. Não altera vendas, estoque ou saldo. Toda agregação usa snapshot
histórico do item (`product_name_snapshot`, `sku_snapshot`, `category_name_snapshot`,
`unit_price`, `cost_total`) e nunca o cadastro atual.

| Módulo | Conteúdo |
| --- | --- |
| `queries.py` | indicadores, gráficos e relatórios de estoque/vendas |
| `views.py` | dashboard, central e páginas de relatório |
| `exports.py` | CSV UTF-8 com `;` e XLSX OpenPyXL, fórmulas neutralizadas |
| `static/js/charts.js` | oito gráficos Chart.js local |

## Regras

- Mês atual é o período padrão. Estoque atual não sofre filtro temporal.
- Válida é `COMPLETED` no intervalo de `sale_date`. Cancelada fica fora do período
  original e entra em canceladas pela data de `cancelled_at`.
- Faturamento válido usa `net_total`; CMV usa `cost_total` histórico do item.
- Margem consolidada é lucro total dividido por faturamento total, não média de margens.
- Comercial usa `sale_payments`; recebimentos e reembolsos usam `payment_events` por data
  efetiva, sem duplicar valor reaproveitado em troca.
- Categoria histórica vem do snapshot. Inativo com saldo entra no valor de custo;
  valor potencial e lucro potencial só no subconjunto ativo e comercializável.
- Divisão sem denominador retorna indisponível; monetário sem dados retorna zero.
- Export inclui todas as linhas filtradas, datas e números tipados, texto iniciado por
  `=`, `+`, `-` ou `@` prefixado com apóstrofo.

## Operação

```sh
uv run pytest apps/reports -m "not e2e"
uv run pytest apps/reports -m e2e --browser chromium --browser firefox --browser webkit
uv run python tools/evals/run.py --cases apps/reports/evals/cases.json --output /tmp/opencode/reports-evals.json
```

Rotas: `/` dashboard, `/relatorios/` central, `/relatorios/estoque/<tipo>/`,
`/relatorios/vendas/<tipo>/`. Export via `?exportar=csv` ou `?exportar=xlsx`.
