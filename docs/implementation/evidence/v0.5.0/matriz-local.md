# Matriz local da v0.5.0

Base: tag `v0.4.0` (`010603a`). Branch: `feature/v0.5.0-vendas`.
Ambiente: PostgreSQL 18.7 isolado, Python 3.13.18, Django 5.2.19, dados fictícios.
Aceite humano, merge e tag pendentes.

| US | Aceite local | Evidência |
| --- | --- | --- |
| US-020 | Inativar/reativar; bloquear com reserva; excluir sem histórico e remover saldo | `apps/catalog/tests/test_product_lifecycle.py` |
| US-029 | Reposição por disponível, sugestão `max(0, desejado - A)`, ignora inativos | `test_replenishment_uses_available_and_skips_inactive` |
| US-030 | Venda DRAFT com comprador opcional e data comercial | `test_draft_reserves_without_moving_stock` |
| US-031 | Somente ativo/comercializável, preço local e produto único por venda | `test_inactive_non_sellable_and_duplicate_products_rejected` |
| US-032 | F10/R4/A6, reserva persistente, sem movimento/faturamento | `test_draft_reserves_without_moving_stock` |
| US-033 | Editar considerando reserva própria; descartar libera e preserva | `test_edit_uses_own_reservation_and_updates_atomically`, `test_discard_releases_and_preserves_draft_history` |
| US-034 | Desconto individual antes do geral; maiores restos; soma exata | `test_general_discount_uses_largest_remainder_exactly` |
| US-035 | Alerta por item/total, token vinculado a valores/versão/ator, nova revisão | `test_below_cost_requires_review_and_revalidates_values`, `test_below_cost_requires_fresh_review` |
| US-036 | Seis modalidades; soma exata; total positivo | `test_finalize_requires_exact_payment_sum_and_positive_total` |
| US-037 | Baixa, reserva, movimento, pagamento, evento e auditoria no commit | `test_finalize_consumes_reservation_and_writes_history`, `test_finalize_flow_posts_payment_and_moves_stock` |
| US-038 | Data anterior aceita; futura rejeitada; sem recálculo | `test_future_sale_date_rejected_and_past_allowed` |
| US-039 | Histórico com filtros, snapshots e detalhes | `test_history_filters_and_status`, `test_snapshots_survive_catalog_changes` |

## Critérios de aceitação

| CA | Estado local |
| --- | --- |
| CA-003 | Venda/reserva acima do livre bloqueada nos serviços e na disputa concorrente |
| CA-005/006/021/035/046 | Conclusão atômica, idempotente e sem duplicidade; falha reverte |
| CA-007/032/043/054 | Snapshots de preço, nome e categoria preservados |
| CA-008/023/024/025/026/059/060 | Rascunho, reserva, edição, descarte e persistência |
| CA-009/033 | Soma de pagamentos e total zero bloqueados |
| CA-010 | Abaixo do custo com confirmação auditada e token |
| CA-014 | Reposição por disponível |
| CA-027/028/029/038 | Consumo da reserva própria, disputa da última unidade, R<=F |
| CA-039 | Exclusão bloqueada por histórico; inativação disponível |
| CA-045/070 | Versão de rascunho detecta edição concorrente |
| CA-048 | Rateio conserva centavos |
| CA-058 | Revisão exibe valores antes da confirmação |
| CA-068 | Reenvio informa/retorna resultado sem duplicar |
| CA-053 | Smoke isolado preserva reserva/venda após restore |
| CA-055/056/061/063/065/066/071/072/074/076 | Regressões de interface/temas/assets mantidas |

Cancelamentos, trocas, inventários completos, relatórios e homologação física
permanecem NOT_RUN. Safari físico continua na v0.9.
