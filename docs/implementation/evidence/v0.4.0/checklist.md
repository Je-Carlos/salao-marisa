# Checklist da candidata v0.4.0

Base `693e50c`; código `43e2fab`, `456121d` e correção E2E `f94d24f`.
Referências: [relatório](relatorio.md), [matriz](matriz-local.md), [auditoria](auditoria.md).

- [x] US-019 e US-021–028 no escopo, sem antecipar módulos de v0.5/v0.6.
- [x] Decisões de custeio/estorno de 01/12 preservadas.
- [x] Serviços explícitos, Decimal, UUID/hash, transações e ordem de locks.
- [x] Testes PostgreSQL real de custo, concorrência, rollback e SQL/ORM imutável.
- [x] Migrations em banco vazio, upgrade e preservação de catálogo fictício.
- [x] Ruff, Django/checkdeploy, drift e cobertura nos limites.
- [x] Interface, autenticação/CSRF, revisão assinada e regressão de catálogo.
- [x] Build e smoke de estoque, TLS, privilégios, recriação e restore isolado.
- [x] CI completa aprovada em `f94d24f`, incluindo E2E Chromium/Firefox/WebKit.
- [x] Evals e serviço noturno com registro final sanitizado: 64 casos, 100%, zero erros/falsos aceites críticos.
- [x] NCs reproduzidas/corrigidas com testes e evals; [rotina codificada](auditoria.md).
- [x] Evidências e rastreabilidade distinguem aceite local de CA integral futuro.
- [x] Jean aprovou a entrega e autorizou merge; integrada na main em `63b7293`.
- [x] Tag anotada `v0.4.0` criada e publicada.

Pendência futura explícita não é PASS: reservas reais, CA-003/042 integrais,
Safari físico, revisão manual de acessibilidade e requisitos de produção.
