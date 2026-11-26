# AGENTS.md — Salão Marisa

## Missão e escopo de atuação

O Codex executa implementação, testes, correções e deploy autorizado; o ChatGPT neste projeto especifica e revisa; o usuário aprova decisões, gates e ações sensíveis. Trabalhe apenas na US/entrega explicitamente solicitada. Não avance para outro marco automaticamente. Este pacote é documentação, não software implementado.

## Antes de editar

Leia README.md, docs/02-escopo.md, docs/05-regras-de-negocio.md, docs/10-backlog.md, docs/11-plano-de-implementacao.md, docs/17-pendencias-e-revisoes.md e docs/implementation/plano-mestre.md; selecione o roteiro da entrega em docs/implementation/README.md. Consulte RF/RNF, ADRs, modelagem, UX, CA e rastreabilidade pertinentes. Verifique branch, commit, diff e instruções locais. Preserve alterações existentes; não sobrescreva trabalho alheio. Identifique US, dependências, DoR e pendências. Se conflito/ambiguidade alterar regra ou escopo, registre proposta em modelo de decisão, solicite aprovação da parte afetada e prossiga apenas em tarefas independentes. Decisões mais recentes explicitamente aprovadas prevalecem; roteiros não substituem baseline.

## Stack e arquitetura

Python 3.13, Django 5.2 LTS, Templates/HTMX/JS nativo, Bootstrap 5.3, PostgreSQL 18/Psycopg, Docker Compose (proxy/app/db/backup), Gunicorn, Caddy, WireGuard. Pytest/pytest-django, Playwright, Ruff. Chart.js, OpenPyXL, CSV nativo. Monólito modular, serviços explícitos, ORM/migrations fonte física. Não introduzir microsserviços, SPA independente, Redis ou abstrações sem necessidade. Fixar versões após verificar compatibilidade; não antecipar todos os módulos. Código/identificadores em inglês; UI e documentação pt-BR.

## Invariantes obrigatórios

- Físico >= reservado >= 0; livre = físico - reservado; reserva persistente sem expiração, sem movimento físico/receita/CMV. Somatório de reservas ativas deve corresponder ao saldo reservado.
- Custo médio móvel derivado de valor total; Decimal/NUMERIC, seis casas internas e duas comerciais; última unidade zera valor. Preservar custos, preços e categorias históricos; rateios conservam totais. Não usar float para dinheiro.
- Não editar/excluir movimentos ou vendas concluídas diretamente. Ajustes/estornos/cancelamentos e troca vinculada, sem duplicar baixas ou recebimentos. Sem venda zero/fiado. Reembolso efetivo ou justificativa formal.
- Transações atômicas, locks em ordem consistente, versionamento e idempotência. Revalidar sob lock, proteger FKs e constraints; testar concorrência em PG18 real. Não usar signals para efeitos críticos nem admin Django como atalho para alterar saldos.

## UI e segurança

Logo original, preto/branco/dourado, temas claro/escuro/automático, preferência persistente, PC/iPhone, fontes/assets locais. WCAG 2.2 AA como objetivo, não certificação. Protótipo é referência visual, não fonte dos cálculos. Sessões 8h inatividade, múltiplas, Argon2id, HTTPS e VPN WireGuard. Validar autorização no servidor, nunca expor DB/app diretamente. Roles separadas, menor privilégio, sem segredos/dados reais em Git, logs ou testes. Backup diário/30 dias, externo criptografado e restore real antes de produção.

## Execução e evidência

Fatias verticais mínimas; implementar migrations e testes aplicáveis. Executar Ruff, Django checks, makemigrations --check, pytest e E2E, build e regressões conforme roteiro. Verificar PostgreSQL real, nunca substituir concorrência por SQLite. Registrar comando, ambiente, commit e resultado PASS/FAIL/BLOCKED/NOT_RUN/N/A justificado. Não alegar execução, acesso, CI ou deploy inexistentes. Atualizar docs e rastreabilidade; preencher relatório, checklist e continuidade usando docs/implementation/templates/. Guardar apenas evidência sanitizada em evidence/<versao>/ quando existir ou linkar PR/CI. DoD inclui revisão humana. Main estável, GitHub Flow e Conventional Commits; GitHub Issues/Projects são referência de estado. Não fazer push, merge/tag, ações remotas ou produção sem autorização compatível; não criar tags de release antes do gate. Se ferramenta/credencial/hardware faltar, registrar bloqueio e comandos pendentes.

## Limites operacionais

Não executar operações destrutivas, reset, down -v ou sobrescrita de dados sem autorização específica. Deploy somente após gate v0.9, autorização explícita, backup externo e restore verificados, rollback revisado e host identificado. Importação de dados reais exige autorização e conferência. Se falhar, preservar estado e comunicar. Em nova sessão, confrontar checkpoint com Git; não presumir que conversa anterior ou contexto está disponível.
