# ADR-017 — Trocas vinculadas

**Status:** Aprovada na validação de arquitetura v1.0.

## Contexto

Evitar baixa/pagamento duplicado.

## Alternativas consideradas

Cancelar e recriar sem vínculo.

## Decisão e consequências

Trocas vinculadas. Conservar custo histórico, diferença física e eventos de pagamento; data da troca padrão.

**Implementação v0.6.0:** `Sale.replacement_of` vincula a substituta à original cancelada. Itens mantidos não geram movimento; unidades novas usam `consume_sale_stock`; pagamentos reaproveitados apontam para o pagamento original por `origin_payment`. `sale_single_replacement` garante uma substituta por original.

Referências internas: [arquitetura](../07-arquitetura.md), [regras](../05-regras-de-negocio.md), [dados](../08-modelagem-de-dados.md), [pendências](../17-pendencias-e-revisoes.md).
