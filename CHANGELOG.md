# Changelog

## [0.7.0] — 2026-12-07

- Aprovada por Jean em 07/12/2026, integrada na main pelo merge `8aca0e1`; tag pendente de autorização separada, sem deploy de produção.
- App `reports` somente leitura com dashboard, central e 18 relatórios (10 estoque, 8 comercial).
- 7 indicadores de estoque e 10 comerciais, 8 gráficos Chart.js local e 9 filtros de período.
- Snapshot histórico para categoria, produto, preço e custo; cancelamento separado pela data do evento; margem consolidada.
- Export CSV UTF-8 com `;` e XLSX OpenPyXL, todas as linhas filtradas e fórmulas neutralizadas.
- Validação local e evals aprovados; merge autorizado. Tag e deploy de produção pendentes.

## [0.6.0] — 2026-12-06

- Aprovada por Jean em 06/12/2026, integrada na main pelo merge `060323a`; tag pendente de autorização separada, sem deploy de produção.
- Cancelamento integral de venda concluída com decomposição retornado/mantido/perdido, custo histórico e reembolso ou justificativa.
- Troca vinculada sem baixa duplicada: itens mantidos preservam custo, novos usam custo atual e só o complemento gera recebimento.
- Inventário completo ou selecionado com versão capturada, reconferência, bloqueio de contagem menor que reservado e confirmação atômica.
- UI de cancelamento, troca e inventário; histórico inclui vendas canceladas.
- Correções da revisão independente: perda não gera reembolso, troca sem diferença rejeitada, item abaixo do custo com confirmação, reembolso limitado ao retornado e à modalidade original, trigger endurecido e versão de contagem.
- Validação local e evals aprovados; merge autorizado. Tag e deploy de produção pendentes.

## [0.5.0] — 2026-12-06

- Aprovada por Jean em 06/12/2026, integrada na main pelo merge `ab17a06` e identificada pela tag `v0.5.0`; sem deploy de produção.

- Vendas com rascunhos persistentes, reservas sem expiração, edição, descarte e histórico.
- Descontos individual/geral com rateio exato, seis modalidades de pagamento e conclusão atômica com baixa e custo histórico.
- Alerta abaixo do custo com revisão assinada; data comercial anterior; filtros e snapshots.
- Reposição por disponível, inativação/reativação e exclusão elegível de produto.
- Reconciliação passa a somar reservas ativas; smoke cobre venda e restauração.
- Validação local e CI aprovadas; tag `v0.5.0` criada. Sem deploy de produção.

## [0.4.0] — 2026-12-06

- Aprovada por Jean em 06/12/2026, integrada na main pelo merge `63b7293` e identificada pela tag `v0.4.0`; sem deploy de produção.
- Escopo aprovado: compras, saldo inicial, saídas, ajustes, histórico e correções parciais/integral de estoque.
- Valor de aquisição baseado no total da linha em centavos; compensação pelo custo médio atual e devolução limitada à compra líquida de origem.
- Suite de evals inventory e inclusão no serviço noturno; catálogo avaliado com saldo inicial opcional.
- Histórico protegido no PostgreSQL, reconciliação somente leitura e smoke com estoque sintético preservado após recriação e restore.
- Revisão assinada de correções, reenvio de compra sem data após meia-noite e navegação móvel corrigidos com regressões.
- Validação local e CI aprovadas; tag `v0.4.0` criada. Sem deploy de produção.

## [0.3.0] — 2026-11-26

- Fundação Django/PostgreSQL, Compose, auditoria, idempotência e CI.
- Autenticação, sessões, recuperação administrativa, interface responsiva e preferências.
- Categorias, fornecedores e produtos com SKU imutável, saldo zero atômico e pesquisa.
- Testes locais e CI aprovados; aceite humano conjunto das entregas v0.1–v0.3 registrado.
- Integração na main e tag v0.3.0; sem deploy de produção.

## Documentação baseline 1.0

- Em 26/11/2026, Jean reconfirmou monólito modular Django com um deploy e banco; AGENTS.md alinhado ao ADR-001.
- Confirmados testes planejados e exigências adicionais de gate local/pre-commit e evals do AGENTS.md, a implementar na fundação.

- Requisitos, arquitetura, dados, UX/UI e planejamento consolidados; 10 épicos e 73 itens.
- WireGuard, reservas persistentes, identidade preta/branca/dourada com logo original e temas claro/escuro/automático aprovados.
- Incluídos protótipos demonstrativos e guias pré-implementação.

- Adicionado handoff de engenharia v1.0: plano mestre, dez roteiros, prompts, modelos de evidência e AGENTS.md revisado. Nenhuma mudança de baseline funcional.

O registro inicial acima descreve o pacote documental; o estado atual das versões está nas seções de release.
