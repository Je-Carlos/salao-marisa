# Prompt — correção de não conformidades (copiar e preencher)

Corrija somente os achados [IDS_NC] da auditoria [REFERÊNCIA] da versão [VERSÃO] no repositório aberto. Leia AGENTS.md e critérios/roteiro relevantes. Confirme base e preserve trabalho alheio. Reproduza cada defeito quando possível, identifique causa raiz, escreva teste de regressão que falhe antes da correção quando aplicável, implemente correção mínima sem alterar baseline. Não desabilite validações, reduza cobertura ou troque stack para fazer testes passarem. Se for mudança de negócio ou modelo incompatível, proponha e aguarde aprovação da parte afetada.

Execute reteste direcionado e regressões necessárias, registrando comando, ambiente, commit, resultados antes/depois e evidência. Atualize relatório de NC, documentação e continuidade. Indique achados resolvidos, pendentes ou não reproduzidos, sem inventar resultados. Não avance versão nem faça deploy/merge/tag sem autorização; devolva para auditoria humana.
