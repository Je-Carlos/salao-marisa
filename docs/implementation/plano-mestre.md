# Plano mestre de implementação — Handoff

## Autoridade e responsabilidade

O usuário aprova negócio, mudanças de escopo, marcos, merge/tag e produção. ChatGPT (projeto de planejamento) consolida requisitos, arquitetura, UX, roteiros e análise das evidências trazidas pelo usuário. Codex trabalha no repositório, implementa, testa, corrige, documenta comandos reais e, quando explicitamente autorizado, executa implantação. Não presumir acesso compartilhado, sincronização automática entre conversas, credenciais ou disponibilidade de hardware.

## Fonte de verdade

Baseline: [escopo](../02-escopo.md), [RF](../03-requisitos-funcionais.md), [RNF](../04-requisitos-nao-funcionais.md), [RN](../05-regras-de-negocio.md), [CA](../06-criterios-de-aceitacao.md), [arquitetura](../07-arquitetura.md), [modelo](../08-modelagem-de-dados.md), [UX](../09-ux-ui.md), [ADRs](../adr/README.md). [Backlog](../10-backlog.md) e [plano](../11-plano-de-implementacao.md) determinam escopo e dependências. [Rastreabilidade](../16-rastreabilidade.md) liga CA a US; [pendências](../17-pendencias-e-revisoes.md) registram lacunas. Roteiros deste handoff refinam execução, não autorizam alteração da baseline. Em conflito, não resolver regra de negócio por conta própria: apresentar alternativas, impacto e solicitar decisão. Decisão explícita mais recente registrada e aprovada prevalece; preservar histórico. Models e migrations são fonte física depois de implementados, não substituem regras.

## Ciclo por entrega

1. **Contexto:** identificar repositório, branch, commit, diff e instruções locais. Ler documentação e confirmar versão alvo; não presumir que tarefas estão concluídas. Se houver trabalho alheio, preservar e comunicar conflitos.
2. **DoR:** selecionar histórias cujas dependências estão prontas; mapear RN/RF/CA; revisar pendências; dividir em fatias verticais testáveis; apresentar plano curto e bloqueios. Trabalhar no que for independente sem decidir questões bloqueantes.
3. **Implementação:** branch temporária, mudanças mínimas, serviços explícitos e migrations revisáveis; testes no mesmo incremento. Não adiantar módulos desnecessários. Não alterar arquivos fora do escopo ou executar deploy automático.
4. **Validação:** executar comandos reais, guardar evidência sanitizada, verificar regressão, segurança, integridade, interface e dados. Identificar ambiente/commit/versões. Classificar cada verificação PASS, FAIL, BLOCKED, NOT_RUN ou N/A justificado; não transformar smoke parcial em aceite completo. Falha de infraestrutura não é teste aprovado.
5. **Auditoria:** revisar diff e teste contra baseline, registrar achados por severidade e reproduzir quando possível. Separar observações de defeitos. Corrigir em mudança mínima e retestar; não enfraquecer testes para passar.
6. **Gate:** relatório, checklist, rastreabilidade e continuidade entregues. Usuário valida a promoção; não iniciar próxima entrega sem instrução. Commit/PR conforme autorização, sem merge/tag antecipados; main estável. GitHub Issues/Projects é estado oficial quando disponível; não duplicar status manualmente no backlog.

## Dependências e exceções documentadas

Sequência v0.1 → v0.2 → v0.3 → v0.4 → v0.5 → v0.6 → v0.7 → v0.8 → v0.9 → v1.0. Dentro do marco, ordem por dependências, não por número. US-028 inicia junto com US-023; US-020 e 029 só completam após reservas; US-060 depende de US-062; US-073 inicia antes da homologação. US-040–043 não podem disponibilizar cancelamento incompleto. Segurança/backup começam na fundação; validação operacional se completa na v0.8 e v0.9. CA de venda/relatórios em histórias anteriores são referências futuras, não testes completos já executáveis. Repetir regressões nos marcos seguintes.

## Gates e evidência

- Gate de incremento: todas US previstas e aceitação local verificadas, DoD e CI aplicáveis, regressão, nenhuma falha impeditiva. Critério obrigatório não executado/bloqueado impede promover a entrega afetada; aprovação humana necessária para tag. Limitações de ambiente explicitadas. Testes de integração não substituídos por mocks/SQLite.
- Gate v0.9: CA-001–076, cobertura definida e medida, homologação em PC/iPhone físico, hardware, VPN/LAN/TLS, restore real e RPO/RTO medidos, manuais e aceitação humana. Não usar N/A para requisito obrigatório não testado.
- Gate v1.0: autorização explícita e separada de deploy, backup externo e restauração testados, host identificado, procedimento de atualização e rollback revisado, estoque inicial conferido pelo usuário, smoke e documentação final. Produção nunca por mera aprovação de documentação ou CI.

## Riscos e segurança da execução

Não versionar segredos, dumps, dados reais ou logs identificáveis. Sanitizar evidências; não colar saída de `docker compose config` sem revisar. Ações remotas (criar repo, issues, PR, merge/tag/push), instalação no host, importação real, alteração de firewall/VPN, uso de credenciais e operações destrutivas exigem autorização compatível. Nunca apagar volumes ou sobrescrever produção como atalho. Se ambiente não permitir executar Docker/GitHub/Playwright/PG, registrar limitação, comandos pendentes e evidências disponíveis; não alterar stack para contornar. Não usar dados reais em testes. Nenhum prazo é estimado antes de conhecer capacidade e ambiente.

## Evidências e continuidade

Guardar relatórios sanitizados por release em `docs/implementation/evidence/<versao>/` (criar somente quando houver execução), ou linkar PR/CI/issue. Usar [modelos](README.md). Não commitar artefatos volumosos ou sensíveis. Registrar commit base/final, branch, última US, próximos passos, falhas, pendências e comandos reproduzíveis. Não declarar implementação concluída com base no protótipo HTML. Antes de nova sessão, confrontar registro com `git status` e histórico real. Se divergir, preservar trabalho e reconciliar.

## Decisões de handoff

Os status de evidência, gates de autorização e formato dos relatórios são convenções operacionais propostas neste pacote para executar com segurança a metodologia aprovada; não mudam requisitos. Toda nova decisão de negócio precisa de aprovação. Não há cronograma ou execução prévia presumida.
