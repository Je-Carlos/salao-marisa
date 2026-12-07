# Checklist da candidata v0.6.0

Base `v0.5.0` (`2a4eb59`); branch `feature/v0.6.0-operacoes-avancadas`.
Referências: [relatório](relatorio.md), [matriz](matriz-local.md), [revisão](revisao-engenharia.md).

- [x] US-040–047 no escopo, sem antecipar relatórios ou administração.
- [x] Cancelamento com decomposição, custo histórico, reembolso ou justificativa.
- [x] Troca vinculada sem baixa duplicada, com complemento apenas da diferença.
- [x] Inventário com versão capturada, reconferência, bloqueio de reserva e confirmação atômica.
- [x] Triggers PostgreSQL ajustados só para a transição de cancelamento e reembolso.
- [x] Testes de concorrência em PostgreSQL real para cancelamento e inventário.
- [x] Ruff, Django check, formato e migrations sem drift.
- [x] Regressão não-E2E com cobertura acima de 80% e serviços críticos acima de 90%.
- [x] Correções da revisão independente aplicadas com testes (perda sem reembolso, versão de contagem, trigger endurecido, reembolso limitado, correção de venda bloqueada).
- [x] E2E local completo em Chromium e Firefox (90 PASS); fluxos novos revalidados após ajuste de tipo.
- [ ] WebKit local: BLOCKED por dependências de sistema; CI executa WebKit.
- [x] Evals: inventory 33/33; sales 28/29 na última execução completa, 0 erro e 0 falso aceite crítico; caso corrigido revalidado 1/1.
- [ ] Reexecução final da suíte sales BLOCKED por limite de uso do Codex; registrar novo resultado quando o harness liberar.
- [x] Jean autorizou o merge; integrado na main em `060323a`.
- [ ] Tag de release autorizada separadamente.
- [ ] CI completa e smoke Compose.

Pendências futuras não são PASS: relatórios, homologação física, Safari real,
acessibilidade manual, VPN, backup externo e produção.
