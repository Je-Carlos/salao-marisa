# Revisão de engenharia v0.6.0

Data: 06/12/2026. Autor: modelo LLM em uso na sessão. Base: tag `v0.5.0`.

## O que foi construído

- `sales.cancel_sale`: cancelamento integral único, decomposição por item em
  retornado/mantido/perdido, rateio exato de custo em 6 casas, retorno por
  `SALE_RETURN`, reembolso em `PaymentEvent` REFUND e justificativa obrigatória
  quando não há reembolso.
- `sales.create_replacement`: original cancelada, substituta `COMPLETED` vinculada
  por `replacement_of`, itens mantidos com custo histórico, unidades novas ao custo
  médio atual, pagamentos reaproveitados com `origin_payment`, complemento apenas
  pela diferença e REFUND automático quando a substituta é mais barata.
- `inventory.start_inventory/record_count/inventory_preview/confirm_inventory/cancel_inventory`:
  contagem com versão capturada, reconferência após movimento, bloqueio de contagem
  inferior ao reservado e confirmação atômica por uma única operação idempotente.
- UI de cancelamento, troca e inventário; histórico passa a filtrar canceladas.
- Trigger de venda concluída relaxado só para `COMPLETED -> CANCELLED` com totais
  financeiros inalterados; `payment_events` aceita INSERT em venda `COMPLETED`
  para registrar REFUND, mas continua imutável em update/delete.

## Por que está correto

- Somas de quantidade e custo são conservadas por `_allocate_amount`, que usa
  maiores restos com desempate por índice e total exato na menor unidade (1e-6 para
  custo, 0.01 para comercial). Um item nunca pode ter quantidade negativa e todos os
  itens da venda precisam ser decompostos.
- A original só muda de estado após retorno, decomposição, substituta, pagamentos e
  eventos. `execute_once` usa uma transação para toda a operação; falha em auditoria
  reverte movimento, evento, sessão e ajustes.
- Locks seguem ordem global: operação, venda, itens, produtos, saldos. A confirmação
  de inventário revalida `stock_version` sob lock, então uma saída concorrente força
  reconferência em vez de ser sobrescrita.
- Reaproveitamento de pagamento pega no máximo o menor valor entre original e
  substituta, preservando modalidade e vínculo; só o complemento vira recebimento.
  Reembolso é calculado pelo residual de cada pagamento, sem exceder o total.
- `sale_single_replacement` impede duas substitutas para a mesma original; a cadeia
  só avança para uma venda nova, nunca recancela a original.

## Onde quebra

- Contagem de inventário com físico zero e quantidade positiva é bloqueada: sem
  custo de referência o sistema não inventa valor. Exige ajuste de custo antes.
- Reembolso parcial em cancelamento puro não é validado contra a decomposição; o
  operador informa o valor efetivamente devolvido, limitado ao total da venda.
- Item mantido e unidade nova do mesmo produto viram uma linha com preço do item novo
  e desconto fixo que preserva o valor já pago. A coluna de preço unitário não mostra
  o preço original do item mantido, apenas o preço novo e o desconto compensatório.
- O trigger permite `COMPLETED -> CANCELLED` com totais iguais. Ele não valida a
  existência de decomposição; essa invariante é garantida pelo serviço e pelos testes.
- Inventário completo inclui todos os saldos existentes no momento do início. Produto
  criado depois não entra na sessão.

## Correções após revisão independente (07/12/2026)

- Unidade marcada como perdida não gera reembolso automático; o valor retido entra na
  substituta e o cliente continua cobrado pela unidade que não voltou.
- Troca sem retorno, perda ou item novo é rejeitada; não cancela nem redata a venda.
- Item novo abaixo do custo exige confirmação explícita e grava ator/data na substituta.
- Reembolso de cancelamento é limitado ao valor líquido retornado e precisa usar uma
  modalidade já presente na venda.
- Correção manual de movimento ligado a item de venda é bloqueada; o caminho é
  cancelamento ou troca.
- Cada contagem incrementa a versão da sessão, invalidando uma confirmação aberta antes
  da alteração.
- Trigger permite INSERT em `payment_events` de venda concluída apenas para REFUND,
  bloqueia reatribuição de `sale_id` e exige decomposição completa para cancelar.
- UI aceita várias linhas de reembolso, item novo e complemento; detalhe mostra
  recebimentos/reembolsos; canceladas filtram pela data do evento; sessão encerrada
  redireciona as telas de confirmação.
