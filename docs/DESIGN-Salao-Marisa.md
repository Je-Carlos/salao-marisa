# Salão Marisa — DESIGN.md 2.0 (proposta)

**Status:** proposta para validação humana, não substitui a baseline aprovada. **Referência:** main observada em 07/12/2026, commit `d0b58d78ce50244e0839c6030b6e0c1fc3be05fb`, v0.7.0 integrada. **Escopo:** evolução visual e de interação, não implementação funcional. Design System 2.0 é a versão da especificação, não uma release da aplicação.

> **Nota de 07/12/2026:** Jean autorizou a implementação na branch `design/ui-refresh`. A especificação consolidada e aprovada está em [DESIGN.md](../../DESIGN.md); este documento permanece como registro da proposta e das referências consultadas.

## 1. Direção

Elegância editorial na marca, precisão e clareza na operação. A interface deve parecer um produto de gestão premium, não um site de marketing de salão. A informação e a ação principal comandam a composição. Inspirar-se em Linear (navegação e ritmo), Notion (equilíbrio editorial e superfícies), Square (clareza comercial) e Stripe (hierarquia analítica, não seus gradientes). Usar as referências como repertório, nunca copiar a marca ou seu CSS.

## 2. Restrições e precedência

Preservar AGENTS.md, ADR-003, documentação funcional e de segurança. Django Templates, HTMX, Bootstrap 5.3, CSS, JS pontual, Lucide, Chart.js e assets locais. Não migrar para SPA, Tailwind, React ou dependências de animação. Nenhuma alteração em modelos, migrações, cálculos, permissões, endpoints ou contratos de formulários sem autorização específica. Preservar HTMX, URLs, filtros, idempotência, tokens, versões, CSRF, formsets, mensagens de erro, exportação e confirmações. Design não implica novos dados ou funcionalidades. Em caso de conflito, a baseline funcional e identidade aprovada prevalecem sobre as skills.

## 3. Tokens oficiais (preservados)

| Papel | Claro | Escuro |
|---|---|---|
| Fundo | #F5F5F5 | #121212 |
| Superfície | #FFFFFF | #1E1E1E |
| Seleção | #F8F1DD | #30291A |
| Texto | #252525 | #F5F5F5 |
| Secundário | #666666 | #B5B5B5 |
| Borda | #E4E4E4 | #383838 |
| Menu | #141414 | #141414 |
| Primária | #141414 | #D4AF37 |
| Destaque legível | #806018 | #D4AF37 |

Dourado institucional #D4AF37; sobre branco, texto dourado #806018. Menu selecionado dourado com texto preto, logo original `static/images/marisa.svg` sobre branco, sem reconstrução. Sucesso #247A55, atenção #865408, erro #B42332, informação #34699A, reserva #7955A1; testar variantes escuras e todos os estados interativos. Não depender exclusivamente da cor. Temas claro, escuro e sistema; preservar persistência e troca automática.

## 4. Linguagem de interface

- Inter local para operação, Playfair Display local para títulos institucionais e títulos de página selecionados. Escala proposta: 12/14/16/20/28/36 px; números com `tabular-nums`. Não usar pesos inexistentes sem verificar arquivos locais. Formulários móveis com fonte de entrada de pelo menos 16 px.
- Espaçamentos 4/8/12/16/24/32 px; raio 8–12 px. Cards com borda e elevação leve somente quando útil; evitar caixas dentro de caixas. Superfícies discretas e ritmo consistente.
- Ação primária inequívoca; ações secundárias neutras; destrutivas semânticas e com confirmação. Ícones Lucide consistentes 18–20 px, com texto/nomes acessíveis.
- Cabeçalhos com título, contexto curto, ações relacionadas. Menu agrupado, com estado atual correto, atalho de nova venda e compras quando existentes, rolagem independente, recolhimento preservado. Não ocultar módulos existentes ou duplicar ações indiscriminadamente.
- Hover e foco visíveis; transições curtas (~120–180 ms) quando úteis, sem `transition: all`, loops ou animação de números financeiros; respeitar `prefers-reduced-motion`. Não bloquear ações até animação acabar.
- Sem imagens decorativas de banco em telas de trabalho, excesso de dourado, glassmorphism, neon, gradientes dominantes, gráficos fictícios, marketing, percentuais inventados ou conteúdo redundante.

## 5. Padrões por módulo

### Dashboard — primeira tela piloto
- Cabeçalho enxuto, atalhos Nova venda e Nova compra (rotas existentes), filtro de período e datas explícitas.
- Separar estoque atual e comercial no período, sem misturar semântica. Priorizar faturamento válido, lucro bruto, vendas válidas, estoque baixo/disponível; demais indicadores agrupados por assunto, sem suprimir os 17 indicadores existentes.
- Gráfico de faturamento em maior área, gráficos relacionados em sequência; oito gráficos mantidos. Período legível, legendas acessíveis, alternativa textual aos gráficos, estados vazios reais. Não exibir comparação percentual sem dados do servidor; não inventar tendências ou alertas.
- Nove opções de período existentes e exportações/drill-down preservados, quando aplicáveis.

### Catálogo e estoque
- Barra de pesquisa e filtros alinhados, área de resultados com hierarquia, contagens apenas se já disponíveis. Tabela desktop com números à direita, identificação e ações consistentes, paginação e filtros persistentes. Mobile: cards operacionais ou tabela com rolagem localizada conforme natureza dos dados. Não exigir imagens de produtos.
- Evidenciar físico/reservado/disponível com rótulos; distinguir zerado físico de totalmente reservado. Compras, saídas, ajustes, movimentações, inventários e reposição compartilham padrões sem eliminar campos ou confirmações.

### Vendas — segunda prioridade operacional
- Organização em dois painéis no desktop: dados/itens/descontos e resumo contextual; mobile empilhado. Se resumo for estimativa, declarar que o servidor valida o total. Aproveitar apenas dados já disponíveis; não criar cálculo financeiro paralelo como fonte de verdade.
- Preservar salvar rascunho (reserva), revisar/finalizar e descarte conforme estado; não oferecer conclusão direta se o fluxo atual exige rascunho/revisão. Preservar formset, request_id, expected_version e valores após erro. Pagamentos, troca e cancelamento com consequências e confirmações explícitas.

### Relatórios, login e demais telas
- Central agrupada por estoque/comercial, 18 relatórios existentes. Filtros, totais, tabela e exportações CSV/XLSX; unidade e período visíveis. Sem alterar resultado ou recorte de exportação.
- Login: tratamento editorial discreto, logo original, formulário simples, erros úteis. Preferências: controle acessível de tema/densidade/menu; erros 403/404/500 com retorno apropriado. Módulos administrativos futuros devem consumir os mesmos padrões quando forem implementados.

## 6. Componentes e arquivos

Auditar antes de extrair; não criar abstrações vazias. Organizar tokens, temas e componentes CSS com ordem de carregamento explícita, preservando Bootstrap e seletores de compatibilidade. Ponto de partida: `static/css/app.css`, `templates/base.html`, `templates/layouts/app.html`, `static/js/app.js`, `static/js/theme.js`, `static/js/charts.js`, `templates/components/messages.html`. Extrair componentes Django quando há repetição comprovada: page header, metric card, section header, filter bar, empty state, status label, table/pagination, form field, alert. Não refatorar JS de negócio desnecessariamente. Manter `docs/09-ux-ui.md` alinhado e criar DESIGN.md na raiz após aprovação. AGENTS.md deve remeter à especificação sem sobrepor regras existentes.

## 7. Etapas e gates

| Etapa | Escopo | Evidência de aceite |
|---|---|---|
| VIS-00 | Inventário de rotas/telas atuais, captura antes, dependências, baseline de testes, referência a commits das skills | Matriz tela × tema × viewport × estado; problemas file:line; riscos |
| VIS-01 | Tokens, shell, navegação, componentes fundamentais | Capturas e testes de tema, foco, menu, zoom e mobile |
| VIS-02 | Dashboard e relatórios | 17 KPIs, 8 gráficos, 18 relatórios, filtros e exportações sem regressão |
| VIS-03 | Catálogo e estoque | Operações, HTMX, F/R/A, inventário e reposição preservados |
| VIS-04 | Venda, rascunho, finalização, troca, cancelamento | Fluxos e regras críticas aprovados; resumo sem divergência |
| VIS-05 | Login, preferências, erros, auditoria visual final | Matriz completa, acessibilidade, regressão, documentação, aceite humano |

Sugestão: branch `design/ui-refresh` a partir da main atualizada (confirmar ausência de conflito com v0.8.0); PRs pequenos e dependentes conforme política do projeto. Não alterar roadmap, tags, versão funcional ou executar deploy por esta proposta. Gate humano após shell/dashboard piloto; depois propagação. Sem merge automático.

## 8. Critérios de homologação

- Cobertura de todas as rotas implementadas, estados vazio/carregando/erro/sucesso/conflito, textos longos, dados zero/grandes, tema claro/escuro/sistema, densidades e menu. Capturas com fixtures sintéticas sem dados pessoais.
- Viewports sugeridos 390, 768, 1024, 1440 CSS px; testar 320 para reflow, zoom 200%, iPhone Safari físico quando disponível; sem overflow global. Alvos principais 44×44 px preferenciais; foco não encoberto.
- Objetivo WCAG 2.2 AA: texto comum ≥4,5:1, texto grande ≥3:1, componentes/estados relevantes ≥3:1; teclado, labels, landmarks, feedback assíncrono, cor não exclusiva. Auditoria automática mais inspeção manual; não declarar certificação.
- Aplicar Web Interface Guidelines adaptadas a HTML/Django/pt-BR: relatório com caminho:linha, severidade e remediação. Não importar regras específicas de React ou internacionalização que contradigam o projeto.
- Capturar baseline e depois sob condições iguais (fontes, viewport, fixtures, navegador). Sem regressão nos testes existentes, gates e evals exigidos pelo AGENTS.md; novas regressões visuais/funcionais quando aplicáveis. Medir desempenho antes/depois com ambiente e método documentados, sem piora material não justificada.
- Revisão humana: aparência refinada, ação principal reconhecível, leitura rápida e coerência entre temas, sem dados inventados ou funcionalidade removida. Evidências, limitações, comandos, resultados e pendências registrados em docs/implementation/evidence conforme organização existente.

## 9. Referências e adoção

- https://github.com/VoltAgent/awesome-design-md — formato de especificação e repertório. Referências selecionadas: https://getdesign.md/linear.app/design-md ; https://getdesign.md/notion/design-md ; https://getdesign.md/squareup/design-md ; https://getdesign.md/stripe/design-md . Seleção baseada no catálogo consultado; não implica reprodução integral dos documentos de marca.
- https://agenticskills.io/skills/web-design-guidelines — auditoria de interfaces. Fonte: https://github.com/vercel-labs/agent-skills/tree/main/skills/web-design-guidelines . Revisar snapshot e licenças, fixar revisão e registrar antes de usar.
- https://github.com/Leonxlnx/taste-skill/tree/main/skills/taste-skill — composição, tipografia, responsividade e qualidade de interação. Revisão consultada: SKILL.md blob `7dc7a9fed097364515581a28ec45ef955620eede`. Usar princípios pertinentes ao sistema de gestão; não importar automaticamente o starter, assets ou animações de marketing.

As skills são ferramentas de desenvolvimento/auditoria, não dependências de runtime. Codex deve inspecionar e fixar versões, escopo e licenças; nenhuma instalação automática de terceiros por esta proposta.
