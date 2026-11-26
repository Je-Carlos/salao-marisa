# Critérios de aceitação

Catálogo CA-001–076. Estado inicial: especificados, não executados na aplicação real. CA-021/035 e CA-032/043 preservados mesmo sobrepostos para rastreabilidade.

| ID | Resultado esperado |
| --- | --- |
| CA-001 | Compra de 10 unidades aumenta saldo corretamente. |
| CA-002 | Compras com custos distintos recalculam custo médio. |
| CA-003 | Venda acima do saldo disponível é bloqueada. |
| CA-004 | Consumo interno reduz estoque sem faturamento. |
| CA-005 | Finalização registra itens, pagamentos e movimentos em uma transação. |
| CA-006 | Falha na conclusão não persiste alterações parciais. |
| CA-007 | Alteração de preço cadastrado preserva vendas antigas. |
| CA-008 | Salvar/retomar rascunho recupera dados sem venda concluída. |
| CA-009 | Pagamentos divergentes bloqueiam conclusão. |
| CA-010 | Venda abaixo do custo exige confirmação explícita. |
| CA-011 | Cancelamento preserva histórico e ajusta indicadores. |
| CA-012 | Devolução repõe apenas unidades elegíveis. |
| CA-013 | Inventário gera ajustes e preserva contagens. |
| CA-014 | Atingir mínimo gera alerta de reposição. |
| CA-015 | Exportar inclui todos os registros filtrados. |
| CA-016 | Sem internet, LAN operacional continua funcionando. |
| CA-017 | Interface iPhone responsiva e funcional. |
| CA-018 | Recriar containers preserva dados. |
| CA-019 | 8h de inatividade encerra sessão. |
| CA-020 | Restaurar backup válido recupera aplicação e dados. |
| CA-021 | Dupla finalização não duplica registros ou baixas. |
| CA-022 | Acesso não autenticado bloqueado. |
| CA-023 | Salvar rascunho de 4 unidades reserva 4. |
| CA-024 | Editar quantidade atualiza reserva. |
| CA-025 | Descartar libera reserva. |
| CA-026 | Reiniciar containers preserva rascunhos e reservas. |
| CA-027 | Finalizar baixa físico e libera reserva própria. |
| CA-028 | Disputa pela última unidade: apenas uma reserva. |
| CA-029 | Consumo acima do livre bloqueado. |
| CA-030 | Inventário inferior às reservas exige tratamento. |
| CA-031 | Troca parcial movimenta só diferenças físicas. |
| CA-032 | Alterar categoria preserva relatórios históricos. |
| CA-033 | Desconto que zera venda bloqueia conclusão. |
| CA-034 | Cancelar sem retorno registra perdas sem aumentar estoque. |
| CA-035 | Repetir conclusão não duplica venda ou movimentos. |
| CA-036 | SKU duplicado bloqueado. |
| CA-037 | Saldo físico negativo rejeitado pelo PostgreSQL. |
| CA-038 | Reserva acima do físico bloqueada. |
| CA-039 | Exclusão de produto com histórico bloqueada. |
| CA-040 | Segundo cancelamento rejeitado. |
| CA-041 | Retirar última unidade zera saldo e valor. |
| CA-042 | Retorno a custo histórico recompõe custo médio. |
| CA-043 | Alterar categoria após venda mantém categoria histórica. |
| CA-044 | Inventário desatualizado exige reconferência. |
| CA-045 | Edição simultânea de rascunho detecta conflito de versão. |
| CA-046 | Reutilizar UUID idempotente com dados diferentes rejeita. |
| CA-047 | Falha em compra agrupada reverte tudo. |
| CA-048 | Rateio de desconto conserva centavos. |
| CA-049 | Troca sem complemento não gera novo recebimento. |
| CA-050 | Troca com complemento registra só diferença. |
| CA-051 | Cancelamento sem retorno registra perda sem nova baixa. |
| CA-052 | Cancelamento de mês anterior atualiza período original. |
| CA-053 | Restaurar backup com reservas mantém consistência. |
| CA-054 | Alteração de preço não muda relatório histórico. |
| CA-055 | iPhone sem rolagem horizontal global. |
| CA-056 | Menu lateral disponível no computador. |
| CA-057 | Exibir físico, reservado e disponível. |
| CA-058 | Exibir valores da venda antes da confirmação. |
| CA-059 | Salvar rascunho informa reserva. |
| CA-060 | Descartar informa liberação. |
| CA-061 | Quantidade inválida gera mensagem contextual. |
| CA-062 | Cancelamento mostra consequências físicas e comerciais. |
| CA-063 | Busca atualiza sem recarga integral desnecessária. |
| CA-064 | Dashboard distingue estoque atual de período comercial. |
| CA-065 | Recursos visuais funcionam sem internet. |
| CA-066 | Teclado alcança campos e ações essenciais. |
| CA-067 | Relatório vazio explica ausência de dados. |
| CA-068 | Envio repetido informa processamento e evita duplicidade. |
| CA-069 | Exportação no iPhone disponibiliza arquivo compatível. |
| CA-070 | Conflito de edição não sobrescreve silenciosamente. |
| CA-071 | Alternar claro/escuro. |
| CA-072 | Persistir preferência no perfil. |
| CA-073 | Legibilidade e contraste nos dois temas. |
| CA-074 | Logo original sem distorção. |
| CA-075 | Gráficos, formulários, tabelas e modais adaptam tema. |
| CA-076 | Logo, fontes e recursos visuais funcionam sem internet. |

## Cenários de referência (Dado / Quando / Então)

| US | Dado | Quando | Então |
| --- | --- | --- | --- |
| 023 | 10 un. a R$20 | Comprar 10 a R$30 | 20 un., custo R$25, valor R$500 |
| 023 | Compra agrupada | Um item falha | Rollback de todos os itens |
| 032 | F=10, R=0 | Reservar 4 | F=10, R=4, A=6 |
| 032 | A=6 | Outra venda tenta 7 | Rejeitar sem mutação |
| 033 | Rascunho reserva 4 | Reduzir para 2 | Liberar 2; sem movimento físico |
| 037 | Total 150 | Pix 100 + dinheiro 50 | Concluir; se soma 100, rejeitar |
| 037 | Reserva 3 | Concluir duas vezes | Uma baixa de 3, reserva zerada |
| 043 | Original 130, substituta 150 | Troca com complemento | Receber só 20, manter custos dos itens retidos |
| 043 | Original de mês anterior | Cancelar e substituir | Retirar original e registrar substituta na data da troca |
| 047 | F=10, R=8 | Contar 6 | Bloquear até resolver reservas |
| 047 | Versão 42 | Movimento para versão 43 | Solicitar reconferência |
| 010 | Tema escuro escolhido | Sair/entrar ou abrir outro dispositivo | Preferência persistida; automático segue dispositivo |

Acrescentar cenários de fronteira e falha por história antes de implementá-la, com referência a CA e RN. Não marcar homologação concluída por testes de protótipo.
