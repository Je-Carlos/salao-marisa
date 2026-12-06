# Design v0.6.0 — Operações avançadas

Data: 2026-12-06. Abordagem escolhida: 1 (cancelamento primeiro, inventário depois).
Fonte: `docs/implementation/v0.6.0-operacoes-avancadas.md`, `docs/10-backlog.md` EP-06, `docs/05-regras-de-negocio.md:103-109`, `docs/17-pendencias-e-revisoes.md:23-25`.

## Intent e why

Permitir desfazer venda concluída sem reescrever histórico e conferir saldo físico sem perder reserva. Hoje venda COMPLETED é terminal e divergência físico versus sistema só sai por ajuste manual. Resultado esperado: cancelamento auditável, troca sem baixa duplicada, inventário atômico.

## Goals

- US-040: cancelar COMPLETED uma vez, motivo obrigatório, CANCELLED preservado.
- US-041: decompor cada item em retornado apto, mantido em substituta, perdido. Soma de quantidade e custo iguala original.
- US-042: registrar reembolso efetuado em `payment_events` ou justificativa formal antes de confirmar. Sem contas a receber.
- US-043: troca vinculada: original CANCELLED, substituta COMPLETED com data da troca, custos retidos preservados, novos a custo atual, só diferenças físicas baixadas, sem ciclo em cadeia.
- US-044 a 047: sessão IN_PROGRESS com produtos selecionados, contagem com versão capturada, reconferência se versão mudou, bloqueio se contagem menor que R até resolução explícita, confirmação em uma transação ou cancelamento sem movimento.
- CA vinculados: CA-011, CA-012, CA-013, CA-030, CA-031, CA-034, CA-040, CA-042, CA-044, CA-049, CA-050, CA-051, CA-052, CA-062.

## Non-goals

- Relatórios v0.7, administração e segurança operacional v0.8, homologação v0.9, produção v1.0.
- Processamento bancário, parcelas, contas a receber, pedido de compra automático.
- Safari físico, iPhone real, acessibilidade manual, VPN, backup externo.

## Anti-goals

- Cancelamento parcial, segundo cancelamento, edição direta de COMPLETED ou CANCELLED.
- Baixa duplicada de item mantido, perda com nova baixa física, cancelamento silencioso de reserva.
- Ajuste de inventário fora de transação única.

## Constraints

- Monólito Django 5.2, PostgreSQL 18 real para concorrência. Sem microsserviço, SPA, Redis.
- Limite de escrita: `apps/sales/services.py` e `apps/inventory/services.py`. Nunca alterar `StockBalance` direto. Decimal, nunca float. `F >= R >= 0`, `F=0` implica `V=0`.
- Locks em ordem crescente por grupo: idempotência, documentos, produtos, saldos. Revalidar sob lock. Idempotência por UUID com rejeição de conteúdo divergente.
- Triggers PG de imutabilidade estendidos ao cancelamento. Auditoria na mesma transação.
- Cada fatia shipa teste gate mais eval no mesmo commit. Regressão v0.4.0 e v0.5.0 sempre verde.

## Approaches

1. Cancelamento primeiro, inventário depois (escolhida). Fatia A fecha 040 a 043 como unidade consistente antes de liberar qualquer cancelamento. Depois fatia B 044 a 047. Isola reembolso e custo histórico do risco de contagem. Custo: dois gates.
2. Sequência única 040 a 047. Menos gate, mas mistura locks de venda e de contagem no mesmo diff. Rejeitada por ampliar blast radius.
3. Inventário primeiro. Libera contagem cedo, mas regra de bloqueio com reserva seria redefinida pelo cancelamento. Rejeitada por retrabalho provável.

## Decisões do how (fixadas)

- Fatia A antes de B, sem disponibilizar cancelamento parcial.
- Retorno entra a custo histórico apropriado na venda original. Perdido separado, sem nova baixa. Detalhe em `docs/05-regras-de-negocio.md:93-97`.
- Reembolso ou justificativa é pré-condição do commit de cancelamento, não etapa posterior.
- Troca reaproveita origem e modalidade nos pagamentos, complemento só pela diferença. Cadeia validada contra ciclo.
- Inventário exige modelo novo (`InventorySession`, `InventoryCount`) com ADR e migration antes do serviço. Contagem inferior a R bloqueia até resolução explícita.
- UI segue `UI-027/028` para cancelamento e troca, `UI-017-019` para inventário.

## Left to builder

- Nomes exatos dos serviços novos e assinatura em `apps/sales/README.md` e `apps/inventory/README.md`.
- Campos da migration de inventário e vínculo de troca sucessiva.
- Textos de motivo, justificativa e mensagens de bloqueio.
- Ordem interna de arquivos dentro de cada fatia e casos de eval em `apps/sales/evals/cases.json` e `apps/inventory/evals/cases.json`.
