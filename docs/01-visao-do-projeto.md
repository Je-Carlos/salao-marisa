# Visão e registro de decisões

Objetivo: oferecer controle confiável de mercadorias, comercialização e análise gerencial para a proprietária. Sucesso: operar localmente sem internet, consultar saldos e resultados coerentes, realizar operações auditáveis e recuperar dados após falha. Não há meta de alta disponibilidade 24/7 nem de milhares de usuários.

## Decisões de negócio (DN)

| ID | Decisão consolidada |
| --- | --- |
| DN-001 | Uma proprietária como única usuária inicial. |
| DN-002 | Um estabelecimento. |
| DN-003 | Um estoque. |
| DN-004 | Produtos para venda e consumo interno. |
| DN-005 | Registrar vendas, valores e formas de pagamento. |
| DN-006 | Sem controle de lotes inicialmente. |
| DN-007 | Sem controle de validade inicialmente. |
| DN-008 | Identificação e pesquisa manual de códigos; sem leitor. |
| DN-009 | Quantidades inteiras. |
| DN-010 | Acesso local e remoto. |
| DN-011 | Hospedagem no computador do salão. |
| DN-012 | Bloquear estoque negativo. |
| DN-013 | PostgreSQL. |
| DN-014 | Docker. |
| DN-015 | Aplicação web. |
| DN-016 | Cadastro: nome, descrição, SKU, marca, categoria, fornecedor, custo, preço de venda, mínimo, observações. |
| DN-017 | SKU automático. |
| DN-018 | Categorias simples, sem subcategorias. |
| DN-019 | Fornecedores com nome e contato. |
| DN-020 | Venda e consumo interno compartilham o saldo. |
| DN-021 | Custo médio ponderado móvel. |
| DN-022 | Preço de venda manual. |
| DN-023 | Entradas individuais e compras agrupadas. |
| DN-024 | Saldo inicial no cadastro ou movimentação separada, com histórico. |
| DN-025 | Mínimo individual. |
| DN-026 | Ajuste individual e inventário completo. |
| DN-027 | Saídas: venda, consumo, perda, avaria, brinde, devolução ao fornecedor, ajuste e outros. |
| DN-028 | Exclusão de produto somente sem histórico de movimentos (respeitando demais vínculos). |
| DN-029 | Correções por estorno ou ajuste. |
| DN-030 | Variantes como produtos independentes. |
| DN-031 | Nome do comprador opcional. |
| DN-032 | Vendas apenas de produtos cadastrados. |
| DN-033 | Dinheiro, Pix, débito, crédito, transferência e outros. |
| DN-034 | Pagamentos combinados. |
| DN-035 | Cartão de crédito: apenas total e modalidade, sem parcelas. |
| DN-036 | Não permitir fiado; somente pagos ou aprovados pela operadora. |
| DN-037 | Descontos por item e geral. |
| DN-038 | Descontos em reais ou percentual. |
| DN-039 | Alterar preço apenas naquela venda. |
| DN-040 | Alertar venda abaixo do custo e exigir confirmação. |
| DN-041 | Cancelamento integral com retorno físico somente quando devolvido. |
| DN-042 | Troca por cancelamento/devolução e nova venda vinculada. |
| DN-043 | Sem comprovante inicialmente. |
| DN-044 | Sem taxas de maquininhas. |
| DN-045 | Faturamento, CMV, lucro bruto e margem bruta. |
| DN-046 | Resumo diário por forma de pagamento. |
| DN-047 | Data comercial anterior permitida; preservar data real. |
| DN-048 | Rascunhos de venda. |
| DN-049 | Dashboard geral como página inicial. |
| DN-050 | Sete indicadores de estoque (ver RF). |
| DN-051 | Dez indicadores de vendas (ver RF). |
| DN-052 | Mês atual como período padrão. |
| DN-053 | Nove filtros de período (ver RF). |
| DN-054 | Oito gráficos (ver RF). |
| DN-055 | Nove relatórios de estoque selecionados (ver RF). |
| DN-056 | Oito relatórios de vendas (ver RF). |
| DN-057 | Exportar CSV e XLSX. |
| DN-058 | Alertas internos ao dashboard e estoque. |
| DN-059 | Mínimo e desejado para sugestões de reposição. |
| DN-060 | Produtos sem movimentação com período configurável. |
| DN-061 | Somente valorização atual do estoque. |
| DN-062 | Cancelar retira totais válidos do período original; mostrar cancelamentos à parte. |
| DN-063 | Dashboard predefinido. |
| DN-064 | Windows 11 ou Linux (observação final ampliou escolha). |
| DN-065 | Computador de uso cotidiano do salão. |
| DN-066 | Ligado no expediente e algumas horas adicionais. |
| DN-067 | iPhone e computador/notebook. |
| DN-068 | VPN privada. |
| DN-069 | Domínio próprio: pendente. |
| DN-070 | Operação local sem internet. |
| DN-071 | Usuário e senha. |
| DN-072 | Sem 2FA inicialmente. |
| DN-073 | Recuperação administrativa local. |
| DN-074 | Sessão expira após 8 horas de inatividade. |
| DN-075 | Backup diário. |
| DN-076 | Destino externo: pendente. |
| DN-077 | Retenção dos últimos 30 dias. |
| DN-078 | RTO até 24 horas. |
| DN-079 | Restauração pelo responsável técnico. |
| DN-080 | Atualizações manuais pelo responsável técnico. |
| DN-081 | Auditoria de operações, cadastros, cancelamentos e acessos. |
| DN-082 | Configuração do estabelecimento, perfil, senha/segurança, preferências e consulta de backup. |
| DN-083 | Hardware: não informado. |
| DN-084 | Monólito modular. |
| DN-085 | SKU sequencial imutável PRD-000001. |
| DN-086 | Obrigatórios: nome, categoria, mínimo, desejado; preço para comercializáveis. Demais campos opcionais. |
| DN-087 | Indicador de produto comercializável. |
| DN-088 | Fornecedor preferencial no cadastro e efetivo na compra. |
| DN-089 | Regras de custeio de estornos/devoluções aprovadas (RN e dados). |
| DN-090 | Reservar estoque enquanto existir rascunho ativo. |
| DN-091 | Desconto individual antes do geral; rateio proporcional e arredondamento consistente. |
| DN-092 | Alerta abaixo do custo por item e total, com auditoria. |
| DN-093 | Não concluir venda zerada; usar brinde/cortesia. |
| DN-094 | Cancelamento com motivo, histórico e registro da devolução financeira quando aplicável. |
| DN-095 | Trocas vinculadas com ajuste líquido de estoque. |
| DN-096 | Perdas em cancelamento separadas. |
| DN-097 | Vendas retroativas sem recálculo histórico do estoque; proibir datas comerciais futuras. |
| DN-098 | Inventário permite movimentação, reconferir quando necessário. |
| DN-099 | Desejado >= mínimo; inativos com saldo integram estoque, sem sugestão de compra. |
| DN-100 | Preservar categoria histórica na venda. |
| DN-101 | Sessões simultâneas permitidas. |
| DN-102 | HTTPS local/remoto, PostgreSQL privado, segredos protegidos, logs rotacionados, backups automáticos. |
| DN-103 | Git, documentação, migrations, testes e procedimentos de operação/recuperação. |

DN-069, DN-076 e DN-083 são pendências, não decisões resolvidas. Validações posteriores de arquitetura, modelagem, UX e planejamento: ver ADRs, dados, UX e plano.
