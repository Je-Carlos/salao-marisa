# Handoff de Engenharia — Codex v1.0

Complemento operacional à baseline documental 1.0. Não é uma release de software. ChatGPT neste projeto especifica, planeja e revisa; Codex executa código, testes e deploy; usuário aprova escopo, entregas, ações remotas e produção. Não há código de aplicação neste pacote.

## Começar aqui

1. Ler [AGENTS.md](../../AGENTS.md), [plano mestre](plano-mestre.md) e [pendências](../17-pendencias-e-revisoes.md).
2. Integrar esta documentação à raiz do repositório privado (comparar diff, preservar trabalho existente). Abrir esse repositório no Codex.
3. Usar [prompt inicial](prompts/01-contextualizacao.md), depois [prompt v0.1.0](prompts/02-implementacao-v0.1.0.md). Os prompts são texto para copiar, não comandos já executados.
4. Ao final, solicitar [auditoria](prompts/04-auditoria.md), [correções](prompts/05-correcao.md) quando necessário e trazer o relatório ao ChatGPT para revisão. Usuário decide o gate.
5. Em sessão nova, usar [continuidade](prompts/06-continuidade.md). Para produção, usar o roteiro v1.0.0 somente com autorização explícita.

## Entregas

| Roteiro | US (IDs numéricos) |
| --- | --- |
| [v0.1.0 — Fundação tecnológica](v0.1.0-fundacao.md) | 001, 002, 003, 004, 005, 006 |
| [v0.2.0 — Base visual e autenticação](v0.2.0-base-visual.md) | 007, 008, 009, 010, 011, 012, 013 |
| [v0.3.0 — Catálogo](v0.3.0-catalogo.md) | 014, 015, 016, 017, 018 |
| [v0.4.0 — Gestão de estoque](v0.4.0-estoque.md) | 019, 021, 022, 023, 024, 025, 026, 027, 028 |
| [v0.5.0 — Gestão de vendas e reservas](v0.5.0-vendas.md) | 020, 029, 030, 031, 032, 033, 034, 035, 036, 037, 038, 039 |
| [v0.6.0 — Operações avançadas](v0.6.0-operacoes-avancadas.md) | 040, 041, 042, 043, 044, 045, 046, 047 |
| [v0.7.0 — Inteligência gerencial](v0.7.0-relatorios.md) | 048, 049, 050, 051, 052, 053, 054 |
| [v0.8.0 — Administração e segurança operacional](v0.8.0-administracao.md) | 055, 056, 057, 058, 059, 060, 061, 062, 063, 064, 065, 066, 067 |
| [v0.9.0 — Homologação](v0.9.0-homologacao.md) | 068, 069, 070 |
| [v1.0.0 — Produção](v1.0.0-producao.md) | 071, 072, 073 |

US-073 é preparada antes da homologação e concluída na produção, sem duplicar a história. Os 73 IDs são distribuídos uma única vez como escopo principal. Segurança, auditoria, documentação e testes são transversais.

## Materiais reutilizáveis

- [Prompt de implementação de qualquer entrega](prompts/03-implementacao-incremento.md)
- [Relatório de entrega](templates/relatorio-entrega.md)
- [Relatório de auditoria](templates/relatorio-auditoria.md)
- [Registro de não conformidade / correção](templates/nao-conformidade.md)
- [Registro de decisão pendente](templates/decisao-pendente.md)
- [Checklist geral de homologação](templates/checklist-homologacao.md)
- [Matriz CA-001–076 para homologação](templates/matriz-aceitacao.md)
- [Registro de continuidade](templates/continuidade.md)
- [Checklist de produção](templates/checklist-producao.md)

Todos os modelos estão em branco por intenção. Nenhuma implementação/teste do software foi realizada neste handoff.
