# ADR-010 — Backup lógico diário

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Retenção 30 dias e RTO 24h.

## Alternativas consideradas

Somente volume, snapshots exclusivos.

## Decisão e consequências

Backup lógico diário. pg_dump/restore, hash, criptografia externa, recuperação testada; destino pendente.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
