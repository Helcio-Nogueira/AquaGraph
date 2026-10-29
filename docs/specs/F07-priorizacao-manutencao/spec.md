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

Organizar a fila de avaliação e inspeção preventiva de tubulações da rede de abastecimento através de uma pontuação transparente, auditável e explicável, combinando histórico de rompimentos, material, idade, pressão operacional e consequências de falha, tratando a incerteza cadastral sem penalizar ou esquecer trechos com dados incompletos.

---

## 2. Pergunta Central do Usuário

> *"Quais tubulações do setor apresentam maior necessidade de inspeção preventiva e quais fatores conhecidos ou ausentes justificam essa prioridade?"*

---

## 3. Pré-condições

- Cadastro de trechos do setor carregado (via F01).
- Histórico de intervenções e ordens de manutenção disponível.
- Leituras ou estimativas de pressão operacional nos trechos.

---

## 4. Comportamento e Fluxo da Operação

1. **Acesso Integrado:** O usuário visualiza o ranking de prioridades preventivas integrado à **Tela 1 (Monitoramento e Diagnóstico)**, evitando dispersão em um terceiro módulo isolado no MVP.
2. **Listagem Explicável:** A tabela apresenta os trechos ordenados por pontuação de prioridade decrescente.
3. **Detalhamento do Trecho:** Para cada linha selecionada, o painel explicita:
   - Fatores presentes (ex.: material ferro fundido cinzento com 40 anos, 2 rompimentos históricos).
   - Fatores ausentes (ex.: profundidade não informada, cota de pressão estimada).
   - Dimensão de Incerteza (alta, média ou baixa).
   - Consequência estimada de eventual falha (baseada em diâmetro e criticidade do traçado).
4. **Camada no Mapa:** Trechos do mapa no `MapViewer` coloridos conforme faixas de prioridade preventiva (Alta, Média, Baixa, Incerteza Elevada).
5. **Configuração de Pesos:** O usuário pode ajustar os pesos dos fatores e recalcular a ordenação para simular diferentes políticas de manutenção preventiva.

---

## 5. Regras Invioláveis

- **Prioridade NÃO equivale a probabilidade calibrada de falha:** A pontuação é uma ordenação de apoio à decisão, e não um modelo atuarial preditivo calibrado.
- **Ausência de histórico NÃO significa ausência de risco:** Um trecho recém-adquirido ou sem registros prévios não pode ser considerado "livre de risco".
- **Cadastro incompleto NÃO pode reduzir a prioridade:** A falta de dados cadastrais ativa o fator de compensação de incerteza, mantendo o trecho sob vigilância (**CA-009**).
- **Prioridade de ativo $\neq$ Prioridade de ocorrência:** A prioridade de investigar um vazamento ativo em andamento (urgência imediata) é totalmente distinta da prioridade preventiva de reformar uma adutora antiga sem vazamento detectado.
- **Proibição de métricas inventadas:** É vedado exibir números fictícios de "economia estimada de água em R\$" ou "precisão do modelo de 94%" no MVP.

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

- Modelos preditivos de aprendizado de máquina (Machine Learning / Survival Analysis) no MVP.
- Programação de cronogramas de equipes e frotas de manutenção.
- Otimização orçamentária multianual.

