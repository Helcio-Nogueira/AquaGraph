# AquaGraph — Catálogo e Especificação de Dados Demonstrativos (Mocks)

| Campo | Valor |
|---|---|
| **Projeto** | AquaGraph |
| **Responsável** | Helcio Nogueira |
| **Metodologia** | SDD — Spec-Driven Development |
| **Status** | Especificação do Dataset Demonstrativo do MVP |

---

## 1. Visão Geral do Conjunto de Mocks

Para o **MVP**, a Net3 será a referência hidráulica/topológica e os arquivos
abaixo complementarão somente os dados ausentes do modelo. A Tela 1 consumirá
resultados Net3/WNTR previamente preparados e persistidos; a Tela 2 criará
cenários sob solicitação. Mock data não representa telemetria, cadastro real ou
resultado hidráulico efetivamente calculado.

> [!IMPORTANT]
> A PND-019 entrega o enriquecimento complementar em
> [`net3-complementar/v1/`](net3-complementar/README.md), com gerador, hashes,
> semente e referência temporal fixas. A estrutura e os exemplos legados abaixo
> continuam como planejamento F01; não são arquivos concretos nem IDs Net3.
> Esta entrega não implementa adaptadores F01, GIS, SCADA ou cenários hidráulicos.

---

## 2. Estrutura de Arquivos Prevista

```
mocks/
├── gis/
│   ├── setores.geojson          # Limite do único setor demonstrativo Net3
│   ├── nos.geojson              # Geometria e cotas altimétricas dos nós
│   └── trechos.geojson          # Traçado e atributos cadastrais das tubulações
├── scada/
│   ├── sensores.json            # Metadados e status dos sensores
│   └── leituras.json            # Séries temporais (24h) com diferentes origens/frescores
├── manutencao/
│   ├── ocorrencias.json         # Anomalias registradas com evidências e hipóteses
│   ├── inspecoes.json           # Laudos de inspeção anteriores e inconclusivos
│   └── intervencoes.json        # Histórico de rompimentos e reparos
├── hidraulica/
│   ├── cenarios.json            # Cenários de referência e alternativas hipotéticas
│   └── resultados.json          # Resultados Net3/WNTR ou ilustrativos identificados
└── mapeamento/
    └── id_mapping.json          # Tabela explícita de correspondência de IDs externos
```

---

## 3. Topologia e Caracterização do Setor Único

A Net3 completa será tratada como o único setor demonstrativo do MVP. Não serão
criados Setor Alpha, Setor Beta ou subsetores derivados da sua topologia. Os
nomes Alpha/Beta que aparecem nos fixtures GIS existentes são dados sintéticos
legados e não representam uma decisão de setorização da Net3.

### 3.1 Rede Net3 (contexto operacional único)
- **Finalidade:** Demonstrar o ciclo completo **Detecta $\to$ Localiza $\to$ Investiga $\to$ Prioriza $\to$ Aprende**.
- **Topologia:**
  - As quantidades, unidades, padrões e controles serão obtidos do `.inp`
    efetivamente adotado e registrados no manifesto; não são fixados por este
    catálogo antes da inspeção.
- **Instrumentação:**
  - `S-001`: Sensor de pressão no nó `N-002` — **Ativo**, transmitindo a cada 15 min.
  - `S-002`: Medidor de vazão no trecho `T-002` — **Sem Comunicação** há 24 horas (valida **CA-004**).
  - `S-003`: Sensor de pressão no nó `N-007` — **Ativo**, mas com última leitura gerada há 4 horas (marcada como **Desatualizada**, valida **CA-003**).
- **Ocorrências e Anomalias:**
  - `OCO-2026-001`: Queda anômala de pressão detectada na zona intermediária, associada aos trechos candidatos `T-004` e `T-005`.
- **Histórico de Falhas:**
  - Registro de 1 rompimento ocorrido há 2 anos no trecho `T-005` (ferro fundido).
- **Cenários Hidráulicos:**
  - `C-REF-01`: Operação nominal normal em dia útil.
  - `C-ALT-01`: Hipótese 1 — Vazamento pontual de 5 L/s no trecho `T-004`.
  - `C-ALT-02`: Hipótese 2 — Alteração brusca de consumo industrial no nó `N-005` (indistinguível de C-ALT-01 nos sensores existentes, valida **CA-007**).
  - `C-ALT-03`: Cenário hipotético criado sem execução simulada (valida **CA-006**).

---

## 4. Lacunas Deliberadas e Cenários de Borda Canônicos

Para assegurar que o sistema não presuma redes perfeitas nem invente informações ausentes, os mocks incorporam deliberadamente as seguintes anomalias:

| Elemento | Anomalia Injetada no Mock | Comportamento Esperado do Sistema | Critério Validado |
|---|---|---|---|
| **Trecho `T-003`** | `material = null` (`origem = "desconhecido"`); `ano_instalacao = null` | Exibir "Desconhecido" na interface; marcar qualidade cadastral como "parcial"; manter no radar preventivo via ajuste de incerteza | **CA-002** e **CA-009** |
| **Nó `N-004`** | `elevacao_m = 750.0` com `elevacao_origem = "estimada"` e hipótese "interpolação topográfica SRTM" | Exibir badge indicativo de estimativa com tooltip explicando a hipótese | Princípio da Transparência |
| **Sensor `S-002`** | `status_comunicacao = "sem_comunicacao"`, última transmissão há 24h | Exibir no sumário de alertas e no mapa com ícone distintivo de inoperância | **CA-004** |
| **Leitura `L-010`** | `origem = "medida"`, timestamp de 4 horas atrás | Exibir valor original rotulado simultaneamente como "medida" e "desatualizada" | **CA-003** |
| **Registro `OS-999`** | Ordem de manutenção referenciando o código externo `"PIPE-XYZ"` | Importar e sinalizar no relatório como `"sem vínculo conhecido"`, sem descarte e sem agregação forçada por proximidade | **CA-005** |
| **Cenário `C-ALT-03`** | `origem_resultado = "pendente"` (sem resultados calculados) | Exibir tela com aviso de "Pendente", sem preencher tabelas com valores zero | **CA-006** |
| **Cenários `C-ALT-01` vs `C-ALT-02`** | Variações de pressão no ponto de monitoramento `S-001` inferiores a 0.1 mca | Apresentar parecer técnico indicando que as hipóteses são "indistinguíveis com a instrumentação atual" | **CA-007** |
| **Nó `N-010`** | Ponto insensível a jusante de válvula reguladora (exemplo legado; a Net3 não tem VRP) | Avaliação de sensor virtual no nó retorna `sem_ganho = true` com justificativa hidráulica. No recorte Net3 vigente (F06, DEC-030) o ponto verificado é o nó `60`, ligado ao reservatório River e antes da bomba 335 (ΔP máx. 0,0033 mca) | **CA-008** |
| **Inspeção `INSP-002`** | Laudo acústico no trecho `T-008` com resultado `"inconclusivo"` por ruído externo | Manter ocorrência em investigação e sugerir técnica alternativa (correlação noturna) | **CA-010** |

---

## 5. Exemplos Mínimos de Registros Mock

### 5.1 Trecho com Cadastro Incompleto (`mocks/gis/trechos.geojson`)
```json
{
  "type": "Feature",
  "geometry": {
    "type": "LineString",
    "coordinates": [[-46.6490, -23.5460], [-46.6485, -23.5455]]
  },
  "properties": {
    "id": "T-003",
    "setor_id": "setor-alpha",
    "no_montante_id": "N-005",
    "no_jusante_id": "N-006",
    "material": null,
    "material_origem": "desconhecido",
    "material_hipotese": null,
    "diametro_mm": 150.0,
    "extensao_m": 80.0,
    "ano_instalacao": null,
    "profundidade_m": null,
    "sistema_origem_ids": { "gis": "GIS-P-0003" },
    "fonte": "gis_cadastro_v2",
    "atualizado_em": "2026-01-15T10:00:00-03:00",
    "qualidade_cadastro": "parcial"
  }
}
```

### 5.2 Leitura Medida e Desatualizada (`mocks/scada/leituras.json`)
```json
{
  "id": "L-010",
  "sensor_id": "S-003",
  "timestamp": "2026-10-28T10:00:00-03:00",
  "valor": 31.4,
  "unidade": "mca",
  "origem": "medida",
  "disponibilidade": "disponivel",
  "validade": "valida",
  "atualidade": "desatualizada",
  "atualidade_regra": "leitura_max_2h",
  "qualidade_notas": "Último pacote telemétrico registrado antes da interrupção do concentrador",
  "fonte": "scada_telemetria"
}
```

### 5.3 Ocorrência com Hipóteses Indistinguíveis (`mocks/manutencao/ocorrencias.json`)
```json
{
  "id": "OCO-2026-001",
  "tipo": "anomalia_pressao",
  "status": "em_investigacao",
  "descricao": "Queda atípica de 4.2 mca no nó N-002 no horário de pico matutino",
  "timestamp_deteccao": "2026-10-28T08:15:00-03:00",
  "setor_id": "setor-alpha",
  "trechos_candidatos": ["T-004", "T-005"],
  "evidencias": [
    {
      "tipo": "telemetria",
      "descricao": "Queda abrupta de pressão em S-001 sem correlação com manobra de válvula cadastrada",
      "sensor_id": "S-001",
      "desvio": -4.2,
      "timestamp": "2026-10-28T08:10:00-03:00"
    }
  ],
  "hipoteses": [
    {
      "id": "HIP-01",
      "descricao": "Vazamento não visível de 5 L/s no trecho T-004",
      "evidencias_favor": ["Queda de pressão no nó N-002"],
      "evidencias_contra": [],
      "informacoes_ausentes": ["Vazão na derivação montante (sensor S-002 inoperante)"]
    },
    {
      "id": "HIP-02",
      "descricao": "Sobredemanda localizada pontual no nó N-005",
      "evidencias_favor": ["Perfil temporal compatível com acionamento de bomba industrial"],
      "evidencias_contra": [],
      "informacoes_ausentes": ["Medição no hidrômetro do macroconsumidor"]
    }
  ],
  "prioridade_investigacao": 8.5,
  "fonte_deteccao": "automatica",
  "registrado_em": "2026-10-28T08:20:00-03:00"
}
```

### 5.4 Registro Externo Sem Vínculo Mapeado (`mocks/manutencao/intervencoes.json`)
```json
{
  "id": "INT-999",
  "trecho_id": "PIPE-XYZ",
  "tipo": "reparo",
  "data_inicio": "2025-11-20T14:00:00-03:00",
  "descricao": "Troca de junta de acoplamento mecânico reportada em OS legada",
  "material_utilizado": "Ferro dúctil",
  "fonte": "manutencao_legado_sap",
  "registrado_em": "2025-11-21T09:00:00-03:00"
}
```
