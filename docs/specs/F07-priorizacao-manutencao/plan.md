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

