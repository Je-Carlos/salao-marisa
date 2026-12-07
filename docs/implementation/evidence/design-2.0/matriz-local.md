# Matriz local — Design System 2.0

**Branch:** `design/ui-refresh` · **Base:** `d0b58d7` · **Banco:** `salao_marisa_design`, fixtures sintéticas, ambiente local isolado. Nenhum dado pessoal ou de produção foi usado.

## Cobertura por tela implementada

| ID / rota | Tema | Viewports | Estados verificados | Evidência |
|---|---|---|---|---|
| Shell/sidebar | claro, escuro | 1440, 1024, 768, 390, 320 | rola com a página, recolhe/expande em qualquer viewport, preferência persistida, foco e títulos | [ajuste-sidebar.md](ajuste-sidebar.md), capturas `after-sidebar-*` |
| UI-001 `/login/` | claro, escuro, automático | 1440, 1024, 768, 390, 320 | válido, inválido, foco, autocomplete, logo quadrado, assets locais | capturas `before-login`/`after-login`, e2e de contas |
| UI-002 `/` dashboard | claro, escuro, automático | 1440, 1024, 768, 390, 320 | com dados, 17 indicadores, 8 gráficos, 8 tabelas de dados, período, estoque atual | capturas after, e2e de relatórios, perf local |
| Linhas e troco | claro, escuro | 1440, 1024, 768, 390 | adicionar/remover linhas, última protegida, troco em dinheiro, relatório Recebido/Troco | [ajuste-linhas-troco.md](ajuste-linhas-troco.md), capturas `after-purchase-*`, `after-finalize-cash-*`, `after-report-payments-*` |
| Valores e custos | claro, escuro | 1440, 1024, 768, 390, 320 | preço x custo, lucro un., preferência 2/6 casas, máscara, resumo ao vivo, uma linha de pagamento | [ajuste-vendas-custos.md](ajuste-vendas-custos.md), capturas `after-product-*`, `after-sale-*`, `after-finalize-*` |
| UI-003 `/produtos/` | claro, escuro | 1440, 1024, 768, 390, 320 | com produtos, busca HTMX, vazio, rolagem local | capturas after, e2e de catálogo |
| UI-004 `/produtos/novo/` | claro, escuro | 1440, 390 | formulário, erro de validação, grid | e2e de catálogo, template revisado |
| UI-005 `/produtos/<id>/` | claro, escuro | 1440, 390 | ativo, inativo, F/R/A, movimentações | capturas after, e2e |
| UI-006 `/produtos/<id>/editar/` | claro, escuro | 1440, 390 | formulário preenchido | template e testes de catálogo |
| UI-007 `/categorias/` e nova/editar | claro, escuro | 1440, 390 | lista, vazio, ativo/inativo | e2e de catálogo, template revisado |
| UI-008 `/fornecedores/` e novo/editar | claro, escuro | 1440, 390 | lista, vazio, ativo/inativo | template revisado |
| UI-009 `/estoque/` | claro, escuro | 1440, 1024, 768, 390, 320 | busca, select HTMX, URL, físico zerado, totalmente reservado | capturas after, e2e de estoque e filtro |
| UI-010 `/estoque/compras/` | claro, escuro | 1440, 390 | lista, vazio | capturas after |
| UI-011 `/estoque/compras/nova/` | claro, escuro | 1440, 390 | formulário, revisão, confirmação | e2e de estoque |
| UI-012 `/estoque/compras/<id>/` | claro, escuro | 1440, 390 | resumo e itens | e2e de estoque |
| UI-013 `/estoque/saidas/nova/` | claro, escuro | 1440, 390 | formulário e confirmação | e2e de estoque |
| UI-014 `/estoque/ajustes/novo/` | claro, escuro | 1440, 390 | formulário | template revisado |
| UI-015 `/estoque/movimentacoes/` | claro, escuro | 1440, 390 | filtros, tabela, vazio | e2e de estoque |
| UI-016 `/estoque/movimentacoes/<id>/` | claro, escuro | 1440, 390 | antes/depois, correções, vínculos | e2e de estoque |
| UI-017 `/estoque/inventarios/` | claro, escuro | 1440, 390 | em contagem, confirmado, cancelado, vazio | captura after |
| UI-018 `/estoque/inventarios/<id>/` | claro, escuro | 1440, 390 | contagem, divergência, reserva | e2e de inventário |
| UI-019 `/estoque/inventarios/<id>/confirmar/` | claro, escuro | 1440, 390 | pronto/recontar/resolver reserva | e2e de inventário |
| UI-020 `/estoque/reposicao/` | claro, escuro | 1440, 390 | sugestão, vazio | teste de unidade |
| UI-021 `/vendas/nova/` | claro, escuro | 1440, 1024, 768, 390, 320 | dois painéis, resumo, formset, erro | captura after, e2e de vendas |
| UI-022 `/vendas/rascunhos/` | claro, escuro | 1440, 390 | com rascunhos, vazio | e2e de vendas |
| UI-023 `/vendas/<id>/editar/` | claro, escuro | 1440, 390 | rascunho, reserva, atualização | e2e de vendas |
| UI-024 `/vendas/<id>/finalizar/` | claro, escuro | 1440, 390 | pagamentos, resumo do servidor, abaixo do custo | captura after, e2e |
| UI-025 `/vendas/` | claro, escuro | 1440, 390 | concluídas, canceladas, descartadas, vazio | e2e de vendas |
| UI-026 `/vendas/<id>/` | claro, escuro | 1440, 390 | itens, pagamentos, eventos, cancelamento, troca | e2e de vendas |
| UI-027 `/vendas/<id>/cancelar/` | claro, escuro | 1440, 390 | decomposição, reembolso, erro | e2e de vendas |
| UI-028 `/vendas/<id>/trocar/` | claro, escuro | 1440, 390 | mantidos/retornados/perdidos, complemento | testes de vendas |
| UI-029 `/relatorios/` | claro, escuro | 1440, 1024, 768, 390, 320 | 18 relatórios, grupos, vazio | captura after, e2e |
| UI-030 `/relatorios/estoque/<tipo>/` | claro, escuro | 1440, 390 | filtros, tabela, números, CSV/XLSX, vazio | captura after, testes de relatórios |
| UI-031 `/relatorios/vendas/<tipo>/` | claro, escuro | 1440, 390 | filtros, tabela, exportação, vazio | e2e de relatórios |
| UI-035 `/configuracoes/preferencias/` | claro, escuro, automático | 1440, 768, 390 | tema, densidade, menu, persistência | e2e de contas |
| Erros 403/404/500/bloqueio | claro, escuro | 1440, 390 | mensagem, retorno, logo | template revisado |

UI-032/033/034/036/037 (perfil, senha, estabelecimento, auditoria, backups) pertencem ao escopo administrativo ainda não implementado na baseline v0.7.0; não receberam tela falsa nem foram declarados prontos.

## Capturas

As selecionadas estão em [screens](screens/):

| Arquivo | Conteúdo |
|---|---|
| `before-dashboard-light-1440.png` | baseline com gráficos vazios e logo distorcido |
| `before-login-light-1440.png` | login anterior em cartão único |
| `after-dashboard-light-1440.png` | dashboard final, tema claro |
| `after-dashboard-dark-1440.png` | dashboard final, tema escuro |
| `after-dashboard-light-390.png` | dashboard final no iPhone |
| `after-login-light-1440.png` / `after-login-light-390.png` | autenticação final |
| `after-products-light-1440.png` / `after-products-light-390.png` | catálogo final |
| `after-sale-new-light-1440.png` / `after-sale-finalize-light-1440.png` | venda em dois painéis e revisão |
| `after-report-light-1440.png` | relatório de estoque |
| `after-inventory-light-1440.png` | inventários |
| `after-menu-light-390.png` | offcanvas mobile |

As capturas completas (104 arquivos, 2 temas, 1440/1024/768/390) ficam fora do repositório em `/tmp/opencode/design-shots/final2`; a pasta de evidência mantém a seleção.

## Testes executados

| Verificação | Comando | Resultado |
|---|---|---|
| Ruff | `uv run ruff check .` | PASS |
| Formatação | `uv run ruff format --check .` | PASS |
| Django check | `uv run python manage.py check` | PASS |
| Sem drift de migration | `uv run python manage.py makemigrations --check --dry-run` | PASS, sem alterações |
| Unidade/integração | `uv run pytest -m "not e2e"` | 406 PASS, 1 falha ambiental do teste do script de migration |
| Gate limpo | `env -u POSTGRES_MIGRATOR_PASSWORD uv run pytest -m gate` | 82 PASS em 0,37 s |
| E2E Chromium + Firefox | `uv run pytest -m e2e --browser chromium --browser firefox` | 106 PASS (53 testes × 2 navegadores) |
| E2E WebKit | `uv run pytest -m e2e --browser webkit` | BLOCKED: host sem `libicu74`, `libjpeg-turbo8`, `gstreamer1.0-libav` |
| Eval de design, 1ª rodada | `uv run python tools/evals/run.py --cases tools/evals/design.json` | 4 FAIL; achados corrigidos |
| Eval de design, 2ª rodada | idem | BLOCKED: cota do Codex CLI esgotada (`gpt-6.2-astra`) |

A falha do `test_migrate_fails_clearly_without_migrator_password` ocorre porque o ambiente do shell exporta `POSTGRES_MIGRATOR_PASSWORD` de `.env`; com o ambiente limpo, o gate passa. Não é regressão do refresh.

## Performance local

`perf-local.json` registra 15 requisições no dashboard, 1,15 MB decodificados (Bootstrap, Chart.js, Lucide, fontes e CSS), zero requisições externas, CLS entre 0 e 0,001 e sem rolagem horizontal em 1440/390. A medição é local, com cache do navegador e fixtures sintéticas; não substitui benchmark no hardware de produção.

## Não verificado

- WebKit local e Safari físico (host/CI).
- Leitor de tela físico, zoom 200% em dispositivo real e alto contraste forçado.
- Homologação humana da direção visual e decisão de merge.
- Repetição do eval independente de design enquanto a cota do Codex CLI estiver bloqueada.
