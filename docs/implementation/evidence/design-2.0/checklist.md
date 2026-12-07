# Checklist — Design System 2.0

**Branch:** `design/ui-refresh` · **Base:** `d0b58d7` · **Data:** 07/12/2026. Base funcional v0.7.0 preservada. Sem merge, tag ou deploy.

## Identidade e sistema

- [x] Tokens oficiais preservados em `static/css/tokens.css` e `themes.css`.
- [x] Playfair Display e Inter locais, apenas pesos existentes (600 e 400/700).
- [x] Logo original sobre branco, proporção quadrada, sem reconstrução.
- [x] Um único `aria-current="page"` por rota, resolvido no servidor.
- [x] Menu com todos os módulos existentes, atalhos de nova venda e nova compra, rolagem independente e estado atual.
- [x] Dourado como acento; primário preto no claro e dourado no escuro, sem excesso.
- [x] Sem glassmorphism, neon, gradientes dominantes, carrossel, tilt, parallax ou loop decorativo.
- [x] Sem imagem decorativa, gráfico fictício, percentual inventado ou conteúdo redundante.

## Componentes e telas

- [x] Botões primário/secundário/destrutivo, foco visível, 44 px, hover e active.
- [x] Formulários com rótulos, erros contextuais, grid responsivo e 16 px no mobile.
- [x] Tabelas com caption, cabeçalho micro, números à direita, tabular e rolagem local focável.
- [x] Filtros em barra única, com estado preservado e HTMX.
- [x] Estados vazio, erro, sucesso, atenção e reserva com texto além da cor.
- [x] Dashboard com 17 indicadores, 8 gráficos e separação entre estoque atual e período.
- [x] Gráficos com 8 tabelas de dados, `role="img"` e estado vazio real.
- [x] Relatórios com 18 links, filtros, contagem, CSV/XLSX e vazio explicativo.
- [x] Catálogo, posição, compras, movimentações, reposição e inventários revisados.
- [x] Venda em dois painéis, revisão com totais do servidor, cancelamento e troca revisados.
- [x] Login, preferências e erros 403/404/500/bloqueio no shell editorial.
- [x] Mobile 320/390: sem rolagem global, menu offcanvas, ações empilhadas, tabelas locais.
- [x] Sidebar rola com a página no desktop e recolhe/expande em qualquer viewport, com preferência persistida.
- [x] Preço de venda e custo unitário aparecem juntos, com lucro unitário no produto.
- [x] Custos detalhados em 2 ou 6 casas conforme preferência; exportações em 2 casas.
- [x] Campos de dinheiro com máscara de 2 casas; custo unitário mantém 6.
- [x] Revisão de venda mobile sem overflow, uma linha de pagamento e saldo ao vivo.
- [x] Resumo da venda atualiza em tempo real; servidor valida o total.
- [x] Compra e venda começam com uma linha; adicionar e remover; última linha protegida.
- [x] Troco em dinheiro registrado, exibido no detalhe e no relatório de pagamentos; demais formas rejeitam recebido.

## Critérios de aceitação relacionados

| CA | Estado | Evidência |
|---|---|---|
| CA-055 | PASS | e2e 320/390/768, `scrollWidth <= innerWidth`; capturas 390 |
| CA-056 | PASS | sidebar fixa/recolhível em desktop, e2e 1440 |
| CA-057 | PASS | F/R/A em produto e posição; testes existentes |
| CA-058 | PASS | revisão de venda com totais do servidor; e2e |
| CA-059 | PASS | rascunho reserva sem baixa; e2e de vendas |
| CA-060 | PASS | descarte informa liberação de reservas |
| CA-061 | PASS | erros contextuais nos formulários; testes existentes |
| CA-062 | PASS | decomposição e reembolso no cancelamento |
| CA-063 | PASS | busca HTMX de produtos; e2e |
| CA-064 | PASS | resumo comercial separado de estoque atual |
| CA-065 | PASS | zero requisições externas no e2e e perf |
| CA-066 | PASS | skip link, foco visível, labels, teclado; e2e/manual |
| CA-067 | PASS | relatório vazio explica ausência de dados |
| CA-068 | PASS | estado `aria-busy` e bloqueio de duplo envio existentes |
| CA-069 | NOT_RUN | download em iPhone físico pertence à homologação v0.9 |
| CA-070 | PASS | conflito de versão preservado; testes existentes |
| CA-071 | PASS | temas claro/escuro/automático; e2e |
| CA-072 | PASS | preferência persistida no perfil; e2e |
| CA-073 | PASS | contraste calculado; certificação e leitor físico pendentes |
| CA-074 | PASS | logo quadrado; teste de proporção e2e |
| CA-075 | PASS | gráficos, formulários e tabelas nos dois temas; e2e |
| CA-076 | PASS | fontes/logo/assets locais; e2e sem requests externos |

## Gate e evals

- [x] Gate determinístico de design: 34 testes de tokens, contraste, fontes, logo, shell, gráficos e contratos.
- [x] Gate completo: 82 PASS em 0,37 s.
- [x] Casos de eval em `tools/evals/design.json` e allowlist de fontes ampliada com teste.
- [x] Primeira rodada de eval independente executada; 4 achados corrigidos.
- [ ] Segunda rodada de eval independente: BLOCKED por cota do Codex CLI.
- [ ] WebKit local: BLOCKED por dependências do host.
- [ ] Homologação humana e decisão de merge.

## Comandos

```sh
uv run ruff check .
uv run ruff format --check .
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
env -u POSTGRES_MIGRATOR_PASSWORD uv run pytest -m gate --no-cov
uv run pytest -m "not e2e" --no-cov
uv run pytest -m e2e --browser chromium --no-cov
uv run pytest -m e2e --browser firefox --no-cov
uv run python tools/evals/run.py --cases tools/evals/design.json --output /tmp/opencode/design-evals-final.json
```

O teste `test_migrate_fails_clearly_without_migrator_password` depende de ambiente sem `POSTGRES_MIGRATOR_PASSWORD`; por isso o gate é executado com `env -u` quando o shell carregou `.env`.
