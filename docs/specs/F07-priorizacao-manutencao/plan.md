# Plano de Implementação: F07 — Priorizar Inspeções e Manutenção

| Campo | Valor |
|---|---|
| **Feature** | F07 |
| **Componentes Afetados** | `MaintenancePrioritizer`, `PriorityCalculationService`, `PredictiveFailureModel`, `MapViewer` |
| **Status** | Aprovado (Opção C: Modelagem Preditiva de Machine Learning — DEC-008) |

---

## 1. Pipeline Analítico de Machine Learning / Sobrevivência

A priorização preventiva utiliza modelagem de Aprendizado de Máquina (Random Forest Classifier / Regressão de Sobrevivência de Cox/Weibull) para inferir a propensão de falha no horizonte de 12 meses:

### 1.1 Vetor de Features por Trecho ($X_i$)
- $x_1$: Material (codificado por one-hot ou ordinal conforme fragilidade histórica).
- $x_2$: Idade do tubo ($\text{ano\_atual} - \text{ano\_instalacao}$).
- $x_3$: Diâmetro nominal ($mm$).
- $x_4$: Extensão do segmento ($m$).
- $x_5$: Quantidade de intervenções/rompimentos prévios no trecho e vizinhança imediata.
- $x_6$: Pressão média de regime operacional ($mca$).

### 1.2 Target e Horizonte Temporal
- **Variável Alvo ($y_i$):** Ocorrência de rompimento ou vazamento estrutural que exigiu reparo nos 12 meses subsequentes à data de corte $T$.
- **Divisão Temporal de Treinamento e Teste:** Dados históricos anteriores a $T$ formam o conjunto de treino; dados no intervalo $[T, T+12\text{m}]$ formam o teste, garantindo ausência total de *data leakage*.

### 1.3 Explicabilidade e Tratamento de Incerteza
- **Explicabilidade por Trecho:** O modelo expõe a contribuição relativa de cada atributo (Feature Importances / SHAP values) na predição individual.
- **Tratamento de Dados Incompletos:** Trechos com atributos ausentes (ex.: ano ou material desconhecidos) recebem imputação conservadora e ativam o termo aditivo de incerteza cadastral (**CA-009**), garantindo que a ausência de dados não reduza artificialmente a prioridade do ativo.

---

## 2. Dependências
- `F01`: Cadastro de trechos e histórico de manutenção.
- `F02`: Filtro e contexto do setor selecionado.
- `contracts/README.md`: Estrutura `AvaliacaoPrioridade` e `FatorPrioridade`.
- `scikit-learn` / `scipy.stats`: Módulos de treinamento e inferência estatística.

---

## 3. Validação
- Teste com trecho de histórico perfeito e dados completos.
- Teste com trecho sem histórico e cadastro incompleto (**CA-009**).
- Teste de divisão temporal de treino e teste sem vazamento de dados pós-evento.
- Teste de consistência das importâncias de features em cada avaliação.

## 4. Correção autorizada do recorte heurístico v2 (2026-11-09)

T07-02/T07-07 reabertas após A1–A3. Em `priority_service.evaluate`, substituir
P75 por 1,0 para ausências: uma contribuição observada normalizada nunca
excede a imputação, e o ajuste por ausência não é negativo. A saturação em 1,0
preserva essa monotonicidade. Retirar a dependência da imputação em estatísticas
dos demais trechos e a função de quantil sem uso. Versionar `modelo_id` para v2.

Em `_observe`, somente eventos positivos suportam contagem de falhas; ausência
de tais eventos mantém fator desconhecido, independentemente de inspeções ou
manutenções presentes. Em `_uncertainty`, consumir `completo` e manter pressão
ausente fora de baixa incerteza. Nenhuma mudança de contrato ou dependência.

Validação: nove testes direcionados, incluindo matriz de 360 combinações, e
suíte PostgreSQL/AppTest em cluster descartável. O teste de UI deve omitir
material apenas no fixture da sessão, mostrar explicação v2 e confirmar que o
snapshot consultado do banco permaneceu intacto.

## 5. Experimento supervisionado sintético — DEC-026

`analysis/priority_dataset.py` valida cobertura/known_at e monta split purgado;
`analysis/priority_experiment.py` gera a base separada, ajusta RF e exporta
árvores JSON com equivalência numérica. Só a função de treino importa sklearn.
`services/priority_experiment_service.py` monta as seis features do snapshot
liberado; `ui/priority_experiment_panel.py` apenas apresenta o resultado e os
avisos, abaixo do ranking v2 preservado. Treino só por CLI; artefato inválido
degrada apenas o painel. Dados/modelo têm hashes e proteção de bytes LF.

11 testes de treino/contrato e um novo PostgreSQL/AppTest validam inferência
identificada por trecho/amostra, ausência com proteção, explicação, preservação
do replay e continuidade quando o artefato falha. Resultados não encerram
PND-011 operacional; ver `implement/reports/f07-modelo-sintetico.md`.

## 6. Revisão por capacidade e validação (DEC-027)

`analysis/priority_review.py` compara modelos/limiares na validação, preserva
teste original e verifica 2024 sem tuning. Candidata que piora top-30 rejeitada:
política ativa `review-v2`, mesmas árvores e corte 0,25. Catálogo hidráulico em
`simulation/priority_hydraulic_catalog.py`, sem alimentar prognóstico com
janela pós-vazamento. Relatório/hashes identificam pressão escalar artificial
do benchmark e limites de extrapolação.

Serviço `rank_experiment` calcula fila e semântica de corte/atenção no snapshot;
UI só apresenta e sincroniza seleção. `pressure_evidence` explicita nós e
quantidade de amostras usadas pela RF. AppTest seleciona o primeiro item,
confere destaque, score, Q/V e pressões, abre detalhe e retorna no mesmo instante.
118 testes completos passaram; retreino reproduz todas as árvores e métricas.

