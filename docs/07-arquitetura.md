# Arquitetura aprovada

Monólito modular, uma aplicação de negócio e um banco; chamadas internas por domínio, processamento síncrono predominante, sem API pública inicial. Camadas pragmáticas: views/formulários/templates → serviços explícitos → ORM/queries. Sem microsserviços, Redis, Celery, Kubernetes, mensageria ou banco analítico antecipados.

| Componente | Escolha |
| --- | --- |
| Linguagem/backend | Python 3.13, Django 5.2 LTS |
| Frontend | Templates, HTMX 2.x, JavaScript nativo |
| UI | Bootstrap 5.3, Lucide, CSS próprio, recursos locais |
| Gráficos e exportação | Chart.js 4.x, csv padrão, OpenPyXL 3.1.x |
| Persistência | PostgreSQL 18, Psycopg 3.x, Django ORM/Migrations |
| Autenticação | Django Authentication, AbstractUser customizado, Argon2id, sessões no PostgreSQL |
| Execução | Gunicorn, Caddy, Docker Compose v2, containers Linux |
| VPN | WireGuard no hospedeiro (não Tailscale) |
| Testes | Pytest, pytest-django, Playwright, Ruff |
| Git | GitHub privado, Actions, GitHub Flow |
| Backup | pg_dump formato customizado, pg_restore, SHA-256 |

Versões patch e dependências transitivas a fixar e testar na fundação; esta documentação não comprova compatibilidade executada.

```mermaid
flowchart TD
 LAN[Rede local] --> FW[Firewall hospedeiro]
 VPN[WireGuard] --> FW
 FW --> P[Caddy proxy HTTPS]
 P --> A[Django + Gunicorn app]
 A --> DB[(PostgreSQL 18 db)]
 B[backup] --> DB
 DB --> V[Volume persistente]
 B --> L[Cópia local]
 L --> E[Destino externo pendente]
```

Quatro serviços: proxy, app, db e backup. frontend_network liga proxy/app; backend_network liga app/db/backup. Só proxy publica portas web restritas à LAN/VPN; Gunicorn 8000 e PostgreSQL 5432 internos. Firewall e WireGuard no host; UDP VPN acessível conforme rede. Sem dependência externa em execução local. Caddy pode usar CA interna, persistida e protegida; instalar raiz confiável no iPhone/computador. Configurar DNS/endereço local independente da internet. Validar firewall real em Windows/Linux e Docker, sem presumir isolamento apenas pela configuração de rede. Backup externo pode precisar de saída de rede controlada.

## Módulos

| App | Responsabilidade |
| --- | --- |
| accounts | Identidade, perfil, sessões |
| catalog | Produtos, categorias, fornecedores |
| inventory | Saldos, movimentos, compras, reservas, inventários |
| sales | Vendas, descontos, pagamentos, cancelamentos/trocas |
| dashboard | Indicadores e página inicial |
| reports | Consultas e exportações |
| settings | Estabelecimento e preferências (evitar conflito de nomes no Python) |
| audit | Rastreabilidade |
| operations | Saúde e estado de backup |
| core | Recursos realmente compartilhados, idempotência |

Serviços de vendas chamam serviços de estoque, não alteram saldos diretamente. Críticos sem signals ocultos. `models.py` ou pacote models, `services.py`, `selectors.py` quando necessário, forms/views/urls/templates/tests/migrations. Não criar abstrações vazias. Dashboard e relatórios consultam dados operacionais, sem tabelas agregadas inicialmente. Monorepo; ADRs registram decisões e alternativas.

## Alternativas consideradas

Laravel/Livewire era alternativa integrada próxima; NestJS+React e Next.js oferecem mais flexibilidade de frontend, mas introduzem decisões/contratos não necessários neste MVP. Django integrado selecionado por ORM, auth, formulários, transações e produtividade. Bootstrap compilado local evita pipeline frontend obrigatório; HTMX para HTML parcial e JS pontual. WireGuard escolhido explicitamente, apesar de exigir endpoint alcançável; CGNAT é pendência real. Avaliação qualitativa, sem benchmark.
