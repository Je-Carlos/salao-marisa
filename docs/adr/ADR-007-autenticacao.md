# ADR-007 — Django Authentication e Argon2id

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Uma conta inicial, sessão 8h e simultâneas.

## Alternativas consideradas

Auth externa, implementação própria.

## Decisão e consequências

Django Authentication e Argon2id. Custom User inicial, sessão DB, controle inatividade explícito, recuperação local.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
