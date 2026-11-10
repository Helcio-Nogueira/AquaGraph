# Feature F06: Avaliar Pontos de Medição

| Campo | Valor |
|---|---|
| **Identificador** | F06 |
| **Nome** | Avaliação e Planejamento de Pontos Estratégicos de Medição |
| **Status** | Especificação Aprovada · Implementada no recorte MVP Net3 sintético em 2026-11-10 (branch `feature/f06-sensores-virtuais`, integrada em `feature/ui-explicacoes-visual`; DEC-030 provisória) |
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

---

## 8. Implementação MVP (2026-11-10, DEC-030 — provisória)

O que ficou implementado, sem alterar as seções acima:

- **Entrada:** Tela 2, terceira opção do rádio “Tipo de intervenção”: **Sensores novos (virtuais)**, a partir da mesma origem fixada da Tela 1 (F05). A tela avisa que sensor virtual não altera a rede, só avalia onde medir.
- **Cenários (§4.1):** como `Cenario` não é persistido (DEC-024), os dois cenários são hipóteses executadas na sessão pelo serviço F05 (`run_scenario`, execução pareada WNTR/EPANET 2.2): **detecção** (sem evento × vazamento de Q L/s no trecho de origem) ou **discriminação** (vazamento no trecho de origem × o mesmo Q em outro trecho escolhido). Aumento de consumo em nó não foi implementado como hipótese.
- **Posicionamento (§4.2, §4.5):** seleção múltipla de nós (pressão, mca) e trechos (vazão, L/s), com padrão nas pontas e no próprio trecho de origem; clique no mapa do resultado e botões das sugestões acrescentam pontos. Após executar, trocar sensores ou limiares reavalia instantaneamente sobre as mesmas séries (sem nova simulação); mudar hipótese ou horizonte volta a “Resultado Pendente de Execução” (CA-006).
- **Avaliação (§4.3):** maior |Δ| = |H2 − H1| no horizonte e instante em que ocorre, confrontado com limiar do instrumento configurável (padrão 0,5 mca e 1,0 L/s, assumidos e não medidos; piso 0,2 mca / 0,1 L/s, abaixo do qual o limiar é recusado); ganho em [0, 1] e prioridade pela regra declarada da DEC-030; 5 sugestões ponto a ponto sobre todas as junções e tubulações, sem otimização combinatória (§7).
- **Recomendação (§4.4):** `RecomendacaoSensor` por sensor, com `sem_ganho` (contrato 2.12 atualizado), justificativa e contexto topológico do ponto; JSON exibido na tela. Na Net3 não há VRP: o caso CA-008 verificado é o nó 60, ligado diretamente ao reservatório River e antes da bomba 335 (ΔP máx. 0,0033 mca para 10 L/s em 101 por 6 h).
- **Regras invioláveis (§5):** sensores e limiares não entram na simulação (`test_virtual_sensor_invariance.py`); proximidade não entra no cálculo — o ganho vem só do |Δ| simulado no ponto. Exemplo: as pontas do trecho com vazamento de 10 L/s em 6 h estão entre os maiores ΔP da rede (0,38/0,39 mca), mas saem sem ganho porque não alcançam o limiar assumido de 0,5 mca; com limiar de 0,3 mca teriam ganho. A classificação é consequência do limiar, que aguarda o PO (PND-023); acústica fora do cálculo; limitações e ausências listadas ao lado do mapa.
- **Arquivos:** `implement/src/services/sensor_evaluation.py`, `implement/src/simulation/scenario_runner.py` (`element_catalog`), `implement/src/ui/sensor_planner.py`, `implement/src/ui/scenario_entry.py`, `implement/src/ui/schematic_map.py` (`sensor_map_figure`). A assinatura do `plan.md` (`evaluate_virtual_sensor(node_id, tipo_sensor, cenario_ids, ...)`) foi adaptada: recebe as hipóteses já simuladas (ver contrato §5.2B).
- **Pendências:** avaliação em cenários independentes (CA-016, tarefa T06-08 não cadastrada), hipóteses de consumo anômalo, custo/viabilidade, nível de tanques e vazão de bombas como candidatos, ratificação do PO sobre limiares e regra (DEC-030). Evidências em `implement/reports/f06-sensores-virtuais.md`.
- **Integração (2026-11-10, `feature/ui-explicacoes-visual`):** ajudas e legendas da TUI-01 (hipóteses H1 × H2, limiar do instrumento com o piso, ganho, sem ganho, prioridade, sugestões ponto a ponto), com os valores lidos de `DEFAULT_*_THRESHOLD_*` e `MIN_*_THRESHOLD_*`; revisão visual da TUI-02 (classes de ganho com cores sem colisão com a seleção, "sem ganho" com símbolo vazado, sugestões S1–S5 com badge). No code review, `evaluate_virtual_sensor` passou a avaliar só o ponto pedido (`93d6e2f`), sem mudar regra nem resultado. Evidências em `implement/reports/ui-explicacoes-visual.md`.
