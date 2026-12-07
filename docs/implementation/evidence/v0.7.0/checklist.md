# Checklist da candidata v0.7.0

Base `c406e71`; branch `feature/v0.7.0-relatorios`.
Referências: [relatório](relatorio.md), [matriz](matriz-local.md), [revisão](revisao-engenharia.md).

- [x] US-048–054 no escopo, sem antecipar administração ou homologação.
- [x] App `reports` somente leitura, sem migration ou escrita.
- [x] 7 indicadores de estoque e 10 comerciais.
- [x] 8 gráficos Chart.js local e 9 filtros de período.
- [x] 10 relatórios de estoque e 8 comerciais com snapshot histórico.
- [x] Export CSV/XLSX filtrado, tipado e com fórmulas neutralizadas.
- [x] Ruff, Django check, formato e migrations sem drift.
- [x] Regressão não-E2E 316 PASS e cobertura 92%; reports 91%.
- [x] Evals reports 7/7, 100%, zero falso aceite crítico.
- [x] E2E local completo em Chromium e Firefox (94 PASS, incluindo dashboard e relatórios).
- [ ] CI completa e smoke Compose: pendente de execução da CI; não é declarado PASS.
- [x] Jean autorizou o merge; integrado na main em `8aca0e1`.
- [ ] Tag de release autorizada separadamente.

Pendências futuras não são PASS: iPhone físico, Safari, acessibilidade manual, VPN,
backup externo, homologação e produção.
