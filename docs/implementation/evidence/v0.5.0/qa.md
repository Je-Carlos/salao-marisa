# QA v0.5.0 — browser e funcional

Data: 06/12/2026. Alvo: branch `feature/v0.5.0-vendas`.
Superfície: browser autenticado e fluxos funcionais. Ambiente isolado:
Django `development` em `http://127.0.0.1:8099`, PostgreSQL 18.7 de teste,
usuário/dados sintéticos. Nenhuma credencial real, produção ou dado pessoal.

Método: gstack headless Chromium (`$B`), sessão Django criada para o usuário
sintético `qa-v050`; console verificado em cada página; Playwright E2E como
cobertura complementar de temas/resoluções/engines.

## Cobertura executada

| Fluxo | Resultado |
| --- | --- |
| Login por sessão, dashboard e navegação | PASS, sem erro de console |
| Produtos, posição F/R/A, custo médio | PASS |
| Reposição com A<=mínimo e sugestão | PASS (F10/R9/A1, mínimo 2, desejado 5, sugestão 4) |
| Nova venda, rascunho de 9, mensagem de reserva | PASS |
| Edição para 1, reserva atualizada | PASS |
| Descarte, liberação e rascunho preservado | PASS |
| Finalização abaixo do custo com alerta e confirmação | PASS; custo 20, total 10, confirmação auditada |
| Adicionar linha de pagamento combinado | PASS; duas linhas iniciais viram três após o botão |
| Histórico e detalhe da venda | PASS |
| Inativação bloqueada com reserva ativa | PASS, mensagem contextual |
| Inativar/reativar sem reserva | PASS |
| Exclusão de produto com histórico | PASS, bloqueada com mensagem |
| Erros de console nas páginas visitadas | 0 |

Evidências: `/tmp/opencode/marisa-v050/qa-reports/run-20261206T182555Z/screenshots/`
(`home.jpg`, `draft-created.jpg`, `position-reserved.jpg`, `replenishment.jpg`,
`discard-result.jpg`, `below-cost-finalized.jpg`, `product-protection.jpg`).

## Achados

| ID | Severidade | Achado | Correção e reteste |
| --- | --- | --- | --- |
| QA-050-01 | Baixa | Select de desconto do item exibia "Sem desconto" duas vezes (opção vazia e enum) | Rótulo da opção vazia alterado para "---------"; reteste no browser confirmou `["---------","Sem desconto","Valor","Percentual"]`; teste de unicidade de rótulos adicionado |

Nenhum outro defeito reproduzível foi encontrado nos fluxos cobertos.

## Limites

- QA de browser usou Chromium headless; Firefox/WebKit, temas e seis resoluções
  estão cobertos pelo Playwright e pela CI (`762c250`).
- Sem Aside; o fallback headless da gstack foi usado.
- Safari físico, iPhone real, acessibilidade manual e desempenho no hardware final
  continuam NOT_RUN na homologação.
- Score de saúde não é reportado: categorias não testadas (links completos,
  performance, acessibilidade manual) impedem um score comparável; a cobertura
  executada passou sem erros de console.
