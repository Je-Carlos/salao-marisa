# UX/UI — identidade revisada e aprovada

A guideline preta, branca e dourada substitui integralmente vinho/rosé e monograma conceitual. Usar SVG original em `static/images/marisa.svg`, sem distorção, sobre superfície branca inclusive no menu escuro. Playfair Display (institucional), Inter (operacional), Lucide, Bootstrap 5.3 e CSS próprio. Recursos locais WOFF2 e licenças a incorporar na implementação; não incluídos neste pacote. Elegância minimalista sem prejudicar eficiência.

A evolução visual 2.0 está especificada em [DESIGN.md](../DESIGN.md) e implementada na branch `design/ui-refresh`: shell editorial, componentes de métrica/gráfico/estado vazio, tabelas com números alinhados, gráficos com alternativa textual e autenticação em dois painéis. Os tokens aprovados abaixo continuam sendo a fonte; nenhuma funcionalidade, cálculo ou contrato foi alterado. Favicon a definir.

| Token | Claro | Escuro |
| --- | --- | --- |
| Fundo | #F5F5F5 | #121212 |
| Superfície | #FFFFFF | #1E1E1E |
| Superfície selecionada | #F8F1DD | #30291A |
| Texto | #252525 | #F5F5F5 |
| Muted | #666666 | #B5B5B5 |
| Borda | #E4E4E4 | #383838 |
| Menu | #141414 | #141414 |
| Ação primária | #141414 | #D4AF37 |
| Destaque | #806018 | #D4AF37 |

Dourado institucional #D4AF37; texto dourado sobre branco #806018; seleção com contraste adequado. Menu selecionado dourado com texto preto. Header claro/escuro conforme tema. Ações destrutivas sem confundir com ação primária. Cores semânticas claras: sucesso #247A55, atenção #865408, erro #B42332, informação #34699A, reserva #7955A1; variantes escuras devem passar testes de contraste. Não usar cor como único sinal. Gráficos preto/dourado/neutros no claro, branco/dourado/neutros no escuro. Logo sobre branco, preservar proporções.

Tema claro, escuro e automático pelo dispositivo aprovados; persistir em users.preferences. `data-bs-theme`, tokens CSS e `prefers-color-scheme`; automático segue mudança do dispositivo. Proposta de padrão inicial automático, a confirmar no primeiro incremento visual; oferecer seletor acessível e evitar flash. Densidade de tabela e menu recolhido no computador são preferências; estrutura dashboard fixa. Compartilhar templates entre temas.

## Componentes

Botões primário/secundário/destrutivo com confirmação, cards branco/escuro, tabelas com filtros e paginação, valores à direita, campos rotulados, quantidades inteiras, erros junto do campo, toasts para sucesso, alertas persistentes para bloqueios, modais curtos e páginas para formulários complexos. Espaçamentos 4/8/12/16/24/32 px, raio 8–12 px. Foco visível, teclado, leitores de tela, contraste WCAG 2.2 AA como objetivo, não certificado. Estados: carregando, sucesso, erro, vazio, conexão perdida, sessão expirada, conflito de edição/reserva, backup atrasado. Evitar duplo envio, preservar digitação quando viável, sem afirmar gravação antes do servidor confirmar.

Os componentes reutilizáveis de apresentação ficam em `templates/components/`: `metric_card`, `chart_card`, `empty_state`, `status_badge`, `form_field` e `messages`. A navegação atual é resolvida no servidor por `nav_active` (um único `aria-current`), não por comparação de URL no JavaScript.

Valores monetários aparecem com 2 casas. Custos detalhados respeitam a preferência "Arredondar" ou "Mostrar completo" em Aparência; o custo unitário de entrada continua com até 6 casas. Campos de dinheiro têm máscara de 2 casas; a venda mostra uma estimativa em tempo real, mas o servidor valida o total e o rateio.

## Navegação

Menu lateral participa do fluxo da página e rola com o conteúdo no desktop, sem ficar fixo; offcanvas no tablet/iPhone. Recolhível em qualquer dispositivo, com preferência persistida e item atual correto. Seções: visão geral (Dashboard); catálogo (Produtos, Categorias, Fornecedores); estoque (Posição, Compras/Entradas, Saídas/Ajustes, Movimentações, Inventários, Reposição); vendas (Nova venda, Rascunhos, Histórico); gestão (Relatórios, Configurações, Auditoria/Backups); perfil/sair. Dashboard com atalhos nova venda e entrada, 17 indicadores, oito gráficos, nove filtros. Estoque atual separado do período comercial.

## Mapa de telas (37 referências)

| ID | Tela/fluxo | Rota proposta |
| --- | --- | --- |
| UI-001 | Login | /login/ |
| UI-002 | Dashboard | / |
| UI-003 | Lista de produtos | /produtos/ |
| UI-004 | Novo produto | /produtos/novo/ |
| UI-005 | Detalhes do produto | /produtos/{id}/ |
| UI-006 | Editar produto | /produtos/{id}/editar/ |
| UI-007 | Categorias | /categorias/ |
| UI-008 | Fornecedores | /fornecedores/ |
| UI-009 | Posição de estoque | /estoque/ |
| UI-010 | Histórico de compras | /estoque/compras/ |
| UI-011 | Nova compra | /estoque/compras/nova/ |
| UI-012 | Detalhes da compra | /estoque/compras/{id}/ |
| UI-013 | Saída | /estoque/saidas/nova/ |
| UI-014 | Ajuste individual | /estoque/ajustes/novo/ |
| UI-015 | Movimentações | /estoque/movimentacoes/ |
| UI-016 | Detalhes e estorno | /estoque/movimentacoes/{id}/ |
| UI-017 | Inventários | /estoque/inventarios/ |
| UI-018 | Conferência | /estoque/inventarios/{id}/ |
| UI-019 | Revisão | /estoque/inventarios/{id}/revisao/ |
| UI-020 | Reposição | /estoque/reposicao/ |
| UI-021 | Nova venda | /vendas/nova/ |
| UI-022 | Rascunhos | /vendas/rascunhos/ |
| UI-023 | Retomar venda | /vendas/{id}/editar/ |
| UI-024 | Pagamento e revisão | /vendas/{id}/finalizar/ |
| UI-025 | Histórico de vendas | /vendas/ |
| UI-026 | Detalhes | /vendas/{id}/ |
| UI-027 | Cancelamento | /vendas/{id}/cancelar/ |
| UI-028 | Troca | /vendas/{id}/trocar/ |
| UI-029 | Central de relatórios | /relatorios/ |
| UI-030 | Relatório estoque | /relatorios/estoque/{tipo}/ |
| UI-031 | Relatório vendas | /relatorios/vendas/{tipo}/ |
| UI-032 | Perfil | /configuracoes/perfil/ |
| UI-033 | Senha | /configuracoes/seguranca/ |
| UI-034 | Estabelecimento | /configuracoes/estabelecimento/ |
| UI-035 | Preferências | /configuracoes/preferencias/ |
| UI-036 | Auditoria | /configuracoes/auditoria/ |
| UI-037 | Backups | /configuracoes/backups/ |

## Fluxos

- Compra: começa com uma linha → localizar/cadastrar produto → informar quantidade e custo → adicionar ou remover itens → revisar fornecedor e total → confirmar → atualizar saldo e média. Entrada individual usa o mesmo mecanismo.
- Venda: começa com um item → selecionar produtos, quantidades, preços e descontos → adicionar ou remover itens → resumo estimado em tempo real → salvar reserva ou finalizar → revisão com uma linha de pagamento (total preenchido, forma em branco) e saldo ao vivo → em dinheiro, valor recebido e troco → alerta abaixo do custo se necessário → confirmação atômica → resumo. Desktop seleção e resumo lado a lado; iPhone vertical. Preço de venda e custo unitário aparecem juntos no produto, na posição e na revisão. Rascunhos exibem idade e reserva, podem retomar ou descartar com confirmação; sem expiração.
- Cancelar/trocar: consultar original → motivo → classificar retornados/mantidos/perdidos → novos itens quando aplicável → acerto financeiro (origem, complemento, restituição ou justificativa) → revisar consequências → confirmar. Sem processamento bancário.
- Inventário: selecionar produtos → contar físico → comparar versão → reconferir se desatualizada → resolver conflitos com reservas → revisar ajustes → confirmar. Exibir pendentes/conferidos/divergentes.
- Posição: mostrar F/R/A com distinção entre totalmente reservado e zerado físico. Reposição sugere compra, não altera estoque. Relatórios com filtros e exportação de todos os dados filtrados.

## Responsividade

Bootstrap breakpoints 576/768/992/1200/1400 px; abaixo de 576 xs. Desktop múltiplas colunas, iPhone uma/duas colunas; cards para consultas operacionais móveis, rolagem horizontal localizada para tabelas de relatórios; sem scroll horizontal global. Toques importantes preferencialmente 44×44 px, foco e zoom preservados. Testar 320, Safari físico, teclado, download XLSX/CSV, HTMX e ambos os temas.

## Templates

base.html, layouts/app.html, layouts/auth.html e components/{messages, metric_card, chart_card, empty_state, status_badge, form_field}; errors/403,404,500. Templates por módulo. static/css/tokens.css, themes.css, app.css; static/js/app.js, charts.js, theme.js; assets locais em static/vendor e fonts. Não criar arquivos vazios antecipadamente.

## Protótipos

Ver [arquivos](prototypes/README.md). Protótipo v2 original com logo e paleta aprovada; revisão demonstrativa para temas não é implementação Django. Critérios CA-055–076. Não usar protótipo como fonte dos cálculos reais.
