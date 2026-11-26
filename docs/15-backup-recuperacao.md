# Backup e recuperação

Backup lógico diário, retenção últimos 30 dias, RTO alvo 24h; RPO estimado até 24h apenas se backup diário íntegro e recuperável. Máquina desligada pode ampliar janela. Destino externo ainda indefinido: bloqueia produção. Volume não é backup. Estratégia recomendada 3-2-1: original, cópia local independente e cópia externa criptografada; destino e custo a aprovar.

## Fluxo diário

Agendar durante período ligado, recuperar execução perdida ao ligar. `pg_dump` formato customizado, versão compatível PostgreSQL 18, credencial backup. Escrever arquivo temporário, verificar retorno, SHA-256 e listagem `pg_restore --list` (não substitui restore real), finalizar atomicamente e gerar manifesto com versão/schema/data/tamanho/hash. Transferir cópia externa criptografada, verificar destino e registrar estados local e externo separadamente. Retenção por data: não remover última cópia válida em falha. Registrar execução no banco e manifesto fora do banco, reconciliar após restore. Alertar na interface se atraso/falha/destino não configurado; sem notificação externa inicial. Não expor segredos em logs/nomes de arquivos.

Proteger também configurações, versão da aplicação, roles/grants necessários, CA Caddy, chaves VPN/segredos indispensáveis (armazenamento criptografado separado, acesso restrito). pg_dump não cobre automaticamente roles globais ou segredos do host. Documentar reconstrução. Backup antes de atualizações.

## Restauração — responsável técnico

1. Identificar incidente, isolar produção e escolher cópia válida; registrar janela de perda, versão e autorização.
2. Verificar hash, descriptografar em local seguro, disponibilizar release e configurações correspondentes; preparar PostgreSQL isolado e roles, sem exposição.
3. Restaurar via pg_restore em banco vazio de teste, interromper em erro; conferir migrations/compatibilidade, integridade F/R/V, vendas, usuários, reservas e auditoria, contagens e smoke tests.
4. Medir duração e RPO real. Só após aprovação, recuperar produção com procedimento controlado, preservar cópia do estado anterior e reconciliar manifestos/backup_runs. Revogar segredos comprometidos quando aplicável.
5. Validar LAN/VPN, login e operação, documentar resultado e retomar backup. Teste periódico e antes de release crítica (cadência exata pendente).

Comandos ilustrativos: `pg_dump -Fc -f <arquivo> <banco>`, `pg_restore --list <arquivo>`, `pg_restore --exit-on-error -d <banco-isolado> <arquivo>`. Configurar conexão segura e roles no procedimento definitivo; não executar sobre produção por engano. Nenhum backup real foi criado ou restaurado neste pacote.
