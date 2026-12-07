# Pendências, ambiguidades e refinamentos

As decisões aprovadas foram preservadas. Os pontos abaixo são explicitamente abertos ou refinamentos técnicos propostos, não novos requisitos aprovados.

| Tema | Resolução esperada | Gate |
| --- | --- | --- |
| Hardware/OS/horários | CPU, RAM, disco, Windows ou Linux definitivo, suspensão/startup | Dimensionamento e produção |
| WireGuard/CGNAT/domínio | Endpoint alcançável, DNS local, certificado e roteador, custo eventual | Antes de acesso remoto |
| Backup externo | Destino, criptografia/chaves, horário, retenção operacional e teste | Antes de produção |
| RPO/RTO | Medir restore e janela de perda; 24h não é garantia | Homologação |
| Licenciamento/GitHub | Dono do repo, acesso, licença e plano | US-001 |
| Versões/roles/volume PG18 | Fixar patches, validar imagem/paths, grants e migrations | v0.1 |
| Auditoria | Prazo de retenção, privacidade, acesso | v0.8, antes de produção |
| Tema | Padrão inicial automático é sugestão; cores semânticas dark a testar | US-010 |
| Favicon/fontes | Versão reduzida da logo, fontes locais/licenças | v0.2 |
| Protótipo | HTML demonstração, não app; Safari físico e acessibilidade pendentes | Homologação |
| Pesquisa manual | Q01 definiu cadastro/pesquisa manual de código de barras; Q02 aprovou SKU sem campo explícito de código de barras separado. Não criar scanner; confirmar se código adicional manual é necessário | Antes de US-016 |
| Exclusão de produto | Saldo 1:1 protegido não deve impedir exclusão legítima; remover saldo dependente atomicamente. Rascunho descartado mantém FK: definir tratamento quando sem movimentos mas com histórico de rascunho | US-020 |
| Precisão | Decisão fechada em 01/12/2026: total da linha em centavos é fonte do valor incorporado; unitário informado é referência. Validar limites de quantidade, valor e média; rejeitar NaN/Inf. Evidência de implementação pendente | US-023 |
| Estornos | Decisão fechada em 01/12/2026: exato integral do último elegível; compensações integrais/parciais ao custo atual e vinculadas, entrada sem saldo exige custo. Devolução limitada à compra líquida de origem e livre. Evidência pendente | US-027 |
| Ajuste exclusivo de custo | Restringir zero unidades e valor não zero, F=0 implica V=0; justificar e auditar | US-025 |
| Idempotência e locks | Ordem global consistente em todos os fluxos; testar criação concorrente da chave, deadlocks, revisão de produto sob lock | US-006/028 |
| Inventário | Versão capturada no momento da contagem, detecção de alteração durante contagem e tratamento explícito de reservas | US-046 |
| Trocas | Conservar custos em devolução parcial e sucessiva, definir origem/modalidade de pagamento reaproveitado e alocação em cadeia. Modelo aprovado possui valores agregados, avaliar vínculo adicional via migration se necessário | US-043 |
| Cancelamento sem reembolso | Justificativa formal obrigatória; não confundir faturamento cancelado com recebimento real retido. Definir reconciliação por modalidade, sem contas a receber | US-042/043 |
| Categorias históricas | Preservar ID e nome snapshot; definir agrupamento quando categoria renomeada | US-052 |
| Relatórios | Definir separador CSV regional, ranking/agrupamento, inatividade sem movimentos desde cadastro, filtros e limites temporais | US-050–053 |
| Segurança | Rate limit concreto, política de sessão/polling e reset, TLS e grants | US-007/066 |
| Performance | Metas numéricas e benchmark dependem do hardware | US-069 |

## Correções de consistência documental

RN-040 antiga (sem reserva) explicitamente superada por DN-090 e ADR-012; CA de reserva preservados. Tailscale substituído por WireGuard. Monograma conceitual e rosé substituídos pelo SVG original e paleta aprovada; tema escuro e automático incluídos. RF-VEN-011 retirado, ID preservado. RNF-001–012 não reconstruídos sem fonte explícita. Contagens 103 DN (incluindo pendências), 79 RN (uma superada), 21 entidades, 37 UI, 18 ADRs, 73 US, 76 CA. Critérios adicionais por US e rastreabilidade são elaboração de planejamento, não evidências executadas.

## Decisões de execução de 26/11/2026

- Somente SKU automático, sem campo de código de barras adicional.
- Avanço técnico autorizado até v0.3.0 após testes de cada marco; aceite humano conjunto final, sem merge, tags ou produção automática.
- Codex CLI local substitui todas as referências operacionais a Claude; sem chamadas diretas a APIs de LLM.
- Jean prepara Docker local; falta de acesso real bloqueia os gates de infraestrutura.
- Defaults: tema automático, paginação 25, rate limit cinco falhas por usuário/IP em 15 minutos.

## Decisões de execução de 01/12/2026

Jean aprovou o plano e pediu sua implementação na branch v0.4.0. As quatro escolhas de negócio foram: total de linha em centavos como valor incorporado; compensação ao custo médio atual; devolução limitada à compra de origem; correções integrais ou parciais. Detalhes, limites e regressões estão no roteiro v0.4.0. Não há autorização de merge, tag ou produção nem de avanço à v0.5.

## Decisões de execução de 06/12/2026 — v0.5.0

Jean autorizou o planejamento e a execução da v0.5.0 e fechou as quatro pendências do roteiro:

- **1A:** desconto geral rateado por maiores restos, desempate por ID estável, soma exata em centavos.
- **2A:** inativação ou remoção de comercialização bloqueada enquanto houver reserva ativa; exigir resolução explícita dos rascunhos.
- **3A:** qualquer venda ou item histórico, inclusive rascunho descartado, bloqueia exclusão do produto; somente inativar.
- **4A:** confirmação abaixo do custo vinculada a valores, itens, ator e versão, no padrão de token assinado da v0.4.0; qualquer mudança exige nova revisão.

Escopo autorizado: US-020 e US-029–039, branch `feature/v0.5.0-vendas`. Merge, tag, produção e v0.6.0 dependem de autorização separada.

## Decisões de execução de 06/12/2026 — v0.6.0

Jean autorizou a implementação da v0.6.0 na branch `feature/v0.6.0-operacoes-avancadas`. Decisões tomadas durante a execução, registradas para revisão:

- Cancelamento grava decomposição em `sale_cancellation_items`; retornado usa `SALE_RETURN` ao custo histórico, perdido não movimenta e item mantido só existe em troca.
- Reembolso efetivado vira `PaymentEvent` REFUND na venda original; ausência exige justificativa. Reembolso não pode exceder o total da venda.
- Troca reaproveita pagamentos da original até o menor valor entre original e substituta, preservando modalidade e vínculo por `origin_payment`; somente o complemento gera novo recebimento. Troca mais barata registra REFUND automático da diferença; justificativa é opcional.
- Item mantido e unidade nova do mesmo produto ocupam uma única linha, com preço do item novo e desconto fixo que conserva o valor já pago.
- Inventário cria `InventorySession` e `InventoryCount`, recaptura versão a cada contagem, exige reconferência após movimento e bloqueia contagem menor que o reservado sem cancelar rascunhos.
- Contagem positiva com físico zero exige ajuste de custo prévio; o inventário não inventa custo médio sem referência.
- Correções da revisão independente em 07/12/2026: unidade perdida continua cobrada na substituta e não gera reembolso automático; reembolso de cancelamento limitado ao valor retornado e à modalidade original; troca sem diferença rejeitada; item novo abaixo do custo exige confirmação; correção manual de movimento de venda bloqueada; cada contagem incrementa a versão da sessão; trigger só aceita INSERT de REFUND em venda concluída e exige decomposição para cancelar.

Merge autorizado em 06/12/2026 e integrado na main em `060323a`; tag, produção e v0.7.0 seguem pendentes.

## Decisões de execução de 07/12/2026 — v0.7.0

Jean autorizou o planejamento e a implementação da v0.7.0 na branch `feature/v0.7.0-relatorios`.

- Abordagem 1: app `reports` novo e somente leitura; nenhuma escrita em vendas ou estoque.
- CSV UTF-8 com separador `;`. XLSX via OpenPyXL com datas e números tipados.
- Produtos sem movimentação medidos em dias desde o último movimento, com presets 15/30/60/90/180 e padrão 30.
- Dashboard passa a ser a rota `/`; estoque atual não sofre filtro temporal.
- Sem entidade nova e sem migration de negócio; a fonte continua sendo models existentes.

Merge, tag, produção e v0.8.0 dependem de autorização separada. Merge autorizado em 07/12/2026 e integrado na main em `8aca0e1`; tag, produção e v0.8.0 seguem pendentes.

## Decisões de execução de 07/12/2026 — Design System 2.0

Jean autorizou a criação de branch separada e a execução do refresh visual em 07/12/2026. A implementação está em `design/ui-refresh`, a partir de `d0b58d7` (v0.7.0). Não há merge, tag ou deploy de produção.

- `DESIGN.md` na raiz é a especificação aprovada; `docs/09-ux-ui.md` foi alinhado e `AGENTS.md` passou a remeter ao documento.
- A direção preserva os tokens aprovados, o logo original sobre branco, Playfair/Inter locais e os temas claro/escuro/automático. Dourado é acento, não preenchimento dominante.
- O refresh usa somente Django Templates, Bootstrap 5.3.3, CSS próprio, JS nativo, Lucide 0.468.0 e Chart.js local. Nenhuma dependência de runtime foi adicionada.
- O shell, componentes, dashboard, relatórios, catálogo, estoque, vendas, login, preferências e erros foram atualizados sem alterar modelos, migrações, cálculos, permissões, endpoints ou contratos de formulários.
- Corrigido o gráfico que não renderizava por JSON serializado duas vezes; os oito gráficos agora têm alternativa textual e estado vazio.
- A navegação atual passou a ser resolvida no servidor, com um único `aria-current`; o logo deixou de ser distorcido.
- Gate determinístico `tests/gate/test_design_system.py` cobre tokens, contraste, fontes, logo, shell, gráficos e contratos HTMX. Casos de eval local em `tools/evals/design.json`.
- Evidências, matriz e limitações em `docs/implementation/evidence/design-2.0/`. Homologação humana e decisão de merge continuam pendentes.

## Decisões de execução de 07/12/2026 — valores, custos e revisão de venda

- Custo unitário de compra continua aceitando até 6 casas; a preferência "Exibição dos custos" em Aparência alterna a visualização entre arredondar (2 casas, padrão) e mostrar completo (6 casas).
- Exportações CSV e XLSX arredondam custos para 2 casas, junto com as telas.
- Revisão de venda começa com uma linha de pagamento, valor total preenchido e forma de pagamento em branco.
- Preço de venda e custo unitário aparecem juntos em produto, posição, venda e revisão; o detalhe do produto inclui lucro unitário.
- Campos de dinheiro têm máscara de 2 casas; o custo unitário fica fora da máscara.
- O resumo da venda é estimado em tempo real no navegador; o servidor continua sendo a autoridade do rateio e do total.

## Decisões de execução de 07/12/2026 — linhas removíveis e troco

- Compra começa com uma linha e permite adicionar e remover; a última linha visível não pode ser removida. O servidor ignora linhas marcadas para remoção e exige ao menos um item.
- Venda segue o mesmo padrão, com remoção de itens e resumo recalculado sem as linhas removidas.
- Pagamento em dinheiro pode registrar valor recebido e troco. `sale_payments` ganhou `received_amount` e `change_amount`, com constraints de par, cobertura e vínculo com CASH; migration `sales.0006`.
- O troco é recebido menos o valor creditado; não altera o total da venda, aparece no detalhe e no relatório de pagamentos (colunas Recebido e Troco).
- PIX, débito, crédito, transferência e outro não aceitam recebido nem troco.
- Nenhuma aplicação em produção; o banco de demonstração recebeu a migration.
