# Revisão de engenharia v0.7.0

## Desenho

- `apps/reports/queries.py` concentra indicadores, séries e relatórios. Tudo leitura,
  sem `save`, `update` ou serviço de escrita.
- Válidas filtram `COMPLETED` por `sale_date`. Canceladas filtram `CANCELLED` por
  `cancelled_at`. A original cancelada não aparece no período comercial original.
- Itens agregados por snapshot (`product_name_snapshot`, `category_name_snapshot`),
  então renomear categoria ou produto não reescreve histórico.
- Margem consolidada calculada sobre o total; divisão sem denominador retorna
  `None` e a tela mostra indisponível.
- Export usa a mesma lista de linhas da tela, sem paginação, e neutraliza prefixos de
  fórmula em texto; números e datas mantêm tipo no XLSX.
- Limites locais semiabertos convertidos para UTC em movimentações.

## Onde pode quebrar

- Conjunto filtrado é materializado em memória; volume muito alto aumenta tempo e RAM.
- `lucro potencial` usa somente ativos comercializáveis, enquanto `valor de custo`
  inclui inativos com saldo. É intencional e coberto por teste.
- Gráficos leem cores do tema no carregamento. Troca de tema com recarga reaproveita;
  troca dinâmica sem recarga não repinta o canvas.
- Perdas de cancelamento vêm da decomposição; se o serviço de cancelamento mudar, o
  relatório precisa acompanhar.
- Relatórios não substituem homologação de Safari físico nem download real em iPhone.

## Testes

- Indicadores comparados com cálculo independente em dataset controlado.
- Todos os 18 relatórios executados por parâmetro para pegar erro de query.
- Snapshot histórico, cancelamento por data de evento, perda/reembolso e export com
  fórmula maliciosa cobertos.
- Evals cobrem margem consolidada, categoria histórica, data de evento e export.
