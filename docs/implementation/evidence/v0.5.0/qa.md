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
| Nova venda: um item inicial, botão para adicionar outro, preço automático e subtotal | PASS; 1 item ao abrir, 2 após adicionar; preço 30,00 preenchido e subtotal R$ 60,00 |
| Adicionar item sem produto selecionado | PASS; linha em branco criada e ignorada se não preenchida |
| Botão de adicionar no rascunho | PASS; botão de largura total abaixo dos itens |
| Menu lateral no tema claro | PASS; placa da logo com moldura preta e scrollbar escura |
| Desconto sem tipo selecionado | PASS; campo desabilitado e vazio até escolher Valor ou Percentual |
| Erros de console nas páginas visitadas | 0 |

Evidências: `/tmp/opencode/marisa-v050/qa-reports/run-20261206T182555Z/screenshots/`
(`home.jpg`, `draft-created.jpg`, `position-reserved.jpg`, `replenishment.jpg`,
`discard-result.jpg`, `below-cost-finalized.jpg`, `product-protection.jpg`).

## Achados

| ID | Severidade | Achado | Correção e reteste |
| --- | --- | --- | --- |
| QA-050-01 | Baixa | Select de desconto do item exibia "Sem desconto" duas vezes (opção vazia e enum) | Rótulo da opção vazia alterado para "---------"; reteste no browser confirmou `["---------","Sem desconto","Valor","Percentual"]`; teste de unicidade de rótulos adicionado |

Nenhum outro defeito reproduzível foi encontrado nos fluxos cobertos.

## Melhoria de UI solicitada

A tela de Nova Venda foi reorganizada em três blocos: dados da venda, itens e
desconto geral. O formulário abre com **um item**, e "Adicionar outro item" cria
novas linhas. O preço unitário é preenchido pelo cadastro ao escolher o produto
e o subtotal da linha é calculado em tempo real. A quantidade de formulários
iniciais caiu de quatro para um.

Evidência: `/tmp/opencode/marisa-v050/qa-reports/run-20261206T190832Z/screenshots/new-sale-filled.jpg`.
Regressão: `test_new_sale_starts_with_one_item_and_product_prices` e E2E de venda.

## Correções dos três bugs relatados

1. **Adicionar item com linha vazia:** o botão passou para o rodapé da lista e o JS usa linha em branco; linhas vazias são ignoradas. O `app.js` e o `app.css` agora têm `?v=0.5.0` para evitar cache antigo no navegador.
2. **Menu claro com área branca:** a placa da logo foi inserida com margem preta ao redor e o scrollbar do menu foi escurecido; o restante do menu permanece `#141414`.
3. **Botão ausente no rascunho:** o botão "Adicionar item" agora fica sempre abaixo dos itens, na criação e na edição, com largura total.

Evidência: `final-ui/menu-375.jpg` e `final-ui/edit-375.jpg` no diretório de QA.
Regressão: teste de item inicial único, presença do botão e E2E de venda.



## Limites

- QA de browser usou Chromium headless; Firefox/WebKit, temas e seis resoluções
  estão cobertos pelo Playwright e pela CI (`cacbc11`).
- Sem Aside; o fallback headless da gstack foi usado.
- Safari físico, iPhone real, acessibilidade manual e desempenho no hardware final
  continuam NOT_RUN na homologação.
- Score de saúde não é reportado: categorias não testadas (links completos,
  performance, acessibilidade manual) impedem um score comparável; a cobertura
  executada passou sem erros de console.
