# Backlog inicial aprovado

10 épicos e 73 histórias/tarefas; todos não iniciados na aplicação real. P0 crítico, P1 obrigatório MVP, P2 acabamento incluído. Dependências numéricas referenciam US-xxx. Critérios por história abaixo, com CA associados no arquivo de rastreabilidade. Refinar subtarefas no GitHub sem renumerar.

## EP-01 — Fundação tecnológica

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-001 | Criar repositório Git privado | P0 | - | Repositório privado, main e documentação inicial; sem segredos. |
| US-002 | Executar aplicação com Docker Compose | P0 | 001 | Quatro serviços definidos; smoke e persistência. |
| US-003 | Configurar Django e PostgreSQL por ambiente | P0 | 002 | Configurações dev/test/prod; conexão PostgreSQL 18. |
| US-004 | Migrations e usuário personalizado inicial | P0 | 003 | AUTH_USER_MODEL antes da primeira migration; banco vazio migra. |
| US-005 | Configurar testes, lint e CI | P0 | 003 | Ruff, pytest, CI e configuração Playwright executáveis. |
| US-006 | Logs, health checks, auditoria básica e idempotência | P0 | 004 | Health/logs sanitizados, operação idempotente básica e auditoria. |

## EP-02 — Identidade e experiência

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-007 | Entrar e sair com segurança | P0 | 004 | Login/logout e 8h de inatividade, sessões simultâneas. |
| US-008 | Visualizar identidade original do salão | P1 | 003 | Logo SVG e tokens aprovados, recursos locais. |
| US-009 | Navegar entre módulos | P0 | 007,008 | Menu acessível, rotas protegidas. |
| US-010 | Alternar tema claro/escuro/automático | P1 | 008,009 | Três opções; automático segue dispositivo. |
| US-011 | Utilizar computador e iPhone | P1 | 009 | Layout responsivo, sem scroll global. |
| US-012 | Receber mensagens claras de sucesso, atenção e erro | P1 | 009 | Feedback acessível e erro contextual. |
| US-013 | Preservar preferências visuais | P2 | 010 | Tema, densidade e menu persistidos no perfil. |

## EP-03 — Catálogo

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-014 | Gerenciar categorias | P0 | 009 | Nome único sem caixa; proteger vínculos. |
| US-015 | Gerenciar fornecedores | P0 | 009 | Nome e contato; proteger compras históricas. |
| US-016 | Cadastrar produtos com SKU automático | P0 | 014,015 | SKU único/imutável, saldo 1:1. |
| US-017 | Editar produtos, preços e limites | P0 | 016 | Validar mínimo/desejado e preço comercializável. |
| US-018 | Pesquisar e filtrar produtos | P1 | 016 | Busca por SKU/nome/marca/categoria. |
| US-019 | Consultar detalhes e histórico de produto | P1 | 016,023 | Saldos e movimentos históricos. |
| US-020 | Inativar, reativar ou excluir produto elegível | P1 | 016,028 | Reservas resolvidas e vínculos protegidos. |

## EP-04 — Gestão de estoque

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-021 | Consultar físico, reservado e disponível | P0 | 016 | F/R/A e valor físico coerentes. |
| US-022 | Registrar saldo inicial | P0 | 016,023 | Movimento inicial em transação. |
| US-023 | Registrar compras individuais/agrupadas e custo médio | P0 | 016,006 | 20 un. após 10×20 + 10×30, média 25. |
| US-024 | Registrar consumo, perda, avaria, brinde e demais saídas | P0 | 023 | Saídas só do livre, sem receita. |
| US-025 | Ajustar quantidade e custo com justificativa | P0 | 023 | Motivo, histórico e valor não negativo. |
| US-026 | Consultar movimentações | P1 | 023,024 | Filtros por produto, tipo e data. |
| US-027 | Corrigir por estorno ou compensação | P0 | 025,026 | Origem e compensação sem reescrita. |
| US-028 | Proteger saldo contra operações inválidas/concorrentes | P0 | 021,023 | Locks, checks e rollback, sem negativo. |
| US-029 | Consultar alertas e sugestões de reposição | P1 | 021,017,032 | Sugestão desejado menos livre no limiar. |

## EP-05 — Gestão de vendas

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-030 | Iniciar venda com comprador opcional | P0 | 016,028 | Comprador opcional, estado DRAFT. |
| US-031 | Selecionar produtos, alterar quantidades/preços | P0 | 030 | Somente ativos comercializáveis; preço local. |
| US-032 | Salvar rascunhos com reserva persistente | P0 | 031,028 | F10/R4/A6 ao salvar 4; não expira. |
| US-033 | Retomar, editar ou descartar rascunhos | P0 | 032 | Alterar reserva atomicamente; descartar preservando histórico. |
| US-034 | Aplicar descontos individuais e gerais | P0 | 031 | Individual antes do geral; rateio exato. |
| US-035 | Alertar abaixo do custo | P1 | 034,023 | Alerta por item/total; nova confirmação se custo mudar. |
| US-036 | Registrar pagamentos simples/combinados | P0 | 034 | Seis modalidades; soma exata. |
| US-037 | Finalizar venda com baixa automática | P0 | 032,035,036 | Baixa, reserva, eventos e histórico em um commit. |
| US-038 | Registrar data comercial anterior | P1 | 037 | Data comercial não futura; sem recálculo. |
| US-039 | Consultar histórico e detalhes da venda | P1 | 037 | Filtros, snapshots e detalhes. |

## EP-06 — Operações avançadas

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-040 | Cancelar venda preservando histórico | P0 | 037 | Motivo e único cancelamento. |
| US-041 | Registrar devoluções e perdas do cancelamento | P0 | 040,027 | Decomposição quantidade/custo; retorno histórico. |
| US-042 | Registrar reembolso realizado ou justificar ausência | P0 | 040,036 | Restituição efetiva ou justificativa antes de concluir. |
| US-043 | Realizar troca vinculada sem duplicidade | P0 | 041,042 | Original 130/substituta 150: só 20 novo; diferenças físicas. |
| US-044 | Iniciar inventário completo/selecionado | P1 | 023 | Sessão IN_PROGRESS, produtos selecionados. |
| US-045 | Registrar contagens e divergências | P1 | 044 | Contagem física com versão. |
| US-046 | Alertar contagens desatualizadas e conflitos de reserva | P0 | 045,032 | Reconferir se versão mudou; resolver reserva. |
| US-047 | Confirmar inventário e consultar histórico | P0 | 046,025 | Confirmar em transação ou cancelar sem ajustes. |

## EP-07 — Inteligência gerencial

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-048 | Visualizar sete indicadores de estoque | P1 | 021,029 | Sete indicadores, valor físico atual. |
| US-049 | Visualizar dez indicadores comerciais | P1 | 037,043 | Dez indicadores, vendas válidas e custos históricos. |
| US-050 | Consultar oito gráficos e nove filtros | P1 | 048,049 | Oito gráficos, nove filtros, dois temas. |
| US-051 | Consultar dez relatórios de estoque | P1 | 047,027,029 | Dez relatórios, incluindo inatividade. |
| US-052 | Consultar oito relatórios comerciais | P1 | 043,049 | Oito relatórios, pagamentos/categoria histórica. |
| US-053 | Exportar CSV e XLSX filtrados | P1 | 051,052 | Todos filtrados, tipos corretos, proteção fórmulas. |
| US-054 | Acessar detalhes a partir dos indicadores | P2 | 050,051,052 | Atalhos para consulta filtrada. |

## EP-08 — Administração

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-055 | Editar perfil | P1 | 007 | Dados pessoais editáveis. |
| US-056 | Alterar senha | P0 | 007 | Hash seguro, política de sessão. |
| US-057 | Recuperar acesso administrativamente | P0 | 007 | Procedimento local autenticado, sem senha padrão. |
| US-058 | Editar estabelecimento | P1 | 009 | Configuração única persistida. |
| US-059 | Consultar auditoria | P1 | 006 | Consulta eventos sem dados sensíveis. |
| US-060 | Consultar situação dos backups | P1 | 062 | Estado local/externo e atraso real. |

## EP-09 — Segurança operacional

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-061 | Configurar HTTPS e redes privadas Docker | P0 | 002,003 | TLS confiável LAN/VPN, app/db privados. |
| US-062 | Executar backups automáticos diários | P0 | 003 | Backup diário e recuperação de horário perdido. |
| US-063 | Verificar integridade, retenção e cópias externas | P0 | 062 | SHA-256, 30 dias, cópia externa criptografada. |
| US-064 | Restaurar backups por procedimento documentado | P0 | 063 | Restaurar em ambiente isolado e medir RTO. |
| US-065 | Configurar WireGuard privado | P0 | 061 | Acesso iPhone autorizado, LAN sem internet. |
| US-066 | Proteger credenciais, privilégios e logs | P0 | 003,007 | Roles e segredos fora do Git. |
| US-067 | Atualizar e recuperar de forma controlada | P0 | 064,066 | Backup prévio, migrations e rollback documentado. |

## EP-10 — Homologação e implantação

| ID | História/tarefa | Prioridade | Dependências | Aceitação mínima |
| --- | --- | --- | --- | --- |
| US-068 | Validar todos critérios de aceitação | P0 | Funcionalidades MVP | Todos CA aplicáveis executados; falhas tratadas. |
| US-069 | Validar segurança/desempenho no hardware real | P0 | 068 | Medições hardware e segurança real. |
| US-070 | Homologar computador/iPhone com proprietária | P0 | 068 | Homologação real nos dois dispositivos/temas. |
| US-071 | Implantar produção | P0 | 064,065,069,070 | Gate de produção e acesso seguro. |
| US-072 | Registrar estoque inicial real | P0 | 071 | Estoque inicial real conferido sem dados demo. |
| US-073 | Disponibilizar manuais de operação e manutenção | P1 | Antes da homologação/produção | Manuais entregues antes do uso real. |


Histórias operacionais: como proprietária, quero executar a funcionalidade para gerir meu negócio; tarefas de fundação/segurança/deploy pertencem ao responsável técnico/desenvolvedor. US-020 depende também da implementação de reservas para a inativação final; US-028 começa junto de US-023. Prioridade não retira escopo. US-073 deve ser preparado antes da homologação, ainda que publicado na v1.0.0. O estado de execução será mantido em GitHub Issues/Projects, não duplicado neste arquivo.
