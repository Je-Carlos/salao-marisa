# Plano de implementação aprovado

Kanban, fatias verticais, GitHub Flow, Conventional Commits, GitHub Actions. 10 épicos, 73 histórias, 76 CA. Cada incremento entrega banco + serviço + interface + testes + documentação aplicáveis. Sem cronograma arbitrário antes de medir capacidade. P0/P1/P2 determinam sequência, não cortes.

| Marco | Escopo | Gate |
| --- | --- | --- |
| v0.1.0 | US-001–006 | Ambiente reproduzível, migrations, CI, persistência |
| v0.2.0 | US-007–013 | Autenticação, logo, temas e navegação |
| v0.3.0 | US-014–018 | Catálogo persistido |
| v0.4.0 | US-019,021–028 | Estoque, custeio, ajustes e histórico |
| v0.5.0 | US-020,029–039 | Vendas, reservas, alertas, inativação |
| v0.6.0 | US-040–047 | Cancelamentos, trocas e inventários |
| v0.7.0 | US-048–054 | Dashboard, relatórios e exportações |
| v0.8.0 | US-055–067 | Administração, segurança, backup e VPN |
| v0.9.0 | US-068–070, preparação US-073 | Homologação e recuperação real |
| v1.0.0 | US-071–073 | Deploy, estoque real e manuais |

Segurança, auditoria, backup e documentação iniciam cedo; v0.8 consolida operação. Não operar comercialmente antes de validar cancelamentos, backups, recuperação e homologação. A dependência US-029 de reservas justifica conclusão em v0.5. US-028 (integridade) começa junto de US-023. Dentro de uma versão seguir dependências, não ordem numérica.

## Inicialização v0.1.0 — ordem de execução

1. US-001: criar repositório privado `salao-marisa`, branch main, importar este pacote após revisão, decidir licença/acessos. Não commitar credenciais. Criar milestones e issues com IDs estáveis, labels e links; proteger main conforme recursos do plano GitHub. Commit documental separado.
2. US-002/003: criar base Python 3.13/Django 5.2 LTS, dependências fixadas, `.env.example` sem segredos, settings base/dev/test/prod, manage.py, Dockerfile, compose.yaml e compose.dev.yaml. App Gunicorn, db PostgreSQL 18, proxy Caddy, backup. Configurar volumes, redes, health checks, segredos e roles. Implementar startup de dev reproduzível; não publicar db/app. Confirmar layout de volume da imagem PostgreSQL 18 na implementação; não reutilizar caminho de versões antigas sem verificar. WireGuard/backup externo completos aguardam rede/destino; em dev usar dados fictícios e sinalizar limitações.
3. US-004: `AUTH_USER_MODEL` antes da primeira migration; usuário customizado e comando seguro de bootstrap (sem senha padrão); executar migrations no PostgreSQL vazio com role migrator, app com menor privilégio. Não criar todas as 21 entidades antecipadamente: começar pelas necessárias à fundação, acrescentar por domínio.
4. US-005: pyproject.toml para Ruff/Pytest, pytest-django, Playwright, workflow GitHub Actions com PostgreSQL real, checks/migrations/testes/build. Fixar versões e revisar licenças, dependências e compatibilidade. Pipeline não faz deploy automático.
5. US-006: endpoints health sem dados sensíveis, logs sanitizados/rotacionados, estruturas mínimas de auditoria/idempotência e testes de rollback/reenvio. Implementar detalhes de negócio quando histórias exigirem. Backup e TLS em dev devem ter smoke tests; não simular que cópias externas foram feitas.
6. Validar fresh install, migrations e conexão, recriação sem perda, lint/testes, isolamento de portas, configuração por ambiente. Atualizar README/CHANGELOG e evidências. Só marcar v0.1.0/tag após gate real; então iniciar v0.2.0.

### Comandos de referência (ainda não executáveis com este ZIP)

Após os arquivos serem criados e segredos configurados, adaptar ao Compose definitivo:

```bash
docker compose config
docker compose up -d --build
docker compose ps
# migrations com credencial/serviço administrativo, a definir
# executar manage.py migrate usando o procedimento documentado
ruff check .
ruff format --check .
python manage.py check
python manage.py makemigrations --check --dry-run
pytest
```

Em CI usar ambiente test com PostgreSQL; executar Django check --deploy no perfil produção, tratar avisos aplicáveis. Não usar `down -v` em produção. `docker compose config` pode exibir valores sensíveis; não publicar sua saída sem sanitização.

## Gestão e versionamento

Kanban: Backlog → Pronto → Em desenvolvimento → Em revisão → Em homologação → Concluído. Bloqueado via label. GitHub Issues/Projects como estado oficial; milestones por versões. Labels: feature, bug, refactor, documentation, test; P0-critical, P1-high, P2-normal; catalog, inventory, sales, accounts, reports, frontend, backend, database, infrastructure, security, accessibility, performance, blocked, needs-review, technical-debt. Branch main estável; feature/us-032-stock-reservation, fix/..., docs/..., refactor/...; PR com testes e critérios; tags SemVer. Commits `feat(inventory): implement weighted average cost`. Código/identificadores inglês, negócio/interface/documentos pt-BR. Documentação versionada junto do código.

## DoR e DoD

DoR: história compreendida; requisitos identificados; critérios definidos; dependências disponíveis; regras esclarecidas; impacto dados/interface avaliado.

DoD: código conforme arquitetura; migrations quando necessárias; validação/autorização backend; transações/restrições; unitários e integração aprovados; UI, temas, responsividade/acessibilidade aplicáveis; documentação atualizada; Ruff/CI aprovados; revisão e integração Git. N/A justificado. Cobertura não substitui cenários críticos.

## Estrutura alvo

```text
apps/{accounts,catalog,inventory,sales,dashboard,reports,settings,audit,operations,core}/
config/settings/{base,development,testing,production}.py
config/{urls,wsgi}.py
templates/{layouts,components,errors}/
static/{css,js,fonts,images,vendor}/
infrastructure/{caddy,postgres,backup,wireguard}/
scripts/
tests/{integration,e2e}/
docs/{adr,diagrams,prototypes,manuals}/
.github/{ISSUE_TEMPLATE,workflows}/
.env.example  .gitignore  .dockerignore
Dockerfile  compose.yaml  compose.dev.yaml
pyproject.toml  requirements.lock  manage.py
AGENTS.md  CONTRIBUTING.md  CHANGELOG.md  README.md
```

Criar estruturas conforme necessidade. Este pacote contém apenas documentação/recursos e templates de contribuição, não a fundação implementada.
