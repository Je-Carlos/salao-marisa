# audit

record_event registra ator, alvo e metadados na transação do chamador. Histórico append-only protegido por trigger PostgreSQL. Nunca enviar senhas, cookies ou tokens ao contrato. Testes: uv run pytest apps/audit. Evals de integridade compõem a suite core e a avaliação estática tools/evals/implementation.json.
