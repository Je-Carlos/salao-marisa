# Prompt de handoff — Salão Marisa / Design System 2.0

Você é o responsável de engenharia pela evolução visual do repositório Je-Carlos/salao-marisa. Leia AGENTS.md, README.md, CHANGELOG.md, docs/09-ux-ui.md, ADR-003, critérios de aceite, estratégia de testes, plano mestre e evidências recentes. Leia também DESIGN-Salao-Marisa.md (proposta entregue junto a este prompt). Não trate a proposta como aprovada sem confirmação do responsável.

Objetivo: elevar a percepção de qualidade e facilidade de uso do sistema de gestão, preservando arquitetura, identidade e todos os contratos funcionais existentes. Não transformar o sistema em landing page. Não adicionar dependências de runtime nem realizar migração de frontend. Use dados sintéticos na documentação e capturas.

Referências: awesome-design-md (Linear, Notion, Square, Stripe); Vercel Web Design Guidelines; taste-skill. Inspecione instruções, versões e licenças antes de incorporar material ou instalar skills; registre revisões. Adapte as orientações à stack Django/Bootstrap/HTMX, com assets locais, e à língua pt-BR. A baseline do projeto prevalece.

## Execute inicialmente apenas VIS-00

1. Identifique branch, commit e versão real atuais, status do working tree e eventuais PRs concorrentes. Não modifique alterações alheias. Compare a proposta com docs oficiais e protótipos existentes.
2. Suba somente ambiente local de teste conforme documentação, com fixtures sintéticas; nunca use produção. Catalogue telas implementadas e fluxos. Capture antes (390/768/1024/1440, claro/escuro; também 320, zoom e sistema quando aplicáveis). Registre bloqueios reais, não fabrique evidências.
3. Faça auditoria de código e interface (caminho:linha, severidade, impacto, solução). Preserve CSRF, formsets, idempotência, reservas, revisão, permissões, mensagens, filtros, URL, exportação e cálculos.
4. Apresente plano incremental com arquivos efetivos, riscos, testes/gates/evals, forma de rollback e matriz de evidências. Sugira branch/PRs sem alterar roadmap ou versionamento por conta própria. Identifique divergências entre os protótipos existentes e a proposta. Solicite aceite humano da direção e escopo antes de editar código funcional.

## Após aprovação explícita do responsável

Implemente VIS-01 e VIS-02 como piloto (shell, componentes e dashboard), depois pare para homologação visual humana. Após novo aceite, prossiga VIS-03 a VIS-05, com PRs revisáveis conforme AGENTS.md. Não remova indicadores, gráficos, rotas, operações ou estados. Não crie dados/tendências inexistentes. Use o servidor como autoridade. Execute os testes e evals obrigatórios e acrescente regressões relevantes; não contorne hooks. Compare as capturas antes/depois e documente resultados reais. Se não for possível rodar um teste, declare o impedimento e a cobertura faltante.

Entregáveis: DESIGN.md próprio (após aprovação), atualização de docs/09-ux-ui.md e referência em AGENTS.md, matriz por tela/tema/viewport/estado, relatório de auditoria e correção, capturas, resultados de testes/evals, evidências de performance e acessibilidade, lista de pendências e plano de reversão. Não faça merge, tag, deploy de produção ou alteração funcional não autorizada. Respeite a política de autorização do repositório. Não declare DONE se houver gate obrigatório pendente.
