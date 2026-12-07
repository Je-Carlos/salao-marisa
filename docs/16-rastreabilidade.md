# Rastreabilidade inicial

IDs preservados. Mapeamento inicial elaborado nesta consolidação; completar nomes de testes, PRs e caminhos reais durante cada história. Não é evidência de teste executado.

Execução da candidata v0.4.0 (US-019, US-021–028): [matriz local](implementation/evidence/v0.4.0/matriz-local.md), [relatório](implementation/evidence/v0.4.0/relatorio.md) e [auditoria](implementation/evidence/v0.4.0/auditoria.md). Esses registros distinguem aceite local de CA integral futuro e não representam aprovação humana.

Execução da v0.5.0 (US-020, US-029–039): [matriz local](implementation/evidence/v0.5.0/matriz-local.md), [relatório](implementation/evidence/v0.5.0/relatorio.md) e [auditoria](implementation/evidence/v0.5.0/auditoria.md).

| História | Critérios CA | Aceitação local |
| --- | --- | --- |
| US-001 |  | Repositório privado, main e documentação inicial; sem segredos. |
| US-002 | CA-018 | Quatro serviços definidos; smoke e persistência. |
| US-003 | CA-018 | Configurações dev/test/prod; conexão PostgreSQL 18. |
| US-004 | CA-022 | AUTH_USER_MODEL antes da primeira migration; banco vazio migra. |
| US-005 | CA-005, CA-006 | Ruff, pytest, CI e configuração Playwright executáveis. |
| US-006 | CA-021, CA-046 | Health/logs sanitizados, operação idempotente básica e auditoria. |
| US-007 | CA-019, CA-022 | Login/logout e 8h de inatividade, sessões simultâneas. |
| US-008 | CA-074 | Logo SVG e tokens aprovados, recursos locais. |
| US-009 | CA-056 | Menu acessível, rotas protegidas. |
| US-010 | CA-071, CA-073, CA-075 | Três opções; automático segue dispositivo. |
| US-011 | CA-017, CA-055, CA-066 | Layout responsivo, sem scroll global. |
| US-012 | CA-061, CA-067, CA-068 | Feedback acessível e erro contextual. |
| US-013 | CA-072 | Tema, densidade e menu persistidos no perfil. |
| US-014 | CA-036 | Nome único sem caixa; proteger vínculos. |
| US-015 |  | Nome e contato; proteger compras históricas. |
| US-016 | CA-036 | SKU único/imutável, saldo 1:1. |
| US-017 | CA-007, CA-014 | Validar mínimo/desejado e preço comercializável. |
| US-018 | CA-063 | Busca por SKU/nome/marca/categoria. |
| US-019 | CA-057 | Saldos e movimentos históricos. |
| US-020 | CA-039 | Reservas resolvidas e vínculos protegidos. |
| US-021 | CA-057 | F/R/A e valor físico coerentes. |
| US-022 | CA-001 | Movimento inicial em transação. |
| US-023 | CA-001, CA-002, CA-047 | 20 un. após 10×20 + 10×30, média 25. |
| US-024 | CA-004, CA-029 | Saídas só do livre, sem receita. |
| US-025 | CA-041 | Motivo, histórico e valor não negativo. |
| US-026 | CA-057 | Filtros por produto, tipo e data. |
| US-027 | CA-042 | Origem e compensação sem reescrita. |
| US-028 | CA-003, CA-037, CA-038 | Locks, checks e rollback, sem negativo. |
| US-029 | CA-014 | Sugestão desejado menos livre no limiar. |
| US-030 | CA-058 | Comprador opcional, estado DRAFT. |
| US-031 | CA-003, CA-058 | Somente ativos comercializáveis; preço local. |
| US-032 | CA-023, CA-026, CA-028, CA-038, CA-059 | F10/R4/A6 ao salvar 4; não expira. |
| US-033 | CA-008, CA-024, CA-025, CA-045, CA-060, CA-070 | Alterar reserva atomicamente; descartar preservando histórico. |
| US-034 | CA-033, CA-048 | Individual antes do geral; rateio exato. |
| US-035 | CA-010 | Alerta por item/total; nova confirmação se custo mudar. |
| US-036 | CA-009 | Seis modalidades; soma exata. |
| US-037 | CA-005, CA-006, CA-021, CA-027, CA-035, CA-046 | Baixa, reserva, eventos e histórico em um commit. |
| US-038 | CA-054 | Data comercial não futura; sem recálculo. |
| US-039 | CA-007, CA-054 | Filtros, snapshots e detalhes. |
| US-040 | CA-011, CA-040, CA-052, CA-062 | Motivo e único cancelamento. |
| US-041 | CA-012, CA-034, CA-042, CA-051 | Decomposição quantidade/custo; retorno histórico. |
| US-042 | CA-062 | Restituição efetiva ou justificativa antes de concluir. |
| US-043 | CA-031, CA-049, CA-050, CA-052 | Original 130/substituta 150: só 20 novo; diferenças físicas. |
| US-044 | CA-013 | Sessão IN_PROGRESS, produtos selecionados. |
| US-045 | CA-013 | Contagem física com versão. |
| US-046 | CA-030, CA-044 | Reconferir se versão mudou; resolver reserva. |
| US-047 | CA-013, CA-030, CA-044 | Confirmar em transação ou cancelar sem ajustes. |
| US-048 | CA-014, CA-057, CA-064 | Sete indicadores, valor físico atual. |
| US-049 | CA-011, CA-032, CA-043, CA-054 | Dez indicadores, vendas válidas e custos históricos. |
| US-050 | CA-064, CA-075 | Oito gráficos, nove filtros, dois temas. |
| US-051 | CA-067 | Dez relatórios, incluindo inatividade. |
| US-052 | CA-052, CA-054, CA-067 | Oito relatórios, pagamentos/categoria histórica. |
| US-053 | CA-015, CA-069 | Todos filtrados, tipos corretos, proteção fórmulas. |
| US-054 | CA-064 | Atalhos para consulta filtrada. |
| US-055 | CA-022 | Dados pessoais editáveis. |
| US-056 | CA-019, CA-022 | Hash seguro, política de sessão. |
| US-057 | CA-022 | Procedimento local autenticado, sem senha padrão. |
| US-058 |  | Configuração única persistida. |
| US-059 |  | Consulta eventos sem dados sensíveis. |
| US-060 | CA-020 | Estado local/externo e atraso real. |
| US-061 | CA-016, CA-022 | TLS confiável LAN/VPN, app/db privados. |
| US-062 | CA-020 | Backup diário e recuperação de horário perdido. |
| US-063 | CA-020 | SHA-256, 30 dias, cópia externa criptografada. |
| US-064 | CA-020, CA-053 | Restaurar em ambiente isolado e medir RTO. |
| US-065 | CA-016, CA-017 | Acesso iPhone autorizado, LAN sem internet. |
| US-066 | CA-022 | Roles e segredos fora do Git. |
| US-067 | CA-018, CA-020 | Backup prévio, migrations e rollback documentado. |
| US-068 | CA-001–076 | Todos CA aplicáveis executados; falhas tratadas. |
| US-069 | CA-016, CA-017, CA-018 | Medições hardware e segurança real. |
| US-070 | CA-017, CA-055, CA-069, CA-071, CA-073 | Homologação real nos dois dispositivos/temas. |
| US-071 | CA-016, CA-018, CA-020, CA-022 | Gate de produção e acesso seguro. |
| US-072 | CA-001, CA-002 | Estoque inicial real conferido sem dados demo. |
| US-073 |  | Manuais entregues antes do uso real. |

## Ligações por domínio

| Requisitos/decisões | Regras | Histórias |
| --- | --- | --- |
| DN-016–030, 085–089; RF-EST-001–005, 014, 016 | RN-010, 012, 021–027 | US-014–020 |
| DN-021, 023–029; RF-EST-006–013, 015–016 | RN-001–009, 013–020, 028–030 | US-021–029 |
| DN-031–048, 090–094, 097, 100; RF-VEN (exceto 011) | RN-031–050, 070–079 | US-030–039 |
| DN-041–042, 094–098 | RN-007, 024–025, 043–045, 069, 078 | US-040–047 |
| DN-049–063, 099; IND/REL, RF-DAS | RN-051–069 | US-048–054 |
| DN-071–074, 081–082, 101; RF-AUT | RN-049, 079 quando aplicável; RNF segurança | US-007,055–060 |
| DN-064–080, 083, 102–103 | RNF-013–040 | US-001–006,061–073 |
| UX revisada, temas aprovados | CA-055–076 (interface) | US-008–013,050,054 |

Exemplo: DN-090 → RN-071/074/079 → US-032 → CA-023/026/028 → `test_draft_reserves_stock` no módulo de vendas/estoque. Cada PR referencia US e CA/RN relevantes.

## Evidência de testes v0.6.0

| Histórias | Suíte |
| --- | --- |
| US-040–042 | `apps/sales/tests/test_cancellation.py` |
| US-043 | `apps/sales/tests/test_replacement.py` |
| US-044–047 | `apps/inventory/tests/test_inventory.py` |
| UI e browser | `apps/sales/tests/test_ui.py`, `apps/inventory/tests/test_ui.py`, `test_browser.py` |

A matriz detalhada por CA fica em `docs/implementation/evidence/v0.6.0/matriz-local.md`. Testes de v0.1.0 a v0.6.0 estão implementados por módulo.

## Evidência de testes v0.7.0

| Histórias | Suíte |
| --- | --- |
| US-048–050 | `apps/reports/tests/test_reports.py`, `test_browser.py` |
| US-051–052 | `apps/reports/tests/test_reports.py` |
| US-053 | `apps/reports/tests/test_reports.py` |
| US-054 | `apps/reports/tests/test_reports.py`, `test_browser.py` |

A matriz detalhada por CA fica em `docs/implementation/evidence/v0.7.0/matriz-local.md`.
