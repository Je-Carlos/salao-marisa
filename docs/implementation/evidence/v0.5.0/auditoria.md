# Auditoria da v0.5.0

Base `010603a` (v0.4.0). Revisão por quem concluiu a implementação; não substitui
revisão humana independente. Escopo: models/migrations de sales e reservas,
serviços, views/formulários/templates, catálogo, reconciliação, testes, evals e smoke.

| NC | Severidade | Achado e correção | Prova |
| --- | --- | --- | --- |
| 050-01 | Alta | Formulários de itens/pagamentos tinham selects com valor padrão em linhas extras; o navegador exigia linhas vazias. Opção em branco e campo opcional corrigem o envio dinâmico | E2E de venda falhou antes e passou após; formulários Django cobrem criação/edição |
| 050-02 | Alta | `expected_version` chegava como string nas views de descarte/finalização, rejeitando rascunho válido. Conversão explícita com fallback | `test_create_edit_and_discard_draft`, `test_finalize_flow_posts_payment_and_moves_stock` |
| 050-03 | Alta | Ordem de locks divergia entre edição, descarte e conclusão (produtos antes/depois de reservas). Ordem fixada: venda, reservas, produtos, saldos | `test_two_drafts_dispute_last_unit`, revisão de `inventory/services.py` |
| 050-04 | Média | Token abaixo do custo não vinculava ator nem preço de catálogo. Payload inclui ator e preço atual; alteração exige nova revisão | `test_below_cost_requires_review_and_revalidates_values`, aviso de catálogo no template |
| 050-05 | Média | Reconciliação ainda imprimia reservas como NOT_RUN. Passa a somar reservas ativas e denunciar divergência | `test_reconciliation_includes_reservations`; smoke |
| 050-06 | Média | Exclusão de produto precisava remover saldo 1:1 sem perder histórico e bloquear qualquer item de venda, inclusive descartado | `test_delete_eligible_product_without_history`, `test_delete_blocked_by_sale_history_and_movements` |
| 050-07 | Baixa | Venda podia ser concluída após produto ficar inativo por SQL direto. Serviço revalida ativo/comercializável na conclusão | `sales-inactive-product` (eval) e validação no serviço |
| 050-08 | Média | E2E de edição esperava uma URL igual à atual, lendo o ORM antes do POST no WebKit. Passa a aguardar a navegação e a mensagem de sucesso | CI `47682419308` expôs 2 falhas; reteste local Chromium/Firefox e nova CI |

## Decisões aplicadas

1A rateio por maiores restos com desempate estável; 2A bloqueio de inativação com
reserva; 3A PROTECT por qualquer histórico de venda; 4A confirmação abaixo do custo
assinada e vinculada a ator, valores, itens, preço de catálogo e versão.

## Limitações

- WebKit local não inicia no Fedora por dependências do sistema; matriz completa
  depende da CI Ubuntu, como na v0.4.0.
- Não há cancelamento/troca/inventário nesta versão; triggers e modelos futuros
  permanecem fora do escopo.
- Nenhuma operação em produção, dados reais, Safari físico ou backup externo.
