# ADR-001 — Monólito modular

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Uma proprietária, um estoque e transações compartilhadas.

## Alternativas consideradas

Microsserviços, arquitetura distribuída.

## Decisão e consequências

Monólito modular. Um deploy e banco; modularidade por domínio e expansão sem distribuição prematura.

Reconfirmada por Jean em 26/11/2026: monólito modular Django, um deploy da aplicação e um banco PostgreSQL. O AGENTS.md foi alinhado a essa decisão, substituindo a orientação genérica anterior de serviços com deploy independente.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
