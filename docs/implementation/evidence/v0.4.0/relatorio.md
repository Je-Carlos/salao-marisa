# Entrega candidata v0.4.0

Data: 06/12/2026, America/Sao_Paulo. Executor: OpenCode com Codex CLI local nos evals.
Base: `693e50c` (v0.3.0). Código: `43e2fab`, complemento de regressão `456121d`.
Sincronização E2E corrigida em `f94d24f`, após a primeira CI revelar corrida no WebKit.
Branch: `feature/v0.4.0-estoque`, mesclada na main em `63b7293` por autorização de Jean
e identificada pela tag anotada `v0.4.0`. Produção e v0.5.0 continuam pendentes de autorização separada.

## Resultado

US-019 e US-021–028 implementadas: posição e histórico, compras individuais/agrupadas,
saldo inicial opcional, saídas, devolução ao fornecedor, ajustes físicos/de valor,
estorno exato e compensações vinculadas. [Matriz por US/CA](matriz-local.md).
Contrato e comandos: [inventory](../../../../apps/inventory/README.md).

Resultado mensurável: físico, valor e versão conciliados com movimentos; rejeição de
saldo livre negativo, reenvio duplicado e gravação parcial. Smoke conserva sete
unidades, valor 140, versão dois, dois movimentos e suas auditorias após recriação
e restauração isolada.

## Verificações

| Verificação | Comando/procedimento | Resultado |
| --- | --- | --- |
| Ruff | `uv run ruff check .` e `uv run ruff format --check .` | PASS |
| Django | `manage.py check`, `makemigrations --check --dry-run`, perfil production `check --deploy --fail-level WARNING` | PASS, sem drift ou avisos de deploy |
| Gate local | `python -m pytest -m gate --no-cov -q` | 37 PASS; medição final completa incluindo startup 1,833s; hooks executados sem bypass |
| Regressão PostgreSQL 18.7 | `uv run pytest -m "not e2e" --cov --cov-report=term-missing --cov-fail-under=80` | 184 PASS em 54,43s; cobertura total 94,26% |
| Serviços críticos, linhas | `coverage report --include="apps/<módulo>/services.py" --fail-under=90` por módulo | core 97,22%; audit/catalog 100%; inventory 93,58% |
| Instalação limpa e upgrade | `apps/inventory/tests/test_migrations.py` e migrations com migrator no Compose | PASS, catálogo/saldo v0.3 preservados |
| Atomicidade/concorrência | `test_integrity.py`, `test_services.py`, `test_lock_order.py` | PASS, conexões PostgreSQL independentes, falhas intermediárias e imutabilidade SQL/ORM |
| E2E local | `pytest -m e2e --browser chromium --browser firefox --browser webkit` | 50 PASS locais (Chromium/Firefox); 25 ERROR de setup WebKit por bibliotecas ausentes no Fedora, não falhas de aplicação. Matriz WebKit comprovada na CI Ubuntu |
| Build/Compose isolado | `docker compose build`, `./scripts/compose-smoke.sh` | PASS local: TLS confiável, app sem DDL, backup sem escrita, histórico imutável, persistência e restore com estoque |
| Evals | `tools/evals/run.py`, casos de calibração/domínios/snapshots, Codex `gpt-6.2-astra` | 64 casos, 100% de concordância, zero falso aceite crítico, zero erro na validação final; `eval-results.json` |
| CI Ubuntu | [Quality de f94d24f](https://github.com/Je-Carlos/salao-marisa/actions/runs/47672371051) | PASS completo em 06/12/2026: Ruff, migrations, 184 testes PostgreSQL, cobertura crítica, E2E Chromium/Firefox/WebKit, build, check --deploy e smoke Compose |

Cobertura sobre `apps`, exclusões já definidas no pyproject (migrations, testes,
apps.py e init). Não foi reduzido limiar nem removido teste para obter aprovação.
E2E: 18 combinações por engine para estoque (três temas, seis resoluções), mais
regressão do catálogo e autenticação. WebKit não comprova Safari físico.

## Banco, operação e segurança

Migrations incrementais `inventory.0002` → `0003` → `0004`: documentos/itens/movimentos,
triggers de imutabilidade e CHECKs de sinais/origens. Não há backfill de dados reais.
Reversão estrutural remove estruturas e histórico desta versão; não executar em
ambiente com dados operacionais como rollback de rotina. Antes de promoção real,
preservar backup e definir reversão sob autorização.

Os testes usaram somente containers `marisa-v040-tests` e projeto
`marisa-v040-smoke`, com credenciais fictícias fora do Git e portas separadas.
Os containers preexistentes `salao-marisa-*` não foram migrados nem reiniciados.
O restore é em banco novo `restore_*`, com hash verificado; como `restore.sh` omite
ACLs, o smoke reaplica grants explicitamente só nesse banco. Volumes e fixtures
históricas não são apagados.

Sem dependência nova de produção, SPA, microsserviço ou integração externa.
Autenticação/CSRF preservados. Segredos e logs brutos não versionados.
Arquivos brutos locais: `/tmp/opencode/marisa-v040/`, incluindo `non-e2e.log`,
`coverage.json`, `e2e.log`, `compose-build.log`, `compose-smoke.log`, `progress.log`.
Esses arquivos são temporários, não prova durável sem este resumo/CI.

## Auditoria, evals e limites

[Auditoria e regressões](auditoria.md) descrevem import de assinatura ausente,
data implícita no hash, ordem de locks, menu móvel e limite de filtro.
Compensação física pelo custo atual pode exceder o valor antigo da origem: regra
aprovada, coberta por teste; não foi introduzido teto indevido de valor.

A primeira rodada de evals teve oito erros de processo e exemplos incompletos que
geraram falsos negativos; nenhum erro foi convertido manualmente em PASS.
Foram executados retestes no mesmo modelo, com exemplos completos e sem reduzir
requisitos/limiar. A atualização do serviço de usuário inclui inventory e usa
`systemctl --user daemon-reload`, sem sudo. O serviço instalado foi executado:
`Result=success`, `ExecMainStatus=0`, timer ativo para 07/12/2026 às 02h -03.
Os dois últimos casos de regressão também têm execução CLI real, suplementando
a lista já carregada pelo serviço. Pontuação, hashes e tentativas anteriores em
`eval-results.json`.

Primeira CI (`43e2fab`): 72 E2E PASS e três falhas WebKit expuseram consultas ORM/
navegações iniciadas antes de finalizar o POST anterior. Segunda CI (`456121d`):
73 PASS e duas falhas da mesma classe na saída de estoque. O teste agora espera a
URL de destino em login, compra, saída e correção, sem sleeps ou retries. A CI de
`f94d24f` passou integralmente nos três engines.

Permanecem futuros: reservas reais (v0.5), vendas, retornos/trocas/inventários
completos (v0.6), relatórios, VPN, backup externo, hardware final e Safari físico.
Acessibilidade manual e revisão humana não são substituídas pelo E2E.

## Atualização no ambiente autorizado

Nenhum restart de produção foi feito ou é necessário para revisar a branch.
Quando Jean autorizar atualizar seu ambiente de desenvolvimento:

```sh
./scripts/migrate.sh
docker compose up -d --build app proxy backup
```

Carregar antes as credenciais administrativas pelo procedimento de infraestrutura,
sem publicá-las. Não apagar volumes. Atualização de produção exige autorização separada.

**Recomendação:** APTO PARA REVISÃO HUMANA. CI `f94d24f` aprovada integralmente.
**Decisão de Jean:** merge autorizado em 06/12/2026; integrado na main em `63b7293`.
Tag anotada `v0.4.0` criada e publicada. Produção e v0.5.0 dependem de nova autorização.
