# Ajuste da barra lateral — rolagem e recolhimento

**Data:** 07/12/2026. **Branch:** `design/ui-refresh`. **Pedido:** a barra lateral deve rolar com a página em vez de ficar fixa; o recolhimento deve existir em computador, tablet e celular, com a preferência mantida.

## Comportamento

- No desktop, a sidebar deixou de ser `sticky`/`fixed`: participa do fluxo da página, rola junto com o conteúdo e não prende a navegação na tela. O menu não tem mais rolagem interna nesse contexto; a página inteira rola.
- No tablet e no celular, o padrão continua sendo offcanvas. O botão `Recolher`/`Expandir` fica no topo da barra e funciona também dentro do offcanvas, reduzindo-o para 84 px com ícones.
- O estado é persistido em `users.preferences.sidebar_collapsed` por um POST com CSRF. A preferência anterior de tema e densidade é preservada.
- O endpoint é `POST /configuracoes/menu/` (`accounts:sidebar_toggle`), com validação de `next` local, resposta JSON para o aprimoramento com `fetch` e fallback de formulário completo sem JavaScript.
- Com a barra recolhida, cada link mantém `aria-label` e `title`; o item atual continua com exatamente um `aria-current="page"`.
- O controle é um botão real dentro de um formulário, com `aria-pressed`, rótulo que muda entre `Recolher menu` e `Expandir menu`, foco visível e transição de 160 ms. `prefers-reduced-motion` desliga a transição.

## Arquivos

| Arquivo | Mudança |
|---|---|
| `templates/layouts/app.html` | formulário de recolhimento, `title` nos links, estado vindo do perfil |
| `static/css/app.css` | sidebar em fluxo, estado recolhido global, offcanvas de 84 px, transição |
| `static/js/app.js` | toggle via `fetch`, atualização de `data-sidebar-collapsed`, fallback |
| `apps/accounts/views.py` | `toggle_sidebar` com lock, auditoria, JSON e redirect seguro |
| `apps/accounts/urls.py` | rota `configuracoes/menu/` |
| `apps/accounts/tests/test_sidebar.py` | persistência, JSON, POST, autenticação e `next` externo |
| `tests/e2e/test_accounts_ui.py` | rolagem com a página, recolhimento em 1440 e 390, persistência |
| `tests/gate/test_design_system.py` | contrato de fluxo, markup e CSS do recolhimento |
| `tools/evals/design.json` | caso `design-sidebar-scroll-collapse` |

## Evidências

- `screens/after-sidebar-expanded-1440.png`
- `screens/after-sidebar-scrolled-1440.png`
- `screens/after-sidebar-collapsed-1440.png`
- `screens/after-sidebar-mobile-open-390.png`
- `screens/after-sidebar-mobile-collapsed-390.png`

## Verificações

| Verificação | Resultado |
|---|---|
| `uv run ruff check .` | PASS |
| `uv run pytest apps/accounts/tests/test_sidebar.py` | 4 PASS |
| `uv run pytest tests/gate/test_design_system.py tests/gate/test_evals.py` | 41 PASS |
| E2E `test_sidebar_scrolls_with_page_and_collapses_on_any_viewport` | PASS no Chromium |
| E2E completo Chromium + Firefox | 106 PASS (53 testes × 2 navegadores) |
| Suíte não E2E | 406 PASS; permanece a falha ambiental do script de migration |
| Eval independente | caso adicionado; repetição segue bloqueada pela cota do Codex CLI |

A medição visual foi feita no preview local com o banco sintético `salao_marisa_design`. Nenhum dado de produção foi usado.
