# Regras de negócio

Registro consolidado dos IDs RN-001–079; RN-040 foi superada pela aprovação expressa de reservas. Algumas regras derivadas de implementação foram aprovadas em blocos nas validações; lacunas ainda abertas estão em 17-pendencias-e-revisoes.md.

| ID | Regra |
| --- | --- |
| RN-001 | Proibir saldo negativo, físico e disponível. |
| RN-002 | Quantidades inteiras. |
| RN-003 | Estoque único. |
| RN-004 | Venda e consumo interno compartilham saldo. |
| RN-005 | Movimento registra data, quantidade e tipo. |
| RN-006 | Venda concluída baixa estoque (consome sua reserva). |
| RN-007 | Cancelamento repõe apenas itens efetivamente retornados em condição elegível. |
| RN-008 | Movimentações não são excluídas pela interface. |
| RN-009 | Correções por ajuste ou estorno. |
| RN-010 | Produto com histórico somente inativar/reativar. |
| RN-011 | Dinheiro em aritmética decimal exata. |
| RN-012 | Alterar preço cadastrado não muda vendas anteriores. |
| RN-013 | Venda e movimentações em uma transação. |
| RN-014 | Recalcular custo médio em aquisições. |
| RN-015 | Saídas comuns preservam custo médio, ressalvado arredondamento. |
| RN-016 | Nova compra com saldo zero estabelece custo médio. |
| RN-017 | Venda registra custo vigente no momento da conclusão. |
| RN-018 | Alterações de custo não alteram lucro histórico. |
| RN-019 | Custo médio não é livremente editável; COST_ADJUSTMENT justificado. |
| RN-020 | Precisão decimal conforme política aprovada. |
| RN-021 | Excluir produto sem movimentos somente se não houver outros vínculos impeditivos. |
| RN-022 | Produto com histórico somente inativar/reativar. |
| RN-023 | Movimentos não são editados ou excluídos diretamente. |
| RN-024 | Corrigir por estornos/ajustes. |
| RN-025 | Estorno referencia movimento original. |
| RN-026 | Produto inativo não entra em novas vendas. |
| RN-027 | Inativos permanecem no histórico. |
| RN-028 | Validar disponibilidade em toda saída. |
| RN-029 | Atualizar saldo e registrar movimento atomicamente. |
| RN-030 | Proteger contra duplicidade. |
| RN-031 | Comprador opcional. |
| RN-032 | Venda apenas de produtos cadastrados e comercializáveis. |
| RN-033 | Múltiplas modalidades de pagamento. |
| RN-034 | Soma de pagamentos comerciais igual ao total da venda. |
| RN-035 | Sem pagamento pendente em venda concluída. |
| RN-080 | Dinheiro pode registrar valor recebido e troco; o troco é recebido menos o valor creditado e não altera o total da venda. |
| RN-036 | Descontos por item e geral, valor ou percentual. |
| RN-037 | Descontos não geram valores negativos; total zero não é venda. |
| RN-038 | Preço negociado não altera cadastro. |
| RN-039 | Alerta abaixo do custo por item e total, confirmação auditada. |
| RN-040 | SUPERADA pela DN-090: rascunhos reservam saldo, sem saída física. |
| RN-041 | Revalidar estoque e reservas na conclusão. |
| RN-042 | Venda concluída não é editável diretamente. |
| RN-043 | Cancelamento comercial integral. |
| RN-044 | Somente unidades devolvidas em condição de venda retornam ao saldo. |
| RN-045 | Preservar histórico do cancelamento e motivo. |
| RN-046 | Data comercial pode diferir da data real; não futura. |
| RN-047 | Preservar preço, custo e categoria no item histórico. |
| RN-048 | Rascunhos não integram faturamento. |
| RN-049 | Conclusão transacional e idempotente. |
| RN-050 | Ratear desconto geral proporcionalmente aos itens. |
| RN-051 | Dashboard como página inicial. |
| RN-052 | Mês atual padrão comercial. |
| RN-053 | Valorização do estoque sempre atual. |
| RN-054 | Mínimo e desejado por produto. |
| RN-055 | Desejado >= mínimo >= 0. |
| RN-056 | Sugestão de reposição não altera estoque. |
| RN-057 | Inativos não geram sugestões de compra. |
| RN-058 | Período de inatividade configurável. |
| RN-059 | Exportar CSV e XLSX. |
| RN-060 | Exportações respeitam filtros e incluem todas as linhas. |
| RN-061 | Excluir vendas canceladas dos totais válidos do período original. |
| RN-062 | Mostrar cancelamentos separadamente. |
| RN-063 | Dashboard predefinido. |
| RN-064 | Alertas internos à aplicação. |
| RN-065 | Rascunhos excluídos dos indicadores comerciais. |
| RN-066 | Indicadores usam valores históricos. |
| RN-067 | Inativos com saldo integram valor de custo. |
| RN-068 | Margem consolidada = lucro consolidado / faturamento, não média de margens. |
| RN-069 | Perdas de cancelamento identificáveis, sem nova baixa física. |
| RN-070 | Disponível = físico - reservado. |
| RN-071 | Salvar/editar rascunho reserva quantidades correspondentes. |
| RN-072 | Descartar libera reservas e preserva rascunho DISCARDED. |
| RN-073 | Finalizar consome reservas e realiza saída física. |
| RN-074 | Reservar somente saldo livre, considerando reserva própria em edição. |
| RN-075 | Saídas não consomem reservas de outros rascunhos. |
| RN-076 | Reserva não gera faturamento, CMV ou movimento físico. |
| RN-077 | Atualização de reserva e conclusão transacionais. |
| RN-078 | Inventário trata conflitos de reserva explicitamente. |
| RN-079 | Rascunhos e reservas persistem após reinicialização, sem expiração. |

## Invariantes de catálogo e estoque

SKU PRD-000001 gerado por sequência, imutável e não reutilizado; lacunas normais. Nome, categoria, mínimo e desejado obrigatórios; preço positivo para comercializável; demais campos opcionais. Fornecedor preferencial não restringe fornecedor efetivo. Cada variante é produto independente. Saldo inicial, no cadastro ou separado, gera movimento INITIAL_BALANCE. Produto inativo com saldo é valorizado, mas não vendido nem sugerido para reposição; antes de inativar, resolver reservas. Exclusão exige ausência de histórico e vínculos impeditivos, com remoção transacional do saldo associado.

F = quantidade física, R = reservada, A = F - R, V = valor total do estoque. Sempre 0 <= R <= F e V >= 0, F=0 implica V=0. R é soma das reservas ativas por produto, preservadas até conclusão/descarte; nenhuma expiração automática. Reserva não altera F, V ou versão de movimento. Na edição, disponibilidade para a própria venda = A + reserva anterior da venda. Saídas comuns só usam A. Alertas: ativos com A=0 ou 0<A<=mínimo; diferenciar indisponível por reserva de físico zerado. Reposição se A<=mínimo: max(0, desejado-A); não gera pedidos nem alterações. Valor potencial apenas ativos comercializáveis, usando F; lucro potencial deduz o custo do mesmo subconjunto. Produtos parados: período configurável; proposta de presets 15/30/60/90/180 dias e filtro distinto de ausência de vendas.

## Custeio e precisão

Custo médio móvel = V/F se F>0; sem saldo, custo indisponível (zero apenas para agregações quando apropriado). Compra/entrada: V'=V+valor da entrada, F'=F+quantidade. Saída comum: custo = arredondar(V × quantidade / F, 6); subtrair custo e quantidade. Última unidade apropria todo valor residual. Retorno de venda pelo custo histórico efetivamente apropriado, recompondo V; itens mantidos em troca preservam custo. Ajuste positivo pelo custo médio atual ou custo informado quando não houver referência válida; negativo pelo custo médio. Devolução ao fornecedor pelo custo médio vigente, referência à aquisição original. Estorno exato somente se viável (último movimento, saldo e reservas permitem); após operações posteriores usar correção compensatória documentada, nunca reescrever histórico. COST_ADJUSTMENT modifica exclusivamente V, sem saldo negativo nem valor residual quando F=0; motivo obrigatório. Estorno de venda via cancelamento/troca. Estornos complexos de compra exigem detalhamento antes de US-027.

Valores comerciais/pagamentos 2 casas; custos unitários e V/CMV 6; percentuais 4. Decimal Python com ROUND_HALF_UP para valores comerciais; precisão intermediária superior, agregar custos antes de arredondar exibição. Rateio residual determinístico, soma exata; algoritmo concreto a fechar (sugestão: maiores restos, desempate ID estável). Custos de devolução/itens retidos/perdas devem conservar exatamente custo total original, inclusive resíduos.

## Vendas e pagamentos

DRAFT -> COMPLETED ou DISCARDED; COMPLETED -> CANCELLED. Rascunhos editáveis, sem expiração de reserva; DISCARDED preservado, sem saldo reservado. Revalidar preços negociados preservados e sinalizar mudanças de preço cadastrado, custo, comercialização e saldo na conclusão. Desconto individual sobre total da linha, depois geral sobre subtotal; ratear proporcionalmente aos valores líquidos de descontos individuais. Valores não negativos e total final >0. Brindes registrados como saída GIFT. Alerta abaixo do custo por linha após rateio e por venda; confirmação vinculada aos valores validados, repetir se mudarem. Seis modalidades: CASH, PIX, DEBIT_CARD, CREDIT_CARD, BANK_TRANSFER, OTHER. Soma dos pagamentos = total. Dinheiro pode registrar valor recebido e troco; o troco é a diferença entre recebido e valor creditado, não altera o total e fica registrado no pagamento e no relatório de pagamentos. As demais modalidades não aceitam recebido nem troco. Cartão registra aprovação declarada, sem parcela ou integração. Nome livre opcional. Data comercial anterior permitida; baixa e CMV no momento real da conclusão; não recalcular passado.

## Cancelamentos e trocas

Cancelar uma vez, integralmente, motivo obrigatório. Decompor cada item original em retornado apto, mantido em substituta, perdido/sem retorno; somas de quantidade e custo igualam originais. Retornado entra a custo histórico; não retornado não sofre nova baixa, custo perdido fica separado. Substituta vinculada com data da troca por padrão; itens mantidos não sofrem baixa duplicada, custos históricos preservados; novos itens ao custo atual; ajustes físicos líquidos. Uma única transação cancela original, conclui substituta, registra pagamentos/retornos e auditoria. Reembolso efetivamente realizado registrado ou ausência formalmente justificada antes de cancelar; sem processamento bancário ou contas a receber. Composição comercial em sale_payments; recebimento/refund efetivo em payment_events; preservar origem/modalidade dos reaproveitados, complementos apenas pelo valor adicional. Se troca sucessiva, validar cadeia sem ciclos, origens e custo conservado. Faturamento original retirado do período original; substituta entra no período comercial da troca. Cancelamentos listados pela data do evento; relatórios históricos podem mudar. Perdas não somem do relatório de perdas; lucro bruto comercial não é lucro líquido.

## Inventário e concorrência

Inventário IN_PROGRESS -> COMPLETED/CANCELLED. Contar físico, registrar versão do saldo, momento e usuário. Movimentos físicos/de valor após contagem exigem reconferência; reservas não incrementam versão física, mas devem ser revalidadas. Contagem inferior a reservas bloqueia confirmação até resolução explícita dos rascunhos; não cancelar silenciosamente. Confirmar tudo atomicamente, inclusive ajustes, ou nenhum; cancelamento não altera saldo. Lock consistente por documento e produto, ordem crescente, revalidar sob lock. Idempotência por UUID, hash da solicitação e resultado, rejeitar reutilização com conteúdo divergente; não substituir validações de estado. Auditoria crítica na mesma transação.
