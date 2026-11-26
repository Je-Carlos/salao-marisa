# ADR-012 — Reservas persistentes de rascunhos

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Estoque comprometido até descarte/conclusão.

## Alternativas consideradas

Sem reserva, expiração automática.

## Decisão e consequências

Reservas persistentes de rascunhos. R<=F, reservas não físicas, liberar/consumir atomicamente.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
