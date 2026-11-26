# ADR-005 — Docker Compose com quatro serviços

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Portabilidade Windows/Linux.

## Alternativas consideradas

Instalação nativa, Kubernetes.

## Decisão e consequências

Docker Compose com quatro serviços. proxy/app/db/backup, redes e volumes; validar startup e licenciamento Windows.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
