# AquaGraph — Modelo de Dados e Núcleo de Integração

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Especificação Estável de Dados e Integração |

---

## 1. Visão Geral e Princípios Epistêmicos

O modelo de dados do AquaGraph foi concebido para unificar fontes heterogêneas de saneamento básico (GIS, SCADA, manutenção, arquivos de modelo hidráulico) sob identificadores consistentes, com rastreabilidade total de proveniência e governança rigorosa sobre incertezas.

### Premissas Invioláveis:
1. **O Modelo Digital não é uma réplica perfeita:** Ele representa o estado de conhecimento disponível sobre a rede. Sua confiabilidade é explicitamente ponderada pela disponibilidade, atualização e qualidade dos dados importados.
2. **Separação Rígida entre Estado Observado e Cenários Hipotéticos:** O estado operacional observado da rede é armazenado em entidades separadas e imutáveis em relação aos cenários alternativos e simulações "e se".
3. **Preservação de Versões e Recuperabilidade:** Toda análise investigativa ou recomendação de intervenção deve registrar a versão exata da topologia da rede e o intervalo temporal de referência utilizados na sua geração.
4. **Distinção Quádrupla de Origem:** Medições reais, estimativas de engenharia, simulações numéricas e dados ilustrativos (mocks) são distinguidos por enumerações estritas e nunca se confundem.

---

## 2. Núcleo de Integração: Pipeline e Regras (Camada 2)

O Núcleo de Integração orquestra a ingestão e validação dos dados externos através do fluxo determinístico:

$$\text{Receber} \longrightarrow \text{Validar} \longrightarrow \text{Normalizar} \longrightarrow \text{Vincular} \longrightarrow \text{Registrar} \longrightarrow \text{Disponibilizar}$$

### 2.1 Detalhamento das Etapas do Fluxo
1. **Receber:** Adaptadores de entrada especializados (`GISAdapter`, `SCADAAdapter`, `MaintenanceAdapter`, `HydraulicModelAdapter`) realizam a leitura física dos arquivos ou respostas de conectores em modo read-only.
2. **Validar:** Verificação estrutural de contratos (presença de chaves primárias, tipagem de coordenadas GeoJSON, intervalos plausíveis de grandezas físicas como pressões não-negativas em regime normal).
3. **Normalizar:** 
   - Conversão de unidades para os padrões de engenharia do sistema: pressão em `mca`, vazão em `L/s`, velocidade em `m/s`, cotas e extensões em `m`, diâmetros em `mm`.
   - Normalização temporal estrita em ISO 8601 com timezone explícito (UTC ou horário local com offset).
4. **Vincular (Mapeamento de Identificadores):**
   - Cruzamento entre códigos de sistemas legados (`COD_GIS`, `TAG_SCADA`, `NUM_OS`) e os identificadores internos unificados (`T-001`, `N-001`, `S-001`) via tabela de mapeamento explícito (`id_mapping.json`).
   - **Regra de Não-Agressão:** Registros sem correspondência conhecida no mapeamento são marcados com `vinculo_status = "sem_vinculo"` e preservados no modelo para auditoria. **É terminantemente proibido associar registros externos por proximidade geográfica ou semelhança léxica de strings**.
5. **Registrar:** 
   - Gravação imutável de proveniência em cada registro: `fonte` de origem, `importado_em` e identificador do lote de importação.
   - Detecção de conflitos (ex.: mesmo trecho com diâmetro divergente no GIS e no cadastro de ativos): ambos os valores são mantidos com flags de conflito registradas no relatório de importação.
6. **Disponibilizar:** Publicação das entidades aprovadas no Modelo Digital Integrado (`DataStore`).

---

## 3. Estrutura do Modelo Digital Integrado da Rede (Camada 3)

O Modelo Digital organiza-se em três grupos estruturais complementares:

```mermaid
graph TD
    subgraph MD ["Camada 3: Modelo Digital Integrado"]
        subgraph G1 ["1. Topologia e Ativos"]
            Setores["Setores (Zonas de Pressão / DMAs)"]
            Nos["Nós (Junções, Reservatórios, Tanques)"]
            Trechos["Trechos (Tubulações de Adutora e Distribuição)"]
            Acessorios["Válvulas (VRP, Bloqueio) e Bombas"]
        end
        subgraph G2 ["2. Estado Hidráulico"]
            Pressao["Pressões pontuais nos nós"]
            Vazao["Vazões e Velocidades nos trechos"]
            Fresco["Quádrupla: Origem, Disponibilidade, Validade, Atualidade"]
        end
        subgraph G3 ["3. Histórico e Eventos"]
            Eventos["Eventos Operacionais (Manobras, Paradas)"]
            Ocorrencias["Ocorrências e Investigações em Andamento"]
            InspecaoReparo["Laudos de Inspeção e Histórico de Intervenções"]
        end
    end
    G1 --> G2
    G1 --> G3
    G2 --> G3
```

### 3.1 Grupo 1: Topologia e Ativos
- **Representação Topológica:** Malha nodal conectada onde trechos conectam um `no_montante` a um `no_jusante`, preservando geometria georreferenciada em WGS84 (`EPSG:4326`).
- **Versionamento:** A topologia carrega um atributo `versao_topologia` (hash ou string semântica), garantindo que qualquer alteração cadastral gere um novo snapshot sem destruir referências de análises passadas.
- **Tratamento de Desconhecidos:** Atributos ausentes (material, ano de assentamento, profundidade) são gravados como `null` e acompanhados de `origem = "desconhecido"` e `qualidade_cadastro = "parcial"`. Não são permitidas presunções automáticas.

### 3.2 Grupo 2: Estado Hidráulico
- **Semântica Física Preservada:**
  - Pressão é grandeza pontual associada exclusivamente aos **Nós**.
  - Vazão e velocidade são grandezas vetoriais associadas aos **Trechos**. Para um trecho, a pressão nas extremidades é obtida via inspeção dos nós montante e jusante correspondentes.
- **As 4 Dimensões Ortogonais Obrigatórias:**
  1. *Origem:* `medida` (sensor físico), `estimada` (cálculo de engenharia / interpolação), `simulada` (motor WNTR/EPANET) ou `ilustrativa` (mock demonstrativo).
  2. *Disponibilidade:* `disponivel` (dado em memória), `indisponivel` (falha telemétrica) ou `pendente` (simulação ainda não executada).
  3. *Validade:* `valida` (dentro dos limites físicos), `invalida` (valores absurdos), `suspeita` (gradiente atípico) ou `nao_verificada`.
  4. *Atualidade:* `atual` (dentro da janela de frescor configurada, ex.: $\le 2h$) ou `desatualizada` (timestamp superior à janela).
- **Referência Temporal:** Toda leitura ou resultado armazena seu timestamp exato ou intervalo de amostragem.

### 3.3 Grupo 3: Histórico e Eventos
- **Eventos Operacionais:** Manobras de válvulas, partidas de grupos moto-bomba e descargas de rede, correlacionados aos ativos afetados.
- **Ocorrências e Diagnósticos:** Registro das investigações, associando evidências telemétricas, hipóteses concorrentes formuladas e lista de trechos candidatos.
- **Laudos de Campo e Intervenções:** Registro auditável de inspeções acústicas/visuais e de ordens de reparo executadas, mantendo a proveniência e histórico acumulado por trecho.
- **Avaliações agendadas de risco (implementado em 2026-11-10, DEC-029, provisória):** registro append-only no PostgreSQL local, uma linha por reprodução, amostra liberada e modelo, com nível heurístico, motivo, ponto de pressão, trechos candidatos, Top 5 F07/RF e limitações (migração 005, `contracts/replay-temporal.md` adendo 1.2). Não é `Ocorrência`: não tem evidências nem hipóteses, e a série Net3 não tem vazamento injetado.

---

## 4. Dicionário de Entidades e Atributos

*(Mantém e consolida todas as definições das 13 entidades especificadas: `Setor`, `Nó`, `Trecho`, `Sensor`, `Leitura`, `EventoOperacional`, `Ocorrência`, `Inspeção`, `Intervenção`, `Cenário`, `ResultadoSimulação`, `RecomendaçãoSensor`, `AvaliaçãoPrioridade` com seus campos detalhados, tipagens e invariantes físicos).*

---

## 5. Rastreabilidade de Referência em Análises

Toda análise gerada pelos motores da Camada 4 registra metadados de ancoragem:
- `versao_topologia`: Hash do modelo da rede utilizado.
- `intervalo_temporal_referencia`: Data/hora inicial e final das leituras consumidas.
- `versao_regras`: Identificação e versão dos parâmetros ou pesos aplicados.
- `cenario_base_id`: Em cenários alternativos, referência imutável ao cenário de referência clonado.
