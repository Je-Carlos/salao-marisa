# Continuidade v0.7.0

Base: main `c406e71`. Branch: `feature/v0.7.0-relatorios`.

## Escopo

US-048 a US-054, autorizadas por Jean em 07/12/2026. Design e plano em
`/home/revachol/.opencode/plan/v0.7.0-relatorios.md`.

## Registro de execução

- App `apps/reports` com queries somente leitura, views, exports e gráficos.
- Dashboard em `/`, central em `/relatorios/`, 18 relatórios tipados.
- OpenPyXL adicionado; Chart.js 4.4.7 vendorizado com licença.
- Nenhuma migration ou alteração de modelo.

## Validação

- Ruff, formato, Django check e migrations sem drift: PASS.
- Regressão não-E2E: 316 passed, cobertura total 92%; reports 91%.
- Evals reports: 7/7, 100%, zero erro e zero falso aceite crítico.
- E2E completo em Chromium e Firefox: 94 passed em 444 s. WebKit local depende da
  CI por falta de dependências de sistema; download em iPhone físico fica na v0.9.

## Próxima ação

Merge autorizado por Jean e integrado na main em `8aca0e1`; tag, produção e v0.8.0
seguem pendentes de autorização separada.
