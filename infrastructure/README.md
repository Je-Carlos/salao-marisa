# Infraestrutura de desenvolvimento

Copie `.env.example` para `.env`, gere segredos distintos e carregue suas variáveis localmente. Nunca publique a saída de `docker compose config` com segredos.

```sh
docker compose build
docker compose up -d db
# POSTGRES_MIGRATOR_PASSWORD deve estar definido no shell, sem logar seu valor.
./scripts/migrate.sh
docker compose up -d
docker compose run --rm app python manage.py bootstrap_owner marisa
```

A aplicação usa marisa_app, sem DDL; somente migrations usam marisa_migrator. Backup usa marisa_backup somente leitura. O owner é NOLOGIN. Arquivos initdb executam somente com volume vazio; alterar senhas em .env não altera credenciais existentes. Nunca apagar o volume como correção.

Proxy em https://localhost. A CA fica no volume caddydata; extraia apenas o certificado público `/data/caddy/pki/authorities/local/root.crt` para confiar no navegador. Não exporte a chave privada. Teste TLS com `curl --cacert root.crt https://localhost/health/ready/`. Nenhuma porta da app ou banco é publicada. Acesso LAN, firewall do host, WireGuard e produção dependem de configuração explícita futura.

Backup diário local no volume backups, retenção 30 dias. Para smoke: `docker compose exec backup /scripts/backup.sh`. A cópia externa criptografada está pendente e bloqueia produção. Restore exige um banco vazio isolado cujo nome comece test_ ou restore_, credencial administrativa e `RESTORE_ISOLATED_CONFIRM=YES`; o script não cria nem apaga bancos.

Reiniciar após mudanças de aplicação: `docker compose up -d --build app proxy backup`. Depois de alterar modelos, executar migrations antes do restart. Não usar down -v. O Docker local deste ambiente ainda não estava acessível na implementação inicial; comandos e testes de containers precisam de execução real antes do gate.
