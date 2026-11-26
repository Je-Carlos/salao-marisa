# Checklist geral de homologação — por incremento

Versão: [ ] · Commit: [ ] · Ambiente: [ ] · Revisor: [ ] · Data: [ ]

- [ ] Escopo autorizado e US do roteiro conferidos.
- [ ] Dependências e DoR verificadas; pendências resolvidas ou bloqueios registrados.
- [ ] Regras críticas e integridade validadas em PostgreSQL real quando aplicáveis.
- [ ] Migrations limpas/upgrade e rollback avaliados.
- [ ] Ruff, Django checks, testes unitários/integração/concorrência/E2E e CI aplicáveis executados.
- [ ] Critérios do roteiro com evidências e regressão de incrementos anteriores.
- [ ] Cobertura calculada conforme estratégia; cenários críticos comprovados.
- [ ] Interface: logo, português, temas, responsividade, acessibilidade e assets locais quando aplicáveis.
- [ ] Segurança: autorização, segredos, logs, portas e privilégios revisados.
- [ ] Documentação, rastreabilidade, manuais e CHANGELOG atualizados conforme entrega.
- [ ] Auditoria e não conformidades impeditivas resolvidas e retestadas.
- [ ] Relatório e checkpoint entregues; lacunas explícitas.
- [ ] Aprovação humana do gate registrada, com autorização separada para merge/tag conforme necessário.

Em cada item, anexar referência de evidência ou status justificado. Requisito obrigatório FAIL/BLOCKED/NOT_RUN impede gate. Usar checklist específico do roteiro; para v0.9 preencher também matriz completa CA, e para v1.0 checklist de produção. Não marcar caixa apenas por existir arquivo ou teste.
