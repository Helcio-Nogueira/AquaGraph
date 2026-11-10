# Revisão do modelo preditivo e da fila de inspeção — AquaGraph

Data: 2026-11-09. Branch `feature/f07-modelo-treinado-sintetico`.
Base revisada: `e652661`; árvore de trabalho limpa ao iniciar.

## Diagnóstico e decisão de versão

O resultado original foi reproduzido exatamente: **5 TP, 29 FN, 1 FP, 82 TN**
em 117 Pipes de 2023, 34 positivos, limiar 0,50. Precisão 83,33%, recall 14,71%,
F1 25,00%. **O modelo não detecta vazamento atual:** estima falha sintética
reparada nos 12 meses seguintes à origem. Positivo é evento de
vazamento/rompimento com `repair_id`, posterior à origem e dentro do horizonte;
negativo exige cobertura completa sintética declarada. Não usa `repair_id`,
probabilidade geradora, intensidade, duração, instante futuro ou ID como feature.

Dos 29 perdidos, nove já estavam entre os primeiros 30. Os demais não: há
positivo na posição 116, escore 0,092. Logo há perda por corte **e** limitação de
ordenação. A lista completa está em `review-v2/review.json`,
`false_negatives_original`. Não basta baixar o limiar para melhorar top-K.

**Árvores originais preservadas.** Quatro configurações foram comparadas na
validação 2022 após ajuste 2018–2021. A candidata balanceada rasa ganhou na
validação (16 positivos/top-30 contra 13), mas perdeu em teste: 11 contra 14 em
2023 e 13 contra 15 em 2024. Foi rejeitada, sem testar outra configuração para
“ganhar” no teste. O único ajuste adotado é **corte 0,25**, obtido por F2 na
validação da configuração original. Nenhuma melhora de ordenação é alegada.

SHA-256 de `synthetic-v1/model.json` e `review-v2/model.json`, idênticos:
`5fef74a1f3764f1dbd4fb3bce4f610dd858c437bb4b392c86d0a522bf4fa1dd9`.
Model ID em uso: `f07-random-forest-sintetico-v1-3d3a6e47a512`.
Política: `implement/data/models/f07/review-v2/policy.json`.
Tentativa intermediária `review-v1` preservada como evidência, não ativa.

## Antes e depois — mesmo teste original

| Versão | Corte | TP | FN | FP | TN | Precisão | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 0,50 | 5 | 29 | 1 | 82 | 83,33% | 14,71% | 25,00% |
| Candidata balanceada rasa, rejeitada | 0,45 | 28 | 6 | 48 | 35 | 36,84% | 82,35% | 50,91% |
| **Em uso: árvores originais, corte validado** | **0,25** | **25** | **9** | **41** | **42** | **37,88%** | **73,53%** | **50,00%** |

O ganho de 20 positivos custa **40 falsos candidatos adicionais**; são 66
candidatos em vez de 6. Isso não é “menos alarmes”: é troca explícita entre
recuperação e carga. Nenhum alerta operacional de vazamento é criado.
Na verificação adicional 2024 (117 Pipes, 35 positivos), o modelo preservado
passa de TP/FN/FP = 6/29/3 para 28/7/47, recall 80%, precisão 37,33%, F1 50,91%.

### Capacidade fixa de inspeções

K ainda não foi definido pelo PO. São limites ilustrativos: 5, 10, 20, 30,
50 e 60 de 117 ativos. K=30 (~um quarto da rede) foi pré-fixado para seleção
na validação, não escolhido por desempenho no teste.

| K | Original bruto / em uso bruto | Candidata rejeitada bruto | Fila com proteção por ausência (em uso) |
|---:|---:|---:|---:|
| 5 | 4/34 | 3/34 | 3/34 |
| 10 | 7/34 | 6/34 | 6/34 |
| 20 | 10/34 | 10/34 | 9/34 |
| 30 | 14/34 | 11/34 | 13/34 |
| 50 | 21/34 | 21/34 | 21/34 |
| 60 | 23/34 | 24/34 | 23/34 |

A proteção por ausência coloca índice 1,0 antes do escore RF. Ela mantém
atenção conservadora (CA-009), mas tem custo e empates: não é probabilidade nem
melhora estatística da RF. A UI deve distinguir escore bruto, atenção e corte.
A fila principal heurística v2 permanece identificada e independente.

## Dados, volume e variabilidade

**Base anual congelada:** 936 linhas, 117 ativos, 8 origens anuais (2018–2025),
260 IDs únicos de eventos (142 rompimentos, 118 vazamentos). São 260 sorteios
de evento anual na mesma rede, não 936 eventos físicos independentes. Há
correlação entre anos do mesmo ativo e histórico acumulado; dimensões podem
funcionar como identificação indireta. Sem prova de generalização entre redes.

Seis variáveis brutas, 15 colunas codificadas (4 categorias + 5 numéricas +
6 indicadores de ausência), 936 combinações de features:

| Variável | Valores/faixa | Ausências em 936 |
|---|---|---:|
| Material | 4: ferro fundido, ferro dúctil, PVC, PEAD | 63 |
| Idade | 3–65 anos, 63 valores | 74 |
| Diâmetro | 203,2–2514,6 mm, 10 valores | 0 |
| Extensão | 0,3048–13868,4 m, 89 valores | 0 |
| Falhas anteriores | 0–7, 8 valores | 82 |
| Pressão média | 20,14–74,91 mca, 860 valores | 0 |

**Lacuna importante:** a pressão dessa base é uniforme aleatória escalar, não
saída EPANET; não há dinâmica hidráulica, profundidade ou vazão/velocidade no
treino. Material/instalação permanecem estáveis por ativo (null indica ausência
de conhecimento); idade avança; o contador de falhas só é incrementado após
criar o exemplo do ano, sem incluir a falha-alvo. Labels usam relação artificial
sigmoide + Bernoulli; o valor da probabilidade latente não entra no treino.
Isso testa aprendizado da relação inventada, não risco hidráulico real.

### Ampliação hidráulica coerente, sem contaminar o alvo anual

Criado `hydraulic-stress-v1`, via WNTR/EPANET 2.2 em cópias da Net3:

- 4 cenários sem vazamento injetado: referência, consumo ×0,8, consumo ×1,2,
  ciclo da bomba 10 fechada às 26 h e reaberta às 30 h. Alteram condições
  normais/operacionais sem atribuir automaticamente falha anual.
- 9 vazamentos: Pipes **109, 183 e 325**, cada um com **10 L/s por 2 h,
  25 L/s por 6 h e 50 L/s por 12 h**, início em 24 h. Faixas dentro do
  adaptador demonstrativo, para testar respostas pequenas/médias/fortes e
  curtas/persistentes; não são parâmetros de campo calibrados.
- 13 simulações de 72 h, 73 amostras horárias cada: **111.033 observações
  Pipe/tempo** (117 Pipes originais), **9 intervenções de vazamento**, não
  111.033 eventos. 4.563 resumos de três janelas por Pipe/cenário.
- Resumos: pressão média/mínima/desvio, vazão média/desvio e velocidade
  média/desvio; material/instalação/profundidade mock estáveis, diâmetro e
  extensão Net3. Null cadastral preservado. Sem CRS inventado.
- Features pré-evento dos vazamentos vêm da referência **não dividida**:
  elimina assinatura de ruído numérico da divisão do Pipe que poderia
  entregar o rótulo antes do evento. Teste compara as janelas exatamente.
- Pressões negativas DDA e avisos são preservados como limitação física.
  Os cenários não são medição nem validação de vazamento de concessionária.

O catálogo amplia os dados de comportamento e estresse, **não** os rótulos
anuais: não é correto treinar prognóstico de 12 meses com pressão pós-vazamento
ou declarar um cenário de 72 h como negativo observado durante 12 meses.
Por isso não se misturou essa base ao benchmark para alegar melhora. Usá-la
como dataset de detecção/localização exigirá F10/validação por evento. Incorporar
profundidade e dinâmica ao prognóstico requer alvo/observação temporal coerentes,
nova base e teste externo reservado, próxima tarefa.

## Treinamento e consistência

Protocolo DEC-027 registrado antes da execução:

- Ajuste 2018–2021: 468 linhas; validação 2022: 117; reajuste final 2018–2022:
  585; teste original 2023: 117; adicional 2024: 117. Origem 2025 não usada.
  Fim e conhecimento dos desfechos de ajuste não ultrapassam o começo da
  validação. Um evento anual por linha, sem janelas do mesmo evento em conjuntos
  diferentes. IDs únicos e split temporal verificados.
- Quatro configurações limitadas; seleção top-30 na validação, exigindo ganho
  de pelo menos dois versus original, desempate AP. Escolhida balanceada rasa
  (128 árvores, profundidade 4, folha 10); rejeitada pelo gate final top-30.
  Modelo original: 128 árvores, profundidade 6, folha 5, sem pesos de classe.
- Corte por F2 na grade fixa 0,05..0,95, exclusivamente em validação. A fallback
  original usa seu próprio corte de validação, sem nova busca no teste.
- Imputação só no ajuste. Material/ID não são target encoding. Nenhum ID,
  repair_id, tempo/intensidade futuros, logit gerador ou estatística do teste
  entra na RF. Teste já divulgado de 2023 é regressão; não se alega teste cego.
- Cada artefato original permanece intacto; novos modelos/políticas têm
  manifesto e hashes. Não se carrega pickle. Adicionada recusa clara de treino
  com todos os materiais ausentes e de metadados de modelo/relatório inconsistentes.

**Checkpoint atual:** sete testes da revisão passaram em 3,936 s. As 27
regressões unitárias F07 também passaram (`f07-revisao-unidade.txt`). Catálogo
repetido byte a byte: SHA-256
`4c7ffd1f43a26cbe157723d3abfec1e70f318fdbf6317ec6d6e49ab03705d5f8`.
Integração da nova fila está em validação.

## Roteiro e validação da interface

Em preparação neste checkpoint: tabela RF com K ilustrativo, seleção sincronizada
ao mapa/lista/ficha e aviso de corte preventivo, sem confundir com ponto de
atenção hidráulico ou alerta F10. Resultado final e percurso serão acrescentados
após teste da entrada Streamlit com PostgreSQL descartável.

## Tarefas Concluídas

- T07-01/T07-08: revisão experimental, teste congelado e decisão de preservar
  RF; limiar validado e custo de falsos candidatos documentados.
- T07-04/T07-07: fila RF/guardrail em validação; não declarar E2E físico neste checkpoint.
- PND-011 operacional continua aberta; nenhum uso de decisão operacional foi aprovado.

## Arquivos Alterados

Caminhos completos serão enumerados em `f07-revisao-arquivos.txt` no encerramento.
Componentes: `analysis/priority_review.py`, guardas em `priority_experiment.py`,
`simulation/priority_hydraulic_catalog.py`, CLIs de revisão/catálogo, teste de
revisão, serviço de consulta experimental, política/artefatos novos e documentos
de estado/spec. Nenhuma migração, dependência, formato canônico ou dado real alterado.

## Critérios Verificados e Evidências

`data/models/f07/review-v2/review.json` contém comparações, inventário, partições,
seleção na validação e falsos negativos individuais. `hydraulic-stress-v1/catalog.json`
contém todos os cenários, resumos, atributos e avisos; manifestos conferem INP
antes/depois e conteúdo. `test_priority_review.py` verifica reprodução de
artefatos, 5/34, mesma ordem com corte novo e dados pré-evento sem assinatura do alvo.

## Testes Executados e Resultado

```powershell
$env:PYTHONPATH='implement'
.\.venv\Scripts\python.exe -B -m unittest discover -s implement/tests -p test_priority_review.py -v
.\.venv\Scripts\python.exe -B implement/tools/review_priority_experiment.py --output implement/data/models/f07/review-v2
.\.venv\Scripts\python.exe -B implement/tools/build_priority_hydraulic_catalog.py --output implement/data/models/f07/hydraulic-stress-v1
```

✅ Sete testes aprovados. As duas CLIs exigem diretório **novo**, não sobrescrever
os diretórios acima para repetir. Use `scratch/<nome-novo>`. Catálogo repetido
em `scratch/f07-hydro-repro-20261109`, sem tocar na referência.

## Limitações e Pendências

Adequado à demonstração experimental local **com essas limitações visíveis**;
não adequado a priorização operacional autônoma. A ordem não melhorou e um
orçamento de 30 inspeções perde 20 positivos pelo escore bruto. A proteção por
ausência tem custo adicional e não é previsão. A classificação com mais recall
produz 41 falsos candidatos. Sem capacidade/benefício/custo aprovados, corte e K
não são política operacional. Próxima tarefa: dataset prognóstico coerente com
cobertura anual e variáveis hidráulicas disponíveis na origem, mais validação
externa; não retunar indefinidamente os 34 positivos conhecidos.

## Mudanças de Contrato ou Decisões Necessárias

DEC-027/spec F07 §10 registram o protocolo; nenhum contrato canônico alterado.
O corte é política experimental separada da probabilidade/escore e da proteção
CA-009. O PO ainda deve definir capacidade de inspeção e custo de FP/FN para
um eventual uso real. Fontes metodológicas:
[limiar](https://scikit-learn.org/stable/modules/classification_threshold.html),
[F-beta](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.fbeta_score.html).
