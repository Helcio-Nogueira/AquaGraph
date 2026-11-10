# F04 — Investigar Ocorrência

## Objetivo

Permitir ao usuário investigar uma anomalia detectada, visualizando evidências, hipóteses e trechos candidatos, e decidir a próxima ação.

## Usuário

Profissional de saneamento investigando anomalia reportada ou detectada.

## Pré-condições

- Ocorrência existente com status `detectada` ou `em_investigação`.
- Dados do setor carregados (F01, F02).

## Comportamento

### 1. Seleção da ocorrência

Selecionar ocorrência na lista de alertas ou no mapa.

### 2. Painel de investigação

Exibir painel de investigação contendo:

- **Tipo e descrição** da ocorrência.
- **Timestamp de detecção** e **fonte** (automática, manual, telemetria, campo).
- **Status atual** da ocorrência.

### 3. Evidências

- Leituras anômalas que geraram a detecção (com sensor, valor, timestamp, desvio do esperado).
- Eventos operacionais coincidentes (manobras, paradas de bomba).
- Informações ausentes que limitam a investigação.

### 4. Hipóteses

- Lista de hipóteses possíveis (ex: vazamento no trecho T-X, alteração de demanda no nó N-Y).
- Cada hipótese com:
  - Evidências a favor
  - Evidências contra
  - Informação ausente
- Hipóteses **NÃO** são ordenadas como probabilidades — são candidatas.

### 5. Trechos candidatos

- Destacados no mapa.
- Com justificativa de por que cada trecho é candidato.

### 6. Recomendação de próxima ação

| Ação | Resultado |
|---|---|
| "Investigar no simulador" | Navega para Tela 2 com contexto da ocorrência |
| "Solicitar inspeção de campo" | Abre fluxo F08 |
| "Adicionar medição" | Sugere ponto de observação |

Cada recomendação mostra:

- Evidências que a suportam
- Limitações
- Informações ausentes

## Regras

- Anomalia **NÃO** equivale a vazamento confirmado — a interface deve usar linguagem de **investigação**, não diagnóstico.
- Trechos candidatos são **candidatos**, não localizações confirmadas.
- Prioridade de investigação da ocorrência é **DIFERENTE** de prioridade preventiva do ativo.
- **Não** deduzir quantidade de usuários sem abastecimento apenas de pressão calculada.

## Estados de Erro

| Situação | Tratamento |
|---|---|
| Ocorrência sem evidências | Exibir com nota "Sem evidências disponíveis para análise" |
| Todas as hipóteses com mesma sustentação | Indicar que são indistinguíveis (CA-007) |
| Ocorrência sem trechos candidatos | Informar limitação da localização |

## Critérios de Aceite

| ID | Descrição | Verificação |
|---|---|---|
| CA-007 | Hipóteses indistinguíveis: quando cenários produzem resultados similares, o sistema indica que são indistinguíveis | Painel exibe indicação explícita de que hipóteses não podem ser diferenciadas com as evidências disponíveis |
| — | Cada hipótese mostra evidências a favor, contra e informações ausentes | Todas as três categorias de informação presentes para cada hipótese |
| — | Ação "Investigar no simulador" navega para Tela 2 preservando contexto | Contexto da ocorrência (ID, trechos candidatos, hipóteses) transferido para o simulador |

## Fora do Escopo

- Detecção automática de anomalias (no MVP, ocorrências são criadas manualmente ou via mock).
- Diagnóstico definitivo.
- Cálculo de probabilidade calibrada.

## Implementação no recorte MVP (estado em 2026-11-10)

Não existe ocorrência F04, painel de hipóteses nem CA-007. O que existe é um recorte
descritivo que antecipa os itens 5 (trechos candidatos) e 6 (próxima ação):

- **Ponto de atenção (DEC-023, provisória, main):** junção com a maior queda de pressão no
  instante exibido em relação à média das amostras liberadas, exibida a partir de 1 mca com
  pelo menos 2 amostras; níveis A (setor), B (trechos adjacentes, área de busca) e C (fora do
  escopo). Texto fixo: anomalia descritiva, não vazamento confirmado nem detecção F10.
  Cálculo em `implement/src/services/attention_service.py`.
- **Avaliação agendada (DEC-029, provisória; branch `feature/ui-explicacoes-visual`):** o
  serviço da reprodução grava, para cada amostra liberada, nível, nó, queda e trechos
  candidatos (`implement/src/services/risk_monitor.py`). Na Tela 1, o bloco "Área de busca",
  ao lado do mapa, junta o ponto de atenção, os níveis A/B/C e a prioridade de ocorrência
  gravada, com um botão "Inspecionar trecho X" por candidato.
- **Ação seguinte:** "Simular intervenção a partir deste instante" abre a Tela 2 com o trecho
  e a amostra (F05), sem contexto de ocorrência nem hipóteses.

Pendentes: T04-01, T04-02, T04-04 (com contexto de ocorrência), T04-05 e T04-06/CA-007.
