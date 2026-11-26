# Matriz de homologação CA-001–076

Versão/commit: [ ] · Ambiente: [ ] · Data: [ ] · Revisor: [ ]

Fonte: [critérios aprovados](../../06-criterios-de-aceitacao.md). Estado inicial NOT_RUN; preencher com teste/comando, resultado, evidência e eventual NC/reteste. PASS só com evidência; N/A precisa de justificativa e aceite, não se aplica a requisitos obrigatórios não testados. Não duplicar status de issues.

| CA | Resultado esperado | Status inicial | Teste/evidência | NC/reteste |
| --- | --- | --- | --- | --- |
| CA-001 | Compra de 10 unidades aumenta saldo corretamente. | NOT_RUN | | |
| CA-002 | Compras com custos distintos recalculam custo médio. | NOT_RUN | | |
| CA-003 | Venda acima do saldo disponível é bloqueada. | NOT_RUN | | |
| CA-004 | Consumo interno reduz estoque sem faturamento. | NOT_RUN | | |
| CA-005 | Finalização registra itens, pagamentos e movimentos em uma transação. | NOT_RUN | | |
| CA-006 | Falha na conclusão não persiste alterações parciais. | NOT_RUN | | |
| CA-007 | Alteração de preço cadastrado preserva vendas antigas. | NOT_RUN | | |
| CA-008 | Salvar/retomar rascunho recupera dados sem venda concluída. | NOT_RUN | | |
| CA-009 | Pagamentos divergentes bloqueiam conclusão. | NOT_RUN | | |
| CA-010 | Venda abaixo do custo exige confirmação explícita. | NOT_RUN | | |
| CA-011 | Cancelamento preserva histórico e ajusta indicadores. | NOT_RUN | | |
| CA-012 | Devolução repõe apenas unidades elegíveis. | NOT_RUN | | |
| CA-013 | Inventário gera ajustes e preserva contagens. | NOT_RUN | | |
| CA-014 | Atingir mínimo gera alerta de reposição. | NOT_RUN | | |
| CA-015 | Exportar inclui todos os registros filtrados. | NOT_RUN | | |
| CA-016 | Sem internet, LAN operacional continua funcionando. | NOT_RUN | | |
| CA-017 | Interface iPhone responsiva e funcional. | NOT_RUN | | |
| CA-018 | Recriar containers preserva dados. | NOT_RUN | | |
| CA-019 | 8h de inatividade encerra sessão. | NOT_RUN | | |
| CA-020 | Restaurar backup válido recupera aplicação e dados. | NOT_RUN | | |
| CA-021 | Dupla finalização não duplica registros ou baixas. | NOT_RUN | | |
| CA-022 | Acesso não autenticado bloqueado. | NOT_RUN | | |
| CA-023 | Salvar rascunho de 4 unidades reserva 4. | NOT_RUN | | |
| CA-024 | Editar quantidade atualiza reserva. | NOT_RUN | | |
| CA-025 | Descartar libera reserva. | NOT_RUN | | |
| CA-026 | Reiniciar containers preserva rascunhos e reservas. | NOT_RUN | | |
| CA-027 | Finalizar baixa físico e libera reserva própria. | NOT_RUN | | |
| CA-028 | Disputa pela última unidade: apenas uma reserva. | NOT_RUN | | |
| CA-029 | Consumo acima do livre bloqueado. | NOT_RUN | | |
| CA-030 | Inventário inferior às reservas exige tratamento. | NOT_RUN | | |
| CA-031 | Troca parcial movimenta só diferenças físicas. | NOT_RUN | | |
| CA-032 | Alterar categoria preserva relatórios históricos. | NOT_RUN | | |
| CA-033 | Desconto que zera venda bloqueia conclusão. | NOT_RUN | | |
| CA-034 | Cancelar sem retorno registra perdas sem aumentar estoque. | NOT_RUN | | |
| CA-035 | Repetir conclusão não duplica venda ou movimentos. | NOT_RUN | | |
| CA-036 | SKU duplicado bloqueado. | NOT_RUN | | |
| CA-037 | Saldo físico negativo rejeitado pelo PostgreSQL. | NOT_RUN | | |
| CA-038 | Reserva acima do físico bloqueada. | NOT_RUN | | |
| CA-039 | Exclusão de produto com histórico bloqueada. | NOT_RUN | | |
| CA-040 | Segundo cancelamento rejeitado. | NOT_RUN | | |
| CA-041 | Retirar última unidade zera saldo e valor. | NOT_RUN | | |
| CA-042 | Retorno a custo histórico recompõe custo médio. | NOT_RUN | | |
| CA-043 | Alterar categoria após venda mantém categoria histórica. | NOT_RUN | | |
| CA-044 | Inventário desatualizado exige reconferência. | NOT_RUN | | |
| CA-045 | Edição simultânea de rascunho detecta conflito de versão. | NOT_RUN | | |
| CA-046 | Reutilizar UUID idempotente com dados diferentes rejeita. | NOT_RUN | | |
| CA-047 | Falha em compra agrupada reverte tudo. | NOT_RUN | | |
| CA-048 | Rateio de desconto conserva centavos. | NOT_RUN | | |
| CA-049 | Troca sem complemento não gera novo recebimento. | NOT_RUN | | |
| CA-050 | Troca com complemento registra só diferença. | NOT_RUN | | |
| CA-051 | Cancelamento sem retorno registra perda sem nova baixa. | NOT_RUN | | |
| CA-052 | Cancelamento de mês anterior atualiza período original. | NOT_RUN | | |
| CA-053 | Restaurar backup com reservas mantém consistência. | NOT_RUN | | |
| CA-054 | Alteração de preço não muda relatório histórico. | NOT_RUN | | |
| CA-055 | iPhone sem rolagem horizontal global. | NOT_RUN | | |
| CA-056 | Menu lateral disponível no computador. | NOT_RUN | | |
| CA-057 | Exibir físico, reservado e disponível. | NOT_RUN | | |
| CA-058 | Exibir valores da venda antes da confirmação. | NOT_RUN | | |
| CA-059 | Salvar rascunho informa reserva. | NOT_RUN | | |
| CA-060 | Descartar informa liberação. | NOT_RUN | | |
| CA-061 | Quantidade inválida gera mensagem contextual. | NOT_RUN | | |
| CA-062 | Cancelamento mostra consequências físicas e comerciais. | NOT_RUN | | |
| CA-063 | Busca atualiza sem recarga integral desnecessária. | NOT_RUN | | |
| CA-064 | Dashboard distingue estoque atual de período comercial. | NOT_RUN | | |
| CA-065 | Recursos visuais funcionam sem internet. | NOT_RUN | | |
| CA-066 | Teclado alcança campos e ações essenciais. | NOT_RUN | | |
| CA-067 | Relatório vazio explica ausência de dados. | NOT_RUN | | |
| CA-068 | Envio repetido informa processamento e evita duplicidade. | NOT_RUN | | |
| CA-069 | Exportação no iPhone disponibiliza arquivo compatível. | NOT_RUN | | |
| CA-070 | Conflito de edição não sobrescreve silenciosamente. | NOT_RUN | | |
| CA-071 | Alternar claro/escuro. | NOT_RUN | | |
| CA-072 | Persistir preferência no perfil. | NOT_RUN | | |
| CA-073 | Legibilidade e contraste nos dois temas. | NOT_RUN | | |
| CA-074 | Logo original sem distorção. | NOT_RUN | | |
| CA-075 | Gráficos, formulários, tabelas e modais adaptam tema. | NOT_RUN | | |
| CA-076 | Logo, fontes e recursos visuais funcionam sem internet. | NOT_RUN | | |
