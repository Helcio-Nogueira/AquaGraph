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
- `tasks.md`: Lista detalhada de tarefas executáveis com identificadores (`TXX-YY`), responsáveis, arquivos esperados e evidências. Os arquivos esperados (`src/…`, `tests/…`) são relativos a `implement/` (DEC-024; ver §3).

---

## 2. Catálogo de Funcionalidades

| ID | Funcionalidade | Pasta de Especificação | Status | Requisitos Cobertos | Critérios Canônicos |
|---|---|---|---|---|---|
| **F01** | Integrar e normalizar dados demonstrativos | [`F01-integracao-dados/`](F01-integracao-dados/spec.md) | Aprovada para Execução | RF-001, RF-014, RNF-001, RNF-003 | **CA-005**, **CA-022**, **CA-040** |
| **F02** | Consultar rede por setor | [`F02-consulta-setor/`](F02-consulta-setor/spec.md) | Aprovada para Execução | RF-002, RNF-003 | **CA-001**, **CA-004**, **CA-042** |
| **F03** | Inspecionar trecho e leituras | [`F03-inspecao-trecho/`](F03-inspecao-trecho/spec.md) | Aprovada para Execução | RF-003, RNF-003 | **CA-002**, **CA-003** |
| **F04** | Investigar ocorrência | [`F04-investigacao-ocorrencia/`](F04-investigacao-ocorrencia/spec.md) | Aprovada para Execução | RF-004, RNF-003 | **CA-007** |
| **F05** | Comparar cenários | [`F05-comparacao-cenarios/`](F05-comparacao-cenarios/spec.md) | Aprovada para Execução | RF-005, RF-012, RF-015, RF-017, RNF-002, RNF-003 | **CA-006**, **CA-017**, **CA-020**, **CA-043**, **CA-044**, **CA-049**, **CA-052** |
| **F06** | Avaliar pontos de medição | [`F06-avaliacao-sensores/`](F06-avaliacao-sensores/spec.md) | Aprovada para Execução | RF-006, RF-011, RNF-003 | **CA-008**, **CA-016** |
| **F07** | Priorizar inspeções e manutenção | [`F07-priorizacao-manutencao/`](F07-priorizacao-manutencao/spec.md) | Aprovada para Execução; não implementada | RF-007, RNF-003 | **CA-009**, **CA-049** |
| **F08** | Registrar resultados de campo | [`F08-registro-campo/`](F08-registro-campo/spec.md) | Aprovada para Execução | RF-008, RNF-003 | **CA-010** |
| **F09** | Assistente de IA Contextual (LLM Local) | [`F09-assistente-ia/`](F09-assistente-ia/spec.md) | Aprovada para Execução (Pós-MVP) | RF-013, RF-015, RNF-003, RNF-004 | **CA-011**, **CA-012**, **CA-013**, **CA-018**, **CA-045**, **CA-046** |
| **F10** | Detecção e localização experimental | [`F10-deteccao-localizacao/`](F10-deteccao-localizacao/spec.md) | Especificada; não implementada | RF-009, RF-010, RNF-006 | **CA-014**, **CA-015**, **CA-042**, **CA-049** |
| **F11** | Reprodução temporal persistente da Net3 (trilha transversal TNET3; DEC-041) | [`F11-reproducao-temporal/`](F11-reproducao-temporal/spec.md) | Especificada (TNET3-05); TNET3-01 e TNET3-03 feitas, TNET3-02 e TNET3-04 parciais | RF-012, RF-016, RNF-007, RNF-013, RNF-014 | **CA-017**, **CA-019**, **CA-021**, **CA-040**, **CA-041**, **CA-051**, **CA-052** |

Numeração de RF e CA conforme a DEC-023 (CA-001 a CA-022 em `docs/validacao.md` §2; CA-037 a CA-054, critérios operacionais, em `docs/validacao.md` §5; RF-016 e RF-017 em `docs/requirements.md` §3.2). As colunas "Requisitos Cobertos" e "Critérios Canônicos" seguem as linhas de RF da matriz `docs/plano/05-marcos.md` §5.7.2: um CA compartilhado entre features aparece em cada feature citada na linha (ex.: CA-042 em F02 e F10; CA-049 em F05, F07 e F10), e os RNF continuam os já listados.

Critérios das trilhas transversais (um CA compartilhado com uma feature aparece também na linha dela, acima). Só a TNET3 tem spec própria, a F11, criada na TNET3-05; as demais seguem sem spec:

| Trilha | Requisitos | Critérios | Spec |
|---|---|---|---|
| TNET3 — reprodução temporal | RF-012, RF-016 | **CA-017**, **CA-019**, **CA-021**, **CA-040**, **CA-041**, **CA-051**, **CA-052** | [`F11-reproducao-temporal/`](F11-reproducao-temporal/spec.md) (TNET3-05; DEC-041) |
| TOP — operação, infraestrutura e implantação | RF-014, RF-015, RNF-009…RNF-012 | **CA-037**, **CA-038**, **CA-039**, **CA-041**, **CA-044**, **CA-047**, **CA-048**, **CA-050**, **CA-053**, **CA-054** | `docs/implantacao.md` |
| TMOCK — dados demonstrativos | RF-001, RF-007 | **CA-022** | `docs/implantacao.md` §5.3 e catálogo de fixtures |

---

## 3. Próxima Funcionalidade Pronta para Execução

A primeira funcionalidade que deve ser iniciada é a **`F01: Integrar e normalizar dados demonstrativos`**, iniciando especificamente pela tarefa **`T01-01`** (`implement/src/domain/models.py`). A F10 depende de dados e contratos de medição, e F07 depende adicionalmente de histórico temporal elegível.

> **Caminhos (DEC-024) — atualizado em 2026-11-02:** `implement/` é a raiz Python. Nas specs, planos e `tasks.md`, os caminhos `src/…` e `tests/…` são relativos a `implement/` (`src/<x>` = `implement/src/<x>`, `tests/<x>` = `implement/tests/<x>`), e os comandos rodam a partir de `implement/`; `contracts/` e `mocks/` continuam na raiz do repositório. Cada `tasks.md` traz essa nota no topo. Equivalências completas em `docs/plano/02-arquitetura.md` §2.2.6.
