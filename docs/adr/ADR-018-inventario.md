# ADR-018 — Concorrência em inventários

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Operações podem ocorrer durante contagem.

## Alternativas consideradas

Bloquear estoque inteiro.

## Decisão e consequências

Concorrência em inventários. Versão física, reconferência, conflitos com reservas explícitos.

**Implementação v0.6.0:** `InventorySession` (`IN_PROGRESS`, `COMPLETED`, `CANCELLED`) e `InventoryCount` guardam quantidade esperada, contada e versão física capturada por produto. A confirmação revalida a versão sob lock, bloqueia contagem menor que o reservado e aplica todos os ajustes em uma transação ou nenhum. Cancelar não altera saldo.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
