# Matriz de aceite da candidata v0.4.0

Base: `693e50c`. Código principal: `43e2fab`, regressão adicional `456121d`. Ambiente: PostgreSQL 18.7 isolado,
dados fictícios, Python 3.13.18 / Django 5.2.19. Aceite humano pendente.
Comandos, cobertura e CI: [relatório](relatorio.md).

| US | Critério local | Testes/evidência |
| --- | --- | --- |
| US-019 | Detalhe de produto com saldos, média e movimentos vinculados | `test_browser.py::test_grouped_purchase_position_history_out_and_correction` |
| US-021 | F/R/A, valor e média; média indisponível sem unidades | `test_ui.py::test_position_purchase_and_movement_filters`, `test_services.py::test_purchase_average_and_last_unit` |
| US-022 | Saldo inicial somente sem histórico, opcional no cadastro e atômico | `test_initial_never_repeated_even_after_reversal`, `test_catalog_form_accepts_optional_initial_balance_and_rolls_back` |
| US-023 | Compras agrupadas, centavos incorporados, custo médio e fornecedor efetivo | `test_purchase_average_and_last_unit`, `test_purchase_effective_supplier_can_differ_from_preferred_and_is_snapshotted`, `test_grouped_purchase_rolls_back_after_second_movement_is_written` |
| US-024 | Consumo, perda, avaria, brinde, outros e devolução limitada à origem/livre | `test_reservations_protected_and_history_immutable`, `test_supplier_net_capacity`, `test_stock_action_forms_write_only_valid_commands` |
| US-025 | Ajuste físico e exclusivo de valor justificados, sem saldo/valor inválido | `test_physical_adjustment_values_at_current_average_and_respects_reserved`, `test_invalid_adjustments_leave_no_operation`, `test_cost_adjustment_and_partial_value_correction` |
| US-026 | Consulta por produto, tipo e intervalo, sem alterar histórico | `test_position_purchase_and_movement_filters`, E2E |
| US-027 | Estorno exato, compensações parciais, teto líquido, revisão e reenvio | `test_exact_partial_compensation_and_conflict`, `test_physical_compensation_uses_current_cost_not_original_value_ceiling`, `test_correction_confirmation_and_replay_after_stock_changes` |
| US-028 | Constraints, atomicidade, locks, idempotência e reconciliação | `test_integrity.py`, `test_lock_order.py`, `test_migrations.py`, concorrência em `test_services.py` |

Nomes sem caminho pertencem aos testes de `apps/inventory/tests/`.
O status executado de cada suíte e da CI está no relatório, não é inferido pela
existência do arquivo.

| CA | Alcance nesta candidata |
| --- | --- |
| CA-001/002/004/037/041/047/057 | Aceite local de estoque coberto por integração PostgreSQL e interface |
| CA-029 | Bloqueio acima do livre comprovado com R sintético; integração com reservas reais deve ser repetida na v0.5 |
| CA-038 | CHECK de reserva acima do físico comprovado; soma de reservas reais NOT_RUN v0.5 |
| CA-046 | UUID divergente rejeitado; reenvio preserva resultado inclusive após novo saldo e meia-noite |
| CA-018/020 | Smoke isolado com compra/saída, histórico e auditoria persistidos e restaurados; não é homologação de produção ou backup externo |
| CA-022/061/063/068/070 | Regressões de autenticação, CSRF, formulários, HTMX, reenvio e revisão desatualizada |
| CA-055/056/065/066/071/072/074/076 | Evidências automatizadas responsivas/temas/assets e regressão; revisão manual de acessibilidade não substituída |
| CA-003 e critérios comerciais/reservas | NOT_RUN integral, v0.5 ou posterior |
| CA-042 (retorno de venda ao custo histórico) | NOT_RUN integral, v0.6. Não confundir com compensação de estoque da US-027 |
| Safari/iPhone físico, contraste manual, VPN, backup externo | NOT_RUN, gates operacionais futuros |

Playwright WebKit não é Safari físico. Não há autorização de promoção, tag,
produção ou próximo incremento nesta matriz.
