# Auditoria da candidata v0.4.0

Base `693e50c`, código principal `43e2fab`. Revisão de fonte e regressões por quem
concluiu a implementação; não é uma revisão humana independente.
Escopo: serviços, custeio, models/migrations, integração de catálogo, views,
templates, autenticação/CSRF, suíte e smoke de estoque.

| NC | Severidade | Achado e correção | Prova de regressão |
| --- | --- | --- | --- |
| 040-01 | Alta | `views.Correction` usava `signing` sem import: revisão terminava em NameError. Import explícito, sem alterar contrato | Ruff F821 antes; revisão/confirmar, assinatura inválida/expirada, dados/ator/origem alterados e conflito de versão em `test_ui.py` |
| 040-02 | Alta | Data implícita da compra participava do hash antes de reclamar idempotência; reenvio após meia-noite divergiria. Data padrão agora só é materializada na primeira ação | `test_purchase_without_date_replays_after_midnight`; eval `inventory-replay-midnight` |
| 040-03 | Média | Locks de compra agrupada intercalavam produtos/saldos, em desacordo com ordem global. Todos os produtos são bloqueados antes dos saldos | `test_grouped_purchase_locks_all_products_before_balances`; eval `inventory-group-lock-order` |
| 040-04 | Alta | Novos links tornavam Aparência inacessível no menu de celular. Sidebar rolável, navegação sem quebra de coluna e links compatíveis com modo recolhido | E2E de Aparência falhou em 375x812 antes e passou após correção; eval `inventory-mobile-menu` |
| 040-05 | Baixa | Data final 9999-12-31 causava overflow ao construir limite exclusivo. Tratar OverflowError como filtro inválido | `test_position_purchase_and_movement_filters`; eval `inventory-filter-date-boundary` |
| 040-06 | Média | Evals descreviam requisitos maiores que seus exemplos de sucesso, gerando falsos negativos de catálogo/reconciliação. Exemplos completados, requisitos e limiares preservados | Resultados originais e retestes identificados no relatório de evals |
| 040-07 | Média | Primeira e segunda CI expuseram corrida no teste WebKit: ORM ou próxima navegação antes do término do POST. Esperar URL de destino em cada transição, sem sleeps/retries | Runs `43e2fab` (3 FAIL) e `456121d` (2 FAIL); CI `f94d24f` 75 E2E PASS nos três engines; eval `inventory-browser-commit-wait` |

Outras lacunas fechadas: rollback após segunda gravação, falha de auditoria em
todos os comandos, duas correções concorrentes, SQL/ORM imutáveis,
constraints/overflow, custo zero, compensação a média atual, upgrade com catálogo
preservado, reconciliação acusando divergência e smoke de estoque no restore.

## Falhas convertidas em rotina reproduzível

1. Registrar entrada e comportamento esperado conforme RN/roteiro.
2. Localizar o ponto compartilhado e seus chamadores antes de editar.
3. Preservar erro original, distinguindo defeito de limitação do ambiente.
4. Codificar cenário determinístico nos testes do módulo.
5. Corrigir a causa no serviço, view ou estilo já existente.
6. Acrescentar caso de eval que discrimina o comportamento incorreto.
7. Executar a suíte focada e a regressão PostgreSQL completa.
8. Repetir fluxo de navegador e verificar histórico/auditoria quando aplicável.
9. Registrar ambiente, comando, resultado e referência do código.
10. Manter gate no hook, CI e eval noturno; falha obrigatória bloqueia promoção.

Comandos permanentes e fronteiras: `apps/inventory/README.md`,
`hooks/pre-commit`, `.github/workflows/ci.yml`, `tools/evals/README.md`.
Não foi criado outro harness, framework ou serviço de negócio.

## Limites

- WebKit local: bibliotecas incompatíveis/ausentes no Fedora. Não instalar com sudo
  nem marcar como PASS local; a matriz Ubuntu da CI passou nos três engines.
- Aviso de depreciação de fixture do pytest-playwright com pytest 9, sem erro de
  teste. Reavaliar antes de atualizar para pytest 10, que já está excluído no projeto.
- Assinatura de revisão expira em 30 minutos. Reenvio HTTP após expiração pede nova
  revisão; não duplica a operação. O serviço idempotente preserva o resultado original.
- Nenhuma avaliação em produção, dados reais, Safari físico ou desempenho do host final.

Aceite humano, merge e tag continuam pendentes.
