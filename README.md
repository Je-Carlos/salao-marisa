# Salão Marisa

Aplicação web self-hosted para gestão de estoque e comercialização de produtos de um salão de beleza. Baseline funcional 1.0, arquitetura e modelagem aprovadas; identidade visual revisada e planejamento aprovado em 24/11/2026 (America/Sao_Paulo).

**Estado:** v0.4.0 aprovada por Jean em 06/12/2026, integrada na main pelo merge `63b7293` e identificada pela tag `v0.4.0`; sem deploy de produção. Inclui gestão de estoque, compras, saldo inicial opcional, saídas, ajustes e correções auditáveis. Contrato em [inventory](apps/inventory/README.md); evidências em `docs/implementation/evidence/v0.4.0/`.

**Candidata v0.5.0:** vendas e reservas na branch `feature/v0.5.0-vendas`, sem aceite humano, merge ou tag. Inclui rascunhos com reserva persistente, descontos, pagamentos, finalização atômica, alertas de reposição e ciclo de vida de produto. Contrato em [sales](apps/sales/README.md); evidências em `docs/implementation/evidence/v0.5.0/`. Não confundir candidata com release aprovada.

## Executar em desenvolvimento

Requisitos: Docker Engine com acesso autorizado e Docker Compose v2. Copie `.env.example` para `.env`, gere senhas distintas e carregue as variáveis sem expô-las. Siga [infraestrutura](infrastructure/README.md) para build, migrations, usuário inicial, HTTPS e backups.

```sh
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
DJANGO_SETTINGS_MODULE=config.settings.testing uv run python manage.py check
# Integração exige PostgreSQL 18 real configurado nas variáveis POSTGRES_*:
uv run pytest -m "not e2e" --cov --cov-fail-under=80
uv run playwright install chromium firefox webkit
uv run pytest -m e2e --browser chromium --browser firefox --browser webkit
```

Não usar comercialmente: vendas, reservas reais, relatórios e homologação operacional ainda pertencem aos próximos incrementos. Na candidata v0.4.0, saldo inicial opcional no catálogo passa pelo serviço de estoque e gera histórico; o padrão continua zero.

## Navegação

| Documento | Conteúdo |
| --- | --- |
| [Visão](docs/01-visao-do-projeto.md) | Contexto, objetivos e decisões DN |
| [Escopo](docs/02-escopo.md) | MVP e exclusões |
| [Requisitos funcionais](docs/03-requisitos-funcionais.md) | RF, indicadores e relatórios |
| [Requisitos não funcionais](docs/04-requisitos-nao-funcionais.md) | Qualidade e operação |
| [Regras de negócio](docs/05-regras-de-negocio.md) | RN, cálculos e invariantes |
| [Aceitação](docs/06-criterios-de-aceitacao.md) | CA-001–076 |
| [Arquitetura](docs/07-arquitetura.md) | Stack, módulos e implantação |
| [Dados](docs/08-modelagem-de-dados.md) | 21 entidades e integridade |
| [UX/UI](docs/09-ux-ui.md) | Identidade, temas, telas e fluxos |
| [Backlog](docs/10-backlog.md) | 10 épicos, 73 histórias/tarefas |
| [Implementação](docs/11-plano-de-implementacao.md) | Releases e inicialização v0.1.0 |
| [Testes](docs/12-estrategia-de-testes.md) | Estratégia e qualidade |
| [Segurança](docs/13-seguranca.md) | Controles e privilégios |
| [Deploy](docs/14-deploy.md) | Plano Windows/Linux |
| [Backup](docs/15-backup-recuperacao.md) | RPO, RTO e procedimentos |
| [Rastreabilidade](docs/16-rastreabilidade.md) | Requisitos → histórias → testes |
| [Pendências](docs/17-pendencias-e-revisoes.md) | Decisões em aberto e correções |
| [ADRs](docs/adr/README.md) | Decisões arquiteturais |
| [Protótipos](docs/prototypes/README.md) | HTML e prévias |
| [Handoff para o Codex](docs/implementation/README.md) | Plano mestre, roteiros, prompts e modelos de validação |

## Como integrar

Extraia o ZIP em uma pasta de trabalho ou copie seu conteúdo para a raiz de um repositório privado já criado, preservando arquivos existentes. Revise o diff antes de commitar. Leia AGENTS.md e [Handoff para o Codex](docs/implementation/README.md). ChatGPT planeja/revisa; Codex implementa/testa/implanta sob autorização do usuário. Os comandos de execução dependem da criação e validação do ambiente na primeira entrega.

## Fonte e precedência

Documentação consolidada a partir dos questionários e validações deste projeto. As decisões mais recentes prevalecem sobre propostas anteriores: WireGuard (não Tailscale), reservas persistentes, identidade preta/branca/dourada e dois temas com opção automática. Detalhes inferidos ou lacunas técnicas estão registrados como propostas/pendências, não como novas aprovações. Models/migrations, depois de implementados, serão a fonte física; alterações de escopo exigem decisão registrada.
