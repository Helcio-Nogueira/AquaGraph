# Feature F05: Comparar Cenários

| Campo | Valor |
|---|---|
| **Identificador** | F05 |
| **Nome** | Comparação de Cenários Operacionais e Hipotéticos |
| **Status** | Especificação Aprovada · Implementada no recorte bomba 10/vazamento hipotético (T05-08 a T05-12, DEC-024 provisória); CA-020 verificado, CA-006 parcial |
| **Responsável** | Simulação e Análise |
| **Requisitos Relacionados** | RF-005, RNF-002, RNF-003 |

---

## 1. Objetivo e Valor de Negócio

Permitir ao operador de saneamento criar cenários operacionais hipotéticos ("e se"), comparar seus resultados com o cenário base de referência da rede e visualizar diferenças espaciais e temporais de pressão e vazão, apoiando a tomada de decisão investigativa e o planejamento sem qualquer risco de interferência física na infraestrutura real.

---

## 2. Pergunta Central do Usuário

> *"O que aconteceria se eu alterasse esta condição da rede (demanda, manobra de válvula, parada de bomba ou vazamento hipotético)?"*

---

## 3. Pré-condições

- Malha cadastral e modelo da rede carregados para o setor ativo (via F01 e F02).
- Cenário de referência (`referencia`) disponibilizado pelo sistema.
- Dados hidráulicos de base conhecidos.

---

## 4. Comportamento e Fluxo da Operação

1. **Criação Segura:** O usuário aciona "Criar Cenário Alternativo" a partir do cenário de referência. O sistema instancia uma cópia profunda (`cenario_base_id = ref.id`), garantindo que o cenário base nunca seja sobrescrito.
2. **Definição de Alterações:** O usuário aplica modificações específicas:
   - Alteração de demanda base em um ou mais nós ($L/s$ ou multiplicador).
   - Manobra de válvula (aberta, fechada ou estrangulada com perda de carga).
   - Estado de bomba (ligada, desligada ou velocidade relativa).
   - Inserção de vazamento hipotético (orifício com coeficiente emissor ou demanda pontual).
3. **Revisão de Parâmetros:** A interface sumariza as hipóteses declaradas antes do cálculo.
4. **Execução ou Carga:** O usuário opta por acionar a simulação:
   - *No MVP:* A Tela 1 consulta a sequência Net3/WNTR previamente persistida,
     enquanto a Tela 2 executa cenários alterados pelo usuário sob solicitação.
     Resultados da Tela 2 recebem execução e versão próprias e não são publicados
     automaticamente como medições da Tela 1.
   - Resultados sem base Net3/WNTR identificável podem ser ilustrativos, mas devem
     exibir o badge `"Resultado Ilustrativo — Mock Demonstrativo"`.
5. **Comparação Visual:**
   - Mapa: Trechos e nós coloridos de acordo com a variação percentual ou absoluta ($\Delta P$ em mca, $\Delta Q$ em L/s).
   - Gráficos: Curvas temporais sobrepostas (Referência vs Alternativa).
6. **Registro da Análise:** O usuário pode salvar parecer técnico com conclusões e limitações identificadas.

### 4.1 Entrada a partir da Tela 1

Ao selecionar uma tubulação no mapa ou pela lista da Tela 1, o operador pode
acionar **“Simular a partir deste instante”**. A Tela 2 deve abrir conservando
`replay_id`, `dataset_id`, `sample_index`, `simulated_at` e `pipe_id`, exibindo o
mesmo mapa e o trecho destacado. O cenário deve copiar o estado liberado da
amostra, não acompanhar o avanço posterior do monitoramento.

No MVP, a reconstituição mínima consulta os nós e ligações da amostra já
liberada, a topologia/hashes da preparação Net3, unidades e bombas disponíveis.
Uma nova amostra ou leitura futura não pode ser consultada para completar o
snapshot. Se faltar uma grandeza necessária, a criação deve ficar pendente com
motivo explícito.

**Implementação (2026-11-08, branch `feature/f05-tela2-simulacao`, DEC-024):**
a ficha da Tela 1 oferece “Simular intervenção a partir deste instante”, que
fixa uma cópia imutável do snapshot liberado (replay, dataset, preparação/hash,
amostra, instante, trecho, pressões, vazões e estados) e abre a Tela 2. A
reconstituição usa execução pareada desde t=0 (§4.2), com bomba 10 (controles
por horário) e vazamento hipotético no ponto médio do trecho; a bomba 335
(controles por nível) é listada e bloqueada com motivo. Evidência:
`implement/tests/test_scenario_from_monitoring.py`.

O fluxo mínimo seguinte é:

1. revisar o snapshot e escolher uma bomba existente;
2. selecionar uma alteração suportada (ligada, desligada ou velocidade relativa);
3. validar a alteração contra o modelo e criar cenário alternativo imutável;
4. executar WNTR sob solicitação;
5. comparar referência e alternativa por $\Delta Q$ no trecho e $\Delta P$ nos
   nós, no mesmo instante ou horizonte;
6. retornar à Tela 1 sem modificar replay, cursor, medições ou histórico.

### 4.2 Reconstituição hidráulica — condição de entrada da simulação futura

A amostra exportada contém pressão/carga/demanda nodais e vazão, velocidade,
perda de carga e código de estado das ligações. **Esses valores não são um
checkpoint completo do motor.** Não basta atribuir pressão/vazão a uma cópia
do INP e declarar que ela reiniciou no mesmo instante. Na versão WNTR usada,
EpanetSimulator reinicializa o modelo a cada execução; capacidade de pausa/
retomada de WNTRSimulator não comprova equivalência automática com a referência
preparada por EPANET 2.2.

T05-09 deve verificar e registrar, além da amostra liberada:

- modelo/hash, versão do motor, opções hidráulicas, passo e origem do relógio;
- níveis/volumes dos tanques e condições de contorno dos reservatórios;
- estados e configurações de bombas/válvulas, controles e padrões ativos,
  demandas e posição temporal desses padrões/controles;
- intervenções conhecidas até a origem e política explícita de precedência
  entre a intervenção de teste e controles automáticos do modelo.

O caminho mínimo a investigar é uma execução isolada de aquecimento do INP
original, com a mesma configuração, desde t=0 até o instante relativo liberado,
seguida de checkpoint suportado pelo motor ou execução pareada desde t=0 com
intervenção aplicada somente em t_origem. Nenhuma consulta à série observada
após a origem pode completar esse estado. Previsões do horizonte hipotético são
resultados novos do cenário, nunca amostras futuras da reprodução operacional.

Antes da comparação, a execução de referência reconstituída deve reproduzir a
amostra liberada dentro de tolerâncias hidráulicas documentadas e justificadas
antes do ensaio. Se configuração, estado, suporte ao restart ou equivalência
não forem demonstrados, bloquear a execução com motivo explícito. Não usar
mock de resultado para contornar essa lacuna.

A comparação fixa t_origem, horizonte e passos iguais nas duas execuções;
exibe Q_referência/Q_alternativa/ΔQ em L/s no trecho e
P_referência/P_alternativa/ΔP em mca por nó, versões e limitações.
O monitoramento pode avançar em paralelo sem mudar a referência capturada.
Ocorrência de origem, quando existente, também deve ser identificada, sem
inventar diagnóstico/detecção F04/F10 para viabilizar a entrada.

Referências técnicas para implementação futura:
[WNTR — pausa/reinício](https://github.com/USEPA/WNTR/blob/main/documentation/hydraulics.rst)
e [controles](https://usepa.github.io/WNTR/controls.html).

---

## 5. Regras Invioláveis

- O cenário original de referência é **estritamente imutável**.
- A referência completa e as amostras operacionais liberadas são separadas por
  consulta restrita, cursor ou outro mecanismo equivalente; a Tela 2 não pode
  ler amostras futuras da reprodução.
- Todo resultado ilustrativo deve exibir alerta textual e badge indelével: `"Resultado Ilustrativo — Mock Demonstrativo"`.
- Nenhum comando é transmitido a válvulas ou atuadores reais.
- O sistema **não** infere quantidade de clientes desabastecidos exclusivamente a partir de pressões calculadas sem validação de cotas prediais e reservação domiciliar.

---

## 6. Estados de Exceção e Erro

- **Cenário Sem Execução:** Quando criado mas não simulado, deve exibir o estado `"Pendente de Execução"`, sem preencher tabelas com valores zero (atende ao critério canônico **CA-006**).
- **Parâmetros Inconsistentes:** Se uma alteração produzir divergência matemática ou valores absurdos, a simulação registra falha com mensagem descritiva sem travar a interface.

---

## 7. Critérios de Aceite Verificáveis

### Cenário 1: Preservação da Referência
- **Dado** o cenário `C-REF` ativo com pressões calculadas.
- **Quando** o usuário cria a alternativa `C-ALT-01` e insere um vazamento de 10 L/s no trecho `T-004`.
- **Então** os dados e resultados do cenário `C-REF` permanecem estritamente inalterados.

### Cenário 2: Exibição de Pendência (CA-006)
- **Dado** o cenário alternativo `C-ALT-02` recém-criado sem execução.
- **Quando** o usuário abre a visualização do cenário.
- **Então** a interface exibe o estado `"Pendente de Execução"`, os seletores de mapa bloqueiam valores numéricos e é exibido o botão "Carregar Resultado Ilustrativo".

### Cenário 3: Continuidade a partir do monitoramento (implementado — T05-08/T05-12)
- **Dado** um trecho selecionado e snapshot liberado identificado por replay,
  dataset, preparação/hash, sample_index e simulated_at.
- **Quando** o operador acionar “Simular a partir deste instante” e a Tela 1
  continuar avançando.
- **Então** a Tela 2 conserva o trecho/mapa de origem e o snapshot fixo; ao
  retornar, a Tela 1 mantém seus próprios dados, relógio e seleção.

### Cenário 4: Intervenção mínima e equivalência (implementado — T05-09 a T05-11)
- **Dado** estado de origem reconstituído e verificado e uma bomba existente.
- **Quando** o operador revisar uma intervenção ligada/desligada compatível e
  executar o cenário isolado.
- **Então** compara referência e alternativa no mesmo instante/horizonte,
  preservando IDs/versões e unidades; inexistência de bomba, parâmetro inválido
  ou impossibilidade de reconstituir a origem bloqueiam a execução sem zeros
  fictícios, sem modificar referência ou reprodução.

---

## 8. Fora do Escopo

- Otimização automática e multiobjetivo de manobras de rede.
- Simulação dinâmica de transientes hidráulicos (golpe de aríete).
- Controle direto de bombas, válvulas ou qualquer atuador físico.

---

## 9. Atualização de 2026-11-10 (branch `feature/ui-explicacoes-visual`)

Sem mudança na execução pareada, nas tolerâncias nem nas intervenções da DEC-024:

- **Terceira opção:** o rádio "Tipo de intervenção" tem "Manobra de bomba", "Vazamento
  hipotético no trecho" e "Sensores novos (virtuais)" (F06, DEC-030). A F06 reaproveita
  `run_scenario` e as verificações de reprodução e pré-origem.
- **Explicações (TUI-01):** "Como ler esta tela" e "Glossário" no topo; ajudas em origem
  fixada, tipo de intervenção, bomba, vazão do vazamento, horizonte comparado (0 a 24 h,
  passo 1 h, dentro das 168 h do modelo), verificações (0,001 e 0,01), referência ×
  alternativa, ΔP, ΔQ, maiores variações, mapa de ΔP e curvas no horizonte
  (`implement/src/ui/help_texts.py`). Os números vêm das constantes dos serviços.
- **Visual (TUI-02):** verificações em chips, com os números num expander; cartões com acento
  da referência e da alternativa; escala de ΔP vermelho → cinza → azul, com "escala relativa
  ±X mca" no título do mapa. Após o code review, o mapa recebe o mesmo limite do título.
- **Tabelas:** maiores variações de pressão e vazão com colunas numéricas (2 casas,
  vírgula decimal no navegador em pt-BR), para o clique no cabeçalho ordenar por valor.
- **Ida e volta com a Tela 1 ao vivo (DEC-028):** a origem continua fixa na amostra
  capturada enquanto a Tela 1 avança (`test_tela1_ao_vivo_ui.py`).

Evidências: `implement/reports/f05-tela2-simulacao.md` (recorte original) e
`implement/reports/ui-explicacoes-visual.md`.
