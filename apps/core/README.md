# core

Idempotência UUID por ator/operação/payload canônico, resultado transacional; comando bootstrap_owner interativo e logs sanitizados. Chamadores usam execute_once, que retorna OperationRequest; callbacks devolvem (entity_type, entity_id). Testes: uv run pytest apps/core -m "not e2e"; evals: python3 tools/evals/run.py --cases apps/core/evals/cases.json --output /tmp/marisa-evals/core.json.
