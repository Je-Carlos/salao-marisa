# Estratégia de testes e qualidade

Pirâmide: unitários Pytest (Decimal, descontos, custos), integração pytest-django com PostgreSQL 18 real (constraints, migrations, serviços), concorrência com conexões independentes, E2E Playwright. Ruff para lint/formatação. Meta aprovada no planejamento: 80% código de negócio e 90% serviços críticos; definir métrica/exclusões e não substituir cobertura de cenários. CI: dependências fixadas, Ruff, Django check, makemigrations --check --dry-run, pytest, E2E aplicáveis, build Docker, migration banco vazio. Sem deploy automático. Testar também upgrade e rollback de falhas.

| Área | Testes obrigatórios |
| --- | --- |
| Catálogo | SKU único/imutável, mínimo/desejado, campos, comercialização e exclusão/inativação |
| Estoque | Compra agrupada falha integralmente, saída acima livre, custo médio, última unidade, retorno histórico, ajustes/estornos, reconciliação F/R/V |
| Reservas | Persistência, sem expiração, alteração, descarte, disputa de última unidade |
| Vendas | Pagamentos exatos, seis modalidades, total zero, alerta abaixo do custo, desconto rateado com resíduos, preço/categoria histórica, data retroativa |
| Trocas | Retidos/devolvidos/perdidos, sucessivas, complementos/reembolsos por modalidade, conservação de custo/quantidade e não duplicidade, data da troca |
| Inventário | Contagem/versionamento, conflito de reserva, reconferência, cancelamento sem ajustes |
| Relatórios | Filtros, limites de datas, ausência de dados, cancelamentos retroativos, sem duplicação por joins, exportações tipos/filtros/fórmulas |
| Auth | Não autenticado, autorização, CSRF, hash, rate limit, inatividade de 8h, sessões simultâneas, reset administrativo |
| UI | Claro/escuro/automático, persistência, teclado, foco, contraste, formulários, gráficos e logo, estados HTMX |
| Infra | HTTPS confiável, firewall, ausência de internet, restart, backup/restore real, retenção, cópia externa e RTO |

Concorrência: reserva vs reserva; edição vs edição; conclusão vs conclusão; consumo vs reserva; inventário vs saída; cancelamento vs cancelamento; inativação vs reserva. Usar transações reais e conexões independentes, barreiras sincronizadas e timeouts; SQLite não substitui PostgreSQL. Verificar invariantes após commit e rollback. Reenvio mesma chave retorna resultado, payload divergente rejeitado, nova chave não duplica conclusão.

Playwright Chromium/Firefox/WebKit em 375×812, 390×844, 430×932, 768×1024, 1366×768, 1920×1080; Safari iPhone físico obrigatório para homologar, incluindo VPN/TLS, downloads, sessão, temas. Acessibilidade manual e automatizada: WCAG 2.2 AA como objetivo, sem alegar certificação. Sem internet com LAN ativa. Medir desempenho no hardware real; metas ainda não aprovadas.

## Exigências adicionais do AGENTS.md

Confirmadas por Jean em 26/11/2026: executar toda a estratégia acima e também os testes e evals exigidos pelo AGENTS.md. Essas exigências são cumulativas.

- Gate determinístico local, gratuito e inferior a dois segundos, executado por hook de pre-commit. Integração PostgreSQL, concorrência, E2E e build continuam em suas próprias etapas obrigatórias; não precisam caber nesse gate rápido.
- Cada feature ou correção inclui testes e evals no mesmo commit; correções incluem regressão que reproduza a falha e avaliação que verifique sua generalização.
- Evals periódicos com critério de aprovação explícito, antes da entrega e à noite. Chamadas LLM passam exclusivamente pelo Claude Code local, salvo autorização explícita para API; registrar modelo, casos, resultado e limiar.
- Suites organizadas por módulo do monólito, com integração para operações entre domínios. Os evals não substituem testes determinísticos de valores, constraints ou concorrência.
- Na fundação, implementar o gate/hook e concretizar o harness de evals, seus limiares e execução periódica. Ausência do Claude Code ou de outro requisito de execução deve ser registrada como bloqueio, nunca como PASS.

Esta confirmação define obrigações para a implementação; não comprova execução de testes ou evals neste pacote documental.

## Evidência de conclusão

Cada US referencia CA/RN, teste automatizado e resultado/ambiente, PR e evidência de homologação quando aplicável. CA-001–076 em 06; matriz em 16. Registro de execução: data, commit, ambiente, versão, resultado PASS/FAIL/N/A justificado, defeito e reteste. Nenhum teste da aplicação real executado ainda.
