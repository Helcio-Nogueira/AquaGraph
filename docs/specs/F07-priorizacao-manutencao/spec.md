# Feature F07: Priorizar Inspeções e Manutenção

| Campo | Valor |
|---|---|
| **Identificador** | F07 |
| **Nome** | Priorização Preventiva de Manutenção de Ativos |
| **Status** | Especificação Aprovada |
| **Responsável** | Simulação e Análise |
| **Requisitos Relacionados** | RF-007, RNF-003 |

---

## 1. Objetivo e Valor de Negócio

Organizar a fila de avaliação e inspeção preventiva de tubulações da rede de abastecimento através de **modelagem preditiva de Aprendizado de Máquina (Random Forest / Análise de Sobrevivência — Opção C aprovada na DEC-008)**, estimando a propensão de falha no horizonte de **12 meses**, combinando histórico de rompimentos, material, idade, extensão, diâmetro e pressão operacional média, com explicabilidade total de atributos e tratamento de incerteza cadastral sem penalizar trechos com dados incompletos.

---

## 2. Pergunta Central do Usuário

> *"Quais tubulações do setor apresentam maior propensão de falha nos próximos 12 meses e quais fatores observados ou ausentes sustentam essa prioridade?"*

---

## 3. Pré-condições

- Cadastro de trechos do setor carregado (via F01).
- Histórico de intervenções e ordens de manutenção disponível.
- Leituras ou estimativas de pressão operacional nos trechos.
- Pipeline preditivo (treinado com divisão temporal estrita sem data leakage).

---

## 4. Comportamento e Fluxo da Operação

1. **Acesso Integrado:** O usuário visualiza o ranking de prioridades preventivas integrado à **Tela 1 (Monitoramento e Diagnóstico)**, evitando dispersão em um terceiro módulo isolado no MVP.
2. **Listagem Explicável:** A tabela apresenta os trechos ordenados por propensão/pontuação preditiva de falha decrescente.
3. **Detalhamento do Trecho:** Para cada linha selecionada, o painel explicita:
   - Propensão estimada de falha no horizonte de 12 meses.
   - Decomposição de fatores preditivos (Feature Contributions / importância relativa de idade, material, histórico prévio de rompimentos, pressão e diâmetro).
   - Fatores ausentes (ex.: profundidade não informada, cota de pressão estimada).
   - Dimensão de Incerteza cadastral (`baixa`, `media`, `alta` ou `indeterminada`), conforme o contrato 2.13 e a DEC-014; `indeterminada` não equivale a baixa e não reduz automaticamente a prioridade preventiva.
   - Consequência estimada de eventual falha (baseada em diâmetro e criticidade do traçado).
4. **Camada no Mapa:** Trechos do mapa no `MapViewer` coloridos conforme faixas de prioridade preventiva (Alta, Média, Baixa, Incerteza Elevada).
5. **Configuração e Sensibilidade:** O operador pode inspecionar o peso relativo dos atributos do modelo e simular cenários de manutenção preventiva.

---

## 5. Regras Invioláveis

- **Validação Temporal Obrigatória:** Treinamento e avaliação do modelo preditivo devem usar divisão temporal estrita (*time-based train/test split*), sem usar dados posteriores ao horizonte de previsão (proibição de *data leakage*).
- **Definição Clara do Evento de Falha:** Considera-se falha o rompimento estrutural ou vazamento expressivo que exigiu abertura de vala e intervenção de reparo/substituição registrada em histórico.
- **Ausência de histórico NÃO significa ausência de risco:** Um trecho recém-instalado ou sem registros prévios não pode ser considerado "livre de risco".
- **Cadastro incompleto NÃO pode reduzir a prioridade:** A falta de dados cadastrais ativa o fator de compensação de incerteza, mantendo o trecho sob vigilância (**CA-009**).
- **Prioridade de ativo $\neq$ Prioridade de ocorrência:** A prioridade de investigar um vazamento ativo em andamento (urgência imediata) é totalmente distinta da prioridade preventiva de reformar uma tubulação com alta propensão de falha nos próximos 12 meses.
- **Proibição de métricas inventadas:** É vedado exibir números fictícios de "economia estimada de água em R\$" ou "precisão artificial de 99%" no MVP.

---

## 6. Critérios de Aceite Verificáveis

### Critério Canônico CA-009: Prioridade com Evidências Insuficientes
- **Dado** o trecho `T-015` com `material = null`, `ano_instalacao = null` e nenhuma ordem de serviço histórica registrada.
- **Quando** o serviço `PriorityCalculationService` gera o ranking preventivo do setor.
- **Então**:
  1. O trecho `T-015` **não** é classificado na faixa de menor prioridade;
  2. O trecho recebe o selo visual de `"Incerteza Elevada — Cadastro Incompleto"`;
  3. A lista de fatores ausentes discrimina nominalmente: Material, Ano de Instalação e Histórico de Falhas;
  4. A justificativa orienta a realização de cadastro em campo ou inspeção exploratória.

---

## 7. Fora do Escopo

- Programação de cronogramas de equipes e frotas de manutenção em tempo real.
- Otimização orçamentária e financeira multianual de investimentos.

