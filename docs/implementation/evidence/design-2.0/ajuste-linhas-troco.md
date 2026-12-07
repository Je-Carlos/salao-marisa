# Linhas removíveis e troco em dinheiro

**Data:** 07/12/2026. **Branch:** `design/ui-refresh`. **Pedido:** compra começar com uma linha e permitir remover; venda permitir remover itens; registrar troco de pagamento em dinheiro e exibi-lo nos relatórios.

## Mudanças

### Compra
- `PurchaseLines` passou a `extra=0` com `min_num=1` e `can_delete=True`. A tela mostra uma linha e o botão Adicionar item.
- Cada linha ganhou o botão Remover. Ele marca o `DELETE` do formset, esconde a linha, renumera as visíveis e desativa o remover quando resta uma.
- O POST de `inventory:purchase_create` ignora as linhas marcadas para remoção no cálculo do total e na incorporação ao estoque.

### Venda
- `SaleItems` ganhou `can_delete=True`; o formulário de venda tem o mesmo botão Remover.
- `sale_data` ignora linhas marcadas para remoção; o resumo em tempo real também ignora as linhas removidas.
- A última linha visível não pode ser removida; o servidor mantém `min_num=1`.

### Troco
- Migration `sales/0006_sale_payment_cash_change`: `sale_payments` ganhou `received_amount` e `change_amount`, com constraints de par, recebido maior ou igual ao valor, troco igual a recebido menos valor e troco apenas em CASH.
- `FinalizePaymentForm` adiciona "Valor recebido (dinheiro)"; o campo aparece só quando a forma é Dinheiro. O navegador calcula "Troco: R$ ..." em tempo real.
- `_validate_payments` aceita recebido apenas para CASH, rejeita recebido menor que o valor e grava `change_amount = received - amount`. O total da venda continua sendo a soma dos valores creditados.
- O detalhe da venda mostra "recebidos R$ 200,00 · troco R$ 50,00".
- O relatório "Resumo diário por forma de pagamento" ganhou as colunas Recebido e Troco; CSV e XLSX trazem as colunas automaticamente.
- A auditoria da conclusão registra os totais de recebido e troco.

## Validação manual

- Compra: uma linha inicial; Adicionar item cria a segunda; Remover esconde, marca `DELETE` e renumera; a linha removida não entra no total.
- Venda: uma linha inicial; Adicionar cria a segunda; Remover esconde e marca `DELETE`; o rascunho salvo fica com um item.
- Troco: venda de R$ 119,90, dinheiro recebido R$ 200,00, troco R$ 80,10. Detalhe e relatório exibem os três valores; o total permanece R$ 119,90.
- Relatório de pagamentos: colunas `DATA COMERCIAL`, `FORMA`, `VALOR`, `RECEBIDO`, `TROCO`.

## Testes

| Verificação | Resultado |
|---|---|
| Ruff e formatação | PASS |
| Suíte não E2E | 406 PASS; falha ambiental do script de migration permanece |
| Gate | 82 PASS em 0,37 s |
| E2E Chromium + Firefox | 106 PASS (53 testes × 2 navegadores) |
| Migration | `makemigrations --check` sem drift; `sales.0006` aplicada no banco de teste e no banco de demonstração |
| Unidade | compra com uma linha e DELETE ignorado; venda com DELETE ignorado; troco gravado; PIX com recebido rejeitado; recebido menor rejeitado; relatório com Recebido/Troco |
| E2E | compra com adicionar/remover; venda com remover item; troco no detalhe e no relatório |

## Capturas

- `screens/after-purchase-one-line-1440.png`
- `screens/after-purchase-add-line-1440.png`
- `screens/after-sale-remove-line-1440.png`
- `screens/after-finalize-cash-change-1440.png`
- `screens/after-finalize-cash-change-390.png`
- `screens/after-sale-detail-change-1440.png`
- `screens/after-report-payments-change-1440.png`

## Limitações

- WebKit local continua bloqueado por dependências do host.
- A repetição do eval independente segue bloqueada pela cota do Codex CLI; os casos de troco e remoção foram adicionados em `apps/sales/evals/cases.json` e `apps/inventory/evals/cases.json`.
- A migration é nova e não foi aplicada em produção. Nenhum dado de produção foi usado.
- O troco é informativo e financeiro por pagamento em dinheiro; não há cálculo de notas e moedas nem integração bancária.
