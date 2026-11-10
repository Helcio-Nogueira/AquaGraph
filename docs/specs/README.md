# AquaGraph — Índice de Especificações de Funcionalidades (Specs)

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Especificações Preparatórias Aprovadas para Implementação |

---

## 1. Visão Geral das Funcionalidades do MVP (Etapa A)

Cada funcionalidade possui uma pasta dedicada contendo:
- `spec.md`: Objetivo, usuário, pré-condições, regras de negócio, critérios Dado/Quando/Então e fora de escopo.
- `plan.md`: Componentes afetados, contratos de interface, dependências e validação.
- `tasks.md`: Lista detalhada de tarefas executáveis com identificadores (`TXX-YY`), responsáveis, arquivos esperados e evidências.

---

## 2. Catálogo de Funcionalidades

| ID | Funcionalidade | Pasta de Especificação | Status | Requisitos Cobertos | Critérios Canônicos |
|---|---|---|---|---|---|
| **F01** | Integrar e normalizar dados demonstrativos | [`F01-integracao-dados/`](F01-integracao-dados/spec.md) | Aprovada para Execução | RF-001, RNF-001, RNF-003 | **CA-005** |
| **F02** | Consultar rede por setor | [`F02-consulta-setor/`](F02-consulta-setor/spec.md) | Aprovada para Execução | RF-002, RNF-003 | **CA-001**, **CA-004** |
| **F03** | Inspecionar trecho e leituras | [`F03-inspecao-trecho/`](F03-inspecao-trecho/spec.md) | Aprovada para Execução | RF-003, RNF-003 | **CA-002**, **CA-003** |
| **F04** | Investigar ocorrência | [`F04-investigacao-ocorrencia/`](F04-investigacao-ocorrencia/spec.md) | Aprovada para Execução | RF-004, RNF-003 | **CA-007** |
| **F05** | Comparar cenários | [`F05-comparacao-cenarios/`](F05-comparacao-cenarios/spec.md) | Aprovada para Execução | RF-005, RNF-002, RNF-003 | **CA-006** |
| **F06** | Avaliar pontos de medição | [`F06-avaliacao-sensores/`](F06-avaliacao-sensores/spec.md) | Implementada no recorte MVP Net3 sintético (Tela 2, DEC-030 provisória); CA-008 verificado; CA-016 parcial | RF-006, RNF-003 | **CA-008** |
| **F07** | Priorizar inspeções e manutenção | [`F07-priorizacao-manutencao/`](F07-priorizacao-manutencao/spec.md) | Heurística v2 integrada; modelo treinado em experimento sintético (DEC-026); validação operacional pendente | RF-007, RNF-003 | **CA-009** |
| **F08** | Registrar resultados de campo | [`F08-registro-campo/`](F08-registro-campo/spec.md) | Aprovada para Execução | RF-008, RNF-003 | **CA-010** |
| **F09** | Assistente de IA Contextual (LLM Local) | [`F09-assistente-ia/`](F09-assistente-ia/spec.md) | Aprovada para Execução (Pós-MVP) | RNF-003, RNF-004 | **CA-011**, **CA-012**, **CA-013** |
| **F10** | Detecção e localização experimental | [`F10-deteccao-localizacao/`](F10-deteccao-localizacao/spec.md) | Especificada; não implementada | RF-009, RF-010, RNF-006 | **CA-014**, **CA-015** |

---

## 3. Próxima Funcionalidade Pronta para Execução

A primeira funcionalidade que deve ser iniciada é a **`F01: Integrar e normalizar dados demonstrativos`**, iniciando especificamente pela tarefa **`T01-01`** (`src/domain/models.py`). A F10 depende de dados e contratos de medição, e F07 depende adicionalmente de histórico temporal elegível.
