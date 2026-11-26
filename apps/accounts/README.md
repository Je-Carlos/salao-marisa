# Identidade, sessões e preferências

Login `/login/`, logout POST `/logout/`, início `/` e preferências autenticadas `/configuracoes/preferencias/`.

A sessão vence após oito horas sem atividade humana. Requisições marcadas `X-Marisa-Activity: passive` não renovam o relógio; polling deve usar esse cabeçalho. Sessões simultâneas têm relógios independentes. O Django Axes persiste falhas e bloqueia a combinação usuário/IP após cinco tentativas por 15 minutos. Login usa mensagem genérica. Não há cadastro público.

Preferências no `User.preferences`: `theme` (`auto`, `light`, `dark`), `density` (`comfortable`, `compact`), `sidebar_collapsed` (boolean). O padrão é automático, confortável e menu aberto. Assets são locais; versões e licenças acompanham `static/vendor` e `static/fonts`. WOFF2 usa Git LFS. O SVG original é também o favicon.

Reset administrativo, com credencial apropriada e senha digitada de forma oculta:

```bash
python manage.py reset_owner_password NOME_DO_USUARIO
```

A troca do hash invalida sessões anteriores na próxima requisição. Senhas não entram em argumentos, logs ou auditoria. Auditoria de autenticação e preferências passa pelo módulo audit.

Testes: `pytest apps/accounts/tests`; browsers: `pytest tests/e2e/test_accounts_ui.py --browser chromium --browser firefox --browser webkit`. PostgreSQL 18 real obrigatório. E2E testa seis resoluções; não substitui Safari físico da homologação. Assets podem ser carregados sem internet, desde que a rede local e o servidor estejam disponíveis.
