# Vendas v0.6.0

Limite de escrita: `services.py`. Vendas usam serviços de estoque para reservar,
retornar e baixar; nunca alteram `StockBalance` diretamente. Toda escrita recebe
`actor` e `request_id` (UUID), registra auditoria e compartilha transação com a
idempotência. Mesmo UUID/ator/conteúdo retorna o resultado original; conteúdo
divergente é rejeitado.

| Serviço | Entrada | Resultado |
| --- | --- | --- |
| `create_draft` | `data`: comprador/data/itens/desconto geral | `Sale` DRAFT com reservas |
| `update_draft` | `sale_id`, `expected_version`, `data` | `Sale` DRAFT atualizada |
| `discard_draft` | `sale_id`, `expected_version` | `Sale` DISCARDED sem reservas |
| `completion_preview` | `sale`, `actor` | prévia de custos, alerta e token assinado |
| `finalize_sale` | `sale_id`, `expected_version`, pagamentos, token | `Sale` COMPLETED |
| `cancel_sale` | `sale_id`, `expected_version`, motivo, decomposição, reembolsos ou justificativa | `Sale` CANCELLED |
| `create_replacement` | `sale_id`, `expected_version`, motivo, decomposição, itens novos, complemento | `Sale` substituta COMPLETED vinculada |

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
- Cancelamento é integral e único, com motivo. Cada item é decomposto em retornado,
  mantido e perdido; quantidade e custo somam exatamente o original. Retornado reentra
  por movimento `SALE_RETURN` ao custo histórico; perdido fica separado e não sofre nova
  baixa. Reembolso efetivado vira `PaymentEvent` REFUND, limitado ao valor líquido
  retornado e a uma modalidade já usada na venda; ausência exige justificativa.
- Troca vinculada cancela a original e cria uma substituta `COMPLETED` com
  `replacement_of`. Itens mantidos e perdidos preservam preço e custo históricos, novos
  itens usam o custo médio atual, e só as unidades novas geram movimento `SALE`. O
  complemento recebe apenas a diferença; pagamentos reaproveitados preservam origem e
  modalidade. Unidade perdida não gera reembolso automático: continua no valor retido da
  substituta. Troca mais barata registra REFUND da diferença somente quando o valor
  devolvido excede a substituta. Troca sem diferença física ou comercial é rejeitada.
  Item novo abaixo do custo exige confirmação explícita, gravada na substituta. Cadeia
  sucessiva é permitida, sem recancelar a original.
- Venda concluída, itens, pagamentos e eventos são imutáveis por triggers PostgreSQL,
  exceto a transição `COMPLETED -> CANCELLED` com totais inalterados.

## Operação

```sh
uv run pytest apps/sales apps/catalog apps/inventory -m "not e2e"
uv run pytest apps/sales -m e2e --browser chromium --browser firefox --browser webkit
uv run python tools/evals/run.py --cases apps/sales/evals/cases.json --output /tmp/opencode/sales-evals.json
uv run python manage.py reconcile_stock
```

`reconcile_stock` compara também `R` com a soma das reservas ativas. Evidências:
`docs/implementation/evidence/v0.6.0/`. Relatórios e homologação não pertencem a este
incremento.
