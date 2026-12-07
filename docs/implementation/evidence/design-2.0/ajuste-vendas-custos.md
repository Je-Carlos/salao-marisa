# Ajuste de valores, custos e revisão de venda

**Data:** 07/12/2026. **Branch:** `design/ui-refresh`. **Pedido:** corrigir a revisão de venda no mobile, diferenciar preço de venda e preço de custo, padronizar casas decimais, formatar campos de valor, iniciar o pagamento com uma linha e calcular o resumo em tempo real.

## Decisões do responsável

- Custo unitário continua aceitando até 6 casas. A visualização dos custos é uma preferência do usuário: arredondar (2 casas, padrão) ou mostrar completo (6 casas).
- Exportações CSV/XLSX arredondam custos para 2 casas, junto com as telas.
- Revisão de venda começa com o valor total preenchido e a forma de pagamento em branco, para o usuário selecionar.
- Detalhe do produto mostra preço de venda, preço de custo e lucro unitário.

## O que mudou

- `templates/sales/finalize.html` e `static/css/app.css`: grid com `minmax(0, 1fr)` e `min-width: 0` nos painéis. A tabela de 720 px passa a rolar dentro do painel. Medido em 390 px: scroll global caiu de 774 para 390.
- `apps/accounts/forms.py`, `context_processors.py`, `templates/accounts/preferences.html`: preferência "Exibição dos custos", persistida em `users.preferences.cost_display`, com `cost_precision` no contexto.
- Templates de catálogo, estoque, vendas e relatórios: custos usam `floatformat:cost_precision`; nenhum `floatformat:6` literal ficou nos templates.
- `apps/reports/views.py` e `exports.py`: relatório respeita a preferência; CSV/XLSX arredondam custos para 2 casas e XLSX usa `#,##0.00`.
- `apps/sales/forms.py`, `apps/catalog/forms.py`, `static/js/app.js`: campos de dinheiro recebem `data-money`, limitam a 2 casas ao digitar e formatam ao sair. Custo unitário fica fora da máscara.
- `apps/sales/forms.py` e `views.py`: `FinalizePayments` com uma linha; total preenchido, forma vazia; adicionar pagamento continua disponível.
- `templates/sales/form.html` e `static/js/app.js`: resumo ao vivo com subtotal, descontos dos itens, desconto geral e total estimado; subtotal de cada linha já desconta o desconto do item. O texto mantém que o servidor calcula o rateio exato e valida o total.
- `templates/sales/finalize.html` e JS: saldo de pagamentos em tempo real ("faltam", "excedem" ou "conferem").
- Preço x custo: coluna "Custo un." na lista de produtos, "Preço" e "Custo un." na posição, bloco "Preços" com venda, custo e lucro unitário no detalhe, dica "Custo un." na nova venda, "Custo un." na revisão e no detalhe da venda.

## Exemplo validado

Produto Base Velvet 30, preço de venda R$ 119,90, custo médio R$ 58,00:

- Detalhe: venda R$ 119,90, custo R$ 58,00, lucro unitário R$ 61,90.
- Venda de 2 unidades: líquido R$ 239,80, custo unitário R$ 58,00.
- Com preferência "completo", custo aparece como R$ 58,000000; com "arredondar", R$ 58,00.

O caso original de 2 × R$ 69,90 com custo R$ 140,000000 era matematicamente correto: o custo unitário era R$ 70,00, então 2 × 70,00 = R$ 140,00. O defeito era a exibição em 6 casas.

## Verificações

| Verificação | Resultado |
|---|---|
| Ruff e formatação | PASS |
| Suíte não E2E | 406 PASS; permanece a falha ambiental do script de migration |
| Gate | 82 PASS em 0,37 s |
| E2E Chromium + Firefox | 106 PASS (53 testes × 2 navegadores) |
| Revisão de venda em 390 | sem scroll global; uma linha de pagamento; forma vazia; total preenchido; saldo correto |
| Resumo ao vivo | 2 × R$ 149,90 = R$ 299,80; desconto de 10% = R$ 269,82; desconto geral de R$ 9,82 = R$ 260,00 |
| Máscara | 9,999 vira 10,00 ao sair do campo |
| Preferência de custo | 2 casas por padrão; 6 casas com "completo", inclusive na posição |

## Capturas

- `screens/after-product-prices-1440.png`
- `screens/after-product-full-cost-1440.png`
- `screens/after-product-list-cost-1440.png`
- `screens/after-position-price-cost-1440.png`
- `screens/after-preferences-costs-1440.png`
- `screens/after-sale-summary-1440.png`
- `screens/after-finalize-mobile-390.png`

## Limitações

- WebKit local continua bloqueado por dependências do host.
- O eval independente segue sem repetição por limite de cota do Codex CLI; o caso `design-money-costs-summary` foi adicionado.
- Safari físico, leitor de tela e homologação humana permanecem pendentes.
- Nenhuma migration, cálculo de negócio, modelo ou permissão foi alterado. O banco de demonstração é sintético.
