# Escopo do MVP 1.0

Uma proprietária, um salão, um estoque; web responsiva em português brasileiro, BRL, America/Sao_Paulo. Hospedagem self-hosted Windows 11 ou Linux, containers Linux, PostgreSQL 18. Acesso por computador/notebook e iPhone na LAN ou VPN privada WireGuard; servidor ligado e não suspenso. Não exige internet para a operação local.

| Área | Incluído |
| --- | --- |
| Catálogo | Produtos, SKU automático, categorias, fornecedores, comercializável, preços, mínimo/desejado, variantes independentes |
| Estoque | Saldo inicial, compras individuais/agrupadas, saídas, custo médio, ajustes, estornos, inventários, reservas, reposição, produtos parados |
| Vendas | Comprador opcional, rascunhos persistentes, descontos, preço negociado, seis formas, pagamentos combinados, cancelamentos integrais, trocas vinculadas, data comercial anterior, lucro bruto |
| Dashboard | 17 indicadores, oito gráficos, nove filtros, organização predefinida |
| Relatórios | 10 de estoque (inclui parados), oito comerciais, CSV/XLSX |
| Administração | Login/logout, perfil, senha, recuperação local, sessões, preferências, estabelecimento, auditoria, estado de backup |
| UX | Logo original, preto/branco/dourado, claro/escuro/automático, responsivo, acessibilidade |
| Operação | HTTPS, WireGuard, backup diário, retenção 30 dias, recuperação alvo 24h, atualizações manuais |

## Fora do escopo

Cadastro de clientes (nome livre na venda é permitido); agenda, serviços, funcionários, comissões, filiais, múltiplos estoques, controle de contas a pagar/receber, fiado, parcelas/vencimentos, abertura/fechamento de caixa, conciliação, taxas, integrações bancárias e maquininhas, emissão fiscal e comprovante, PDF de relatórios, lotes, validade, quantidades fracionadas, leitor de barras, fotos de produtos, app nativo, notificações externas, valorização histórica, personalização estrutural do dashboard, 2FA inicial, sincronização offline entre dispositivos e múltiplos servidores.

## Controle de mudança

P0/P1/P2 são prioridades de execução, não autorização de retirar escopo. Mudanças funcionais devem ser aprovadas, registradas e refletidas nos requisitos, RN, ADRs, US e CA afetados. Não introduzir módulos futuros preventivamente.
