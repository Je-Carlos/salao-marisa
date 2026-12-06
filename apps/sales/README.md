# Vendas v0.5.0

Limite de escrita: `services.py`. Vendas usam serviços de estoque para reservar e
baixar; nunca alteram `StockBalance` diretamente. Toda escrita recebe `actor` e
`request_id` (UUID), registra auditoria e compartilha transação com a idempotência.
Mesmo UUID/ator/conteúdo retorna o resultado original; conteúdo divergente é
rejeitado.

| Serviço | Entrada | Resultado |
| --- | --- | --- |
| `create_draft` | `data`: comprador/data/itens/desconto geral | `Sale` DRAFT com reservas |
| `update_draft` | `sale_id`, `expected_version`, `data` | `Sale` DRAFT atualizada |
| `discard_draft` | `sale_id`, `expected_version` | `Sale` DISCARDED sem reservas |
| `completion_preview` | `sale`, `actor` | prévia de custos, alerta e token assinado |
| `finalize_sale` | `sale_id`, `expected_version`, pagamentos, token | `Sale` COMPLETED |

## Regras

- Somente produto ativo e comercializável, com preço positivo. Cada produto aparece
  uma vez por venda; preço negociado não altera o catálogo.
- Rascunho reserva `R` sem alterar `F`, `V`, versão física ou gerar faturamento/CMV.
  Reservas não expiram e só podem consumir o livre; na edição, o disponível da própria
  venda é `A + reserva anterior`. Descartar libera tudo e preserva `DISCARDED`.
- Desconto individual incide sobre a linha e vem antes do geral. O geral é rateado
  proporcionalmente com maiores restos e desempate por ID estável; a soma é exata em
  centavos. Total final deve ser positivo.
- Conclusão revalida versão, produto ativo/comercializável, reservas e pagamentos.
  A soma dos pagamentos deve ser exatamente o total. Seis modalidades; sem fiado,
  parcelas, taxas ou troco. Cartão é aprovação declarada.
- Abaixo do custo: prévia por item e total; confirmação assinada por 30 minutos,
  vinculada a valores, itens, ator e versão. Qualquer mudança exige nova revisão.
- Conclusão consome apenas a reserva da própria venda, cria movimento `SALE` por item,
  grava custo histórico, pagamentos, `payment_events` e auditoria no mesmo commit.
  Reenvio com a mesma chave devolve a venda original.
- Data comercial anterior é permitida; futura é rejeitada. Baixa e custo ocorrem no
  momento real da conclusão, sem recalcular o passado.
- Venda concluída, itens, pagamentos e eventos são imutáveis por triggers PostgreSQL.
  Produto com histórico de venda/movimento não é excluído; inativação e remoção de
  comercialização exigem resolver reservas ativas.

## Operação

```sh
uv run pytest apps/sales apps/catalog apps/inventory -m "not e2e"
uv run pytest apps/sales -m e2e --browser chromium --browser firefox --browser webkit
uv run python tools/evals/run.py --cases apps/sales/evals/cases.json --output /tmp/opencode/sales-evals.json
uv run python manage.py reconcile_stock
```

`reconcile_stock` agora compara também `R` com a soma das reservas ativas. Evidências:
`docs/implementation/evidence/v0.5.0/`. Cancelamentos, trocas, inventários e relatórios
não pertencem a este incremento.
