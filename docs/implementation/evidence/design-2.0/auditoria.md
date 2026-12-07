# Auditoria — Design System 2.0

**Base:** `main` em `d0b58d7` (v0.7.0), 07/12/2026. **Branch:** `design/ui-refresh`. **Método:** leitura de código, capturas Playwright antes/depois, `web-design-guidelines`, testes de unidade/gate, Chromium/Firefox e inspeção manual. Nenhum dado de produção foi usado; o banco de capturas foi isolado com fixtures sintéticas.

| ID | Severidade | Achado na baseline | Impacto | Correção | Evidência |
|---|---|---|---|---|---|
| A01 | Crítica | `apps/reports/views.py:53` passava `json.dumps(charts)` para `{{ charts|json_script }}` (`templates/reports/dashboard.html:46`), serializando duas vezes. `static/js/charts.js:4` recebia string e `data.revenue` ficava indefinido. | Os oito gráficos não desenhavam; erro de JavaScript no console. | O view passa o dicionário; o `json_script` serializa uma vez. Guardas no JS e tabela de dados. | `tests/gate/test_design_system.py`, `apps/reports/tests/test_reports.py`, `apps/reports/tests/test_browser.py`, captura `after-dashboard-light-1440.png`. |
| A02 | Alta | Logo quadrado 291×291 exibido como 180×100 em `templates/layouts/app.html:6` e 230×120 em `templates/accounts/login.html:4`. | Distorção da identidade; CA-074. | `width="291" height="291"` e CSS com `height:auto`; teste e2e de proporção. | `tests/e2e/test_accounts_ui.py`, `tests/gate/test_design_system.py`. |
| A03 | Alta | `static/js/app.js:87-91` marcava `aria-current` por prefixo de URL; `/vendas/nova/` marcava “Nova venda” e “Histórico” ao mesmo tempo. | Estado atual incorreto para leitor de tela e visual. | `nav_active` calculado no servidor, um único item; teste para todas as rotas e e2e. | `apps/accounts/context_processors.py`, `apps/accounts/tests/test_navigation.py`, e2e. |
| A04 | Alta | Dashboard misturava alertas de estoque atual sob “Resumo do período” e usava datas não resolvidas no formulário (`templates/reports/dashboard.html:12-34`). | Semântica ambígua entre período e saldo atual; CA-064. | Resumo comercial separado; estoque atual em seção própria; datas `start/end` resolvidas e período personalizado. | `templates/reports/dashboard.html`, testes de dashboard. |
| A05 | Alta | Gráficos sem alternativa textual, legenda acessível ou estado vazio; `templates/reports/dashboard.html:37-44`. | Conteúdo invisível para leitor de tela e estados vazios silenciosos. | Cartões com `<details>` e tabela, `role="img"`, estado vazio real, tema lido dos tokens. | `templates/components/chart_card.html`, `tests/gate/test_design_system.py`, e2e. |
| A06 | Alta | Tabelas sem `caption`, números sem alinhamento/tabular e rolagem móvel sem affordance (`templates/reports/report.html:15`, catálogo, estoque, vendas). | Leitura difícil e navegação por teclado no mobile. | Captions, classes `num`, cabeçalho micro, scroll local com região focável e barra visível. | `static/css/app.css`, `static/js/app.js`, e2e 320. |
| A07 | Média | Filtros inconsistentes; `templates/inventory/movement_list.html:1` usava inputs sem `form-control`; `templates/inventory/position.html:3` não reagia a `change` do select nem empurrava URL. | Filtro parecia quebrado e perdia estado. | Barra de filtro única, `form-control`, `hx-push-url="true"` e `change from:select`. | Teste e2e de posição. |
| A08 | Média | `templates/components/messages.html:1` usava `role="status"` para erro. | Erro não anunciado com urgência. | Erro com `role="alert"`, sucesso/informação com `status`, ícones. | Revisão de código; testes de mensagens. |
| A09 | Média | `templates/base.html:4` sem descrição, `theme-color`, preload de fontes; theme-color não acompanhava o tema. | Metadados incompletos e possível flash de cor do navegador. | Metas, preload local, `theme.js` atualiza `theme-color`. | `tests/gate/test_design_system.py`. |
| A10 | Média | `static/css/app.css:4` (minificado) fazia o primário virar dourado no hover, corpo em 0.94 rem, inputs ~15 px, foco removido em campos e `prefers-reduced-motion` ainda aplicava transform. | Hierarquia confusa, zoom/leitura pior, foco abaixo de 3:1. | Tokens, tipografia 16 px, estados de foco sólidos, bordas 3:1 e movimento reduzido sem transform. | `tests/gate/test_design_system.py` (contraste/foco/movimento). |
| A11 | Média | Login e erros em cartão único e genérico (`templates/accounts/login.html:4`). | Primeira impressão sem a identidade editorial aprovada. | Shell em dois painéis, logo sobre branco, mobile compacto; erros com texto específico. | `templates/layouts/auth.html`, capturas de login. |
| A12 | Baixa | Sidebar com links ocultos e rodapé redundante; nav ocupava mais que a altura útil. | “Relatórios” e “Aparência” exigiam rolagem sem indicação. | Compactação, remoção do rodapé redundante e rolagem independente; todos os links visíveis em 1440×900. | Capturas `after-dashboard-light-1440.png`, menu 390. |
| A13 | Baixa | Venda em coluna única, sem resumo contextual. | Ação e revisão distantes em telas largas. | Dois painéis no desktop, resumo com aviso de validação do servidor; empilhado no mobile. | `templates/sales/form.html`, `finalize.html`, e2e. |
| A14 | Baixa | Formulários longos, campos sempre em uma coluna. | Compra e cadastro desperdiçavam largura. | `form-grid` 2/3 colunas, textareas em linha inteira, mobile em uma coluna. | Templates de compra, catálogo, estoque e venda. |
| A15 | Baixa | Tabelas móveis cortadas sem região focável. | Usuário de teclado não alcançava a rolagem horizontal. | Região `role="region"` com `tabindex="0"`, rótulo derivado da caption e barra de rolagem. | `static/js/app.js`, e2e 320. |

## O que foi preservado

- Rotas, CSRF, HTMX, filtros, URLs, idempotência, `request_id`, `expected_version`, `review_token`, formsets, mensagens, exportações, confirmações e cálculos não foram alterados.
- 17 indicadores, 8 gráficos, 18 relatórios, 9 períodos, F/R/A, cancelamento/troca/inventário e ações de venda continuam disponíveis.
- Nenhuma migration, modelo, permissão ou dependência de runtime nova.

## Riscos residuais

- WebKit não abriu no ambiente local por dependências do host (`libicu74`, `libjpeg-turbo8`, `gstreamer1.0-libav`); não é falha do código. A CI cobre WebKit quando as dependências existem.
- O eval local de design reproduziu os achados A10/A12/A04/A07 e foi corrigido; a segunda execução ficou bloqueada pelo limite de uso do Codex CLI (`gpt-6.2-astra`). O gate determinístico cobre as correções, mas o julgamento independente precisa ser repetido quando a cota voltar.
- Contraste foi calculado por tokens; não há certificação WCAG nem teste com leitor de tela físico.
- Performance medida apenas em ambiente local, com fixtures sintéticas; não representa o hardware final nem rede real.
