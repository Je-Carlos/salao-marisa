# Requisitos não funcionais

Os identificadores RNF-013–040 foram explicitados durante o levantamento. RNF-001–012 não têm enunciado recuperável nesta consolidação; não serão renumerados nem preenchidos artificialmente. Requisitos de qualidade aprovados aparecem também por categoria abaixo.

| Área | Requisito |
| --- | --- |
| Usabilidade | Português brasileiro, BRL, formulários claros, busca e feedback, computador e Safari/iPhone, claro/escuro/automático |
| Acessibilidade | Objetivo WCAG 2.2 AA, teclado, foco, contraste, sem depender apenas de cores |
| Integridade | Quantidades inteiras, Decimal/NUMERIC, ACID, bloqueios, restrições e idempotência |
| Manutenção | Monólito modular, documentação, Git, migrations, testes, dependências fixadas |
| Segurança | Autorização no backend, sessão por inatividade, HTTPS, VPN privada, menor privilégio, auditoria |
| Disponibilidade | Durante funcionamento do servidor, LAN sem internet, sem promessa 24/7 |
| Desempenho | Consultas eficientes, paginação, dimensionar e medir no hardware real; sem metas numéricas aprovadas |

| ID | Requisito |
| --- | --- |
| RNF-013 | Inicialização automática após reboot, condicionada ao hospedeiro. |
| RNF-014 | Operação local sem internet com LAN funcional. |
| RNF-015 | Acesso remoto seguro. |
| RNF-016 | Não expor banco publicamente. |
| RNF-017 | Backup periódico automatizado (diário). |
| RNF-018 | Cópia fora do computador. |
| RNF-019 | Persistência após substituição de containers. |
| RNF-020 | Restauração documentada e testada. |
| RNF-021 | Baixo consumo de recursos. |
| RNF-022 | pt-BR, America/Sao_Paulo. |
| RNF-023 | BRL. |
| RNF-024 | HTTPS local e remoto (aprovado na validação final). |
| RNF-025 | Hash seguro de senha. |
| RNF-026 | Limitação de tentativas de autenticação. |
| RNF-027 | Proteção de cookies e sessões. |
| RNF-028 | Segredos fora do Git. |
| RNF-029 | Banco acessível somente a serviços autorizados. |
| RNF-030 | Health checks de containers. |
| RNF-031 | Rotação de logs. |
| RNF-032 | Backup consistente e automatizado do PostgreSQL. |
| RNF-033 | Criptografia de backups externos. |
| RNF-034 | Testes periódicos de restauração. |
| RNF-035 | Migrations versionadas e reproduzíveis. |
| RNF-036 | Backup antes de atualizações relevantes. |
| RNF-037 | Procedimentos documentados de atualização e recuperação. |
| RNF-038 | Recursos de interface locais, sem CDN. |
| RNF-039 | Paginação e filtros de históricos e relatórios. |
| RNF-040 | Tratamento seguro de dados pessoais e comerciais. |

RPO de até 24h é estimativa condicionada a cópias bem-sucedidas; RTO alvo 24h. Retenção 30 dias. Não confundir volume com backup.
