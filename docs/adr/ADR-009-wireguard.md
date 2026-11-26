# ADR-009 — WireGuard privado

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Escolha explícita do usuário.

## Alternativas consideradas

Tailscale, exposição pública.

## Decisão e consequências

WireGuard privado. No host, chaves por dispositivo; CGNAT/endereço público a validar.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
