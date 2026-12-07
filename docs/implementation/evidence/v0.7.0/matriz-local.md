# Matriz local v0.7.0

Base: main `c406e71` (v0.6.0 + hotfix). Branch: `feature/v0.7.0-relatorios`.

| US | Aceite local | Evidência |
| --- | --- | --- |
| US-048 | Sete indicadores de estoque com F/R/A, valor de custo, valor potencial e lucro potencial; estoque atual sem filtro temporal | `test_stock_indicators_use_current_physical_and_valuation` |
| US-049 | Dez indicadores comerciais com válidas, CMV histórico, margem consolidada, ticket e canceladas por data do evento | `test_sales_indicators_exclude_cancelled_and_use_event_date` |
| US-050 | Oito gráficos, nove filtros, dois temas e período padrão mês atual | `test_period_presets_and_chart_payload`, `test_dashboard_and_report_center_render`, `test_dashboard_and_reports_render_in_browser` |
| US-051 | Dez relatórios de estoque com inatividade configurável | `test_every_stock_report_produces_columns_and_rows`, `test_cancellation_loss_and_refund_appear_in_reports` |
| US-052 | Oito relatórios comerciais com snapshot histórico e pagamentos por composição | `test_every_sales_report_produces_columns_and_rows`, `test_historical_snapshot_survives_category_and_price_changes` |
| US-053 | CSV e XLSX filtrados, tipados e com fórmulas neutralizadas | `test_export_csv_and_xlsx_include_all_rows_and_neutralize_formulas` |
| US-054 | Indicadores e relatórios com atalhos para consulta filtrada | `test_dashboard_and_report_center_render`, `test_dashboard_and_reports_render_in_browser` |

## Critérios de aceitação

| CA | Estado local |
| --- | --- |
| CA-007, CA-054 | Preço alterado não muda líquido histórico; snapshots preservados |
| CA-011 | Cancelamento sai do período original e entra em canceladas pela data do evento |
| CA-014 | Estoque baixo e reposição usam disponível e mínimo |
| CA-015 | Export inclui todas as linhas filtradas, não apenas a página |
| CA-032, CA-043 | Categoria histórica do snapshot sobrevive à renomeação |
| CA-052 | Venda de mês anterior cancelada hoje aparece no período do evento |
| CA-062 | Canceladas mostram motivo e reembolso |
| CA-064 | Dashboard separa estoque atual do período comercial |
| CA-067 | Relatório vazio explica ausência de dados |
| CA-075 | Dashboard e relatórios renderizam nos temas claro e escuro |
| CA-069 | NOT_RUN local: download em iPhone físico pertence à homologação v0.9 |

Relatórios, homologação física, Safari real, acessibilidade manual e produção permanecem NOT_RUN.
