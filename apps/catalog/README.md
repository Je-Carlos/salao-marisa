# Catálogo (v0.3.0)

Categorias simples, fornecedores e produtos; UI protegida em `/produtos/`, `/categorias/` e `/fornecedores/`.

`create_product(actor, request_id, data)` usa a infraestrutura de idempotência e cria produto/saldo vazio atomicamente. `update_product(actor, product_id, data)` aceita somente os campos editáveis e bloqueia a linha durante a atualização. SKU é alocado por sequência PostgreSQL e protegido por trigger contra alteração. Lacunas de sequência são esperadas após rollback. Sem código de barras adicional, exclusão/inativação de produtos ou alteração de estoque nesta versão.

Categorias removem espaços externos; `LOWER(name)` é único. Relações com categoria e fornecedor preferencial usam PROTECT. Pesquisa HTMX usa os mesmos filtros do GET completo, com paginação de 25 linhas e ordenação estável.

Testes: `uv run pytest apps/catalog/tests`. Exigem PostgreSQL real e migrations, incluindo o trigger; SQLite não substitui essa validação.
