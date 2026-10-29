# AquaGraph — Registro de Requisitos

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Requisitos Aceitos para o MVP (Etapa A) |

---

## 1. Requisitos Funcionais (RF)

| ID | Requisito | Racional | Prioridade | Condição de Aceite (Dado / Quando / Então) | Feature Spec | Verificação | Status |
|---|---|---|---|---|---|---|---|
| **RF-001** | Integrar dados de GIS, SCADA, Manutenção e Hidráulica com identificadores mapeados | Unificar visão da infraestrutura sem duplicidades ou cruzamentos arbitrários | Essencial | **CA-005:** Dado registro com ID externo não mapeado, quando importado, então é preservado como "sem vínculo conhecido" sem associação geográfica forçada | `F01-integracao-dados` | Teste de integração do `DataIntegrationService` | Aceito |
| **RF-002** | Consultar a rede por setor com sincronismo total de mapa, indicadores e alertas | Permitir ao operador isolar o contexto geográfico e operacional de análise | Essencial | **CA-001 / CA-004:** Dado o Setor Alpha ativo, quando o usuário seleciona o Setor Beta, então o mapa, sensores, alertas e ocorrências sincronizam exclusivamente com o Setor Beta | `F02-consulta-setor` | Teste E2E de troca de setor | Aceito |
| **RF-003** | Inspecionar trecho com cadastro, dados hidráulicos e histórico temporal | Apresentar integridade dos ativos, preservando desconhecidos e sinalizando frescor de leitura | Essencial | **CA-002 / CA-003:** Dado trecho com material desconhecido e sensor com leitura antiga, quando inspecionado, então exibe "Desconhecido" no cadastro e rotula a leitura como "medida" e "desatualizada" | `F03-inspecao-trecho` | Teste unitário e de componente do `PipeInspector` | Aceito |
| **RF-004** | Investigar ocorrências apresentando evidências, hipóteses e trechos candidatos | Estruturar a investigação de anomalias sem prometer diagnóstico precoce infundado | Essencial | **CA-007:** Dados dois cenários de anomalia com sinais idênticos na instrumentação atual, quando comparados, então o sistema aponta que são indistinguíveis | `F04-investigacao-ocorrencia` | Teste de serviço de hipóteses concorrentes | Aceito |
| **RF-005** | Criar e comparar cenários hipotéticos preservando a referência original | Apoiar análise "e se" sem afetar a configuração base da rede | Alta | **CA-006:** Dado cenário criado sem execução do motor, quando aberto, então exibe status "Pendente" sem exibir zeros; cenário de referência permanece inalterado | `F05-comparacao-cenarios` | Teste unitário de clonagem e diff de cenários | Aceito |
| **RF-006** | Avaliar posicionamento de sensores virtuais quanto ao ganho de observabilidade | Orientar investimentos em instrumentação indicando quando um sensor não agrega valor | Alta | **CA-008:** Dado sensor virtual posicionado em nó de baixa sensibilidade, quando avaliado, então retorna recomendação com `sem_ganho = true` e justificativa | `F06-avaliacao-sensores` | Teste do `SensorEvaluationService` | Aceito |
| **RF-007** | Priorizar ativos para manutenção preventiva com fórmula explicável e auditável | Organizar preventivas considerando incerteza cadastral e histórico de falhas | Alta | **CA-009:** Dado trecho sem histórico e sem ano cadastrado, quando calculada a prioridade, então o trecho não recebe prioridade baixa, listando os fatores ausentes | `F07-priorizacao-manutencao` | Teste unitário do `PriorityCalculationService` | Aceito |
| **RF-008** | Registrar resultados de inspeção e intervenção de campo fechando o ciclo | Permitir retroalimentação histórica e avaliação futura das recomendações | Alta | **CA-010:** Dado laudo de inspeção acústica com resultado inconclusivo, quando salvo, então a ocorrência permanece em investigação e sugere método alternativo | `F08-registro-campo` | Teste do `FieldResultService` | Aceito |

---

## 2. Requisitos Não-Funcionais e Restrições (RNF)

| ID | Requisito | Racional | Métrica e Limiar de Aceite | Status |
|---|---|---|---|---|
| **RNF-001** | Stack analítica padronizada em Python 3.12 | Garantir estabilidade e compatibilidade com WNTR 1.5.0 e networkx | Todas as dependências executadas em ambiente virtual venv sem pacotes não homologados | Aceito |
| **RNF-002** | Isolamento de execução e simulação segura | Evitar qualquer possibilidade de envio de comandos acidentais a sistemas reais | Todas as integrações com fontes externas e SCADA são estritamente em modo read-only | Aceito |
| **RNF-003** | Rastreabilidade e Transparência Epistêmica | Evitar que estimativas passem por dados medidos ou heurísticas passem por IA treinada | Toda leitura exibe obrigatoriamente sua quadrupla: Origem, Disponibilidade, Validade e Atualidade | Aceito |
| **RNF-004** | Arquitetura desacoplada e sem microsserviços no MVP | Focar valor de negócio na modelagem e clareza do operador sem dispersão de infraestrutura | Aplicação monolítica modular executada em processo local | Aceito |
| **RNF-005** | Reprodutibilidade de testes e evidências | Garantir que qualquer avaliador possa auditar a solução sem dados inventados | 100% dos critérios canônicos (CA-001 a CA-010) validados por suítes em `tests/` com mocks | Aceito |
