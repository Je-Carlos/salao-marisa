# Matriz local v0.6.0

Base: tag `v0.5.0` (`2a4eb59`). Branch: `feature/v0.6.0-operacoes-avancadas`.
Ambiente: PostgreSQL 18.7 isolado, Python 3.13, Django 5.2, dados fictícios.

| US | Aceite local | Evidência |
| --- | --- | --- |
| US-040 | Cancelamento integral único, motivo obrigatório, histórico preservado | `test_cancel_returns_eligible_units_at_historical_cost_and_separates_loss`, `test_cancel_records_refund_events_and_blocks_second_cancel` |
| US-041 | Decomposição retornado/mantido/perdido com quantidade e custo conservados; retorno pelo custo histórico | `test_cancel_returns_eligible_units_at_historical_cost_and_separates_loss`, `test_cancel_splits_residual_cost_exactly` |
| US-042 | Reembolso efetivado em evento ou ausência justificada; limite ao total | `test_cancel_requires_reason_refund_or_justification`, `test_cancel_records_refund_events_and_blocks_second_cancel`, `test_cancel_rejects_refund_above_net_total` |
| US-043 | Troca vinculada move só diferenças, cobra só complemento, preserva custo e origem | `test_replacement_moves_only_new_units_and_charges_only_difference`, `test_replacement_equal_value_creates_no_new_receipt`, `test_replacement_cheaper_records_refund`, `test_replacement_preserves_kept_cost_and_uses_current_cost_for_new_units`, `test_replacement_merges_kept_and_new_units_on_same_line`, `test_replacement_chain_cannot_cancel_the_original_twice` |
| US-044 | Sessão IN_PROGRESS completa ou selecionada com contagens iniciais | `test_start_full_inventory_creates_counts_for_all_balances` |
| US-045 | Contagem física recaptura saldo e versão | `test_record_count_and_confirm_apply_adjustment`, `test_record_count_rejects_product_outside_session` |
| US-046 | Versão alterada exige reconferência; contagem menor que reservado bloqueia | `test_confirm_requires_recount_after_stock_changes`, `test_confirm_blocks_while_counted_is_below_reserved`, `test_confirm_races_stock_out_without_lost_update` |
| US-047 | Confirmação atômica, idempotente e cancelamento sem ajuste | `test_record_count_and_confirm_apply_adjustment`, `test_confirm_replay_is_idempotent`, `test_cancel_inventory_does_not_change_stock` |

## Critérios de aceitação

| CA | Estado local |
| --- | --- |
| CA-011 | Cancelamento retira a venda dos totais e preserva histórico; reembolso separado |
| CA-012 | Devolução recompõe apenas unidades retornadas elegíveis |
| CA-013 | Inventário gera ajuste por divergência e preserva contagens |
| CA-030 | Contagem menor que reservado bloqueia até resolução explícita |
| CA-031 | Troca move apenas unidades novas; itens mantidos não geram baixa |
| CA-034 | Perdido separado, sem nova baixa e sem aumentar estoque |
| CA-040 | Segundo cancelamento rejeitado |
| CA-042 | Retorno usa custo histórico do item original |
| CA-044 | Versão alterada exige recontagem |
| CA-049 | Troca igual não gera novo recebimento |
| CA-050 | Troca com complemento registra só a diferença |
| CA-051 | Cancelamento sem retorno registra perda sem baixa adicional |
| CA-052 | Cancelamento e substituta usam datas de evento e data da troca |
| CA-062 | UI mostra decomposição, reembolso e vínculo da substituta |

Relatórios, homologação física, Safari real, acessibilidade manual e produção permanecem NOT_RUN.
