# Salão Marisa

Aplicação web self-hosted para gestão de estoque e comercialização de produtos de um salão de beleza. Baseline funcional 1.0, arquitetura e modelagem aprovadas; identidade visual revisada e planejamento aprovado em 24/11/2026 (America/Sao_Paulo).

**Estado deste pacote:** documentação de pré-implementação. Não contém aplicação Django, migrations executáveis, Dockerfile ou ambiente operacional. Protótipos HTML usam dados fictícios. Nenhuma release de software foi publicada.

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
