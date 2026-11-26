# ADR-018 — Concorrência em inventários

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Operações podem ocorrer durante contagem.

## Alternativas consideradas

Bloquear estoque inteiro.

## Decisão e consequências

Concorrência em inventários. Versão física, reconferência, conflitos com reservas explícitos.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
