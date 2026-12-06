# Revisão de engenharia v0.5.0

Alvo: diff `main...feature/v0.5.0-vendas`, com foco em `apps/sales`, reservas em
`apps/inventory`, ciclo de vida em `apps/catalog` e proteções PostgreSQL.
Revisão com o modelo atual, sem Codex. Não substitui revisão humana.

## Arquitetura

- `sales` não altera `StockBalance`; reserva, consumo e custos passam por funções
  explícitas de `inventory`. A leitura direta de `StockBalance` para prévia de custo
  foi removida e substituída por `inventory.services.outgoing_costs`.
- Ordem de locks fixada: venda, reservas, produtos, saldos; IDs crescentes.
- Conclusão, itens, pagamentos, eventos, movimento `SALE`, reserva e auditoria
  compartilham uma transação. Reenvio usa UUID/hash e retorna o resultado original.
- Venda concluída, itens, pagamentos e eventos são imutáveis por triggers; rascunhos
  permanecem editáveis. Produto com reserva não é inativado e com histórico não é
  excluído.
- Sem microsserviço, SPA, fila ou dependência nova de produção.

## Qualidade e correções

| Achado | Correção | Prova |
| --- | --- | --- |
| `sales` lia `StockBalance` e calculava custo fora do serviço de estoque | `outgoing_costs` em inventory | Suíte de vendas/estoque |
| Exclusão de produto ignorava `reserved_quantity` sem linhas de reserva | Bloqueio adicional pelo saldo reservado | Testes de ciclo de vida |
| Descarte aceitava ausência de versão e podia descartar estado mais novo | `expected_version` obrigatório, erro contextual | `test_discard_requires_expected_version` |
| Status de histórico desconhecido virava "todas" silenciosamente | Status inválido normaliza para concluídas | `test_history_filters_and_status` |
| Ação de status de produto aceitava valor arbitrário como inativar | Valida `true`/`false` | `test_product_status_rejects_unknown_action` |
| Soma de custo da venda podia exceder `NUMERIC(24,6)` | `decimal_value` no total de custo | Testes de custo/overflow |
| Select de desconto tinha rótulo duplicado | Opção vazia "---------" | QA browser + teste de rótulos |
| Finalização renderizava só duas linhas de pagamento, sem forma de adicionar combinação maior | Botão "Adicionar pagamento" e template dinâmico; teste com CASH+PIX | `test_finalize_accepts_combined_payments` |
| E2E de edição lia o ORM antes do POST em URL igual | Espera navegação e mensagem | CI `f78831b` |

## Testes

- 238 testes não-E2E PASS; cobertura total 92,42%; `sales/services.py` 91%,
  `inventory/services.py` 92%, `core` 97%, `audit/catalog` 100%.
- Concorrência em PostgreSQL real: última unidade, duas correções, compra agrupada,
  devolução/correção, reenvio idempotente.
- E2E: 86 PASS locais Chromium/Firefox; CI Ubuntu `f78831b` PASS nos três engines,
  build, `check --deploy` e smoke Compose com venda/restore.
- Evals: **BLOCKED** pelo limite de uso do Codex CLI; nenhum PASS inventado.

## Riscos residuais

- Evals de vendas e snapshot `actual-sales` ainda não executados; gate não pode ser
  promovido antes do reteste.
- WebKit local indisponível no Fedora; matriz coberta na CI, não Safari físico.
- Cancelamentos, trocas, inventários, relatórios, VPN e backup externo fora do escopo.
- A soma de pagamentos e a soma de reservas são garantidas por serviço/reconciliação,
  não por CHECK entre tabelas; testes e reconciliação cobrem o invariante.

**Parecer:** código e testes aptos para revisão humana; promoção bloqueada até os
evals serem executados com sucesso e o aceite de Jean.
