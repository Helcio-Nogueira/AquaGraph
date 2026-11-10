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
| **F02** | Consultar rede por setor | [`F02-consulta-setor/`](F02-consulta-setor/spec.md) | Parcial no recorte Tela 1: setor único, mapa esquemático (DEC-022) e, na branch `feature/ui-explicacoes-visual`, Tela 1 ao vivo com nível agendado (DEC-028/029 provisórias); alertas de sensores pendentes | RF-002, RNF-003 | **CA-001**, **CA-004** |
| **F03** | Inspecionar trecho e leituras | [`F03-inspecao-trecho/`](F03-inspecao-trecho/spec.md) | Parcial: ficha, detalhe e retorno no mesmo snapshot; na branch, evolução simulada do trecho nas amostras liberadas; frescor e timeline SCADA pendentes | RF-003, RNF-003 | **CA-002**, **CA-003** |
| **F04** | Investigar ocorrência | [`F04-investigacao-ocorrencia/`](F04-investigacao-ocorrencia/spec.md) | Recorte descritivo: ponto de atenção e trechos candidatos (DEC-023) e, na branch, avaliação agendada gravada por amostra (DEC-029); ocorrência, hipóteses e CA-007 pendentes | RF-004, RNF-003 | **CA-007** |
| **F05** | Comparar cenários | [`F05-comparacao-cenarios/`](F05-comparacao-cenarios/spec.md) | Implementada no recorte bomba 10/vazamento (Tela 2, DEC-024 provisória); CA-020 verificado; CA-006 parcial | RF-005, RNF-002, RNF-003 | **CA-006** |
| **F06** | Avaliar pontos de medição | [`F06-avaliacao-sensores/`](F06-avaliacao-sensores/spec.md) | Implementada no recorte MVP Net3 sintético (Tela 2, DEC-030 provisória; branch integrada em `feature/ui-explicacoes-visual`); CA-008 verificado; CA-016 parcial | RF-006, RNF-003 | **CA-008** |
| **F07** | Priorizar inspeções e manutenção | [`F07-priorizacao-manutencao/`](F07-priorizacao-manutencao/spec.md) | Heurística v2 integrada; modelo treinado em experimento sintético (DEC-026); Top 5 de cada lista gravado na avaliação agendada (DEC-029, na branch); validação operacional pendente | RF-007, RNF-003 | **CA-009** |
| **F08** | Registrar resultados de campo | [`F08-registro-campo/`](F08-registro-campo/spec.md) | Aprovada para Execução | RF-008, RNF-003 | **CA-010** |
| **F09** | Assistente de IA Contextual (LLM Local) | [`F09-assistente-ia/`](F09-assistente-ia/spec.md) | Aprovada para Execução (Pós-MVP) | RNF-003, RNF-004 | **CA-011**, **CA-012**, **CA-013** |
| **F10** | Detecção e localização experimental | [`F10-deteccao-localizacao/`](F10-deteccao-localizacao/spec.md) | Especificada; não implementada | RF-009, RF-010, RNF-006 | **CA-014**, **CA-015** |

---

## 3. Próxima Funcionalidade Pronta para Execução

Registro original: a primeira funcionalidade a iniciar era a **`F01: Integrar e normalizar dados demonstrativos`**, pela tarefa **`T01-01`** (`src/domain/models.py`). A F10 depende de dados e contratos de medição, e F07 depende adicionalmente de histórico temporal elegível.

**Estado em 2026-11-10:** F01 a F07 têm recortes implementados, todos sobre a Net3 simulada e o cadastro mock (ver a coluna Status e a seção "Implementação" de cada spec). F08, F09 e F10 não foram iniciadas. O que o PO pediu em 10/11/2026 e o que foi entregue estão em [plano-feedback-po-2026-11-10.md](../plano-feedback-po-2026-11-10.md).
