# Estoque v0.6.0

Limite de escrita: `services.py`. Views e catálogo usam essas funções, não atualizam
`StockBalance` diretamente. Todas as operações de escrita recebem `actor` e
`request_id` (UUID), registram auditoria e compartilham uma transação com a
idempotência. Mesmo UUID/ator/conteúdo retorna o resultado original; conteúdo
divergente é rejeitado.

| Serviço | Entrada adicional | Resultado |
| --- | --- | --- |
| `register_purchase` | `data`: `items[{product_id, quantity, unit_cost}]`, fornecedor/data/documento/observações opcionais | `Purchase` |
| `register_initial_balance` | `product_id`, `quantity`, `unit_cost` | `StockMovement` |
| `register_stock_out` | `product_id`, `quantity`, `movement_type`, `reason`, `purchase_item_id` opcional | `StockMovement` |
| `adjust_stock` | `product_id`, `reason`, `quantity_delta` ou `value_delta`, custo sem saldo e origem opcionais | `StockMovement` |
| `preview_correction` | `movement_id`, quantidade/valor/custo opcionais | prévia sem escrita, com `expected_version` |
| `correct_movement` | `movement_id`, `expected_version`, `reason`, mesmos parâmetros revisados | `StockMovement` |
| `outgoing_costs` | `quantities` produto→quantidade e saldos já bloqueados opcionais | valores apropriados sem escrita |
| `sync_sale_reservations` | `sale`, quantidades por produto | reservas e `R` atualizados |
| `release_sale_reservations` | `sale` | reservas liberadas |
| `consume_sale_reservations` | `sale`, itens, ator e `request_id` | baixa física e movimentos `SALE` |
| `return_sale_stock` | `sale`, itens `{sale_item, product_id, quantity, value}` | movimentos `SALE_RETURN` |
| `consume_sale_stock` | `sale`, itens sem reserva | movimentos `SALE` e custos apropriados |
| `start_inventory` | `product_ids` opcional, `notes` | `InventorySession` e contagens iniciais |
| `record_count` | `session_id`, `product_id`, `counted_physical`, `notes` | `InventoryCount` com versão capturada |
| `inventory_preview` | `session` | divergências, versão e conflito de reserva sem escrita |
| `confirm_inventory` | `session_id`, `expected_version`, `reason` | ajustes atômicos e sessão COMPLETED |
| `cancel_inventory` | `session_id`, `expected_version`, `reason` | sessão CANCELLED sem movimento |

`initialize_balance` é usado exclusivamente na criação transacional do produto.
Ator e permissão de acesso são responsabilidade do chamador; a interface exige
autenticação e CSRF. Nenhuma chamada externa ocorre com locks abertos.

## Regras

- Quantidades inteiras; físico >= reservado >= 0. Saídas usam apenas o disponível.
- Dinheiro usa `Decimal`, nunca `float`. Total de aquisição por linha em centavos,
  `ROUND_HALF_UP`; valor incorporado e custos internos com seis casas.
- Custo médio deriva de valor/físico; sem unidades é indisponível. A última unidade
  absorve todo resíduo, deixando físico e valor zerados.
- Saldo inicial só sem histórico, mesmo após correção integral.
- Documentos de compra, itens e movimentos são imutáveis por triggers PostgreSQL.
- Estorno exato é integral do último movimento elegível. Compensações físicas usam
  a média atual, limitadas pela quantidade restante, não pelo valor antigo da linha.
  Correção exclusiva de valor respeita o valor restante original.
- Devolução ao fornecedor exige item de compra e respeita compra líquida e saldo
  livre. Correção de devolução recompõe o teto.
- A interface vincula a revisão de correção ao ator, origem, dados e versão com
  assinatura de 30 minutos. Revisão expirada ou estoque alterado exige revisar
  novamente. O serviço mantém idempotência independentemente dessa validade.
- Na compra sem data informada, a data é fixada na primeira execução, não no hash
  do reenvio. Alteração posterior do dia não duplica nem invalida a compra.
- Ordem de locks: idempotência, documentos/itens existentes, origens, produtos,
  saldos; IDs crescentes dentro de cada grupo.
- `SALE_RETURN` exige item de venda e recompõe quantidade e valor pelo custo
  histórico devolvido. `consume_sale_stock` baixa unidades sem reserva para a
  substituta de uma troca.
- Inventário `IN_PROGRESS -> COMPLETED/CANCELLED`. Iniciar cria contagens com a
  versão física atual; cada contagem recaptura versão e saldo esperado e incrementa a
  versão da sessão, invalidando confirmações abertas antes da alteração. Confirmar
  revalida a versão sob lock, exige reconferência se o saldo mudou e bloqueia
  contagem menor que o reservado até resolução explícita dos rascunhos. Aplica
  todos os ajustes em uma transação ou nenhum. Cancelar não altera saldo.
- Movimento ligado a item de venda (`SALE`/`SALE_RETURN`) não é corrigido pela tela de
  correção: o caminho é cancelamento ou troca, que recompõem a cadeia sem duplicar baixa.
- Contagem positiva com físico zero exige ajuste de custo prévio; o inventário não
  inventa custo médio sem referência.

## Reconciliação e validação

Com PostgreSQL de desenvolvimento configurado, `uv run python manage.py
reconcile_stock` compara físico, valor e versão com a cadeia de movimentos em uma
transação somente leitura. Emite JSON e retorna erro diante de divergências.
Não corrige dados. A soma de reservas reais é comparada com o saldo reservado.

```sh
uv run pytest apps/inventory -m "not e2e"
uv run pytest apps/inventory -m e2e --browser chromium --browser firefox --browser webkit
uv run python tools/evals/run.py --cases apps/inventory/evals/cases.json --output /tmp/opencode/inventory-evals.json
```

Evidências e aceite: `docs/implementation/evidence/v0.6.0/`. Relatórios e homologação
não pertencem a este incremento.
