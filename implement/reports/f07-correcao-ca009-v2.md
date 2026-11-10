# Correção F07 — T07-02/T07-07, 2026-11-09

## Tarefas Concluídas

- **T07-02:** corrigidos A1/A2/A3 da auditoria. Fator ausente usa 1,0 (limite
  superior normalizado); inspeção/manutenção sem evento positivo não comprova
  zero falhas; qualidade completa usa `completo` e pressão ausente não resulta
  em baixa incerteza. Índice continua heurístico, com pesos/faixas anteriores.
- **T07-07:** reaberta após contraprovas e reverificada no recorte v2, incluindo
  360 combinações de omissões do mesmo ativo e integração da apresentação.
- Explicabilidade de **T07-03** preservada: `valor=None` para ausentes, com
  contribuição imputada e falta de cobertura histórica descritas. Nenhuma
  fórmula foi acrescentada à interface.

Base: branch `feature/f07-priorizacao-preventiva`, HEAD
`d4aa9de3d54c91f7603cd607b2dcd3418a5c1e37` mais alterações locais desta entrega.
Nenhuma branch integrada ou commit criado. Artefatos da auditoria anterior
preservados; seu relatório ganhou aviso que distingue o snapshot antigo da v2.

## Arquivos Alterados

Todos os caminhos completos desta correção:

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\services\priority_service.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_priority_incomplete.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_mock_integration.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\spec.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\plan.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\tasks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\validacao.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\RELATORIO_REVISAO_TECNICA_AQUAGRAPH.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-correcao-ca009-v2.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\f07-regressoes-antes.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\f07-regressoes-depois.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\f07-integracao-v2.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\auditoria-2026-11-09\f07-probes-v2.txt`

## Critérios Verificados e Evidências

| Critério | Resultado observado | Evidência |
|---|---|---|
| A1: retirar material desfavorável não rebaixa | Fixture P: conhecido **0,600/Alta**, ausente **0,700/Alta**, antes era 0,525/Média | `test_ocultar_material_desfavoravel_nao_rebaixa_prioridade`, `f07-probes-v2.txt` |
| Invariância por omissões combinadas | 4 materiais × 3 idades × 2 contagens positivas × 15 combinações de ausência = **360 casos**; índice e categoria não diminuem | `test_omissoes_combinadas_preservam_indice_em_distribuicoes_distintas` |
| A2: inconclusivo/manutenção não prova zero | Sem histórico e somente inconclusivo: **0,800 em ambos**, Histórico ausente/`valor=None`; manutenção preventiva e evento preventivo também cobertos | `test_registros_sem_falha_nao_comprovam_zero_falhas`, probes |
| A3: enum e leitura ausente | `completo` permite baixa quando todos os fatores existem; `parcial/estimado/desconhecido` retornam média; pressão ausente não fica baixa | `test_incerteza_usa_qualidade_do_contrato_e_preserva_ausencias` |
| CA-009: T-015 incompleto | Fora da menor faixa, fatores ausentes, ajuste aditivo e orientação preservados | Teste canônico e teste AppTest de ranking existente |
| Integração real com interface | Omissão de material apenas no fixture da sessão não rebaixa índice; UI mostra v2, ausência e contribuição superior; snapshot do banco e estado do replay intactos | `test_ranking_f07_v2_preserva_prioridade_ao_omitir_material_na_interface` |
| Sem mutação e versão identificada | Dicionários de entrada iguais após avaliação; `modelo_id=f07-heuristica-transparente-v2` | `test_correcao_nao_muda_entradas_e_identifica_nova_versao` |

## Testes Executados e Resultado

Comandos a partir da raiz, PowerShell; logs em `docs/auditoria-2026-11-09`:

```powershell
$env:PYTHONPATH='implement'
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p test_priority_incomplete.py -v
.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/run_isolated.py
.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/probes.py
git diff --check
```

- **Antes da correção:** ❌ nove testes, 23 falhas incluindo subtestes. Log
  `f07-regressoes-antes.txt`: novos casos reproduzem os defeitos reais.
- **Depois, direcionados:** ✅ `Ran 9 tests in 0.228s`, `OK`, zero ignorados.
  Log `f07-regressoes-depois.txt`. O wrapper PowerShell marcou stderr de progresso
  como `NativeCommandError`; a execução completa abaixo confirmou código zero.
- **Suíte completa:** ✅ `Ran 96 tests in 61.170s`, `OK`, zero ignorados e
  código de saída **0**. Log `f07-integracao-v2.txt`. São os 90 anteriores +
  cinco testes direcionados novos + um novo AppTest PostgreSQL.
- **Contraprovas:** ✅ A1/A2/A3 corrigidos, valores na tabela; comando saiu 0.
  `f07-probes-v2.txt` mantém também a consulta somente de leitura do ambiente
  habitual e sua mensagem de banco indisponível, sem mascarar o pré-requisito.
- **Whitespace:** `git diff --check` sem erro; avisos LF/CRLF em Markdown são
  normalização do checkout e não mudanças nos arquivos hashados de dados.

`run_isolated.py` é o harness preservado da auditoria: cluster PostgreSQL real
descartável em 55433, UTC, schema 3/importação e AppTest. Termina o cluster e
remove seu diretório temporário. Nenhuma escrita no banco habitual, no INP ou
nos mocks/preparações versionados. A suíte também verificou navegação,
simulação WNTR, isolamento do replay, concorrência e importação transacional.

## Limitações e Pendências

- O limite superior é mais conservador que P75: cadastros incompletos podem
  receber índices maiores e empatar no teto 1,0. Não há garantia de manter a
  posição ordinal quando outros ativos/condições do setor mudam.
- Eventos positivos contam somente falhas registradas. Sem janela observada
  com cobertura demonstrada, não se declara ausência de falhas nem completude
  histórica. Este trabalho não adiciona um contrato de cobertura temporal.
- Continua uma heurística não treinada/não calibrada. T07-01/T07-08 e PND-011
  permanecem pendentes; a correção não comprova previsão em 12 meses.
- Homologação física no navegador e sensibilidade interativa T07-06 continuam
  pendentes. O AppTest valida integração, sem alegar clique físico.

## Mudanças de Contrato ou Decisões Necessárias

Nenhum schema, enum, peso, faixa, dependência ou contrato compartilhado
alterado. A mudança autorizada de comportamento foi registrada na DEC-025 e
na spec/plano/tasks F07; `modelo_id` foi incrementado para impedir confusão
entre os índices v1 e v2. A ratificação do recorte heurístico como entrega
reduzida e a elegibilidade do modelo preditivo continuam decisões separadas.
