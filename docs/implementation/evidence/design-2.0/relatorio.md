# Entrega — Design System 2.0

**Data:** 07/12/2026, America/Sao_Paulo. **Executor:** modelo LLM em uso na sessão. **Branch:** `design/ui-refresh`, a partir de `d0b58d7` (v0.7.0). **Status:** DONE_WITH_CONCERNS — implementação e evidências locais concluídas; homologação humana, WebKit local e repetição do eval independente pendentes. Sem merge, tag ou deploy.

## Resultado

O shell, os componentes, o dashboard, os relatórios, o catálogo, o estoque, as vendas, o login, as preferências e as páginas de erro receberam a linguagem visual 2.0: sidebar editorial, tipografia Playfair/Inter local, tabelas com números alinhados, formulários em grid, dois painéis de venda, gráficos com alternativa textual e autenticação em dois painéis.

Resultado mensurável:

- 17 indicadores e 18 relatórios preservados; 8 gráficos voltaram a renderizar.
- O bug de gráficos vazios foi corrigido: `charts` era serializado duas vezes e o JavaScript recebia string.
- Navegação com exatamente um `aria-current="page"` em todas as rotas testadas.
- Logo original na proporção quadrada, sem distorção.
- 8 tabelas de dados acessíveis nos gráficos, 8 canvases com tamanho real, zero requisições externas.
- Sem rolagem horizontal global em 1440, 1024, 768, 390 e 320.
- Nenhum modelo, migration, cálculo, permissão, endpoint ou dependência de runtime novo.

## Arquivos principais

| Área | Arquivos |
|---|---|
| Tokens e CSS | `static/css/tokens.css`, `themes.css`, `app.css` |
| JS | `static/js/theme.js`, `charts.js`, `app.js` |
| Shell e auth | `templates/base.html`, `layouts/app.html`, `layouts/auth.html` |
| Componentes | `templates/components/{metric_card,chart_card,empty_state,status_badge,form_field,messages}.html` |
| Dashboard/relatórios | `templates/reports/*.html`, `apps/reports/views.py` |
| Navegação | `apps/accounts/context_processors.py` |
| Catálogo/estoque/vendas | templates dos módulos, `apps/catalog/views.py` |
| Especificação | `DESIGN.md`, `docs/09-ux-ui.md`, `docs/17-pendencias-e-revisoes.md`, `AGENTS.md` |
| Testes/evals | `tests/gate/test_design_system.py`, `tests/e2e/test_accounts_ui.py`, testes de navegação/relatórios/estoque, `tools/evals/design.json`, `tools/evals/run.py` |
| Evidências | `docs/implementation/evidence/design-2.0/` |

## Verificações

| Verificação | Comando | Resultado |
|---|---|---|
| Ruff | `uv run ruff check .` | PASS |
| Formatação | `uv run ruff format --check .` | PASS, 249 arquivos |
| Django | `uv run python manage.py check` | PASS |
| Migrations | `uv run python manage.py makemigrations --check --dry-run` | PASS, sem drift |
| Unidade/integração | `uv run pytest -m "not e2e" --no-cov` | 406 PASS; 1 falha ambiental explicada abaixo |
| Gate | `env -u POSTGRES_MIGRATOR_PASSWORD uv run pytest -m gate --no-cov` | 82 PASS em 0,37 s |
| E2E Chromium + Firefox | `uv run pytest -m e2e --browser chromium --browser firefox --no-cov` | 106 PASS (53 testes × 2 navegadores) |
| E2E WebKit | `uv run pytest -m e2e --browser webkit --no-cov` | BLOCKED por dependências do host |
| Eval de design | `uv run python tools/evals/run.py --cases tools/evals/design.json` | 1ª rodada: 4 FAIL, corrigidos; 2ª rodada: BLOCKED por cota |

A falha isolada `test_migrate_fails_clearly_without_migrator_password` acontece porque o shell exporta `POSTGRES_MIGRATOR_PASSWORD` de `.env`; o teste espera ambiente limpo. Com `env -u`, o gate passa. Não há regressão no código.

### Eval independente

A primeira rodada do avaliador local encontrou quatro problemas reais, todos corrigidos:

1. contraste de placeholder e borda de controle, foco translúcido e transform sob movimento reduzido;
2. atalho “Nova compra” sem estado atual;
3. alertas de estoque dentro do resumo do período e estado vazio do gráfico de estoque preso ao período;
4. filtro de posição sem `hx-push-url` e sem reação ao select.

As correções têm testes determinísticos em `tests/gate/test_design_system.py` e teste e2e do filtro de posição. A segunda rodada não rodou porque o Codex CLI atingiu o limite de uso do modelo `gpt-6.2-astra`. O resultado da primeira rodada e o bloqueio da segunda estão em `eval-results-first-run.json` e `eval-results-rerun-blocked.json`. Não houve downgrade silencioso de modelo.

## Ajuste pós-homologação: barra lateral

A sidebar passou a rolar com a página em vez de ficar fixa e ganhou recolhimento persistente em desktop, tablet e celular. O endpoint POST `accounts:sidebar_toggle`, o fallback sem JavaScript, os testes de segurança e o teste e2e de rolagem/recolhimento estão em [ajuste-sidebar.md](ajuste-sidebar.md). Isso adiciona 5 testes de unidade/gate, 1 teste e2e por navegador e eleva o total para 393 testes não E2E, 100 E2E Chromium+Firefox e 77 no gate.

## Ajuste de valores, custos e revisão de venda

Preço de venda e custo unitário passaram a aparecer juntos no catálogo, na posição, no detalhe do produto, na venda e na revisão. O detalhe mostra também o lucro unitário. Custos detalhados respeitam a preferência de 2 ou 6 casas; exportações arredondam para 2. A revisão de venda ficou utilizável em 390 px, começou com uma linha de pagamento, total preenchido e forma em branco, e ganhou saldo de pagamentos ao vivo. O resumo da venda é calculado em tempo real no navegador, com o servidor mantendo a validação final. Detalhes e capturas em [ajuste-vendas-custos.md](ajuste-vendas-custos.md).

## Ajuste de linhas e troco

Compra e venda começam com uma linha e permitem adicionar e remover; a última linha não pode ser removida. Pagamentos em dinheiro aceitam valor recebido e gravam troco, sem alterar o total da venda. O detalhe e o relatório de pagamentos mostram Recebido e Troco. A migration `sales.0006` adiciona os campos e constraints. Detalhes em [ajuste-linhas-troco.md](ajuste-linhas-troco.md).

## Performance local

`perf-local.json` (Chromium, banco sintético, localhost): dashboard com 15 requisições, 1,15 MB decodificados, zero requisições externas, CLS entre 0 e 0,001, LCP entre 164 e 172 ms, 8 canvases e 8 tabelas de dados. Login com 13 requisições e 944 KB no primeiro carregamento sem cache. A medição não representa rede ou hardware de produção; é evidência de peso local e ausência de requests externos.

## Limitações e riscos

- **WebKit local:** o host não tem `libicu74`, `libjpeg-turbo8` e `gstreamer1.0-libav`; o navegador não abre. A CI cobre WebKit quando as dependências existem. Não é falha de CSS ou JS.
- **Safari físico, leitor de tela e zoom 200%:** não executados neste ambiente; a matriz marca como pendente.
- **Eval independente:** repetir quando a cota do Codex CLI voltar; o gate determinístico cobre os achados, mas não substitui o julgamento do avaliador.
- **Homologação humana:** a direção visual e o aceite final são de Jean; nenhum merge/tag/deploy foi feito.
- **Contraste:** calculado por tokens; objetivo WCAG 2.2 AA, sem certificação.

## Reversão

Não há migration nem dado novo. Reverter a branch ou os commits restaura a baseline visual anterior sem tocar no banco. A aplicação em produção não foi alterada.

## Próxima ação

1. Revisar as capturas em `docs/implementation/evidence/design-2.0/screens/` e a matriz.
2. Se aprovado, autorizar o merge; depois rebuild/restart local ou de produção.
3. Para repetir o eval: instalar/renovar a cota do Codex CLI e rodar `uv run python tools/evals/run.py --cases tools/evals/design.json --output /tmp/opencode/design-evals-final.json`.
4. Para WebKit local: `sudo playwright install-deps` (comando de Jean, requer sudo) e repetir `uv run pytest -m e2e --browser webkit`.

Nenhum serviço de produção precisa ser reiniciado agora porque nada foi implantado. Para ver a branch no ambiente local, reinicie o servidor de desenvolvimento (`uv run python manage.py runserver` ou o Compose de desenvolvimento).
