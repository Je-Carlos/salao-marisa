# ADR-011 — Integridade transacional explícita

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Evitar saldo negativo e duplicidade.

## Alternativas consideradas

Validação apenas interface, signals ocultos.

## Decisão e consequências

Integridade transacional explícita. Atomic, locks, restrições, versão, idempotência e testes PostgreSQL.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
