# Evals locais

`run.py` executa Codex CLI local autenticado, sem APIs diretas. Modelo explícito `gpt-6.2-astra`, sem downgrade, timeout 180s por caso. Execução isolada temporária, somente leitura, saída estruturada; nenhuma instrução de implementação é fornecida.

```sh
python3 tools/evals/run.py --output /tmp/marisa-evals/calibration.json
python3 tools/evals/run.py --cases apps/accounts/evals/cases.json --output /tmp/marisa-evals/accounts.json
python3 tools/evals/run.py --cases apps/catalog/evals/cases.json --output /tmp/marisa-evals/catalog.json
python3 tools/evals/run.py --cases apps/sales/evals/cases.json --output /tmp/marisa-evals/sales.json
```

Os casos sintéticos calibram a avaliação das regras e sua generalização. Não comprovam que a implementação possui o comportamento narrado: essa evidência exige os testes reais, PostgreSQL e navegador. Não substituir resultados de integração por notas de eval.

Aprovação exige concordância >=90%, nenhum falso aceite crítico e nenhum erro. Autenticação ausente, erro de processo, timeout e JSON inválido reprovam. Relatórios ficam em /tmp, sem credenciais. O teste unitário rápido verifica falha segura e cálculo de limiar.

Para execução noturna, os arquivos de serviço/timer estão em infrastructure/evals; revisar caminho WorkingDirectory antes de instalar no gerenciador systemd do usuário. O timer usa 02h America/Sao_Paulo e Persistent=true. Ativação não foi presumida: depende de instalação no host, fora do repositório.

## Avaliação do código implementado

`python3 tools/evals/run.py --cases tools/evals/implementation.json --output /tmp/marisa-evals/implementation.json` envia snapshots dos arquivos listados nos casos ao avaliador isolado. Isso liga a avaliação ao código real, sem permitir leitura livre do workspace ou execução de comandos. A aprovação estática também não substitui os testes de execução.
