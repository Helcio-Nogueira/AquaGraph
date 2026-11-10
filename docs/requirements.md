# AquaGraph — Registro de Requisitos

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Definições de requisitos separadas da implementação e da verificação observada — atualizado em 2026-11-10 |

---

## Leitura dos estados

- **Aprovação da definição** registra a decisão sobre o requisito. O antigo
  status “Aceito” foi preservado como “Aprovado como requisito (registro anterior)”.
  Isso não significa funcionalidade implementada, teste aprovado ou aceite de
  entrega. Onde não havia aprovação explícita na linha, ela não foi inferida.
- **Implementação / verificação observada** registra o comportamento entregue,
  o recorte testado e a lacuna restante. Parcial não significa aceite completo;
  “verificado no recorte técnico” limita a conclusão aos artefatos/ensaios citados.
- **Método de verificação previsto** é o método originalmente especificado,
  não a afirmação de que classes/serviços com esses nomes já existem. A cobertura
  executada está na coluna de implementação e na matriz de [validacao.md](validacao.md).

Evidências: **E1**, preparação/proveniência Net3 na main; **E2**, backend replay
PostgreSQL/schema 2, 43 testes aprovados sem ignorados na main; **E3**, gerador e
dataset PND-019 aprovados em 242c79e; **E4**, integração complementar aprovada em
ec52038, 59 testes PostgreSQL/AppTest sem ignorados, incorporada à main.
A Tela 1 (6d5f040) acrescenta mapa esquemático e navegação no mesmo snapshot,
com evidência de 65 testes aprovados, zero ignorados. Consulte [testing.md](testing.md)
para caminhos, comandos, opt-in e limites. Não houve nova execução nesta edição.

Atualização de 2026-11-10 (branch `feature/ui-explicacoes-visual`, aguardando integração
pelo PO): **E5**, Tela 1 ao vivo e avaliação agendada (migrações 004/005, DEC-028/029,
`implement/reports/tela1-ao-vivo.md`); **E6**, sensores virtuais F06 (DEC-030,
`implement/reports/f06-sensores-virtuais.md`); **E7**, explicações na tela, revisão visual
e code review (`implement/reports/ui-explicacoes-visual.md`). As colunas de implementação
abaixo foram revistas contra o código da branch e contra a `main` atual (`9e54a84`, com
F05 e F07); as decisões novas são provisórias. Suíte completa da branch sobre
`a644030`: 203 aprovados, executada pela coordenação. Esta edição não executou testes:
os resultados citados vêm desses relatórios.

As definições/condições de aceite permanecem inalteradas. F07 preditiva, F08 como
fluxo de campo, F09/assistente e funcionalidades completas das telas continuam
pendentes, mesmo quando suas definições foram aprovadas.

**Pendência de governança:** RF-012 e RF-013 são reutilizados com significados
diferentes nas seções 1 e 3; CA-019/020 também possuem usos distintos no catálogo
de implantação e nos critérios canônicos. Cite seção e significado junto ao ID.
As classificações abaixo respeitam cada linha original; não renumeram requisitos
ou resolvem essas colisões silenciosamente. Uma migração dos IDs exige decisão
do PO e atualização coordenada das referências e contratos afetados.

## 1. Requisitos Funcionais (RF)

| ID | Requisito | Racional | Prioridade | Condição de Aceite (Dado / Quando / Então) | Feature Spec | Método de verificação previsto | Aprovação da definição | Implementação / verificação observada |
|---|---|---|---|---|---|---|---|---|
| **RF-001** | Integrar dados de GIS, SCADA, Manutenção e Hidráulica com identificadores mapeados | Unificar visão da infraestrutura sem duplicidades ou cruzamentos arbitrários | Essencial | **CA-005:** Dado registro com ID externo não mapeado, quando importado, então é preservado como "sem vínculo conhecido" sem associação geográfica forçada | `F01-integracao-dados` | Teste de integração do `DataIntegrationService` | Aprovado como requisito (registro anterior) | Parcial — integração complementar e órfãos testados em E3/E4; GIS/SCADA e F01 multifonte pendentes |
| **RF-002** | Consultar a rede no contexto do setor demonstrativo | Permitir ao operador visualizar o contexto geográfico e operacional da Net3 sem particionamento artificial no MVP | Essencial | **CA-001 / CA-004:** Dado o único setor Net3 ativo, quando a consulta é atualizada, então mapa, sensores, alertas e ocorrências permanecem sincronizados com a rede completa | `F02-consulta-setor` | Teste E2E do contexto único | Aprovado como requisito (registro anterior) | Parcial — contexto único, mapa esquemático/ficha/detalhe na main; em E5 a Tela 1 acompanha a reprodução ao vivo (consulta a cada ~2 s, sem avançar o relógio) e mostra o nível da avaliação agendada. Alertas de sensores (CA-004) e telas completas pendentes |
| **RF-003** | Inspecionar trecho com cadastro, dados hidráulicos e histórico temporal | Apresentar integridade dos ativos, preservando desconhecidos e sinalizando frescor de leitura | Essencial | **CA-002 / CA-003:** Dado trecho com material desconhecido e sensor com leitura antiga, quando inspecionado, então exibe "Desconhecido" no cadastro e rotula a leitura como "medida" e "desatualizada" | `F03-inspecao-trecho` | Teste unitário e de componente do `PipeInspector` | Aprovado como requisito (registro anterior) | Parcial — cadastro, hidráulica liberada, histórico e Desconhecido em E4; em E5 a ficha traz a evolução simulada do trecho nas últimas 24 amostras liberadas. Frescor/timeline SCADA pendentes |
| **RF-004** | Investigar ocorrências apresentando evidências, hipóteses e trechos candidatos | Estruturar a investigação de anomalias sem prometer diagnóstico precoce infundado | Essencial | **CA-007:** Dados dois cenários de anomalia com sinais idênticos na instrumentação atual, quando comparados, então o sistema aponta que são indistinguíveis | `F04-investigacao-ocorrencia` | Teste de serviço de hipóteses concorrentes | Aprovado como requisito (registro anterior) | Não implementado/verificado — investigação e comparação de hipóteses pendentes. Há só recorte descritivo: ponto de atenção com trechos candidatos (DEC-023) e, em E5, avaliação agendada que grava nível, nó e trechos candidatos por amostra (DEC-029, heurística); nenhum deles é ocorrência F04 nem CA-007 |
| **RF-005** | Criar e comparar cenários hipotéticos preservando a referência original | Apoiar análise "e se" sem afetar a configuração base da rede | Alta | **CA-006:** Dado cenário criado sem execução do motor, quando aberto, então exibe status "Pendente" sem exibir zeros; cenário de referência permanece inalterado | `F05-comparacao-cenarios` | Teste unitário de clonagem e diff de cenários | Aprovado como requisito (registro anterior) | Parcial — Tela 2 na main (F05, DEC-024 provisória): manobra da bomba 10 e vazamento hipotético a partir do snapshot, execução pareada WNTR, ΔP/ΔQ e “Resultado Pendente de Execução” antes de executar (`test_scenario_from_monitoring.py`). Clonagem de `Cenario` e “Carregar Resultado Ilustrativo” pendentes |
| **RF-006** | Avaliar posicionamento de sensores virtuais quanto ao ganho de observabilidade | Orientar investimentos em instrumentação indicando quando um sensor não agrega valor | Alta | **CA-008:** Dado sensor virtual posicionado em nó de baixa sensibilidade, quando avaliado, então retorna recomendação com `sem_ganho = true` e justificativa | `F06-avaliacao-sensores` | Teste do `SensorEvaluationService` | Aprovado como requisito (registro anterior) | Implementado no recorte MVP Net3 sintético (E6: branch `feature/f06-sensores-virtuais`, integrada em `feature/ui-explicacoes-visual`; DEC-030 provisória): CA-008 verificado em `test_sensor_no_gain.py`; limiar e regra aguardam o PO (PND-023) |
| **RF-007** | Priorizar ativos para manutenção preventiva com modelo preditivo explicável e auditável | Estimar propensão de falha em 12 meses e organizar preventivas sem reduzir risco por lacunas cadastrais | Alta | **CA-009:** Dado trecho sem histórico e sem ano cadastrado, quando calculada a prioridade, então o trecho não recebe prioridade baixa, listando os fatores ausentes e a incerteza | `F07-priorizacao-manutencao` | Teste do `PredictiveFailureModel` e `PriorityCalculationService` com divisão temporal | Aprovado como requisito (DEC-008) | Parcial, sem modelo preditivo operacional — na main, ranking por heurística transparente v2 (DEC-025, CA-009 reverificado) e Random Forest treinada só em base sintética (DEC-026/027), como experimento. Em E5 as 5 primeiras de cada lista são gravadas em cada avaliação agendada, separadas do nível de ocorrência. Propensão calibrada em 12 meses e validação operacional pendentes (PND-011) |
| **RF-008** | Registrar resultados de inspeção e intervenção de campo fechando o ciclo | Permitir retroalimentação histórica e avaliação futura das recomendações | Alta | **CA-010:** Dado laudo de inspeção acústica com resultado inconclusivo, quando salvo, então a ocorrência permanece em investigação e sugere método alternativo | `F08-registro-campo` | Teste do `FieldResultService` | Aprovado como requisito (registro anterior) | Não implementado/verificado como fluxo de campo — histórico mock em E3/E4 não comprova gravação por operador, ciclo da ocorrência ou recomendação |
| **RF-012** | Reproduzir estados hidráulicos preparados ao longo de um tempo simulado | Demonstrar monitoramento operacional sem telemetria real ou recálculo a cada atualização | Essencial | **CA-019:** Dada uma base fixa versionada, consultas agendadas liberam amostras na ordem correta e a Tela 1 exibe apenas a posição já disponibilizada | `docs/implantacao.md` | Teste de relógio, cursor e idempotência | Especificado; aprovação não registrada nesta linha | Parcial — backend PostgreSQL/relógio em E2 e UI complementar em E4; em E5, velocidade de 30 ou 60 s por hora simulada escolhida na criação (DEC-028) e Tela 1 seguindo o cursor sem avançá-lo (AppTest e navegador headless). Serviço instalado, implantação externa e Tela 1 completa pendentes |
| **RF-013** | Executar cenários hipotéticos isolados na Tela 2 | Testar decisões sem alterar a operação reproduzida na Tela 1 | Alta | **CA-020:** Dado um snapshot identificado, quando o usuário executa alterações, então o resultado é versionado separadamente e não altera referência, relógio, alertas ou medições da Tela 1 | `F05-comparacao-cenarios` | Teste de isolamento de cenário | Especificado; aprovação não registrada nesta linha | Verificado no recorte bomba 10/vazamento (main, CA-020): origem imutável com o replay avançando, execução sem alterar cursor, liberações ou snapshot da Tela 1. Em E6, sensores virtuais não alteram a simulação (`test_virtual_sensor_invariance.py`). Demanda e válvula não implementadas |

---

## 2. Requisitos Não-Funcionais e Restrições (RNF)

| ID | Requisito | Racional | Métrica e Limiar de Aceite | Aprovação da definição | Implementação / verificação observada |
|---|---|---|---|---|---|
| **RNF-001** | Stack analítica padronizada em Python 3.12 | Garantir estabilidade e compatibilidade com WNTR 1.5.0 e networkx | Todas as dependências executadas em ambiente virtual venv sem pacotes não homologados | Aprovado como requisito (registro anterior) | Parcial — Python 3.12/venv e stack identificados em E1/E2/E4; pins locais registrados; portabilidade não avaliada |
| **RNF-002** | Isolamento de execução e simulação segura | Evitar qualquer possibilidade de envio de comandos acidentais a sistemas reais | Todas as integrações com fontes externas e SCADA são estritamente em modo read-only | Aprovado como requisito (registro anterior) | Parcial — referência imutável e papéis restritos testados em E2/E4; integrações reais GIS/SCADA não executadas |
| **RNF-003** | Rastreabilidade e Transparência Epistêmica | Evitar que estimativas passem por dados medidos ou heurísticas passem por IA treinada | Toda leitura exibe obrigatoriamente sua quadrupla: Origem, Disponibilidade, Validade e Atualidade | Aprovado como requisito (registro anterior) | Parcial — proveniência e desconhecidos preservados em domínio/artefatos/UI complementar; leituras SCADA e telas completas pendentes |
| **RNF-004** | Arquitetura desacoplada e sem microsserviços no MVP | Focar valor de negócio na modelagem e clareza do operador sem dispersão de infraestrutura | Aplicação monolítica modular executada em processo local | Aprovado como requisito (registro anterior) | Parcial — código modular e consulta sem LLM; aplicação completa não verificada; implantação física futura segue DEC-013 |
| **RNF-005** | Reprodutibilidade de testes e evidências | Garantir que qualquer avaliador possa auditar a solução sem dados inventados | Cada critério possui teste executável, versão de dados, configuração e saída rastreável antes de ser declarado validado | Especificado; aprovação não registrada nesta linha | Parcial — suítes, dados e logs rastreáveis existentes; nem todos os critérios de produto possuem execução de aceite |
| **RNF-006** | Separação entre detecção, localização e prognóstico | Evitar confundir anomalia atual, candidatos compatíveis e falha futura | Cada saída identifica capacidade, unidade de análise, dados disponíveis e se o score é calibrado | Especificado; aprovação não registrada nesta linha | Parcial — a avaliação agendada (E5) identifica modelo heurístico não calibrado, separa prioridade de ocorrência e preventiva e diz que não é vazamento confirmado; detector e localização F10 não implementados |
| **RNF-007** | Reprodutibilidade experimental hidráulica | Permitir repetir cenários e distinguir simulação de observação | Execuções registram rede, versão/hash, parâmetros, semente, sensores, status e falhas | Especificado; aprovação não registrada nesta linha | Verificado no recorte técnico Net3 (E1/E2) — hash, parâmetros, motor, semente null e falhas registrados; não comprova todo cenário de produto |
| **RNF-008** | Execução segura de rotinas e ferramentas | Evitar treinamento, simulação extensa ou comandos arbitrários em atualizações da UI | Rotinas possuem ID, status, limites, idempotência e ferramentas autorizadas; nenhuma execução física é permitida | Especificado; aprovação não registrada nesta linha | Parcial — jobs/controle explícitos e UI somente de consulta em E2/E4; ferramentas do assistente e limites analíticos completos pendentes |
| **RNF-009** | Persistência operacional | Evitar perda de tarefas, resultados e artefatos entre reinícios | PostgreSQL registra tarefas, estados, versões, heartbeat e referências a artefatos persistentes | Especificado; aprovação não registrada nesta linha | Parcial — PostgreSQL persiste referência, replays, jobs e mocks; heartbeat/fila analítica genérica e implantação externa pendentes |
| **RNF-010** | Idempotência e recuperação | Evitar duplicidade e tarefas abandonadas | Reimportação e disparos repetidos respeitam chaves idempotentes; tarefas abandonadas são reconciliadas | Especificado; aprovação não registrada nesta linha | Parcial — idempotência, concorrência e rollback testados em E2/E4; reconciliação genérica por heartbeat/prazo pendente |
| **RNF-011** | Implantação híbrida segura | Permitir avaliação externa sem expor banco ou Ollama | Web App público via HTTPS; PostgreSQL e Ollama privados; comunicação do modelo via Tailscale autorizado | Especificado; aprovação não registrada nesta linha | Não implementado/verificado externamente — HTTPS, VPS e Tailscale pendentes; restrição local não comprova implantação híbrida |
| **RNF-012** | Continuidade mínima da avaliação | Garantir acesso durante o período planejado sem alegar alta disponibilidade | Disponibilidade planejada de pelo menos um mês; VPS é reconhecida como ponto único de falha | Especificado; aprovação não registrada nesta linha | Não verificado — período de avaliação pública de um mês ainda não executado |
| **RNF-013** | Proveniência e reprodutibilidade da Net3 e do mock data | Distinguir modelo, resultado simulado e enriquecimento sintético | Cada artefato registra origem, versão, data, hash, unidades, configuração, semente quando aplicável e limitações | Especificado; aprovação não registrada nesta linha | Verificado nos artefatos locais Net3/replay e mocks E1–E4 — metadados/hashes e origens separados; não comprova dados reais ou calibração |
| **RNF-014** | Separação entre referência completa e dados liberados | Evitar acesso futuro e vazamento de rótulos na reprodução | Detectores e análises operacionais consultam somente amostras liberadas e sensores selecionados | Especificado; aprovação não registrada nesta linha | Parcial — barreiras temporais de amostras e conhecimento testadas em E2/E4; em E5 a avaliação agendada só grava e expõe amostras liberadas (função do worker recusa amostra futura; views do leitor limitadas ao cursor). Detectores F10 e seleção de sensores completos pendentes |

## 4. Escopo temporal e categorias de dados

1. **Modelo Net3:** somente dados efetivamente presentes no `.inp`.
2. **Resultado hidráulico simulado:** saídas WNTR/EPANET por instante, como
   pressão nos nós e vazão/velocidade nos trechos.
3. **Mock data complementar:** atributos inventados para o MVP, como material,
   idade, profundidade e histórico de manutenção; nunca são medições reais.

O relógio de demonstração relaciona tempo real, instante simulado, amostra,
disponibilização, ingestão e análise. A interface não avança o relógio e não
dispara nova simulação hidráulica da Tela 1.

## 3. Requisitos adicionais de consolidação

| ID | Requisito | Dependências | Critério de aceite | Aprovação da definição | Implementação / verificação observada |
|---|---|---|---|---|---|
| **RF-009** | Detectar possíveis vazamentos atuais com dados disponíveis dos sensores | RF-001, RF-004 | CA-014 compara Random Forest candidata com baseline de regras/desvios sem usar rótulos ou dados futuros na inferência | Especificado; aprovação não registrada nesta linha | Não implementado/verificado — detector, split por evento e métricas F10 pendentes |
| **RF-010** | Ranquear trechos/regiões candidatos à origem de uma anomalia | RF-004, RF-009 | CA-015 permite múltiplos candidatos, região suspeita e evidência insuficiente, distinguindo score de probabilidade calibrada | Especificado; aprovação não registrada nesta linha | Não implementado/verificado — ranking de localização e avaliação pendentes |
| **RF-011** | Avaliar medição temporária e configuração permanente de sensores | RF-005, RF-006 | CA-016 separa investigação de planejamento e calcula ganho verificável em cenários independentes | Especificado; aprovação não registrada nesta linha | Parcial — a F06 identifica modalidade, objetivo e métrica de ganho (DEC-030); ActiveSensing, medição temporária × permanente e avaliação em cenários independentes pendentes |
| **RF-012** | Registrar e reproduzir experimentos Net3 sem alterar a referência | RF-005, RNF-007 | CA-017 identifica arquivo, hash, unidades, elementos, parâmetros e alterações experimentais; bloqueia alegação se o arquivo não estiver disponível | Especificado; aprovação não registrada nesta linha | Verificado no recorte técnico Net3 (E1) — INP, preparação, proveniência e EPS; experimentos de produto completos não demonstrados |
| **RF-013** | Coordenar ferramentas autorizadas pelo assistente local | RNF-008, DEC-010, DEC-011 | CA-018 permite consulta/simulação limitada, valida argumentos, registra execução e mantém fluxos convencionais sem Ollama | Especificado; aprovação não registrada nesta linha | Não implementado/verificado — assistente, allowlist e ferramentas Ollama/Nemotron pendentes |
| **RF-014** | Processar ingestão e análises por tarefas persistentes | RNF-009, RNF-010 | CA-019 registra, executa, recupera e conclui tarefas sem duplicar efeitos | Especificado; aprovação não registrada nesta linha | Parcial — fila persistente e idempotência do replay em E2/E4; em E5, avaliação agendada gravada uma vez por amostra liberada (append-only, idempotente, falha não trava a liberação). Fila analítica genérica, heartbeat e recuperação pendentes |
| **RF-015** | Operar o núcleo analítico sem o notebook do assistente | DEC-013, RNF-011 | CA-020 mantém Web App, consultas, simulações e análises disponíveis com Nemotron desligado | Especificado; aprovação não registrada nesta linha | Não verificado — implantação externa e disponibilidade com notebook desligado não ensaiadas |
