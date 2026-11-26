# Segurança

Conta única operacional, sem cadastro público ou 2FA inicial; sessões simultâneas. Django Authentication/Argon2id; senhas somente hash, política de senha forte, rate limit persistente, mensagens de login sem revelar usuário. Recuperação via procedimento administrativo no host, sem senha padrão; auditar reset e invalidar sessões antigas. Sessão PostgreSQL com última atividade individual controlada no servidor, expirar após 8h de inatividade (leitura/HTMX conta conforme política; polling automático não deve prolongar indefinidamente). Cookies Secure, HttpOnly, SameSite; CSRF em requisições mutáveis HTMX; logout invalida sessão; HTTPS obrigatório. Validar host/origem e proxy confiável; não confiar indiscriminadamente em cabeçalhos forwarded. ORM parametrizado, escape de templates, CSP e headers defensivos compatíveis com assets locais. Autorizar todo endpoint no servidor. Não usar admin Django como atalho para editar históricos/saldos.

## Rede e banco

WireGuard privado com chaves por dispositivo e revogação; acesso remoto não público. Firewall restringe proxy à LAN/VPN e UDP WireGuard conforme necessidade. Caddy TLS local/remoto com CA interna possível; proteger chave/CA e confiar raiz nos clientes. Banco e app sem portas host. Testar isolamento efetivo no OS. Não guardar chaves VPN, CA privada ou `.env` no Git; backup seguro separado. PostgreSQL SCRAM-SHA-256, roles distintas:

| Role | Privilégios previstos |
| --- | --- |
| marisa_owner | proprietário dos objetos, preferencialmente sem login |
| marisa_migrator | alterações estruturais via privilégios controlados |
| marisa_app | DML necessário, sem superuser/DDL; históricos append-only quando viável |
| marisa_backup | leitura necessária ao dump, sem escrita; status de backup via mecanismo restrito |

Detalhar grants/default privileges, sequências, migrations e restauração; não dar permissões amplas para contornar erros. Containers menor privilégio, versões corrigidas, segredos protegidos, sem Docker socket na aplicação. Logs rotacionados e sanitizados.

## Auditoria e privacidade

Registrar ator/ação/alvo/data/origem, login sucesso/falha, senha/reset (sem conteúdo), cadastro e preços, compras/saídas/ajustes, venda/alerta abaixo do custo, cancelamento, inventário, configuração, backup/restore (registro operacional). Não registrar senha, tokens, cookies, segredos ou dados de cartão. Nome livre de comprador opcional, tratar como dado pessoal; limitar acesso, exportação e retenção. Logs append-only operacionalmente, política de retenção pendente. Backup criptografado externo; manter recuperação de segredos protegida. Não publicar dados reais em GitHub, issues ou testes. Procedimentos LGPD específicos e retenção devem ser definidos pelo responsável; não é parecer jurídico.
