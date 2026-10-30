# AquaGraph — Registro de Requisitos

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Requisitos especificados para o MVP (implementação e verificação pendentes) |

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
| **RF-007** | Priorizar ativos para manutenção preventiva com modelo preditivo explicável e auditável | Estimar propensão de falha em 12 meses e organizar preventivas sem reduzir risco por lacunas cadastrais | Alta | **CA-009:** Dado trecho sem histórico e sem ano cadastrado, quando calculada a prioridade, então o trecho não recebe prioridade baixa, listando os fatores ausentes e a incerteza | `F07-priorizacao-manutencao` | Teste do `PredictiveFailureModel` e `PriorityCalculationService` com divisão temporal | Especificado; não verificado |
| **RF-008** | Registrar resultados de inspeção e intervenção de campo fechando o ciclo | Permitir retroalimentação histórica e avaliação futura das recomendações | Alta | **CA-010:** Dado laudo de inspeção acústica com resultado inconclusivo, quando salvo, então a ocorrência permanece em investigação e sugere método alternativo | `F08-registro-campo` | Teste do `FieldResultService` | Aceito |

---

## 2. Requisitos Não-Funcionais e Restrições (RNF)

| ID | Requisito | Racional | Métrica e Limiar de Aceite | Status |
|---|---|---|---|---|
| **RNF-001** | Stack analítica padronizada em Python 3.12 | Garantir estabilidade e compatibilidade com WNTR 1.5.0 e networkx | Todas as dependências executadas em ambiente virtual venv sem pacotes não homologados | Aceito |
| **RNF-002** | Isolamento de execução e simulação segura | Evitar qualquer possibilidade de envio de comandos acidentais a sistemas reais | Todas as integrações com fontes externas e SCADA são estritamente em modo read-only | Aceito |
| **RNF-003** | Rastreabilidade e Transparência Epistêmica | Evitar que estimativas passem por dados medidos ou heurísticas passem por IA treinada | Toda leitura exibe obrigatoriamente sua quadrupla: Origem, Disponibilidade, Validade e Atualidade | Aceito |
| **RNF-004** | Arquitetura desacoplada e sem microsserviços no MVP | Focar valor de negócio na modelagem e clareza do operador sem dispersão de infraestrutura | Aplicação monolítica modular executada em processo local | Aceito |
| **RNF-005** | Reprodutibilidade de testes e evidências | Garantir que qualquer avaliador possa auditar a solução sem dados inventados | Cada critério possui teste executável, versão de dados, configuração e saída rastreável antes de ser declarado validado | Especificado; não verificado |
| **RNF-006** | Separação entre detecção, localização e prognóstico | Evitar confundir anomalia atual, candidatos compatíveis e falha futura | Cada saída identifica capacidade, unidade de análise, dados disponíveis e se o score é calibrado | Especificado; não verificado |
| **RNF-007** | Reprodutibilidade experimental hidráulica | Permitir repetir cenários e distinguir simulação de observação | Execuções registram rede, versão/hash, parâmetros, semente, sensores, status e falhas | Especificado; não verificado |
| **RNF-008** | Execução segura de rotinas e ferramentas | Evitar treinamento, simulação extensa ou comandos arbitrários em atualizações da UI | Rotinas possuem ID, status, limites, idempotência e ferramentas autorizadas; nenhuma execução física é permitida | Especificado; não verificado |
| **RNF-009** | Persistência operacional | Evitar perda de tarefas, resultados e artefatos entre reinícios | PostgreSQL registra tarefas, estados, versões, heartbeat e referências a artefatos persistentes | Especificado; não verificado |
| **RNF-010** | Idempotência e recuperação | Evitar duplicidade e tarefas abandonadas | Reimportação e disparos repetidos respeitam chaves idempotentes; tarefas abandonadas são reconciliadas | Especificado; não verificado |
| **RNF-011** | Implantação híbrida segura | Permitir avaliação externa sem expor banco ou Ollama | Web App público via HTTPS; PostgreSQL e Ollama privados; comunicação do modelo via Tailscale autorizado | Especificado; não verificado |
| **RNF-012** | Continuidade mínima da avaliação | Garantir acesso durante o período planejado sem alegar alta disponibilidade | Disponibilidade planejada de pelo menos um mês; VPS é reconhecida como ponto único de falha | Planejado; não verificado |

## 3. Requisitos adicionais de consolidação

| ID | Requisito | Dependências | Critério de aceite | Status |
|---|---|---|---|---|
| **RF-009** | Detectar possíveis vazamentos atuais com dados disponíveis dos sensores | RF-001, RF-004 | CA-014 compara Random Forest candidata com baseline de regras/desvios sem usar rótulos ou dados futuros na inferência | Especificado; implementação ausente |
| **RF-010** | Ranquear trechos/regiões candidatos à origem de uma anomalia | RF-004, RF-009 | CA-015 permite múltiplos candidatos, região suspeita e evidência insuficiente, distinguindo score de probabilidade calibrada | Especificado; implementação ausente |
| **RF-011** | Avaliar medição temporária e configuração permanente de sensores | RF-005, RF-006 | CA-016 separa investigação de planejamento e calcula ganho verificável em cenários independentes | Especificado; implementação ausente |
| **RF-012** | Registrar e reproduzir experimentos Net3 sem alterar a referência | RF-005, RNF-007 | CA-017 identifica arquivo, hash, unidades, elementos, parâmetros e alterações experimentais; bloqueia alegação se o arquivo não estiver disponível | Pendente de artefato Net3 |
| **RF-013** | Coordenar ferramentas autorizadas pelo assistente local | RNF-008, DEC-010, DEC-011 | CA-018 permite consulta/simulação limitada, valida argumentos, registra execução e mantém fluxos convencionais sem Ollama | Especificado; implementação ausente |
| **RF-014** | Processar ingestão e análises por tarefas persistentes | RNF-009, RNF-010 | CA-019 registra, executa, recupera e conclui tarefas sem duplicar efeitos | Especificado; implementação ausente |
| **RF-015** | Operar o núcleo analítico sem o notebook do assistente | DEC-013, RNF-011 | CA-020 mantém Web App, consultas, simulações e análises disponíveis com Nemotron desligado | Especificado; implementação ausente |
