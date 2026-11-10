# F07 — Modelo treinado em experimento sintético

> **Estado vigente:** revisão DEC-027 em
> [f07-revisao-preditiva.md](f07-revisao-preditiva.md). Modelo preservado;
> corte em uso 0,25 escolhido na validação, com 25 TP/9 FN/41 FP no teste
> original e ranking bruto inalterado. Este documento preserva a entrega
> histórica de treino no corte 0,50; a candidata revisada foi rejeitada.

## Tarefas Concluídas

Checkpoints de treinamento e integração, 2026-11-09, branch
`feature/f07-modelo-treinado-sintetico`, criada do commit `0cb97ed`.
Autorização do PO: experimento sintético, sem validação operacional (DEC-026).

- **T07-01 (parcial):** gate de elegibilidade, gerador temporal separado e
  RandomForestClassifier realmente ajustado com `fit`, não tabela heurística.
- **T07-08 (parcial):** split temporal, baseline constante, métricas,
  importância por permutação, exportação JSON e ablação local.
- **Integração:** painel experimental na Tela 1, por trecho/amostra, sem
  substituir o ranking v2. Artefato inválido degrada só o painel.
- PND-011 operacional continua aberta. Treino versionado em `48181fe`;
  integração validada neste checkpoint subsequente.

## Arquivos Alterados

Raiz absoluta: `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III`.
Neste checkpoint, caminhos completos:

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\contracts\f07-treinamento.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\analysis\priority_dataset.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\analysis\priority_experiment.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\assess_priority_dataset.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tools\train_priority_experiment.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_priority_training.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\requirements.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\decisoes.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\pendencias.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\spec.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\tasks.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-modelo-sintetico.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-pip-dry-run.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-base-atual-elegibilidade.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\models\f07\synthetic-v1\dataset.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\models\f07\synthetic-v1\model.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\models\f07\synthetic-v1\evaluation.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\models\f07\synthetic-v1\manifest.json`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\data\models\f07\synthetic-v1\.gitattributes`

Checkpoint de integração:

- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\services\priority_experiment_service.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\ui\priority_experiment_panel.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\src\ui\app.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\tests\test_mock_integration.py`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\README.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\specs\F07-priorizacao-manutencao\plan.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\docs\validacao.md`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-modelo-integracao.txt`
- `C:\Users\helci\OneDrive\Documentos\Mackenzie\Desafio Sonda Documentos\MVP\MVP - versão III\implement\reports\f07-modelo-integracao-final.txt`

## Critérios Verificados e Evidências

| Critério | Evidência observada |
|---|---|
| Não converter ausência de eventos em negativo | Base complementar: 117 ativos, 11 falhas sintéticas e 4 prevenções; **0 linhas supervisionadas elegíveis** por falta de cobertura/snapshots; relatório `f07-base-atual-elegibilidade.json` |
| Treinar em dados identificados | Novo gerador: 117 Pipes × 8 origens anuais = 936 linhas; material/instalação/pressão/cobertura/eventos sintéticos; dimensões estáticas Net3; semente 707031 |
| Evitar leakage temporal | 585 linhas de treino (433 negativas/152 positivas), desfechos conhecidos até 2023-01-01; 117 de teste (83/34), origens de 2023; 234 origens posteriores excluídas. Imputação só no treino, nenhuma escolha de parâmetros no teste |
| Modelo efetivamente treinado | 128 árvores, profundidade máxima 6, mínimo 5 amostras/folha, seed 707031; sklearn 1.9.1; hashes/versões/configuração nos artefatos |
| Comparação com baseline | RF: ROC AUC **0,6772**, AP **0,4835**, Brier **0,1896**; constante do treino: ROC AUC **0,5000**, AP **0,2906**, Brier **0,2071**. Exclusivamente teste sintético |
| Não ocultar limitações do limiar | Limiar fixo 0,5: matriz RF `[[82,1],[29,5]]`; recupera apenas 5 de 34 positivos. Não ajustar no teste nem alegar detector operacional |
| Reproduzir inferência | JSON de árvores, sem pickle; comparação de cada previsão no teste com sklearn, erro máximo registrado em `evaluation.json` <= 1e-12; integridade por manifesto |
| Explicabilidade | Permutação de cada feature bruta em teste (5 repetições); ablação local versus mediana/moda do treino, não aditiva/causal |
| CA-009 no experimento | Qualquer feature ausente/desconhecida força índice de atenção 1,0, separado do escore RF bruto; não afirmar que a RF em si seja monotônica |
| Integração sem mutação | AppTest abre painel para o Pipe selecionado, com rótulo sintético e métricas; serviço recebe o mesmo snapshot liberado; replay/snapshot permanecem iguais |
| Falha segura | AppTest injeta erro de artefato e confere mensagem de indisponibilidade sem erro de página; mapa e consulta permanecem disponíveis |

## Testes Executados e Resultado

Comandos na raiz:

```powershell
$env:PYTHONPATH='implement'
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p test_priority_training.py -v
.\.venv\Scripts\python.exe -B implement/tools/train_priority_experiment.py --output implement/data/models/f07/synthetic-v1
.\.venv\Scripts\python.exe -B implement/tools/assess_priority_dataset.py --complementary mocks/net3-complementar/v1 --output implement/reports/f07-base-atual-elegibilidade.json
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -B docs/auditoria-2026-11-09/run_isolated.py
```

✅ **11 testes passaram em 3,660 s**, sem ignorados: geração determinística,
snapshots futuros/censura/duplicatas, janela de 12 meses e ano bissexto,
desfechos tardios purgados, classes mínimas, treino sem teste no preprocessador,
inferência JSON, ausências, integridade e recusa de sobrescrita/fonte real.
Treinamento CLI finalizado com `trained_synthetic_only`. Validador da base
antiga retornou `blocked` deliberadamente. `pip check`: sem dependências quebradas.

A primeira suíte completa executou **108 testes, zero ignorados, em 56,139 s**
(`f07-modelo-integracao.txt`). A apresentação gerava aviso Arrow por misturar
texto/números na coluna de valor; foi uniformizada para texto, preservando a
coluna numérica de ablação. A versão final acrescenta também falha segura do
artefato: **108 testes aprovados em 56,567 s, zero falhas/erros/ignorados,
código de saída 0**, sem avisos Arrow/tracebacks, em
`f07-modelo-integracao-final.txt`. O cluster descartável foi encerrado; o
banco habitual e seus dados permaneceram intactos.

Para demonstrar: iniciar PostgreSQL/preparação/replay e Streamlit pelo README;
selecionar um Pipe e expandir **Modelo treinado F07 · experimento sintético**.
O painel acompanha a amostra fixada; atualização continua explícita. Ele lê
JSON local versionado e não executa treino, importa dados ou modifica o replay.
Métricas são do teste sintético histórico; aplicação ao mock atual é exploratória,
sem validar a previsão desse trecho. A inspeção física no navegador não foi
executada nesta entrega; a evidência de integração é PostgreSQL real + AppTest.

Para reproduzir artefatos, usar **outro diretório** no `--output`; o CLI recusa
sobrescrever o existente. Não há treino por renderização, alteração do INP,
mocks, replay, migração, dado do usuário ou deploy.

## Limitações e Pendências

- São relações geradoras inventadas. Aprendê-las não valida concessionária,
  calibração em 12 meses, sensores reais ou generalização a outra rede.
- Ativos se repetem entre anos; avalia-se previsão futura desses ativos,
  não generalização para ativos inéditos. Um corte e uma semente somente.
- Matriz de confusão mostra baixa recuperação de positivos no limiar fixo;
  nenhum uso como alarme operacional foi aprovado.
- Gate verifica estrutura/cronologia, não veracidade da cobertura declarada.
  Para dados reais: base com acompanhamento, qualidade/representatividade,
  validação externa e calibração permanecem pendentes (PND-011).
- Experimento não substitui ranking heurístico v2.

## Mudanças de Contrato ou Decisões Necessárias

Contrato auxiliar novo `f07-treinamento.md`, sem mudar contratos canônicos.
DEC-026 registra autorização sintética e dependências: scikit-learn 1.9.1,
joblib 1.6.0, threadpoolctl 3.8.0 e cloudpickle 3.1.2; pins exatos. PND-011
operacional permanece aberta; T07-01/T07-08 são parciais nesse sentido.
