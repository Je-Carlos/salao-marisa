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
| Precisão | NUMERIC(18,6) custo unitário, NUMERIC(24,6) total interno; definir se total de compra arredondado 2 casas é fonte de custo e reconciliar com movimentos de 6, evitar overflow por limites de quantidade/valor; rejeitar NaN/Inf | Antes de US-023 |
| Estornos | Último movimento exato quando possível; compensação após outros movimentos exige algoritmo, limites de retorno ao fornecedor e vínculo a compra original | US-027 |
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
