# v0.2.0 — Autenticação e base visual

Escopo: US-007–013. Aceite humano conjunto recebido de Jean em 2026-11-26T20:36:48-03:00: “aprovado”. Entregas v0.1–v0.3 aprovadas para integração na main e identificação conjunta pela tag v0.3.0. Não houve deploy de produção.

## Evidências conjuntas

- PostgreSQL 18.7 local: 57 testes não-E2E passaram, cobertura total 92,90%; serviços catalog/inventory/audit 100%, core 92%. Comando final: pytest -m "not e2e" --cov --cov-fail-under=80; 57 PASS em 8,92s.
- Django check e produção check --deploy --fail-level WARNING: PASS. Migrations aplicadas em banco vazio pelo migrator no Compose.
- Ruff lint e formatação: PASS.
- Gate completo pre-commit: 18 testes em 1,367s total, incluindo startup.
- Chromium local: sete cenários E2E PASS, seis resoluções e fluxo catálogo. Matriz completa na CI: 21 cenários Chromium/Firefox/WebKit passaram. Safari físico permanece na v0.9.
- Compose local: HTTPS com CA confiável, app sem DDL, backup sem escrita, recriação persistente e dump/restore isolado PASS. Senhas administrativas ausentes no ambiente runtime.
- Evals locais Codex gpt-6.2-astra: calibração, casos por domínio e snapshots de código, todos aprovados. Resultados sanitizados em ../v0.3.0/eval-results.json. Avaliação estática não substitui testes.
- Timer de usuário marisa-evals.timer ativado para 02h America/Sao_Paulo; execução depende da sessão/gerenciador do usuário e acesso Codex, Persistent=true.

## Limites

Cópia externa, VPN, firewall do host, hardware definitivo e homologação física não foram comprovados e pertencem aos gates futuros. Não há operações de venda/estoque ou relatórios implementados. Seus CA permanecem NOT_RUN. Backups/restore usaram somente dados fictícios. Conta inicial é criada pelo comando interativo bootstrap_owner marisa, sem senha padrão.

## Reinício

Após alterações: executar ./scripts/migrate.sh com variáveis administrativas carregadas, depois docker compose up -d --build app proxy backup. Não apagar volumes. Instruções completas em infrastructure/README.md.

CI da implementação: https://github.com/Je-Carlos/salao-marisa/actions/runs/45910601766 — PASS completo, incluindo PostgreSQL, cobertura crítica, três navegadores, build, checkdeploy e Compose. Código validado: 9e35d46b365503c415a5cb5cf5139fa0a8c8f4e1.
