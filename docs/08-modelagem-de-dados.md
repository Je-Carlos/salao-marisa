# Modelagem de dados — aprovada

21 entidades próprias, mais tabelas internas Django (django_session, permissões, grupos, migrations etc.). DM-001–013 aprovadas. PostgreSQL 18, banco `salao_marisa`, schema `public`, UTF-8, UTC em timestamps e apresentação America/Sao_Paulo. Nomes em inglês snake_case plural; models singular PascalCase, `db_table` explícito; PK BigAutoField, exceções indicadas. Códigos comerciais por sequência (lacunas permitidas), UUID para idempotência. `NUMERIC`/Decimal, TextChoices mais CHECK para enums. Campos opcionais de texto podem usar string vazia conforme convenção Django; NULL explícito conforme dicionário. Migrations são a fonte física oficial; este dicionário é especificação, não DDL executado.

## Decisões DM

| ID | Decisão |
| --- | --- |
| DM-001 | Separar stock_balances. |
| DM-002 | Armazenar valor total de custo, derivar média. |
| DM-003 | BIGINT, UUID idempotência, sequências comerciais. |
| DM-004 | Preservar DISCARDED. |
| DM-005 | Separar payment_events. |
| DM-006 | Substituta com data da troca por padrão. |
| DM-007 | Registrar reembolso realizado ou justificar formalmente ausência. |
| DM-008 | Política decimal e arredondamento aprovada. |
| DM-009 | COST_ADJUSTMENT justificado. |
| DM-010 | Resolver reservas antes de inativar. |
| DM-011 | Transações, locks, versão e idempotência. |
| DM-012 | Separar privilégios PostgreSQL. |
| DM-013 | Modelo relacional, índices, constraints e migrations aprovados. |

## Entidades e campos

### `users` — User

Identidade customizada AbstractUser. Módulo `accounts`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| username | VARCHAR(150) | UQ |
| password | VARCHAR(128) | hash |
| first_name | VARCHAR(150) | opcional |
| last_name | VARCHAR(150) | opcional |
| email | VARCHAR(254) | opcional |
| is_active | BOOLEAN | Obrigatório |
| is_staff | BOOLEAN | Obrigatório |
| is_superuser | BOOLEAN | Obrigatório |
| last_login | TIMESTAMPTZ | NULL |
| date_joined | TIMESTAMPTZ | Obrigatório |
| preferences | JSONB | Obrigatório |

### `establishment_settings` — EstablishmentSettings

Configuração única. Módulo `settings`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK; singleton |
| name | VARCHAR(150) | Obrigatório |
| phone | VARCHAR(30) | opcional |
| email | VARCHAR(254) | opcional |
| address | TEXT | opcional |
| updated_by_id | BIGINT | FK users NULL |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `categories` — Category

Classificação simples. Módulo `catalog`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| name | VARCHAR(100) | UQ lower(name) |
| description | TEXT | opcional |
| is_active | BOOLEAN | default true |
| created_at | TIMESTAMPTZ | Obrigatório |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `suppliers` — Supplier

Fornecedor. Módulo `catalog`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| name | VARCHAR(150) | Obrigatório |
| contact_name | VARCHAR(150) | opcional |
| phone | VARCHAR(30) | opcional |
| email | VARCHAR(254) | opcional |
| notes | TEXT | opcional |
| is_active | BOOLEAN | default true |
| created_at | TIMESTAMPTZ | Obrigatório |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `products` — Product

Cadastro e preço. Módulo `catalog`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sku | VARCHAR(30) | UQ imutável; sequência |
| name | VARCHAR(200) | Obrigatório |
| description | TEXT | opcional |
| brand | VARCHAR(100) | opcional |
| category_id | BIGINT | FK categories |
| preferred_supplier_id | BIGINT | FK suppliers NULL |
| sale_price | NUMERIC(18,2) | NULL se não comercializável |
| is_sellable | BOOLEAN | default true |
| minimum_stock | INTEGER | >=0 |
| target_stock | INTEGER | >= mínimo |
| notes | TEXT | opcional |
| is_active | BOOLEAN | default true |
| created_at | TIMESTAMPTZ | Obrigatório |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `stock_balances` — StockBalance

Posição física e reservada, 1:1. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| product_id | BIGINT | PK/FK products |
| physical_quantity | INTEGER | >=0 |
| reserved_quantity | INTEGER | >=0 e <= físico |
| stock_value | NUMERIC(24,6) | >=0; zero se físico zero |
| stock_version | BIGINT | >=0 |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `stock_movements` — StockMovement

Livro histórico de quantidades e valores. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| product_id | BIGINT | FK products |
| movement_type | VARCHAR(32) | enum |
| quantity_delta | INTEGER | variação com sinal |
| quantity_before | INTEGER | >=0 |
| quantity_after | INTEGER | >=0 |
| unit_cost | NUMERIC(18,6) | custo de referência |
| value_delta | NUMERIC(24,6) | variação com sinal |
| value_before | NUMERIC(24,6) | >=0 |
| value_after | NUMERIC(24,6) | >=0 |
| stock_version | BIGINT | UQ com product_id |
| purchase_item_id | BIGINT | FK purchase_items NULL |
| sale_item_id | BIGINT | FK sale_items NULL |
| inventory_item_id | BIGINT | FK inventory_items NULL |
| cancellation_item_id | BIGINT | FK sale_cancellation_items NULL |
| reversal_of_id | BIGINT | FK stock_movements NULL |
| operation_id | UUID | FK operation_requests |
| reason | TEXT | obrigatório quando aplicável |
| created_by_id | BIGINT | FK users |
| created_at | TIMESTAMPTZ | Obrigatório |

### `stock_reservations` — StockReservation

Reservas ativas, sem expiração. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sale_id | BIGINT | FK sales |
| product_id | BIGINT | FK products |
| quantity | INTEGER | >0 |
| created_at | TIMESTAMPTZ | Obrigatório |
| updated_at | TIMESTAMPTZ | Obrigatório |

### `purchases` — Purchase

Compra individual ou agrupada. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| supplier_id | BIGINT | FK suppliers NULL |
| supplier_name_snapshot | VARCHAR(150) | opcional |
| document_number | VARCHAR(80) | opcional |
| purchase_date | DATE | Obrigatório |
| total_cost | NUMERIC(18,2) | Obrigatório |
| notes | TEXT | opcional |
| created_by_id | BIGINT | FK users |
| created_at | TIMESTAMPTZ | Obrigatório |

### `purchase_items` — PurchaseItem

Mercadorias adquiridas. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| purchase_id | BIGINT | FK purchases |
| product_id | BIGINT | FK products |
| quantity | INTEGER | >0 |
| unit_cost | NUMERIC(18,6) | Obrigatório |
| total_cost | NUMERIC(18,2) | Obrigatório |
| product_name_snapshot | VARCHAR(200) | Obrigatório |
| sku_snapshot | VARCHAR(30) | Obrigatório |

### `inventories` — Inventory

Sessão de inventário. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| inventory_number | BIGINT | UQ |
| status | VARCHAR(20) | IN_PROGRESS/COMPLETED/CANCELLED |
| description | VARCHAR(200) | Obrigatório |
| notes | TEXT | opcional |
| created_by_id | BIGINT | FK users |
| completed_by_id | BIGINT | FK users NULL |
| created_at | TIMESTAMPTZ | Obrigatório |
| completed_at | TIMESTAMPTZ | NULL |

### `inventory_items` — InventoryItem

Contagem e versão conferida. Módulo `inventory`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| inventory_id | BIGINT | FK inventories |
| product_id | BIGINT | FK products |
| expected_quantity | INTEGER | >=0 |
| counted_quantity | INTEGER | NULL ou >=0 |
| counted_stock_version | BIGINT | NULL |
| adjustment_quantity | INTEGER | NULL |
| adjustment_unit_cost | NUMERIC(18,6) | quando aplicável NULL |
| product_name_snapshot | VARCHAR(200) | Obrigatório |
| counted_by_id | BIGINT | FK users NULL |
| counted_at | TIMESTAMPTZ | NULL |
| notes | TEXT | opcional |

### `sales` — Sale

Venda ou rascunho. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sale_number | BIGINT | UQ |
| status | VARCHAR(20) | DRAFT/COMPLETED/CANCELLED/DISCARDED |
| customer_name | VARCHAR(200) | NULL |
| sale_date | DATE | Obrigatório |
| gross_total | NUMERIC(18,2) | Obrigatório |
| item_discount_total | NUMERIC(18,2) | Obrigatório |
| general_discount_type | VARCHAR(10) | NONE/FIXED/PERCENT |
| general_discount_input | NUMERIC(18,4) | Obrigatório |
| general_discount_total | NUMERIC(18,2) | Obrigatório |
| net_total | NUMERIC(18,2) | Obrigatório |
| cost_total | NUMERIC(24,6) | Obrigatório |
| below_cost_confirmed_at | TIMESTAMPTZ | NULL |
| below_cost_confirmed_by_id | BIGINT | FK users NULL |
| notes | TEXT | opcional |
| version | BIGINT | Obrigatório |
| created_by_id | BIGINT | FK users |
| completed_by_id | BIGINT | FK users NULL |
| created_at | TIMESTAMPTZ | Obrigatório |
| updated_at | TIMESTAMPTZ | Obrigatório |
| completed_at | TIMESTAMPTZ | NULL |

### `sale_items` — SaleItem

Linha histórica de venda. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sale_id | BIGINT | FK sales |
| product_id | BIGINT | FK products |
| retained_from_item_id | BIGINT | FK sale_items NULL |
| quantity | INTEGER | >0 |
| product_name_snapshot | VARCHAR(200) | Obrigatório |
| sku_snapshot | VARCHAR(30) | Obrigatório |
| category_id | BIGINT | FK categories |
| category_name_snapshot | VARCHAR(100) | Obrigatório |
| catalog_unit_price | NUMERIC(18,2) | Obrigatório |
| unit_price | NUMERIC(18,2) | Obrigatório |
| gross_total | NUMERIC(18,2) | Obrigatório |
| discount_type | VARCHAR(10) | NONE/FIXED/PERCENT |
| discount_input | NUMERIC(18,4) | Obrigatório |
| discount_total | NUMERIC(18,2) | Obrigatório |
| allocated_discount | NUMERIC(18,2) | Obrigatório |
| net_total | NUMERIC(18,2) | Obrigatório |
| unit_cost_snapshot | NUMERIC(18,6) | NULL até conclusão |
| cost_total | NUMERIC(24,6) | NULL até conclusão |

### `sale_payments` — SalePayment

Composição comercial do pagamento. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sale_id | BIGINT | FK sales |
| payment_method | VARCHAR(25) | enum |
| amount | NUMERIC(18,2) | >0, valor creditado |
| received_amount | NUMERIC(18,2) | opcional; apenas CASH; >= amount |
| change_amount | NUMERIC(18,2) | opcional; recebido - amount |
| notes | TEXT | opcional |
| created_at | TIMESTAMPTZ | Obrigatório |

### `sale_cancellations` — SaleCancellation

Cancelamento único e troca opcional. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| original_sale_id | BIGINT | FK sales UQ |
| replacement_sale_id | BIGINT | FK sales UQ NULL |
| cancellation_type | VARCHAR(20) | CANCEL/REPLACEMENT |
| reason | TEXT | obrigatório |
| retained_payment_amount | NUMERIC(18,2) | Obrigatório |
| refund_amount | NUMERIC(18,2) | Obrigatório |
| settlement_notes | TEXT | justificativa quando aplicável |
| created_by_id | BIGINT | FK users |
| created_at | TIMESTAMPTZ | Obrigatório |

### `sale_cancellation_items` — SaleCancellationItem

Destinação das unidades originais. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| cancellation_id | BIGINT | FK sale_cancellations |
| sale_item_id | BIGINT | FK sale_items UQ |
| returned_quantity | INTEGER | >=0 |
| retained_quantity | INTEGER | >=0 |
| lost_quantity | INTEGER | >=0 |
| returned_cost | NUMERIC(24,6) | Obrigatório |
| retained_cost | NUMERIC(24,6) | Obrigatório |
| loss_cost | NUMERIC(24,6) | Obrigatório |
| notes | TEXT | opcional |

### `payment_events` — PaymentEvent

Recebimentos/aprovações e restituições registrados. Módulo `sales`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| sale_id | BIGINT | FK sales |
| cancellation_id | BIGINT | FK sale_cancellations NULL |
| event_type | VARCHAR(20) | RECEIPT/REFUND |
| payment_method | VARCHAR(25) | enum |
| amount | NUMERIC(18,2) | >0 |
| effective_date | DATE | Obrigatório |
| operation_id | UUID | FK operation_requests |
| created_by_id | BIGINT | FK users |
| created_at | TIMESTAMPTZ | Obrigatório |
| notes | TEXT | opcional |

### `audit_logs` — AuditLog

Eventos auditáveis, sem segredos. Módulo `audit`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| user_id | BIGINT | FK users NULL |
| action | VARCHAR(80) | Obrigatório |
| entity_type | VARCHAR(80) | Obrigatório |
| entity_id | VARCHAR(80) | opcional |
| before_data | JSONB | opcional |
| after_data | JSONB | opcional |
| metadata | JSONB | Obrigatório |
| ip_address | INET | NULL |
| user_agent | TEXT | opcional |
| operation_id | UUID | FK operation_requests NULL |
| created_at | TIMESTAMPTZ | Obrigatório |

### `backup_runs` — BackupRun

Estado do backup e cópia externa. Módulo `operations`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | BIGINT | PK |
| status | VARCHAR(20) | RUNNING/SUCCESS/FAILED |
| external_status | VARCHAR(20) | estado externo |
| file_name | VARCHAR(255) | opcional |
| file_size_bytes | BIGINT | NULL |
| checksum_sha256 | CHAR(64) | NULL |
| started_at | TIMESTAMPTZ | Obrigatório |
| finished_at | TIMESTAMPTZ | NULL |
| error_message | TEXT | opcional sanitizado |
| external_copied_at | TIMESTAMPTZ | NULL |

### `operation_requests` — OperationRequest

Idempotência. Módulo `core`.

| Campo | Tipo físico | Restrição / finalidade |
| --- | --- | --- |
| id | UUID | PK |
| operation_type | VARCHAR(50) | Obrigatório |
| user_id | BIGINT | FK users |
| request_hash | CHAR(64) | Obrigatório |
| result_entity_type | VARCHAR(50) | NULL |
| result_entity_id | BIGINT | NULL |
| created_at | TIMESTAMPTZ | Obrigatório |
| completed_at | TIMESTAMPTZ | NULL |

## Relacionamentos e cardinalidades

Ver [ER catálogo/estoque](diagrams/er-estoque.md) e [ER vendas](diagrams/er-vendas.md). Categoria 1:N produtos; fornecedor opcional 1:N produtos/compras; produto 1:1 saldo; produto 1:N movimentos, reservas, itens de compra/venda/inventário; compra 1:N itens; venda 1:N itens/pagamentos/reservas/eventos; inventário 1:N itens; venda 1:0..1 cancelamento; cancelamento 1:0..1 substituta e 1:N itens; item original 1:0..1 cancelamento detalhado, 1:N linhas retidas; movimento pode referenciar origem e estorno. Usuário 1:N operações. Uma venda concluída/compra registrada tem ao menos um item; rascunho pode estar vazio.

## Restrições e invariantes

- PK, FK, NOT NULL e unicidade de SKU, lower(category.name), números comerciais e pares (product_id, stock_version), (sale_id, product_id) de reservas, (inventory_id, product_id), original/replacement_sale_id, sale_item_id em cancelamento. Imutabilidade SKU via serviço e proteção no banco.
- CHECK minimum_stock>=0, target_stock>=minimum_stock, sale_price NULL ou >=0; comercializável implica preço >0. F>=0, 0<=R<=F, V>=0, versão>=0 e F=0 implica V=0.
- Movimentos: after=before+delta para quantidade e valor, antes/depois não negativos; quantidade delta não zero exceto COST_ADJUSTMENT (value_delta não zero). Validar enum, sinal, justificativa e origem de acordo com tipo; zero físico implica valor zero. Histórico sem UPDATE/DELETE operacional.
- Tipos: INITIAL_BALANCE, PURCHASE, SALE, INTERNAL_USE, LOSS, DAMAGE, GIFT, SUPPLIER_RETURN, SALE_RETURN, ADJUSTMENT, INVENTORY_ADJUSTMENT, REVERSAL, OTHER_OUT, COST_ADJUSTMENT. Entradas positivas, saídas negativas; ajuste/estorno em ambos sentidos, custo exclusivo zero unidades. SALE referencia item de venda, REVERSAL referencia original. Quantidade de reserva/compra/venda >0.
- Vendas: estados permitidos, gross_total>=0, descontos>=0, net_total=gross_total-item_discount_total-general_discount_total>=0, COMPLETED/CANCELLED exigem net_total>0 e completed_at; linha segue mesma decomposição com allocated_discount. Custos e pagamentos não negativos, pagamentos >0. Percentuais 0–100 quando aplicável; justificativa de cancelamento não vazia; original diferente de substituta, REPLACEMENT exige substituta, CANCEL não. Valores/custos de cancelamento >=0; estado e datas coerentes. Evitar ciclos em trocas. Inventário contagem >=0, versão associada à contagem, único por produto.
- Regras entre linhas (soma de itens, pagamentos, reservas, decomposição de cancelamento, vínculo correto de origem) não são CHECK simples: garantir nos serviços com locks e transações, testes e reconciliador. Não duplicar toda regra em triggers; proteções pontuais para imutabilidade quando necessárias.
- `PROTECT` em históricos; saldo dependente pode ser removido atomicamente na exclusão legítima do produto sem outros vínculos. Usuários inativados se históricos. Rascunho descartado preservado; reserva ativa removida ao consumir/liberar, com auditoria. Categorias/fornecedores com vínculos históricos protegidos. Regra de exclusão com rascunho descartado requer refinamento (ver pendências).

## Índices iniciais

| Tabela | Colunas / expressão | Finalidade |
| --- | --- | --- |
| products | sku UQ | busca exata |
| products | lower(name) | ordenação/busca prefixo, validar collation/opclass |
| products | category_id, is_active | filtro |
| categories | lower(name) UQ | unicidade sem caixa |
| stock_movements | product_id, stock_version UQ | histórico ordenado |
| stock_movements | product_id, created_at DESC | último movimento |
| stock_movements | movement_type, created_at DESC | relatórios |
| stock_movements | created_at DESC | período |
| stock_reservations | sale_id, product_id UQ | reserva única |
| stock_reservations | product_id | reservas por produto |
| purchases | purchase_date DESC | histórico |
| purchases | supplier_id, purchase_date DESC | fornecedor |
| purchase_items | product_id | custos |
| sales | status, sale_date DESC | consultas comerciais |
| sales | updated_at DESC WHERE status='DRAFT' | rascunhos |
| sales | sale_date DESC WHERE status='COMPLETED' | candidato para relatórios (medir antes de duplicar) |
| sale_items | sale_id, product_id | itens |
| sale_items | product_id | desempenho |
| sale_items | category_id | categoria histórica |
| sale_payments | sale_id | pagamentos |
| sale_cancellations | created_at DESC | cancelamentos |
| payment_events | effective_date, payment_method | eventos por período |
| inventory_items | inventory_id, product_id UQ | conferência |
| audit_logs | created_at DESC | histórico |
| audit_logs | entity_type, entity_id | histórico por registro |
| audit_logs | action, created_at DESC | eventos |
| backup_runs | started_at DESC | último backup |

PK/UQ e FKs Django já podem criar índices; não duplicar. Medir EXPLAIN com dados representativos. Busca por trechos via ORM inicialmente; pg_trgm/GIN somente se necessário.

## Transações e concorrência

READ COMMITTED, `transaction.atomic()` e `select_for_update()`. Ordem global proposta: reclamar idempotência, bloquear documentos existentes em ordem estável (incluindo original/substituta quando aplicável), produtos e saldos por ID crescente, revalidar estados, versões, disponibilidade e totais sob lock. Nenhuma chamada externa ou interação humana enquanto lock ativo. Confirmação abaixo do custo precisa corresponder aos valores efetivos; se divergirem, rollback e nova confirmação. Repetição limitada de deadlock/serialização somente para operação idempotente. Erros não deixam gravações parciais.

| Operação | Unidade atômica |
| --- | --- |
| Cadastro | produto + saldo + movimento inicial se houver |
| Compra | documento, itens, movimentos, saldo, auditoria |
| Rascunho | estado/versão, itens, reservas, soma R |
| Finalização | validar pagamentos e totais, consumir reserva própria, movimentos, snapshots, eventos, estado e auditoria |
| Descarte | liberar reservas, marcar DISCARDED, auditoria |
| Cancelamento/troca | original, substituta, decomposição, retorno/saída líquida, acerto financeiro, auditoria |
| Inventário | conferir versões e reservas, ajustes de todos itens, estado |
| Estorno | movimento compensatório, saldo e referência |

Idempotência: UUID único, operação/usuário/hash de payload canônico, resultado persistido no mesmo commit. Solicitações concorrentes com mesma chave aguardam resultado; hash divergente rejeita; nova chave não permite repetir documento concluído. Controle otimista de versão evita sobrescrever rascunho. Reconciliação compara F/V com sequência de movimentos e R com soma das reservas; nunca corrige silenciosamente.

## Consultas

Valor do estoque = SUM(stock_value); livre = físico-reservado; custo médio = stock_value/physical_quantity quando >0. Venda válida = status COMPLETED e filtro sale_date. Agregar totais sem multiplicar por joins de itens e pagamentos; usar agregações separadas. Categoria por snapshot. Cancelamentos por created_at do cancelamento. Consultas parametrizadas; nenhum SQL concatenado. Sem tabela analítica inicial.

## Migrations e inicialização

Custom User e settings iniciais antes de relações. Criar catálogo/saldos, operation_requests antes dos FKs dependentes, compras/inventários/vendas/itens, reservas/cancelamentos/pagamentos/movimentos, auditoria e backups, índices/constraints. Dependências reais resolvidas no grafo Django; SQL específico só em migrations versionadas (sequência/imutabilidade/privilégios conforme implementação). Criar conta via comando seguro, estabelecimento único Salão Marisa, sequências a partir de 1; sem senha padrão ou dados demo em produção. Testar migrations em banco vazio e upgrade. Separar roles owner/migrator/app/backup (ver segurança).

## Ajustes a fechar antes da implementação

Ver [pendências](17-pendencias-e-revisoes.md): reconciliação financeira de trocas sucessivas, precisão de compras e estornos, exclusão de produtos, revisão de locks e privilégios. Não há migrations executadas neste pacote.

## Incremento físico v0.4.0

A baseline acima descreve também módulos futuros. No incremento v0.4 são acrescentadas somente compras, itens e movimentos, sem relações antecipadas com vendas, cancelamentos ou inventários. A fonte física são os models e migrations de inventory; os resultados dos testes ficam na evidência da versão.

- `purchases.operation_id` é FK única para a requisição idempotente. O documento e seus itens são imutáveis, assim como os movimentos, por triggers PostgreSQL.
- `stock_movements.correction_mode` identifica `EXACT`/`COMPENSATION` nas correções. `reversal_of_id` liga correção à origem e `origin_movement_id` liga ajuste justificado ao movimento que o motivou, sem reabrir o limite corrigível.
- Variação de quantidade zero continua exclusiva de `COST_ADJUSTMENT`, inclusive quando corrige valor anterior; `REVERSAL` exige quantidade não zero. Regras entre linhas são revalidadas nos serviços sob locks, não expressas como CHECKs com consultas a outras tabelas.
- O total comercial de cada linha (`NUMERIC(18,2)`) é incorporado exatamente como `value_delta` de seis casas. `unit_cost` informado é referência; não recalcular o valor apropriado multiplicando sua referência arredondada.
- Além dos limites dos campos, os serviços validam que o custo médio resultante caiba em `NUMERIC(18,6)`, pois o valor total comporta mais dígitos inteiros que o campo unitário.
- Cada movimento físico/de valor incrementa a versão do saldo; reservas não incrementam essa versão. A reconciliação verifica físico, valor, cadeia e versão; a soma de reservas reais passou a ser verificada na v0.5.
- Compensações físicas respeitam quantidade líquida restante, mas seu valor usa a média atual e pode superar o valor antigo da linha. Somente correções exclusivas de valor usam o teto de valor restante da origem.

## Incremento físico v0.5.0

Acrescenta `sales`, `sale_items`, `sale_payments`, `payment_events`, `stock_reservations` e o tipo de movimento `SALE` com vínculo obrigatório ao item de venda. `sale_number` usa a sequência `sale_number_sequence`. A fonte física são models e migrations de `sales`/`inventory`.

- `stock_reservations` é única por venda/produto, quantidade positiva e persistente. Reserva altera apenas `reserved_quantity`; não altera físico, valor ou versão.
- `sale_items` guarda preço de catálogo, preço negociado, snapshots de nome/SKU/categoria e custo histórico preenchido na conclusão. Descontos individual e rateado são gravados em centavos.
- `sale_payments` registra a composição comercial; `payment_events` registra recebimento efetivo com data comercial e operação idempotente. A soma dos pagamentos deve igualar o total na conclusão. Em dinheiro, `received_amount` e `change_amount` registram valor entregue e troco, sem alterar `amount` nem o total.
- Triggers PostgreSQL impedem alterar ou excluir venda concluída/descartada e seus itens, pagamentos e eventos. Rascunhos podem ser editados; descarte preserva o documento.
- A reconciliação verifica também `R` contra a soma das reservas ativas, além de físico, valor, versão e cadeia de movimentos.

## Incremento físico v0.6.0

Acrescenta cancelamento, troca e inventário. A fonte física são models e migrations de `sales`/`inventory`.

- `sales` ganha `cancelled_at`, `cancelled_by`, `cancellation_reason`, `refund_justification` e `replacement_of` (FK para a original cancelada). `sale_single_replacement` permite no máximo uma substituta por original.
- `sale_cancellation_items` decompõe cada item em `returned_quantity`, `kept_quantity` e `lost_quantity`, com custos de seis casas. A soma de quantidade e custo é validada no serviço; o banco garante não negativos e ao menos uma quantidade.
- `sale_payments.origin_payment` aponta para o pagamento reaproveitado de uma troca. `payment_events` registra REFUND na original e RECEIPT apenas do complemento na substituta.
- `stock_movements` inclui `SALE_RETURN` (entrada positiva com item de venda) e `INVENTORY_ADJUSTMENT` (ajuste de contagem). O trigger permite apenas `COMPLETED -> CANCELLED` com totais financeiros inalterados e INSERT de `payment_events` em venda `COMPLETED`.
- `inventory_sessions` guarda `IN_PROGRESS`, `COMPLETED` ou `CANCELLED`, escopo `FULL`/`SELECTED` e versão. `inventory_counts` é única por sessão/produto e registra `expected_physical`, `counted_physical`, `captured_version`, autor e momento.
- A confirmação de inventário revalida a versão sob lock e aplica `INVENTORY_ADJUSTMENT` para cada divergência em uma transação; cancelar não movimenta saldo.

## Leitura gerencial v0.7.0

Não cria entidade nem migration. `apps/reports` consulta `sales`, `sale_items`, `sale_payments`, `payment_events`, `sale_cancellation_items`, `stock_balances`, `stock_movements`, `purchases`, `purchase_items`, `inventory_sessions` e `inventory_counts` em modo somente leitura. Categoria, produto, preço e custo históricos vêm dos snapshots de `sale_items`. Canceladas usam `cancelled_at`; válidas usam `sale_date`. Nenhum cálculo altera saldo, custo ou venda.
