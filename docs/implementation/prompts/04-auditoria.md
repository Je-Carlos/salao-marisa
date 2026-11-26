# Prompt — auditoria de implementação (copiar e preencher)

Audite a entrega [VERSÃO] no commit/branch [REF] comparando com base [REF_BASE], roteiro da entrega, AGENTS.md, baseline, ADRs, CA, US e pendências. Faça revisão independente do relatório do implementador. Nesta fase não altere código; não execute comandos destrutivos nem acesso a produção. Leia diff, migrations, services, templates e testes relevantes. Reexecute verificações não destrutivas possíveis em ambiente isolado e identifique resultados não reproduzíveis.

Priorize invariantes F/R/V, idempotência, concorrência, custo/centavos, históricos, pagamentos/trocas, autorização, exposição de portas, segredos, backup/restore e requisitos UX aplicáveis. Verifique ausência de escopo extra, alterações silenciosas, testes enfraquecidos e evidência insuficiente. Para cada achado: severidade (crítica/alta/média/baixa), arquivo/linha ou referência, US/RN/CA/ADR, evidência/reprodução, impacto, correção recomendada e teste de regressão. Diferencie defeito comprovado de hipótese. Não declarar ausência de defeitos fora da cobertura revisada.

Preencha modelo relatorio-auditoria.md e recomende APTO PARA REVISÃO HUMANA ou BLOQUEADO; nenhum critério obrigatório não testado pode virar PASS. Informe ambiente, commit, comandos e limitações. Não autorize produção por conta própria.
