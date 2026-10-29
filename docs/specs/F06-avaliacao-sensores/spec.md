# Feature F06: Avaliar Pontos de Medição

| Campo | Valor |
|---|---|
| **Identificador** | F06 |
| **Nome** | Avaliação e Planejamento de Pontos Estratégicos de Medição |
| **Status** | Especificação Aprovada |
| **Responsável** | Simulação e Análise |
| **Requisitos Relacionados** | RF-006, RNF-003 |

---

## 1. Objetivo e Valor de Negócio

Permitir ao engenheiro de planejamento e operação avaliar o impacto da instalação ou realocação de sensores virtuais na rede de abastecimento, identificando limitações de observabilidade e avaliando onde uma medição adicional efetivamente reduz a incerteza para discriminar cenários sob investigação.

---

## 2. Pergunta Central do Usuário

> *"Onde um novo ponto de medição ajudaria a distinguir entre os cenários investigados e quando um sensor adicional não agrega nenhum ganho?"*

---

## 3. Pré-condições

- Cenários comparativos definidos (via F05).
- Configuração existente de sensores carregada (via F01).
- Lista de nós candidatos do setor disponível.

---

## 4. Comportamento e Fluxo da Operação

1. **Seleção de Cenários:** O operador seleciona dois ou mais cenários que geram comportamento similar na instrumentação atual (ex.: vazamento no trecho A vs aumento de consumo no nó B).
2. **Posicionamento de Sensor Virtual:** O operador posiciona um sensor virtual em um nó da rede (para pressão) ou trecho (para vazão).
3. **Avaliação de Observabilidade:** O sistema calcula a capacidade do sensor virtual de discriminar as hipóteses:
   - Mede o $\Delta P$ ou $\Delta Q$ previsto entre os cenários no ponto escolhido.
   - Confronta a diferença com a faixa de ruído e variabilidade esperada do instrumento.
4. **Emissão de Recomendação:**
   - Se a diferença for significativa: emite justificativa técnica do ganho de discriminação.
   - Se a diferença for desprezível: emite parecer explícito de **`sem_ganho = true`**, alertando que o investimento naquele nó é inócuo (**CA-008**).
5. **Ajuste Interativo:** O operador pode mover o ponto virtual pelo mapa e reavaliar instantaneamente.

---

## 5. Regras Invioláveis

- **Sensor virtual altera a observação, NÃO altera a física:** Inserir um medidor virtual não modifica as vazões, pressões ou perdas de carga da rede.
- **Proximidade geográfica não garante observabilidade:** Estar próximo a um trecho suspeito não significa que o sensor detectará a anomalia (ex.: presença de válvula redutora entre o sensor e o evento anula o sinal de pressão).
- **Tratamento de sensores acústicos:** Acústica **não** é simulada pelo EPANET e fica expressamente fora do cálculo no MVP.
- **Transparência de Limitações:** Toda recomendação lista expressamente dados ausentes e incertezas associadas.

---

## 6. Critérios de Aceite Verificáveis

### Critério Canônico CA-008: Sensor Adicional Sem Ganho
- **Dado** dois cenários $C_1$ e $C_2$ em investigação com divergência apenas na ponta leste da rede.
- **Quando** o usuário posiciona um sensor virtual de pressão no nó $N_{20}$ situado na ponta oeste (isolado por reservatório ou VRP).
- **Então** o sistema gera a recomendação com `sem_ganho = true`, apresenta texto claro justificando a insensibilidade do ponto e não induz o usuário a acreditar que a cobertura espacial melhorou a investigação.

---

## 7. Fora do Escopo

- Algoritmos autônomos de otimização combinatória multivariada de posicionamento (genéticos/metaheurísticas) no MVP.
- Simulação física de equipamentos acústicos ou de ruído de vazamento.
- Análise de viabilidade financeira e custos de obras civis de instalação.

