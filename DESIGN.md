# Salão Marisa — Design System 2.0

**Status:** aprovado por Jean em 07/12/2026 para implementação na branch `design/ui-refresh`. Não é release, tag ou autorização de deploy. A baseline funcional, `AGENTS.md`, ADR-003 e a documentação de segurança continuam prevalecendo.

**Escopo:** evolução visual e de interação do sistema de gestão. Nenhum modelo, migração, cálculo, permissão, endpoint, contrato de formulário ou dado novo foi criado.

## 1. Direção

Elegância editorial na marca, precisão na operação. A interface é um produto de gestão, não uma landing page: a informação e a ação principal comandam a composição. O repertório vem de Linear (ritmo, densidade, navegação), Notion (superfícies e equilíbrio editorial), Square (clareza comercial) e Stripe (hierarquia analítica), sem copiar marca, CSS ou conteúdo.

A identidade aprovada é preta, branca e dourada. O dourado é acento institucional: foco, seleção atual, detalhe de hierarquia e ação primária no tema escuro. Ele não preenche telas, não decora dados e não substitui sinal textual.

## 2. Precedência e restrições

- Django Templates, HTMX, Bootstrap 5.3.3, CSS próprio, JS nativo pontual, Lucide 0.468.0, Chart.js local e fontes locais. Sem SPA, Tailwind, React ou dependência de animação.
- CSRF, HTMX, URLs, filtros, idempotência, tokens de revisão, versões, formsets, mensagens, exportações e confirmações preservados.
- Nenhum cálculo financeiro novo no navegador ou no template. O servidor é a autoridade.
- Logo original `static/images/marisa.svg`, sem reconstrução, sempre sobre superfície branca e na proporção intrínseca quadrada.
- Tema claro, escuro e automático, persistido no perfil, sem flash na carga.

## 3. Tokens oficiais

| Papel | Claro | Escuro |
|---|---|---|
| Fundo | `#F5F5F5` | `#121212` |
| Superfície | `#FFFFFF` | `#1E1E1E` |
| Superfície secundária | `#FAFAFA` | `#242424` |
| Seleção | `#F8F1DD` | `#30291A` |
| Texto | `#252525` | `#F5F5F5` |
| Secundário | `#666666` | `#B5B5B5` |
| Borda | `#E4E4E4` | `#383838` |
| Borda de controle | `#8F8F8F` | `#7A7A7A` |
| Menu | `#141414` | `#141414` |
| Primária | `#141414` | `#D4AF37` |
| Texto sobre primária | `#FFFFFF` | `#141414` |
| Destaque legível | `#806018` | `#D4AF37` |
| Dourado institucional | `#D4AF37` | `#D4AF37` |
| Sucesso | `#247A55` | `#6FD3A3` |
| Atenção | `#865408` | `#E7B56B` |
| Erro | `#B42332` | `#FF9DAA` |
| Informação | `#34699A` | `#8FC1EA` |
| Reserva | `#7955A1` | `#C7AEEB` |

Os tokens vivem em `static/css/tokens.css` e `static/css/themes.css`. Os pares de texto e de controles são verificados por `tests/gate/test_design_system.py` com limiares de 4,5:1 para texto e 3:1 para foco e bordas de controle.

## 4. Tipografia e espaço

- Inter local 400/700 para operação. Playfair Display local 600 para títulos de página e da marca. Não usar pesos sem arquivo local.
- Escala: 11 (rótulos), 12, 14, 16, 28 e 36 px. Corpo em 16 px; tabelas em 14 px; formulários mantêm 16 px no mobile.
- Números com `font-variant-numeric: tabular-nums`.
- Valores monetários aparecem com 2 casas. Custos detalhados respeitam a preferência "Arredondar (2 casas)" ou "Mostrar completo (6 casas)"; o custo unitário de entrada continua aceitando até 6 casas e não recebe a máscara de dinheiro.
- Espaçamento 4/8/12/16/24/32 px. Raio 8/10/14 px. Sombra só em auth e elevação de card clicável; o resto é borda de 1 px.
- Títulos com `text-wrap: balance`; subtítulos com `text-wrap: pretty`.
- Playfair com tracking levemente negativo; Inter sem tracking artificial.

## 5. Componentes

### Shell

- Sidebar preta de 264 px que participa do fluxo da página e rola com o conteúdo, sem ficar fixa. Recolhível para 84 px em qualquer viewport; offcanvas abaixo de 992 px. No desktop a navegação não tem rolagem interna; no offcanvas ela rola dentro do painel.
- Botão `Recolher`/`Expandir` no topo da barra, com preferência persistida no perfil e funcionamento em computador, tablet e celular. Quando recolhida, mantém ícones, rótulos acessíveis e títulos de ferramenta.
- Marca em placa branca com o SVG original quadrado, legenda `GESTÃO DO SALÃO` e atalhos `Nova venda` e `Nova compra`.
- Grupos: Início, Catálogo, Estoque, Vendas, Gestão. O item atual vem do servidor via `nav_active`, com um único `aria-current="page"`.
- Header de 72 px com contexto da seção, data real do servidor e menu de conta acessível. Logout continua POST com CSRF.
- Sem rodapé redundante: a marca no topo já identifica o sistema. Em 1440×900 todos os grupos ficam visíveis; em alturas menores, a página rola e leva a barra junto.

### Botões

- Primário preto no claro, dourado no escuro; secundário com borda de controle; destrutivo semântico. Altura mínima de 44 px, raio 8 px, transições de 120–180 ms em propriedades explícitas.
- Foco visível com anel dourado de 3 px. `prefers-reduced-motion` desliga transições e animações.

### Cards e métricas

- Superfície branca/escura, borda de 1 px, raio 10 px, sem sombra padrão.
- `metric` mostra rótulo em caixa alta de 11 px, valor tabular de 28 px e detalhe de 12 px. Cards clicáveis elevam 2 px e ganham borda dourada no hover. Métricas de alerta usam texto e valor sem depender só de cor.
- O dashboard mantém 17 indicadores: 5 prioritários, 7 comerciais complementares e 5 de estoque.

### Filtros, tabelas e paginação

- Barra de filtro em superfície única, rótulos acima dos campos, ação alinhada à base.
- Tabela com cabeçalho micro em caixa alta, linhas de 12 px de respiro, números à direita, link sublinhado no hover e rolagem local no mobile. `caption` visível ou acessível.
- Paginação com metadados tabulares e botões de 38–44 px.

### Formulários

- Rótulo sempre visível e associado; erro junto do campo com `role="alert"`; ajuda em texto secundário.
- Formsets usam `formset-item` com divisória, não caixas dentro de caixas. Compra e venda começam com uma linha e permitem adicionar e remover; a última linha não pode ser removida.
- Ações no fim do formulário; em venda, painel de resumo fixo no desktop e empilhado no mobile. O resumo declara que o servidor valida o total.

### Alertas, estados vazios e status

- Alerta com borda semântica de 3 px, ícone e texto; sucesso/informação usam `role="status"`, erro usa `role="alert"`.
- Estado vazio com ícone, título, explicação e ação quando existe.
- Status com rótulo textual, ponto e cor semântica. Reserva tem cor própria, mas nunca é o único sinal.

### Valores, custos e resumo

- Preço de venda e custo unitário aparecem juntos em produto, posição, revisão e detalhe da venda. O detalhe do produto destaca venda, custo e lucro unitário.
- Campos de dinheiro usam `inputmode="decimal"`, limitam a 2 casas ao digitar e formatam ao sair. Custo unitário mantém até 6 casas.
- O resumo da venda é uma estimativa no navegador, atualizada a cada tecla: subtotal, descontos dos itens, desconto geral e total. O servidor continua sendo a autoridade do rateio e do total.
- Revisão de venda começa com uma linha de pagamento, valor total preenchido e forma em branco; o saldo de pagamentos atualiza em tempo real. Em dinheiro, o campo "Valor recebido" calcula o troco; o troco não altera o total e aparece no detalhe e no relatório de pagamentos.

### Gráficos

- Chart.js local, oito gráficos com os ids preservados: `chart-revenue`, `chart-profit`, `chart-methods`, `chart-products`, `chart-categories`, `chart-product-profit`, `chart-stock-category`, `chart-flow`.
- Faturamento em área larga; demais em grade de duas colunas. Cada gráfico tem tabela textual em `<details>`, legenda acessível e estado vazio real.
- Cores lidas dos tokens; tema alterado reconstrói os gráficos. Sem animação de números financeiros.

### Autenticação e erros

- Shell dividido: painel preto com logo original sobre branco e formulário claro. No mobile, faixa de marca compacta e formulário em tela cheia.
- Login com rótulos, autocomplete, erro útil e recuperação administrativa. 403, 404, 500 e bloqueio usam o mesmo shell com texto específico.

## 6. Padrões por módulo

- **Dashboard:** filtro de período com datas resolvidas, 17 indicadores, 8 gráficos, estoque atual separado do período comercial. Atalhos para nova venda e nova compra.
- **Relatórios:** central com 18 relatórios agrupados; filtros, contagem de linhas, tabela com tipos, exportação CSV/XLSX e estado vazio explicativo. Nenhum recorte ou cálculo alterado.
- **Catálogo:** busca/filtros em barra única, tabela com preço de venda e custo unitário, detalhe com bloco de preços, estoque e movimentações. Formulários com rótulos e erros contextuais.
- **Estoque:** posição com F/R/A, preço e custo unitário; compras começam com uma linha, permitem adicionar e remover, e mantêm revisão e confirmação; saídas, ajustes, movimentações, reposição e inventários preservados.
- **Vendas:** formulário em dois painéis no desktop, resumo estimado em tempo real, itens adicionáveis e removíveis; revisão com uma linha de pagamento, saldo ao vivo, valor recebido/troco em dinheiro, custos unitários e totais do servidor; detalhe, cancelamento e troca mantêm decomposição, reembolso e vínculos.
- **Aparência:** tema, densidade e menu recolhido com persistência no perfil.

## 7. Acessibilidade e movimento

Objetivo WCAG 2.2 AA, sem declarar certificação. Contraste verificado por cálculo; foco visível; skip link; labels; headings em ordem; alvos principais de 44 px; tabelas com caption; gráficos com alternativa textual; cor nunca como único sinal; `prefers-reduced-motion` respeitado. Nada se move por rolagem; não há carrossel, tilt, parallax ou loop decorativo.

## 8. Skills e referências

Ferramentas de desenvolvimento, não dependências de runtime:

- `design-taste-frontend` (tasteskill 2.5, base local): princípios de tipografia, ritmo, responsividade, hover e qualidade de interação. Starter, assets de marketing, shaders e fotografias não foram importados.
- `web-design-guidelines` (snapshot Vercel, SHA-256 `d246b026f4f29b5823a9cc857f9edf3d2507002e055e32040cadeaf3b38e0234`): auditoria de acessibilidade, foco, formulários, movimento e semântica, adaptada a Django/pt-BR.
- `awesome-design-md` (biblioteca local, MIT): repertório de Linear, Notion, Square e Stripe. Nenhum CSS, marca ou conteúdo copiado.

## 9. Arquivos

| Arquivo | Papel |
|---|---|
| `static/css/tokens.css` | fontes, tokens, escala, reset, variáveis Bootstrap |
| `static/css/themes.css` | tema escuro e componentes nativos |
| `static/css/app.css` | shell, componentes, tabelas, gráficos, auth, responsivo |
| `static/js/theme.js` | preferência antes da pintura e `theme-color` |
| `static/js/charts.js` | oito gráficos, tokens, tema e alternativa acessível |
| `static/js/app.js` | formsets, totais de linha, HTMX, período personalizado |
| `templates/layouts/app.html` | shell e navegação com `aria-current` |
| `templates/layouts/auth.html` | login e erros |
| `templates/components/` | métrica, gráfico, estado vazio, status, campo, mensagens |
| `apps/accounts/context_processors.py` | `nav_active` e preferências |
| `apps/reports/views.py` | payload único de gráficos e linhas tipadas |
| `tests/gate/test_design_system.py` | gate determinístico de tokens, contraste e contratos |
| `tools/evals/design.json` | casos de avaliação local do design |

## 10. Verificação, limites e reversão

Comandos e resultados ficam em `docs/implementation/evidence/design-2.0/`. A matriz cobre telas implementadas, temas, viewports 1440/1024/768/390/320, foco, teclado, HTMX e ausência de rede externa. Testes de unidade, e2e Chromium/Firefox/WebKit e evals locais são registrados com o que foi e o que não foi executado; Safari físico e homologação humana continuam pendentes.

Reversão: a mudança é somente de templates, CSS, JS e apresentação em views; não há migration nem dado novo. Reverter a branch ou o commit restaura a baseline visual anterior sem tocar no banco.
