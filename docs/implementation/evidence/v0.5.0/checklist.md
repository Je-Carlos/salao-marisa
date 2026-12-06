# Checklist da candidata v0.5.0

Base `010603a`; branch `feature/v0.5.0-vendas`.
Referências: [relatório](relatorio.md), [matriz](matriz-local.md), [auditoria](auditoria.md).

- [x] US-020 e US-029–039 no escopo, sem antecipar cancelamentos/trocas/inventários.
- [x] Decisões 1A/2A/3A/4A aplicadas e registradas.
- [x] Reservas persistentes, sem expiração, sem movimento físico ou receita.
- [x] Descontos, pagamentos, conclusão atômica, idempotência e auditoria.
- [x] Triggers PostgreSQL para venda concluída/itens/pagamentos/eventos.
- [x] Reconciliação de reservas ativas; smoke com venda e restore.
- [x] Testes de concorrência em PostgreSQL real, snapshots e alerta abaixo do custo.
- [x] Ruff, Django/checkdeploy, drift, gate e cobertura.
- [x] E2E local Chromium/Firefox; WebKit depende da CI.
- [x] Validação pelo modelo atual (revisão + QA + 241 testes); harness Codex BLOCKED por limite, sem pontuação inventada.
- [x] CI completa aprovada em `eefdd7c`, incluindo WebKit e smoke Compose.
- [x] Jean autorizou o merge; integrado na main em `ab17a06`.
- [ ] Tag de release autorizada separadamente.

Pendências futuras não são PASS: cancelamentos/trocas, relatórios, Safari físico,
VPN, backup externo, homologação e produção.
