# Execução até v0.3.0

Base: f3f73e6. Branch: feature/v0.3.0-catalogo. Escopo aprovado: US-001–018.

Decisões: somente SKU; avanço técnico até v0.3, aceite humano conjunto final; Codex CLI local, sem API direta; Docker preparado por Jean. Sem merge/tag/produção.

Blocos de commit: qualidade e decisões; fundação/infra; auditoria/idempotência; autenticação; interface/temas; categorias/fornecedores; produtos/saldo vazio; busca; evidências e correções.

Gate obrigatório: testes rápidos <2s, testes PostgreSQL real/concorrência e Compose, Ruff/checks/migrations/build, E2E e evals locais. Futuros fluxos de estoque/vendas não contam como testados. Nenhuma conclusão é inferida do código.

## Evidências iniciais

- PASS: cinco testes unitários do avaliador, 0,003s de execução de testes.
- BLOCKED: daemon Docker negou acesso mesmo fora do sandbox; plugin Compose ausente. Usuário informado e preparação solicitada.
- FAIL: calibração inicial do avaliador Codex, 7/8 casos (87,5%), limiar 90%; investigar caso auth-expiry. Não reduzido limiar.
- Não há promoção de versão, merge ou tag autorizados nesta evidência.

## Aprendizado codificado

O eval auth-expiry descrevia apenas “após oito horas”, ambíguo entre duração absoluta e inatividade. O avaliador rejeitou corretamente a duração fixa. O caso agora descreve explicitamente renovação por atividade humana e exclusão de polling. Regra reutilizável: fixtures de tempo devem identificar evento inicial, evento de renovação, limite e eventos ignorados; manter exemplos negativos para duração absoluta.

- PASS: calibração Codex gpt-6.2-astra repetida, 8/8 casos, 100%, sem erro nem falso aceite crítico.
- PASS: Django system check; oito testes sem banco em 0,18s; Ruff check e format de 145 arquivos.
- BLOCKED: integração PostgreSQL local recusou conexão; sem substituição por SQLite.

## Estado após desbloqueio do Docker

Docker Desktop ficou acessível após preparação de Jean. PostgreSQL18.7:57PASS; cobertura92,90%; Chromium local7PASS; CI matriz3engines21PASS. Compose local repetido com HTTPS, privilégios, persistência e restore:PASS. Evals31/31 e snapshotscódigo3/3 incluídos. Timer02h ativado. Pendências iniciais Docker e regressões foram resolvidas; histórico acima preservado. Aceitehumano/Safarifísico/produção continuam pendentes.

## Aceite humano

2026-11-26T20:36:48-03:00: Jean aprovou a entrega conjunta até v0.3.0. Integração na main e tag v0.3.0; produção exige autorização separada. Próximo escopo previsto: v0.4.0, ainda não iniciado.
