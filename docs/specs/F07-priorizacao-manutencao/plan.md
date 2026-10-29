# Plano de Implementação: F07 — Priorizar Inspeções e Manutenção

| Campo | Valor |
|---|---|
| **Feature** | F07 |
| **Componentes Afetados** | `MaintenancePrioritizer`, `PriorityCalculationService`, `MapViewer` |
| **Status** | Aprovado |

---

## 1. Contratos e Modelo Matemático Provisório

### Fórmula Provisória de Priorização (Hipótese de Trabalho)
$$\text{Score} = w_1 \cdot F_{\text{material}} + w_2 \cdot F_{\text{idade}} + w_3 \cdot F_{\text{historico}} + w_4 \cdot F_{\text{pressao}} + w_5 \cdot F_{\text{consequencia}} + \text{Ajuste}_{\text{incerteza}}$$

Pesos configuráveis iniciais:
- $w_1 = 0.20$ (Material: ferro fundido antigo > PVC > PEAD)
- $w_2 = 0.20$ (Idade: normalizada em escala linear até 50 anos)
- $w_3 = 0.25$ (Histórico: quantidade de rompimentos/reparos anteriores)
- $w_4 = 0.15$ (Pressão: pressões médias sustentadas $> 40$ mca elevam esforço cíclico)
- $w_5 = 0.20$ (Consequência: diâmetro nominal e área atendida)

### Tratamento de Fatores Ausentes
Se um fator $F_i$ não puder ser computado por ausência de dado cadastral:
- O termo $F_i$ não pontua zero.
- É adicionado um componente ao $\text{Ajuste}_{\text{incerteza}} = \sum \frac{w_i}{2}$, garantindo que a ignorância sobre o estado do tubo mantenha uma vigilância preventiva média-alta e gere alerta de auditoria cadastral.

---

## 2. Dependências
- `F01`: Cadastro de trechos e histórico de manutenção.
- `F02`: Filtro e contexto do setor selecionado.
- `contracts/README.md`: Estrutura `AvaliaçãoPrioridade` e `FatorPrioridade`.

---

## 3. Validação
- Teste com trecho de histórico perfeito e dados completos.
- Teste com trecho sem histórico e cadastro incompleto (**CA-009**).
- Teste de recálculo dinâmico ao modificar pesos na interface.

