# Requisitos funcionais

IDs originais preservados; detalhes complementares consolidados nas RN, indicadores, relatórios e backlog. RF-VEN-011 retirado. RF-DAS-008 permanece proposta de atalho, não um novo gráfico obrigatório.

## AUT

| ID | Requisito |
| --- | --- |
| RF-AUT-001 | Login |
| RF-AUT-002 | Logout |
| RF-AUT-003 | Alteração de senha |
| RF-AUT-004 | Recuperação administrativa local |
| RF-AUT-005 | Perfil da proprietária |

## EST

| ID | Requisito |
| --- | --- |
| RF-EST-001 | Cadastrar produto e saldo associado |
| RF-EST-002 | Editar produto |
| RF-EST-003 | Inativar, reativar ou excluir quando elegível |
| RF-EST-004 | Gerenciar categorias |
| RF-EST-005 | Gerenciar fornecedores |
| RF-EST-006 | Registrar entradas individuais ou agrupadas |
| RF-EST-007 | Registrar consumo interno |
| RF-EST-008 | Registrar perda, avaria, brinde, devolução ao fornecedor e outras saídas |
| RF-EST-009 | Ajustar estoque e valor com justificativa |
| RF-EST-010 | Consultar saldo físico, reservado e disponível |
| RF-EST-011 | Consultar histórico de movimentações e estornos |
| RF-EST-012 | Configurar mínimo e desejado |
| RF-EST-013 | Alertar sobre saldo livre baixo ou zerado |
| RF-EST-014 | Pesquisar por SKU, nome, marca e categoria |
| RF-EST-015 | Ajuste individual e inventário completo com reconferência |
| RF-EST-016 | Controlar custo médio e preço de venda |

## VEN

| ID | Requisito |
| --- | --- |
| RF-VEN-001 | Criar venda |
| RF-VEN-002 | Adicionar múltiplos produtos comercializáveis |
| RF-VEN-003 | Calcular totais |
| RF-VEN-004 | Registrar modalidades de pagamento |
| RF-VEN-005 | Descontos por item e geral em reais ou percentual |
| RF-VEN-006 | Baixa automática na conclusão |
| RF-VEN-007 | Cancelar integralmente com justificativa |
| RF-VEN-008 | Registrar retornos e perdas |
| RF-VEN-009 | Consultar histórico |
| RF-VEN-010 | Consultar detalhes |
| RF-VEN-011 | FORA DO ESCOPO: comprovante (ID preservado) |
| RF-VEN-012 | Calcular lucro bruto e margem |
| RF-VEN-013 | Nome do comprador opcional |
| RF-VEN-014 | Pagamentos combinados |
| RF-VEN-015 | Alterar preço somente na venda |
| RF-VEN-016 | Alertar abaixo do custo por item e total |
| RF-VEN-017 | Data comercial anterior |
| RF-VEN-018 | Salvar rascunhos reservando estoque |
| RF-VEN-019 | Retomar rascunhos |
| RF-VEN-020 | Descartar preservando histórico e liberando reservas |
| RF-VEN-021 | Resumo diário por modalidade |
| RF-VEN-022 | Pesquisar e filtrar vendas |

## DAS

| ID | Requisito |
| --- | --- |
| RF-DAS-001 | Total de produtos ativos |
| RF-DAS-002 | Produtos com estoque baixo |
| RF-DAS-003 | Produtos sem estoque disponível |
| RF-DAS-004 | Valor de custo do estoque |
| RF-DAS-005 | Valor potencial de venda |
| RF-DAS-006 | Vendas por período |
| RF-DAS-007 | Produtos mais vendidos |
| RF-DAS-008 | Movimentações recentes / acesso ao histórico (proposta anterior de atalho) |
| RF-DAS-009 | Exportação CSV e XLSX via relatórios |

## Complementos aprovados (sem novos IDs históricos)

Estoque: estoque desejado, sugestões de compra, produtos parados, reserva persistente, ajustes de custo e devolução ao fornecedor. Vendas: troca vinculada, eventos de pagamento, registro de reembolso ou justificativa formal de ausência. Administração: editar estabelecimento, preferências (claro/escuro/automático, densidade, menu), consulta de auditoria e backup. Segurança: sessão de 8h de inatividade, simultâneas. Dashboard: padrão mês atual, estrutura fixa e filtros; valor do estoque sempre atual.

## Indicadores

| ID | Indicador / cálculo |
| --- | --- |
| IND-EST-001 | Produtos ativos: contagem de cadastros ativos |
| IND-EST-002 | Unidades em estoque: soma física (exibir livre e reservado como complementos) |
| IND-EST-003 | Estoque baixo: ativos com livre positivo <= mínimo |
| IND-EST-004 | Sem estoque disponível: ativos com livre = 0; distinguir físico zerado de totalmente reservado |
| IND-EST-005 | Valor de custo: soma stock_value, inclusive inativos com saldo |
| IND-EST-006 | Valor potencial de venda: físico × preço para ativos comercializáveis |
| IND-EST-007 | Lucro potencial: valor potencial menos custo do mesmo subconjunto de produtos |

| ID | Indicador / cálculo |
| --- | --- |
| IND-VEN-001 | Faturamento bruto: preços praticados × quantidades, vendas COMPLETED |
| IND-VEN-002 | Faturamento após descontos e cancelamentos: soma net_total de COMPLETED |
| IND-VEN-003 | Quantidade de vendas válidas |
| IND-VEN-004 | Quantidade de unidades vendidas em vendas válidas |
| IND-VEN-005 | CMV: soma custo histórico de itens válidos |
| IND-VEN-006 | Lucro bruto: faturamento válido menos CMV |
| IND-VEN-007 | Margem bruta: lucro bruto / faturamento válido × 100 |
| IND-VEN-008 | Ticket médio: faturamento válido / número de vendas válidas |
| IND-VEN-009 | Descontos concedidos: individuais + geral, vendas válidas |
| IND-VEN-010 | Vendas canceladas: contagem pela data do cancelamento |

Monetários sem dados = zero; divisões sem denominador = indisponível. Rascunhos excluídos. Lucro bruto não é lucro líquido; perdas de cancelamento à parte. Valores potenciais não são receita realizada.

## Gráficos e filtros

Oito gráficos: evolução do faturamento; evolução do lucro bruto; vendas por modalidade; produtos mais vendidos; categorias mais vendidas; produtos mais lucrativos; valor de estoque por categoria; entradas e saídas. Rankings de vendas por unidades, lucratividade por lucro bruto (detalhe proposto). Período padrão mês atual. Filtros: hoje, ontem, semana atual (segunda até hoje), mês atual, mês anterior, últimos 7 e 30 dias inclusivos, ano atual, personalizado. Datas comerciais para vendas, data de cancelamento para cancelamentos, data efetiva para movimentos, data de compra para compras; estoque atual independente do período. Intervalos de timestamps devem usar limites locais semiabertos convertidos a UTC.

## Relatórios

| ID | Relatório |
| --- | --- |
| REL-EST-001 | Posição atual |
| REL-EST-002 | Estoque baixo ou zerado |
| REL-EST-003 | Histórico de movimentações |
| REL-EST-004 | Histórico de compras |
| REL-EST-005 | Custos de aquisição |
| REL-EST-006 | Consumo interno |
| REL-EST-007 | Perdas, avarias e brindes (inclui perdas de cancelamento identificadas separadamente) |
| REL-EST-008 | Inventários |
| REL-EST-009 | Sugestão de reposição |
| REL-EST-010 | Produtos sem movimentação (derivado da DN-060) |

| ID | Relatório |
| --- | --- |
| REL-VEN-001 | Vendas detalhadas |
| REL-VEN-002 | Resumo diário por forma de pagamento |
| REL-VEN-003 | Vendas por produto |
| REL-VEN-004 | Vendas por categoria histórica |
| REL-VEN-005 | Lucratividade por produto |
| REL-VEN-006 | Lucratividade por período |
| REL-VEN-007 | Descontos concedidos |
| REL-VEN-008 | Vendas canceladas |

Exportação respeita filtros e inclui todas as linhas, não só página visível; CSV UTF-8, formato regional a validar, XLSX com datas e números tipados. Neutralizar entradas textuais que possam ser interpretadas como fórmulas. Resumo comercial usa sale_payments das vendas válidas; eventos de recebimento/reembolso usam payment_events por data efetiva, sem duplicar valores reaproveitados.
