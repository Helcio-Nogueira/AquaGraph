# Feature F05: Comparar Cenários

| Campo | Valor |
|---|---|
| **Identificador** | F05 |
| **Nome** | Comparação de Cenários Operacionais e Hipotéticos |
| **Status** | Especificação Aprovada |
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

---

## 8. Fora do Escopo

- Otimização automática e multiobjetivo de manobras de rede.
- Simulação dinâmica de transientes hidráulicos (golpe de aríete).
- Controle direto de bombas, válvulas ou qualquer atuador físico.
