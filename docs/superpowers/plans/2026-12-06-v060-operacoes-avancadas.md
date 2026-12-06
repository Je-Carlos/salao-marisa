# v0.6.0 Operações avançadas — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans or superpowers:subagent-driven-development. Steps use checkbox syntax.

**Goal:** cancelar venda concluída com decomposição e reembolso, registrar troca vinculada sem baixa duplicada, e executar inventário atômico com reconferência.

**Architecture:** dois domínios. `sales` orquestra cancelamento e troca chamando `inventory` para retorno e baixa. `inventory` ganha `InventorySession`/`InventoryCount` e serviço de confirmação atômica. Escrita só em `services.py`. Lock ascendente: venda, itens, produtos, saldos.

**Tech Stack:** Django 5.2, PostgreSQL 18, pytest, Playwright.

**Spec:** `docs/superpowers/specs/2026-12-06-v060-operacoes-avancadas-design.md`

## Global Constraints

- `F >= R >= 0`, `F=0` implica `V=0`. Decimal, nunca float. Dinheiro 2 casas, custo 6.
- Venda concluída imutável exceto transição `COMPLETED -> CANCELLED` com totais inalterados.
- Toda escrita recebe `actor` e `request_id`, usa `execute_once`, registra auditoria na mesma transação.
- Locks em ordem crescente; revalidar sob lock. Sem signal para efeito crítico.
- Testes gate determinísticos; evals com casos em `apps/*/evals/cases.json`.

## Review Focus

1. Cancelamento com item parcialmente retornado e custo residual de 6 casas: soma de retornado, mantido e perdido deve igualar quantidade e custo originais.
2. Troca com mesmo produto mantido e unidade nova na mesma linha: preço e desconto precisam conservar o valor já pago.
3. Troca sucessiva: original já cancelada não pode ser cancelada de novo nem gerar ciclo.
4. Inventário com versão alterada entre contagem e confirmação: precisa exigir reconferência, nunca aplicar ajuste velho.
5. Inventário com contagem menor que reservado: precisa bloquear sem cancelar rascunho silenciosamente.
6. Reembolso e recebimento: só o complemento gera novo recebimento; reaproveitado preserva origem e modalidade.

---

### Task 0: Banco de teste isolado e baseline

- [ ] Criar container PostgreSQL 18.7 isolado em porta 5434 e rodar regressão v0.5.0.

### Task 1: Movimento `SALE_RETURN`

**Files:** `apps/inventory/models.py`, `apps/inventory/migrations/0006_sale_return.py`, `apps/inventory/tests/test_integrity.py`

**Interfaces:** `StockMovement.Type.SALE_RETURN`; tipo positivo com `sale_item` obrigatório.

- [ ] Teste falhando: `SALE_RETURN` positivo exige `sale_item`; tipo desconhecido rejeitado.
- [ ] Migration remove/readiciona `movement_known_type`, `movement_type_sign`, `movement_sale_origin` e cria `movement_sale_return_origin`.
- [ ] Teste passa e commit.

### Task 2: Modelos de cancelamento e triggers

**Files:** `apps/sales/models.py`, `apps/sales/migrations/0004_cancellation.py`, `apps/sales/tests/test_integrity.py`

**Interfaces:** `Sale.cancelled_at/by`, `cancellation_reason`, `refund_justification`, `replacement_of`; `SaleCancellationItem(sale, sale_item, returned_quantity, kept_quantity, lost_quantity, returned_cost, kept_cost, lost_cost)`; `SalePayment.origin_payment`.

- [ ] Teste falhando de constraints: CANCELLED exige ator/data; `replacement_of` único.
- [ ] Migration recria `protect_sale_history` permitindo só `COMPLETED->CANCELLED` com totais iguais, e `protect_sale_children` permitindo INSERT de `payment_events` com pai DRAFT ou COMPLETED.
- [ ] Testes de trigger: update de total bloqueado; insert de refund em COMPLETED permitido; update/delete de evento bloqueado.
- [ ] Commit.

### Task 3: Serviço `cancel_sale`

**Files:** `apps/sales/services.py`, `apps/inventory/services.py`, `apps/sales/tests/test_cancellation.py`

**Interfaces:**
- `inventory.services.return_sale_stock(*, sale, items, actor, request_id)` — `items: [{sale_item, product_id, quantity, value}]`.
- `sales.services.cancel_sale(*, actor, request_id, sale_id, expected_version, reason, items, refunds=None, refund_justification="")` — `items: [{sale_item_id, returned_quantity, lost_quantity}]`.
- `sales.services._split_value(total, weights)` — rateio exato 6 casas.

- [ ] Teste falhando: retorno recompõe custo histórico, perdido não move, soma conservada.
- [ ] Teste falhando: sem reembolso exige justificativa; reembolso vira `PaymentEvent` REFUND; segundo cancelamento rejeitado; replay idempotente.
- [ ] Implementar serviço e helpers.
- [ ] Teste de concorrência: dois cancelamentos, um vence.
- [ ] Commit.

### Task 4: Serviço `create_replacement`

**Files:** `apps/sales/services.py`, `apps/inventory/services.py`, `apps/sales/tests/test_replacement.py`

**Interfaces:**
- `inventory.services.consume_sale_stock(*, sale, items, actor, request_id)` — baixa sem reserva, retorna custos.
- `sales.services.create_replacement(*, actor, request_id, sale_id, expected_version, reason, items, new_items, complement_payments=None, refund_justification="", sale_date=None)`.

- [ ] Teste 130/150: complemento 20, só 20 de recebimento, movimentos só das unidades novas.
- [ ] Teste item mantido preserva custo; retornado reentra; troca igual não gera recebimento; troca inferior gera reembolso.
- [ ] Teste mesma linha com mantido + novo; várias modalidades; cadeia sucessiva sem ciclo.
- [ ] Implementar serviço.
- [ ] Commit.

### Task 5: UI de cancelamento e troca

**Files:** `apps/sales/views.py`, `apps/sales/urls.py`, `apps/sales/forms.py`, templates `sales/cancel.html`, `sales/replacement.html`, `sales/detail.html`, `sales/history.html`.

- [ ] Rotas `vendas/<pk>/cancelar/` e `vendas/<pk>/troca/` para COMPLETED.
- [ ] Formulários com decomposição, reembolso e complemento; mensagens e bloqueios.
- [ ] Testes de UI: cancelar, bloquear sem motivo, troca e link da substituta.
- [ ] Commit.

### Task 6: Modelos de inventário

**Files:** `apps/inventory/models.py`, `apps/inventory/migrations/0007_inventory_session.py`, `apps/inventory/tests/test_integrity.py`, `docs/adr/ADR-019-inventario.md`

**Interfaces:** `InventorySession(status, scope, notes, version, created_by, completed_at/by, cancelled_at/by)`; `InventoryCount(session, product, expected_physical, counted_physical, captured_version, counted_by, counted_at, notes)`.

- [ ] Teste falhando de constraint de status e unicidade por sessão/produto.
- [ ] Migration e testes passam.
- [ ] Commit.

### Task 7: Serviços de inventário

**Files:** `apps/inventory/services.py`, `apps/inventory/tests/test_inventory.py`

**Interfaces:**
- `start_inventory(*, actor, request_id, product_ids=None, notes="")`
- `record_count(*, actor, request_id, session_id, product_id, counted_physical, notes="")`
- `inventory_preview(*, session)`
- `confirm_inventory(*, actor, request_id, session_id, expected_version, reason)`
- `cancel_inventory(*, actor, request_id, session_id, expected_version, reason)`

- [ ] Teste: F10/R8 contagem 6 bloqueia confirmação.
- [ ] Teste: versão mudou exige reconferência.
- [ ] Teste: confirmação aplica todos os ajustes ou nenhum; cancelar não move.
- [ ] Teste de concorrência inventário contra saída.
- [ ] Implementar e commit.

### Task 8: UI de inventário

**Files:** `apps/inventory/views.py`, `apps/inventory/urls.py`, `apps/inventory/forms.py`, templates `inventory/inventory_*`, `templates/layouts/app.html`.

- [ ] Lista, início, contagem, revisão/confirmação e cancelamento.
- [ ] Testes de UI cobrindo bloqueio e confirmação.
- [ ] Commit.

### Task 9: Evals, docs e regressão completa

- [ ] Casos novos em `apps/sales/evals/cases.json` e `apps/inventory/evals/cases.json`.
- [ ] Atualizar READMEs dos apps, roteiro v0.6.0, CHANGELOG, README e rastreabilidade.
- [ ] `ruff check`, `ruff format --check`, `manage.py check`, `makemigrations --check`, regressão `-m "not e2e"` com cobertura.
- [ ] Evals: rodar ou registrar BLOCKED sem inventar resultado.
- [ ] Commit.

### Task 10: Evidências e entrega

- [ ] `docs/implementation/evidence/v0.6.0/{relatorio,checklist,matriz-local,continuidade,revisao-engenharia}.md`.
- [ ] Bump para 0.6.0, commit e push.
- [ ] Reportar restart necessário.
