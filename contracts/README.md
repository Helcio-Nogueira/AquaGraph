# Contratos de Dados — AquaGraph

> [!IMPORTANT]
> Este documento define os contratos de dados canônicos do sistema AquaGraph. Todas as camadas (ingestão, armazenamento, API, visualização) **devem** respeitar os tipos, unidades e invariantes aqui especificados. Qualquer desvio constitui defeito.

> **Versão:** 2 — provisória (DEC-032), aplicada **por seção**: cada seção já migrada traz a linha "Status de versão: v2 aplicada (<passo>)"; uma seção sem essa linha segue a v1 (estado do commit `6058838`, de 2026-10-31). O único changelog é a [§6 Histórico de versões](#6-histórico-de-versões).

---

## Sumário

1. [Unidades Padrão](#1-unidades-padrão)
2. [Entidades](#2-entidades)
   - [2.1 Setor](#21-setor)
   - [2.2 Nó](#22-nó)
   - [2.3 Trecho](#23-trecho)
   - [2.4 Sensor](#24-sensor)
   - [2.5 Leitura](#25-leitura)
   - [2.6 EventoOperacional](#26-eventooperacional)
   - [2.7 Ocorrência](#27-ocorrência)
   - [2.8 Inspeção](#28-inspeção)
   - [2.9 Intervenção](#29-intervenção)
   - [2.10 Cenário](#210-cenário)
   - [2.11 ResultadoSimulação](#211-resultadosimulação)
   - [2.12 RecomendaçãoSensor](#212-recomendaçãosensor)
   - [2.13 AvaliaçãoPrioridade](#213-avaliaçãoprioridade)
3. [Diagrama de Relacionamentos](#3-diagrama-de-relacionamentos)
4. [Mapeamento de Identificadores Entre Fontes](#4-mapeamento-de-identificadores-entre-fontes)
5. [Contratos de Serviços entre Camadas da Arquitetura](#5-contratos-de-serviços-entre-camadas-da-arquitetura)
6. [Histórico de versões](#6-histórico-de-versões)

---

## 1. Unidades Padrão

Todas as grandezas físicas no AquaGraph seguem as unidades padronizadas abaixo. Dados ingeridos em unidades diferentes **devem** ser convertidos na camada de ingestão antes de persistência.

| Grandeza | Unidade Padrão | Símbolo |
|---|---|---|
| Pressão | metros de coluna d'água | mca |
| Vazão | litros por segundo | L/s |
| Velocidade | metros por segundo | m/s |
| Comprimento / Extensão | metros | m |
| Diâmetro | milímetros | mm |
| Profundidade | metros | m |
| Elevação | metros | m |
| Coordenadas | graus decimais (WGS84 EPSG:4326) | ° |
| Timestamps | ISO 8601 com timezone | — |

> [!NOTE]
> O sistema de referência espacial adotado é **WGS 84 (EPSG:4326)**. Coordenadas projetadas (ex.: UTM) devem ser reprojetadas na ingestão.

---

## 2. Entidades

### 2.1 Setor

Representa uma subdivisão operacional da rede de distribuição de água. Cada setor agrupa nós e trechos que compõem um subgrafo da rede.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do setor no sistema AquaGraph |
| `nome` | string | ✅ | ❌ | — | Nome descritivo do setor |
| `geometria_contorno` | GeoJSON Polygon | ❌ | ✅ | ° (WGS84) | Polígono de contorno geográfico do setor |
| `sistema_origem_id` | string | ❌ | ✅ | — | Identificador do setor no sistema de origem (ex.: SAP, GIS) |
| `fonte` | string | ✅ | ❌ | — | Identificador da fonte de dados que originou o registro |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Data/hora da última atualização do registro, com timezone |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `geometria_contorno`, quando presente, deve ser um polígono fechado válido (primeiro e último ponto coincidentes).

#### Exemplo JSON

```json
{
  "id": "setor-alpha",
  "nome": "Setor Alpha",
  "geometria_contorno": {
    "type": "Polygon",
    "coordinates": [
      [
        [-46.65, -23.55],
        [-46.64, -23.55],
        [-46.64, -23.54],
        [-46.65, -23.54],
        [-46.65, -23.55]
      ]
    ]
  },
  "sistema_origem_id": "SAP-001",
  "fonte": "gis_cadastro_v2",
  "atualizado_em": "2026-01-15T10:00:00-03:00"
}
```

---

### 2.2 Nó

Representa um ponto da rede hidráulica: junção de tubulações, ponto de demanda, reservatório, tanque ou conexão de bomba.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do nó |
| `setor_id` | string (FK→Setor) | ✅ | ❌ | — | Setor ao qual o nó pertence |
| `coordenadas` | GeoJSON Point | ✅ | ❌ | ° (WGS84) | Localização geográfica do nó |
| `elevacao_m` | float | ❌ | ✅ | m | Elevação topográfica do nó |
| `elevacao_origem` | enum | Condicional¹ | ❌ | — | Origem da informação de elevação |
| `tipo` | enum | ✅ | ❌ | — | Classificação funcional do nó |
| `sistema_origem_ids` | map[string, string] | ❌ | ✅ | — | Mapeamento de identificadores em sistemas externos |
| `fonte` | string | ✅ | ❌ | — | Fonte de dados de origem |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização do registro |
| `qualidade_cadastro` | enum | ✅ | ❌ | — | Indicador de completude cadastral |

¹ **Obrigatório quando `elevacao_m` estiver presente.**

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `elevacao_origem` | `medida`, `estimada`, `desconhecida` |
| `tipo` | `junção`, `reservatório`, `tanque`, `bomba_conexão` |
| `qualidade_cadastro` | `completo`, `parcial`, `estimado`, `desconhecido` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `setor_id` deve referenciar um `Setor` existente.
- Se `elevacao_m` for `null`, então `elevacao_origem` **deve** ser `"desconhecida"`.
- Se `elevacao_m` estiver presente, `elevacao_origem` **deve** ser `"medida"` ou `"estimada"`.

#### Exemplo JSON

```json
{
  "id": "N-001",
  "setor_id": "setor-alpha",
  "coordenadas": {
    "type": "Point",
    "coordinates": [-46.6510, -23.5480]
  },
  "elevacao_m": 742.5,
  "elevacao_origem": "medida",
  "tipo": "junção",
  "sistema_origem_ids": {
    "gis": "GIS-N-0001",
    "epanet": "J-101"
  },
  "fonte": "gis_cadastro_v2",
  "atualizado_em": "2026-01-15T10:00:00-03:00",
  "qualidade_cadastro": "completo"
}
```

---

### 2.3 Trecho

Representa um segmento de tubulação (pipe) que conecta dois nós na rede hidráulica.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do trecho |
| `setor_id` | string (FK→Setor) | ✅ | ❌ | — | Setor ao qual o trecho pertence |
| `no_montante_id` | string (FK→Nó) | ✅ | ❌ | — | Nó na extremidade de montante |
| `no_jusante_id` | string (FK→Nó) | ✅ | ❌ | — | Nó na extremidade de jusante |
| `geometria` | GeoJSON LineString | ✅ | ❌ | ° (WGS84) | Traçado geográfico da tubulação |
| `material` | string | ❌ | ✅ | — | Material da tubulação (ex.: ferro fundido, PVC, PEAD) |
| `material_origem` | enum | ✅ | ❌ | — | Origem da informação de material |
| `material_hipotese` | string | ❌ | ✅ | — | Justificativa técnica quando material é estimado |
| `diametro_mm` | float | ❌ | ✅ | mm | Diâmetro nominal da tubulação |
| `extensao_m` | float | ❌ | ✅ | m | Comprimento do trecho |
| `ano_instalacao` | integer | ❌ | ✅ | — | Ano de instalação da tubulação |
| `profundidade_m` | float | ❌ | ✅ | m | Profundidade média de assentamento |
| `sistema_origem_ids` | map[string, string] | ❌ | ✅ | — | Mapeamento de identificadores externos |
| `fonte` | string | ✅ | ❌ | — | Fonte de dados de origem |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização do registro |
| `qualidade_cadastro` | enum | ✅ | ❌ | — | Indicador de completude cadastral |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `material_origem` | `cadastro`, `estimativa`, `desconhecido` |
| `qualidade_cadastro` | `completo`, `parcial`, `estimado`, `desconhecido` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `no_montante_id` ≠ `no_jusante_id` (um trecho não pode conectar um nó a si mesmo).
- `no_montante_id` e `no_jusante_id` devem referenciar `Nó` existentes.
- `setor_id` deve referenciar um `Setor` existente.
- Se `material` for `null`, então `material_origem` **deve** ser `"desconhecido"`.
- Se `material_origem` for `"estimativa"`, `material_hipotese` **deve** conter a justificativa.

#### Exemplo JSON — Cadastro Completo

```json
{
  "id": "T-001",
  "setor_id": "setor-alpha",
  "no_montante_id": "N-001",
  "no_jusante_id": "N-002",
  "geometria": {
    "type": "LineString",
    "coordinates": [
      [-46.6510, -23.5480],
      [-46.6505, -23.5475],
      [-46.6500, -23.5470]
    ]
  },
  "material": "ferro fundido",
  "material_origem": "cadastro",
  "material_hipotese": null,
  "diametro_mm": 200.0,
  "extensao_m": 150.0,
  "ano_instalacao": 1985,
  "profundidade_m": 1.2,
  "sistema_origem_ids": {
    "gis": "GIS-P-0001",
    "epanet": "P-101"
  },
  "fonte": "gis_cadastro_v2",
  "atualizado_em": "2026-01-15T10:00:00-03:00",
  "qualidade_cadastro": "completo"
}
```

#### Exemplo JSON — Cadastro Incompleto (material desconhecido)

```json
{
  "id": "T-003",
  "setor_id": "setor-alpha",
  "no_montante_id": "N-005",
  "no_jusante_id": "N-006",
  "geometria": {
    "type": "LineString",
    "coordinates": [
      [-46.6490, -23.5460],
      [-46.6485, -23.5455]
    ]
  },
  "material": null,
  "material_origem": "desconhecido",
  "material_hipotese": null,
  "diametro_mm": 150.0,
  "extensao_m": 80.0,
  "ano_instalacao": null,
  "profundidade_m": null,
  "sistema_origem_ids": {
    "gis": "GIS-P-0003"
  },
  "fonte": "gis_cadastro_v2",
  "atualizado_em": "2026-01-15T10:00:00-03:00",
  "qualidade_cadastro": "parcial"
}
```

> [!WARNING]
> Um trecho com `material` nulo e `material_origem` diferente de `"desconhecido"` constitui violação de contrato. A camada de ingestão deve rejeitar ou corrigir esse dado antes da persistência.

---

### 2.4 Sensor

Representa um instrumento de medição (real ou virtual) instalado em um ponto da rede. Um sensor pode estar associado a um **Nó** ou a um **Trecho**, nunca a ambos simultaneamente.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do sensor |
| `tipo` | string | ✅ | ❌ | — | Tipo do sensor (ex.: `pressao`, `vazao`, `nivel`, `qualidade`) |
| `grandeza_observada` | string | ✅ | ❌ | — | Grandeza física medida (ex.: `pressão`, `vazão`) |
| `unidade` | string | ✅ | ❌ | — | Unidade de medida conforme tabela de unidades padrão |
| `localizacao_no_id` | string (FK→Nó) | Condicional¹ | ✅ | — | Nó onde o sensor está instalado |
| `localizacao_trecho_id` | string (FK→Trecho) | Condicional¹ | ✅ | — | Trecho onde o sensor está instalado |
| `coordenadas` | GeoJSON Point | ✅ | ❌ | ° (WGS84) | Posição geográfica do sensor |
| `status_comunicacao` | enum | ✅ | ❌ | — | Estado atual de comunicação |
| `ultima_comunicacao` | datetime ISO 8601 | ❌ | ✅ | — | Timestamp da última comunicação recebida |
| `fonte` | string | ✅ | ❌ | — | Fonte de dados (ex.: `scada_telemetria`) |
| `virtual` | boolean | ✅ | ❌ | — | `true` se for sensor virtual (calculado, não físico) |

¹ **Exatamente um** entre `localizacao_no_id` e `localizacao_trecho_id` deve ser preenchido; o outro deve ser `null`.

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `status_comunicacao` | `ativo`, `intermitente`, `sem_comunicacao`, `desativado` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- Exatamente um entre `localizacao_no_id` e `localizacao_trecho_id` deve ser não nulo (exclusividade mútua).
- A referência FK deve apontar para entidade existente.
- `unidade` deve ser compatível com a `grandeza_observada` segundo a tabela de unidades padrão.

#### Exemplo JSON — Sensor de pressão ativo em um nó

```json
{
  "id": "S-001",
  "tipo": "pressao",
  "grandeza_observada": "pressão",
  "unidade": "mca",
  "localizacao_no_id": "N-002",
  "localizacao_trecho_id": null,
  "coordenadas": {
    "type": "Point",
    "coordinates": [-46.6500, -23.5470]
  },
  "status_comunicacao": "ativo",
  "ultima_comunicacao": "2026-10-28T14:30:00-03:00",
  "fonte": "scada_telemetria",
  "virtual": false
}
```

#### Exemplo JSON — Sensor de vazão sem comunicação em um trecho

```json
{
  "id": "S-002",
  "tipo": "vazao",
  "grandeza_observada": "vazão",
  "unidade": "L/s",
  "localizacao_no_id": null,
  "localizacao_trecho_id": "T-002",
  "coordenadas": {
    "type": "Point",
    "coordinates": [-46.6495, -23.5465]
  },
  "status_comunicacao": "sem_comunicacao",
  "ultima_comunicacao": "2026-10-27T14:30:00-03:00",
  "fonte": "scada_telemetria",
  "virtual": false
}
```

---

### 2.5 Leitura

Representa uma medição pontual registrada por um sensor em um instante específico. Cada leitura carrega metadados de qualidade que classificam sua origem, disponibilidade, validade e atualidade de forma independente.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da leitura |
| `sensor_id` | string (FK→Sensor) | ✅ | ❌ | — | Sensor que gerou a leitura |
| `timestamp` | datetime ISO 8601 | ✅ | ❌ | — | Momento da medição |
| `valor` | float | ✅ | ❌ | (conforme `unidade`) | Valor numérico da medição |
| `unidade` | string | ✅ | ❌ | — | Unidade do valor (deve coincidir com a do sensor) |
| `origem` | enum | ✅ | ❌ | — | Como o valor foi obtido |
| `disponibilidade` | enum | ✅ | ❌ | — | Se o dado está disponível ou ausente |
| `validade` | enum | ✅ | ❌ | — | Se o valor passou nas verificações de plausibilidade |
| `atualidade` | enum | ✅ | ❌ | — | Se a leitura é recente o suficiente para uso operacional |
| `atualidade_regra` | string | ✅ | ❌ | — | Identificador da regra de atualidade aplicada |
| `qualidade_notas` | string | ❌ | ✅ | — | Notas textuais explicativas sobre a qualidade |
| `fonte` | string | ✅ | ❌ | — | Fonte de dados de origem |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `origem` | `medida`, `estimada`, `interpolada`, `default` |
| `disponibilidade` | `disponivel`, `indisponivel` |
| `validade` | `valida`, `suspeita`, `invalida` |
| `atualidade` | `atual`, `desatualizada` |

> [!IMPORTANT]
> **Independência das dimensões de qualidade:** Uma leitura pode ser `"medida"` **e** `"desatualizada"` simultaneamente. Isso ocorre quando uma leitura real (proveniente de instrumento) é válida mas anterior ao limiar temporal de atualidade. Uma leitura `"estimada"` **nunca** deve ser reclassificada como `"medida"` pelo fato de ter sido importada — a origem reflete o método de obtenção, não o canal de ingestão.

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `sensor_id` deve referenciar um `Sensor` existente.
- `unidade` deve ser idêntica à `unidade` do `Sensor` referenciado.
- Se `disponibilidade` for `"indisponivel"`, o `valor` pode ser um sentinela (ex.: `NaN`) mas o registro deve existir para preservar a série temporal.
- `atualidade_regra` deve identificar a regra de negócio que determinou a classificação de `atualidade` (ex.: `"leitura_max_2h"` significa que leituras com mais de 2 horas são classificadas como desatualizadas).

#### Exemplo JSON — Leitura válida e atual

```json
{
  "id": "L-001",
  "sensor_id": "S-001",
  "timestamp": "2026-10-28T14:30:00-03:00",
  "valor": 28.5,
  "unidade": "mca",
  "origem": "medida",
  "disponibilidade": "disponivel",
  "validade": "valida",
  "atualidade": "atual",
  "atualidade_regra": "leitura_max_2h",
  "qualidade_notas": null,
  "fonte": "scada_telemetria"
}
```

#### Exemplo JSON — Leitura medida porém desatualizada

```json
{
  "id": "L-010",
  "sensor_id": "S-001",
  "timestamp": "2026-10-28T08:00:00-03:00",
  "valor": 30.2,
  "unidade": "mca",
  "origem": "medida",
  "disponibilidade": "disponivel",
  "validade": "valida",
  "atualidade": "desatualizada",
  "atualidade_regra": "leitura_max_2h",
  "qualidade_notas": "Leitura medida válida, porém anterior ao limiar de atualidade",
  "fonte": "scada_telemetria"
}
```

---

### 2.6 EventoOperacional

Representa um evento relevante na operação da rede, como manobras de válvula, acionamentos de bomba, mudanças de regime operacional ou alertas SCADA.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do evento |
| `setor_id` | string (FK→Setor) | ✅ | ❌ | — | Setor onde o evento ocorreu |
| `tipo` | enum | ✅ | ❌ | — | Categoria do evento |
| `descricao` | string | ✅ | ❌ | — | Descrição textual do evento |
| `timestamp_inicio` | datetime ISO 8601 | ✅ | ❌ | — | Início do evento |
| `timestamp_fim` | datetime ISO 8601 | ❌ | ✅ | — | Fim do evento (nulo se em andamento) |
| `componente_ids` | list[string] | ❌ | ✅ | — | IDs dos componentes afetados (nós, trechos, sensores) |
| `severidade` | enum | ✅ | ❌ | — | Nível de severidade |
| `fonte` | string | ✅ | ❌ | — | Sistema de origem (ex.: `scada`, `operacao_manual`) |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização do registro |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo` | `manobra_valvula`, `acionamento_bomba`, `mudanca_regime`, `alerta_scada`, `manutencao_programada`, `outro` |
| `severidade` | `informativo`, `atencao`, `alerta`, `critico` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `setor_id` deve referenciar um `Setor` existente.
- Se `timestamp_fim` for preenchido, deve ser ≥ `timestamp_inicio`.
- `componente_ids`, quando presente, deve conter IDs válidos de entidades existentes.

#### Exemplo JSON

```json
{
  "id": "EV-001",
  "setor_id": "setor-alpha",
  "tipo": "alerta_scada",
  "descricao": "Queda de pressão detectada no sensor S-001 abaixo do limiar operacional de 15 mca",
  "timestamp_inicio": "2026-10-28T14:35:00-03:00",
  "timestamp_fim": null,
  "componente_ids": ["S-001", "N-002"],
  "severidade": "alerta",
  "fonte": "scada",
  "atualizado_em": "2026-10-28T14:35:00-03:00"
}
```

---

### 2.7 Ocorrência

Representa uma anomalia detectada ou reportada na rede que requer investigação. Uma ocorrência agrega evidências (leituras, eventos) e hipóteses explicativas, além de listar trechos candidatos à localização do problema.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da ocorrência |
| `setor_id` | string (FK→Setor) | ✅ | ❌ | — | Setor onde a anomalia foi detectada |
| `tipo` | enum | ✅ | ❌ | — | Tipo de anomalia |
| `descricao` | string | ✅ | ❌ | — | Descrição textual da ocorrência |
| `status` | enum | ✅ | ❌ | — | Estado atual da investigação |
| `timestamp_deteccao` | datetime ISO 8601 | ✅ | ❌ | — | Quando a anomalia foi detectada |
| `timestamp_resolucao` | datetime ISO 8601 | ❌ | ✅ | — | Quando foi resolvida (nulo se aberta) |
| `evidencias` | list[Evidencia] | ✅ | ❌ | — | Evidências que suportam a detecção |
| `hipoteses` | list[Hipotese] | ❌ | ✅ | — | Hipóteses explicativas geradas |
| `trechos_candidatos` | list[TrechoCandidato] | ❌ | ✅ | — | Trechos com maior probabilidade de serem a causa |
| `fonte` | string | ✅ | ❌ | — | Fonte ou mecanismo de detecção |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização |

#### Subestruturas

**Evidencia:**

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `tipo` | enum (`leitura`, `evento`, `relato`, `simulacao`) | ✅ | Tipo da evidência |
| `referencia_id` | string | ✅ | ID da entidade referenciada (leitura, evento, etc.) |
| `descricao` | string | ✅ | Descrição textual da evidência |
| `timestamp` | datetime ISO 8601 | ✅ | Quando a evidência foi observada |

**Hipotese:**

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | string | ✅ | Identificador da hipótese |
| `tipo` | enum (`vazamento`, `ruptura`, `bloqueio`, `demanda_anomala`, `falha_sensor`, `outro`) | ✅ | Tipo da hipótese |
| `descricao` | string | ✅ | Descrição textual |
| `confianca` | float (0.0–1.0) | ✅ | Grau de confiança |
| `cenarios_associados` | list[string] | ❌ | IDs de cenários de simulação que testaram esta hipótese |

**TrechoCandidato:**

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `trecho_id` | string (FK→Trecho) | ✅ | ID do trecho candidato |
| `score` | float (0.0–1.0) | ✅ | Pontuação de probabilidade |
| `justificativa` | string | ✅ | Razão pela qual o trecho é candidato |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo` | `anomalia_pressao`, `anomalia_vazao`, `vazamento_confirmado`, `ruptura`, `qualidade_agua`, `outro` |
| `status` | `aberta`, `em_investigacao`, `confirmada`, `resolvida`, `descartada` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `setor_id` deve referenciar um `Setor` existente.
- `evidencias` deve conter ao menos uma evidência.
- Todos os `trecho_id` em `trechos_candidatos` devem referenciar trechos existentes.
- Soma dos `score` em `trechos_candidatos` não precisa ser 1.0, mas cada score individual deve estar no intervalo [0.0, 1.0].

#### Exemplo JSON

```json
{
  "id": "OC-001",
  "setor_id": "setor-alpha",
  "tipo": "anomalia_pressao",
  "descricao": "Queda de pressão sustentada detectada no sensor S-001, sugerindo possível vazamento no entorno",
  "status": "em_investigacao",
  "timestamp_deteccao": "2026-10-28T14:35:00-03:00",
  "timestamp_resolucao": null,
  "evidencias": [
    {
      "tipo": "leitura",
      "referencia_id": "L-001",
      "descricao": "Pressão de 28.5 mca no S-001 — abaixo do padrão de 32 mca para o horário",
      "timestamp": "2026-10-28T14:30:00-03:00"
    },
    {
      "tipo": "evento",
      "referencia_id": "EV-001",
      "descricao": "Alerta SCADA de queda de pressão disparado",
      "timestamp": "2026-10-28T14:35:00-03:00"
    }
  ],
  "hipoteses": [
    {
      "id": "H-001",
      "tipo": "vazamento",
      "descricao": "Vazamento na tubulação de ferro fundido de 1985 entre N-003 e N-004",
      "confianca": 0.72,
      "cenarios_associados": ["CEN-002"]
    },
    {
      "id": "H-002",
      "tipo": "demanda_anomala",
      "descricao": "Aumento de demanda não previsto na região sul do setor",
      "confianca": 0.25,
      "cenarios_associados": []
    }
  ],
  "trechos_candidatos": [
    {
      "trecho_id": "T-003",
      "score": 0.72,
      "justificativa": "Trecho sem material conhecido, localizado na zona de influência do sensor S-001"
    },
    {
      "trecho_id": "T-005",
      "score": 0.55,
      "justificativa": "Histórico de rompimento anterior; tubulação de ferro fundido com 40+ anos"
    }
  ],
  "fonte": "analise_automatica",
  "atualizado_em": "2026-10-28T15:00:00-03:00"
}
```

---

### 2.8 Inspeção

Representa uma inspeção de campo realizada para investigar uma ocorrência ou verificar o estado de um trecho.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da inspeção |
| `ocorrencia_id` | string (FK→Ocorrência) | ❌ | ✅ | — | Ocorrência que motivou a inspeção |
| `trecho_id` | string (FK→Trecho) | ✅ | ❌ | — | Trecho inspecionado |
| `data_inspecao` | datetime ISO 8601 | ✅ | ❌ | — | Data e hora da inspeção |
| `tipo_inspecao` | enum | ✅ | ❌ | — | Método de inspeção utilizado |
| `resultado` | enum | ✅ | ❌ | — | Resultado da inspeção |
| `descricao` | string | ✅ | ❌ | — | Descrição detalhada dos achados |
| `coordenadas_achado` | GeoJSON Point | ❌ | ✅ | ° (WGS84) | Localização exata do achado, quando aplicável |
| `responsavel` | string | ✅ | ❌ | — | Nome ou identificador do responsável |
| `fotos` | list[string] | ❌ | ✅ | — | URLs ou referências a registros fotográficos |
| `fonte` | string | ✅ | ❌ | — | Sistema de registro de origem |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo_inspecao` | `visual`, `acustica`, `correlacao`, `escavacao`, `cctv`, `outro` |
| `resultado` | `normal`, `anomalia_detectada`, `vazamento_confirmado`, `ruptura_confirmada`, `inconclusivo` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `trecho_id` deve referenciar um `Trecho` existente.
- `ocorrencia_id`, quando presente, deve referenciar uma `Ocorrência` existente.

#### Exemplo JSON

```json
{
  "id": "INSP-001",
  "ocorrencia_id": "OC-001",
  "trecho_id": "T-005",
  "data_inspecao": "2026-10-28T16:30:00-03:00",
  "tipo_inspecao": "acustica",
  "resultado": "anomalia_detectada",
  "descricao": "Escuta acústica detectou ruído compatível com vazamento subterrâneo entre os pontos kilométricos 0+050 e 0+080 do trecho T-005",
  "coordenadas_achado": {
    "type": "Point",
    "coordinates": [-46.6488, -23.5458]
  },
  "responsavel": "Equipe Campo 03",
  "fotos": ["foto_insp001_01.jpg", "foto_insp001_02.jpg"],
  "fonte": "sistema_manutencao",
  "atualizado_em": "2026-10-28T17:00:00-03:00"
}
```

---

### 2.9 Intervenção

Representa uma ação corretiva ou preventiva executada sobre um trecho da rede.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da intervenção |
| `trecho_id` | string (FK→Trecho) | ✅ | ❌ | — | Trecho onde a intervenção foi realizada |
| `inspecao_id` | string (FK→Inspeção) | ❌ | ✅ | — | Inspeção que motivou a intervenção |
| `tipo` | enum | ✅ | ❌ | — | Tipo de intervenção |
| `descricao` | string | ✅ | ❌ | — | Descrição da intervenção |
| `data_inicio` | datetime ISO 8601 | ✅ | ❌ | — | Data de início |
| `data_fim` | datetime ISO 8601 | ❌ | ✅ | — | Data de conclusão (nulo se em andamento) |
| `status` | enum | ✅ | ❌ | — | Status da intervenção |
| `responsavel` | string | ✅ | ❌ | — | Equipe ou responsável |
| `material_utilizado` | string | ❌ | ✅ | — | Material utilizado no reparo |
| `custo_estimado` | float | ❌ | ✅ | BRL | Custo estimado da intervenção |
| `fonte` | string | ✅ | ❌ | — | Sistema de registro de origem |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo` | `reparo_pontual`, `substituicao_trecho`, `revestimento`, `manutencao_preventiva`, `outro` |
| `status` | `planejada`, `em_execucao`, `concluida`, `cancelada` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `trecho_id` deve referenciar um `Trecho` existente.
- `inspecao_id`, quando presente, deve referenciar uma `Inspeção` existente.
- Se `data_fim` preenchido, deve ser ≥ `data_inicio`.

#### Exemplo JSON

```json
{
  "id": "INT-001",
  "trecho_id": "T-005",
  "inspecao_id": "INSP-001",
  "tipo": "reparo_pontual",
  "descricao": "Reparo de vazamento com braçadeira em tubulação de ferro fundido DN200 no trecho T-005",
  "data_inicio": "2026-10-28T18:00:00-03:00",
  "data_fim": "2026-10-28T22:00:00-03:00",
  "status": "concluida",
  "responsavel": "Equipe Reparo 07",
  "material_utilizado": "Braçadeira de reparo inox DN200",
  "custo_estimado": 4500.00,
  "fonte": "sistema_manutencao",
  "atualizado_em": "2026-10-28T22:30:00-03:00"
}
```

---

### 2.10 Cenário

Representa um cenário de simulação hidráulica. Cenários podem ser baseados em outros cenários (herança), e cada um contém um conjunto de alterações sobre o cenário base ou sobre o estado real da rede.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do cenário |
| `nome` | string | ✅ | ❌ | — | Nome descritivo |
| `descricao` | string | ✅ | ❌ | — | Descrição detalhada do que o cenário simula |
| `tipo` | enum | ✅ | ❌ | — | Classificação do cenário |
| `cenario_base_id` | string (FK→Cenário) | ❌ | ✅ | — | Cenário pai (nulo para cenário de referência) |
| `setor_id` | string (FK→Setor) | ✅ | ❌ | — | Setor abrangido pela simulação |
| `timestamp_referencia` | datetime ISO 8601 | ✅ | ❌ | — | Instante de referência para condições operacionais |
| `alteracoes` | list[Alteracao] | ❌ | ✅ | — | Modificações aplicadas sobre o cenário base |
| `status` | enum | ✅ | ❌ | — | Estado do cenário |
| `criado_em` | datetime ISO 8601 | ✅ | ❌ | — | Data de criação |
| `atualizado_em` | datetime ISO 8601 | ✅ | ❌ | — | Última atualização |

#### Subestrutura: Alteração

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `componente_tipo` | enum (`no`, `trecho`, `sensor`) | ✅ | Tipo do componente alterado |
| `componente_id` | string | ✅ | ID do componente |
| `campo` | string | ✅ | Campo alterado |
| `valor_original` | any | ❌ | Valor original (para auditoria) |
| `valor_novo` | any | ✅ | Novo valor aplicado na simulação |
| `justificativa` | string | ✅ | Razão da alteração |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo` | `referencia`, `hipotese_vazamento`, `hipotese_ruptura`, `otimizacao`, `manutencao`, `outro` |
| `status` | `rascunho`, `pronto`, `simulado`, `arquivado` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `cenario_base_id`, quando presente, deve referenciar um `Cenário` existente.
- `setor_id` deve referenciar um `Setor` existente.
- Cenário do tipo `referencia` deve ter `cenario_base_id` nulo e `alteracoes` vazio ou nulo.
- Cenários derivados devem ter `cenario_base_id` preenchido.

#### Exemplo JSON — Cenário de referência

```json
{
  "id": "CEN-001",
  "nome": "Operação Normal — Setor Alpha",
  "descricao": "Cenário de referência representando condições operacionais normais do Setor Alpha em 28/10/2026",
  "tipo": "referencia",
  "cenario_base_id": null,
  "setor_id": "setor-alpha",
  "timestamp_referencia": "2026-10-28T14:00:00-03:00",
  "alteracoes": null,
  "status": "simulado",
  "criado_em": "2026-10-28T14:10:00-03:00",
  "atualizado_em": "2026-10-28T14:30:00-03:00"
}
```

#### Exemplo JSON — Cenário de hipótese de vazamento

```json
{
  "id": "CEN-002",
  "nome": "Hipótese Vazamento T-003",
  "descricao": "Cenário alternativo simulando vazamento de 2 L/s no ponto médio do trecho T-003",
  "tipo": "hipotese_vazamento",
  "cenario_base_id": "CEN-001",
  "setor_id": "setor-alpha",
  "timestamp_referencia": "2026-10-28T14:00:00-03:00",
  "alteracoes": [
    {
      "componente_tipo": "trecho",
      "componente_id": "T-003",
      "campo": "vazamento_pontual_ls",
      "valor_original": 0.0,
      "valor_novo": 2.0,
      "justificativa": "Hipótese de vazamento para investigação da queda de pressão detectada em S-001"
    }
  ],
  "status": "simulado",
  "criado_em": "2026-10-28T15:00:00-03:00",
  "atualizado_em": "2026-10-28T15:20:00-03:00"
}
```

---

### 2.11 ResultadoSimulação

Representa os resultados numéricos de uma simulação hidráulica executada para um determinado cenário. Contém valores calculados de pressão e vazão nos componentes da rede.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único do resultado |
| `cenario_id` | string (FK→Cenário) | ✅ | ❌ | — | Cenário simulado |
| `timestamp_simulacao` | datetime ISO 8601 | ✅ | ❌ | — | Quando a simulação foi executada |
| `motor_simulacao` | string | ✅ | ❌ | — | Motor utilizado (ex.: `epanet_2.2`, `wntr`) |
| `convergiu` | boolean | ✅ | ❌ | — | Se a simulação convergiu |
| `resultados_nos` | list[ResultadoNo] | ✅ | ❌ | — | Resultados nos nós |
| `resultados_trechos` | list[ResultadoTrecho] | ✅ | ❌ | — | Resultados nos trechos |
| `metricas_globais` | object | ❌ | ✅ | — | Métricas agregadas da simulação |
| `fonte` | string | ✅ | ❌ | — | Identificador do módulo simulador |

#### Subestruturas

**ResultadoNo:**

| Campo | Tipo | Obrigatório | Unidade | Descrição |
|---|---|---|---|---|
| `no_id` | string (FK→Nó) | ✅ | — | Nó referenciado |
| `pressao_mca` | float | ✅ | mca | Pressão calculada |
| `carga_hidraulica_m` | float | ❌ | m | Carga hidráulica total |
| `demanda_ls` | float | ❌ | L/s | Demanda no nó |

**ResultadoTrecho:**

| Campo | Tipo | Obrigatório | Unidade | Descrição |
|---|---|---|---|---|
| `trecho_id` | string (FK→Trecho) | ✅ | — | Trecho referenciado |
| `vazao_ls` | float | ✅ | L/s | Vazão calculada |
| `velocidade_ms` | float | ❌ | m/s | Velocidade do escoamento |
| `perda_carga_m` | float | ❌ | m | Perda de carga no trecho |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `cenario_id` deve referenciar um `Cenário` existente.
- Todos os `no_id` em `resultados_nos` devem referenciar nós existentes.
- Todos os `trecho_id` em `resultados_trechos` devem referenciar trechos existentes.

#### Exemplo JSON

```json
{
  "id": "RES-001",
  "cenario_id": "CEN-001",
  "timestamp_simulacao": "2026-10-28T14:30:00-03:00",
  "motor_simulacao": "wntr",
  "convergiu": true,
  "resultados_nos": [
    {
      "no_id": "N-001",
      "pressao_mca": 35.2,
      "carga_hidraulica_m": 777.7,
      "demanda_ls": 0.5
    },
    {
      "no_id": "N-002",
      "pressao_mca": 32.1,
      "carga_hidraulica_m": 774.6,
      "demanda_ls": 1.2
    }
  ],
  "resultados_trechos": [
    {
      "trecho_id": "T-001",
      "vazao_ls": 12.5,
      "velocidade_ms": 0.40,
      "perda_carga_m": 0.85
    }
  ],
  "metricas_globais": {
    "pressao_minima_mca": 18.3,
    "pressao_maxima_mca": 42.1,
    "vazao_total_entrada_ls": 45.0,
    "balanco_massa_erro_pct": 0.02
  },
  "fonte": "modulo_simulacao_v1"
}
```

---

### 2.12 RecomendaçãoSensor

Representa uma recomendação gerada pelo sistema para instalação, realocação ou remoção de sensores, com base na análise de cenários de simulação e na capacidade de observabilidade da rede.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da recomendação |
| `tipo_recomendacao` | enum | ✅ | ❌ | — | Tipo de ação recomendada |
| `localizacao_sugerida_no_id` | string (FK→Nó) | ❌ | ✅ | — | Nó sugerido para instalação |
| `localizacao_sugerida_trecho_id` | string (FK→Trecho) | ❌ | ✅ | — | Trecho sugerido para instalação |
| `grandeza` | string | ✅ | ❌ | — | Grandeza que o sensor deve medir (ex.: `pressão`, `vazão`) |
| `justificativa` | string | ✅ | ❌ | — | Razão técnica da recomendação |
| `cenarios_avaliados` | list[string] (FK→Cenário) | ✅ | ❌ | — | Cenários que fundamentaram a análise |
| `ganho_observabilidade` | float (0.0–1.0) | ❌ | ✅ | — | Ganho estimado de observabilidade com o sensor |
| `prioridade` | enum | ✅ | ❌ | — | Prioridade da recomendação |
| `criado_em` | datetime ISO 8601 | ✅ | ❌ | — | Data de criação |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `tipo_recomendacao` | `instalacao`, `realocacao`, `remocao`, `substituicao` |
| `prioridade` | `alta`, `media`, `baixa` |

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `cenarios_avaliados` deve conter ao menos um cenário válido.
- Ao menos um entre `localizacao_sugerida_no_id` e `localizacao_sugerida_trecho_id` deve ser preenchido para recomendações de instalação.

#### Exemplo JSON

```json
{
  "id": "REC-001",
  "tipo_recomendacao": "instalacao",
  "localizacao_sugerida_no_id": "N-005",
  "localizacao_sugerida_trecho_id": null,
  "grandeza": "pressão",
  "justificativa": "A instalação de um sensor de pressão em N-005 permitiria distinguir entre as hipóteses de vazamento em T-003 e demanda anômala na região sul. Atualmente, os cenários CEN-001 e CEN-002 produzem resultados indistinguíveis nos sensores existentes.",
  "cenarios_avaliados": ["CEN-001", "CEN-002"],
  "ganho_observabilidade": 0.68,
  "prioridade": "alta",
  "criado_em": "2026-10-28T16:00:00-03:00"
}
```

---

### 2.13 AvaliaçãoPrioridade

Representa a avaliação de prioridade de um trecho para intervenção. Na F07, a avaliação deve identificar o modelo, o dataset, o horizonte de 12 meses, os fatores explicativos e as lacunas cadastrais. Não deve ser interpretada como fórmula heurística de pesos nem como probabilidade calibrada sem evidência.

#### Campos

| Campo | Tipo | Obrigatório | Nulável | Unidade | Descrição |
|---|---|---|---|---|---|
| `id` | string | ✅ | ❌ | — | Identificador único da avaliação |
| `trecho_id` | string (FK→Trecho) | ✅ | ❌ | — | Trecho avaliado |
| `score_prioridade` | float (0.0–1.0) | ✅ | ❌ | — | Pontuação de prioridade (1.0 = máxima prioridade) |
| `fatores` | list[FatorPrioridade] | ✅ | ❌ | — | Fatores e contribuições explicativas da avaliação |
| `categoria` | enum | ✅ | ❌ | — | Classificação resultante |
| `recomendacao` | string | ✅ | ❌ | — | Recomendação textual de ação |
| `data_avaliacao` | datetime ISO 8601 | ✅ | ❌ | — | Data de realização da avaliação |
| `validade_ate` | datetime ISO 8601 | ✅ | ❌ | — | Data de validade da avaliação (reavaliação necessária após) |
| `fonte` | string | ✅ | ❌ | — | Módulo ou processo que gerou a avaliação |
| `modelo_id` | string | ✅ | ❌ | — | Identificador e versão do modelo ou baseline usado |
| `dataset_id` | string | ✅ | ❌ | — | Identificador e versão do conjunto de dados |
| `horizonte_meses` | integer | ✅ | ❌ | meses | Horizonte da previsão; F07 exige 12 |
| `propensao_falha_12m` | float | ✅ | ❌ | 0–1 | Propensão estimada; não é probabilidade calibrada por padrão |
| `fatores_ausentes` | list[string] | ✅ | ❌ | — | Atributos ausentes ou não confiáveis |
| `incerteza_cadastral` | enum | ✅ | ❌ | — | Classificação da incerteza da avaliação |

#### Subestrutura: FatorPrioridade

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `nome` | string | ✅ | Nome do fator (ex.: `idade`, `material`, `historico_ocorrencias`, `criticidade_hidraulica`) |
| `peso` | float | ❌ | Peso configuracional legado, não usado para declarar modelo preditivo |
| `valor` | float/string/null | ✅ | Valor observado, ausente ou contribuição normalizada |
| `descricao` | string | ✅ | Descrição textual da contribuição |

#### Enumerações

| Campo | Valores Permitidos |
|---|---|
| `categoria` | `critica`, `alta`, `media`, `baixa`, `insignificante` |
| `incerteza_cadastral` | `baixa`, `media`, `alta`, `indeterminada` |

**Significado de incerteza cadastral (DEC-014):**

| Valor | Significado |
|---|---|
| `baixa` | Atributos cadastrais relevantes para a avaliação disponíveis, rastreáveis e consistentes, sem lacunas relevantes identificadas. |
| `media` | Lacunas, estimativas ou divergências identificadas limitam parcialmente a sustentação cadastral da avaliação. |
| `alta` | Lacunas, estimativas ou divergências comprometem substancialmente a sustentação cadastral da avaliação. |
| `indeterminada` | As evidências disponíveis não permitem classificar a incerteza cadastral. Não equivale a incerteza baixa. |

A classificação descreve a qualidade da sustentação cadastral da avaliação; não representa probabilidade de falha nem calibração do modelo. Cadastro incompleto e incerteza `media`, `alta` ou `indeterminada` não devem reduzir automaticamente `score_prioridade`, `categoria` ou a atenção preventiva. Esta classificação não estabelece fórmula de ajuste do ranking.

O valor deve ser informado explicitamente, sem preenchimento padrão. Valores ausentes, nulos ou fora da enumeração são inválidos. A atribuição das classes pelo motor F07 deverá ser justificável pelos fatores ausentes e pelas evidências utilizadas; a DEC-014 não define limiares automáticos.

#### Invariantes

- `id` deve ser **único** em todo o sistema.
- `trecho_id` deve referenciar um `Trecho` existente.
- `validade_ate` deve ser > `data_avaliacao`.
- `horizonte_meses` deve ser 12 para avaliações F07.
- `modelo_id` e `dataset_id` não podem ser omitidos, mesmo em saída ilustrativa.

> [!WARNING]
> O exemplo abaixo usa a forma legada `peso`/`valor` e deve ser migrado antes da implementação da F07. Ele não constitui evidência de modelo treinado.

#### Exemplo JSON

```json
{
  "id": "AP-001",
  "trecho_id": "T-005",
  "score_prioridade": 0.85,
  "fatores": [
    {
      "nome": "idade",
      "peso": 0.30,
      "valor": 0.95,
      "descricao": "Tubulação de 1985, com 41 anos — acima do limiar de vida útil para ferro fundido"
    },
    {
      "nome": "material",
      "peso": 0.20,
      "valor": 0.80,
      "descricao": "Ferro fundido com histórico de corrosão elevado"
    },
    {
      "nome": "historico_ocorrencias",
      "peso": 0.25,
      "valor": 1.00,
      "descricao": "Registro de rompimento anterior no trecho"
    },
    {
      "nome": "criticidade_hidraulica",
      "peso": 0.25,
      "valor": 0.65,
      "descricao": "Trecho alimenta 3 nós de demanda, com rota alternativa disponível"
    }
  ],
  "categoria": "critica",
  "recomendacao": "Programar substituição do trecho T-005 no próximo ciclo de manutenção preventiva. Prioridade elevada devido à combinação de idade avançada, material suscetível e histórico de rompimento.",
  "data_avaliacao": "2026-10-28T16:00:00-03:00",
  "validade_ate": "2027-04-28T16:00:00-03:00",
  "fonte": "modulo_priorizacao_v1"
}
```

---

## 3. Diagrama de Relacionamentos

### Relacionamentos entre entidades

```mermaid
erDiagram
    Setor ||--o{ No : "contém"
    Setor ||--o{ Trecho : "contém"
    No ||--o{ Trecho : "no_montante"
    No ||--o{ Trecho : "no_jusante"
    Sensor }o--o| No : "localizado em"
    Sensor }o--o| Trecho : "localizado em"
    Sensor ||--o{ Leitura : "gera"
    Setor ||--o{ Ocorrencia : "detectada em"
    Ocorrencia }o--o{ Trecho : "trechos_candidatos"
    Ocorrencia ||--o{ Inspecao : "motiva"
    Trecho ||--o{ Inspecao : "inspecionado"
    Trecho ||--o{ Intervencao : "recebe"
    Inspecao ||--o{ Intervencao : "motiva"
    Cenario }o--o| Cenario : "cenario_base"
    Cenario ||--o{ ResultadoSimulacao : "produz"
    RecomendacaoSensor }o--o{ Cenario : "avaliados"
    AvaliacaoPrioridade }o--|| Trecho : "avalia"
    Setor ||--o{ EventoOperacional : "ocorre em"
```

### Descrição textual dos relacionamentos

| Origem | Cardinalidade | Destino | Via |
|---|---|---|---|
| Setor | 1 : N | Nó | `setor_id` |
| Setor | 1 : N | Trecho | `setor_id` |
| Nó | 1 : N | Trecho | `no_montante_id` / `no_jusante_id` |
| Sensor | N : 0..1 | Nó | `localizacao_no_id` |
| Sensor | N : 0..1 | Trecho | `localizacao_trecho_id` |
| Leitura | N : 1 | Sensor | `sensor_id` |
| Ocorrência | N : 1 | Setor | `setor_id` |
| Ocorrência | N : M | Trecho | `trechos_candidatos[].trecho_id` |
| Inspeção | N : 0..1 | Ocorrência | `ocorrencia_id` |
| Inspeção | N : 1 | Trecho | `trecho_id` |
| Intervenção | N : 1 | Trecho | `trecho_id` |
| Intervenção | N : 0..1 | Inspeção | `inspecao_id` |
| Cenário | N : 0..1 | Cenário | `cenario_base_id` (auto-referência) |
| ResultadoSimulação | N : 1 | Cenário | `cenario_id` |
| RecomendaçãoSensor | N : M | Cenário | `cenarios_avaliados[]` |
| AvaliaçãoPrioridade | N : 1 | Trecho | `trecho_id` |
| EventoOperacional | N : 1 | Setor | `setor_id` |

---

## 4. Mapeamento de Identificadores Entre Fontes

O AquaGraph integra dados de múltiplas fontes (GIS, SCADA, EPANET, sistemas de manutenção, etc.). Cada fonte utiliza seus próprios identificadores para os mesmos elementos físicos da rede. A reconciliação desses identificadores é feita **exclusivamente** por meio de tabelas de mapeamento explícitas.

> [!CAUTION]
> **Nunca** realizar mapeamento automático por similaridade de nome, proximidade geográfica ou heurísticas. O mapeamento entre fontes deve ser sempre explícito, auditável e mantido manualmente ou via processo de reconciliação supervisionado.

### Estrutura do Registro de Mapeamento

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `tipo_mapeamento` | string | ✅ | Tipo da entidade mapeada (ex.: `trecho`, `no`, `sensor`) |
| `id_interno` | string | ✅ | Identificador canônico no AquaGraph |
| `sistema` | string | ✅ | Identificador do sistema externo (ex.: `gis`, `epanet`, `scada`) |
| `id_externo` | string | ✅ | Identificador no sistema externo |

### Exemplo JSON

```json
{
  "tipo_mapeamento": "trecho",
  "id_interno": "T-001",
  "sistema": "gis",
  "id_externo": "GIS-P-0001"
}
```

### Tabela de mapeamento completa (exemplo)

```json
[
  { "tipo_mapeamento": "trecho", "id_interno": "T-001", "sistema": "gis", "id_externo": "GIS-P-0001" },
  { "tipo_mapeamento": "trecho", "id_interno": "T-001", "sistema": "epanet", "id_externo": "P-101" },
  { "tipo_mapeamento": "no", "id_interno": "N-001", "sistema": "gis", "id_externo": "GIS-N-0001" },
  { "tipo_mapeamento": "no", "id_interno": "N-001", "sistema": "epanet", "id_externo": "J-101" },
  { "tipo_mapeamento": "sensor", "id_interno": "S-001", "sistema": "scada", "id_externo": "SCADA-PRESS-042" }
]
```

### Regras de mapeamento

1. **Unicidade por sistema:** Para cada combinação (`tipo_mapeamento`, `id_interno`, `sistema`), deve existir no máximo um `id_externo`.
2. **Bidirecionalidade:** O mapeamento deve permitir busca tanto por `id_interno → id_externo` quanto por `id_externo → id_interno`.
3. **Auditabilidade:** Toda alteração na tabela de mapeamento deve ser registrada com timestamp e responsável.
4. **Referência órfã:** Um `id_externo` presente no mapeamento mas sem correspondência no sistema externo deve gerar alerta (nunca exclusão silenciosa).
5. **Referência interna inválida:** Um `id_interno` que não corresponde a nenhuma entidade AquaGraph deve gerar erro de validação.

---

## 5. Contratos de Serviços entre Camadas da Arquitetura

Para além das entidades persistidas, a interação entre as 6 camadas do AquaGraph é regida pelos contratos funcionais abaixo:

### 5.1 Camada 2: Núcleo de Integração — Relatório de Importação

```json
{
  "lote_id": "IMP-20261029-01",
  "fonte": "gis_cadastro_v2",
  "iniciado_em": "2026-10-29T08:00:00-03:00",
  "concluido_em": "2026-10-29T08:00:02-03:00",
  "total_registros_recebidos": 24,
  "total_validados": 23,
  "total_rejeitados": 1,
  "registros_sem_vinculo": [
    {
      "id_externo": "PIPE-XYZ",
      "tipo_entidade": "trecho",
      "motivo": "Identificador não encontrado na tabela de mapeamento de IDs"
    }
  ],
  "conflitos_detectados": [],
  "status": "sucesso_com_ressalvas"
}
```

### 5.2 Camada 4: Motores de Inteligência e Decisão

#### A. Diagnóstico (`DiagnosticEngine`)
- **Assinatura:** `analyze_anomalies(setor_id: str, janela_tempo: IntervaloTempo) -> list[Ocorrencia]`
- **Entrada:** Identificador do setor e intervalo temporal das leituras.
- **Saída:** Lista de ocorrências detectadas com evidências anexadas e trechos candidatos.
- **Invariante:** Se duas hipóteses apresentarem suporte probatório indistinguível, o campo `hipoteses_indistinguiveis` deve ser `true` (**CA-007**).

#### B. Observabilidade (`ObservabilityEngine`)
- **Assinatura:** `evaluate_virtual_sensor(node_id: str, tipo_sensor: str, cenario_ids: list[str]) -> RecomendacaoSensor`
- **Entrada:** Nó candidato, grandeza observada e lista de cenários sob comparação.
- **Saída:** Objeto `RecomendacaoSensor` com campo `sem_ganho` (`true`/`false`) e justificativa técnica (**CA-008**).

#### C. Risco de Falhas (`RiskEngine`)
- **Assinatura:** `calculate_preventive_priorities(setor_id: str, reference_time: datetime, model_version: str) -> list[AvaliacaoPrioridade]`
- **Entrada:** Setor, instante de referência e versão do modelo/dataset elegíveis.
- **Saída:** Lista de avaliações preditivas para 12 meses, com fatores explicativos, fatores ausentes, incerteza e indicação de calibração (**CA-009**).
- **Invariante:** A avaliação usa apenas dados disponíveis no instante de referência e divisão temporal registrada; uma saída ilustrativa não pode ser apresentada como modelo treinado.

#### D. Detecção e localização experimental (`LeakDetectionEngine`)
- **Assinatura:** `detect_and_localize(setor_id: str, observation_window: IntervaloTempo, model_version: str) -> ResultadoDeteccao`
- **Entrada:** Leituras disponíveis, condições operacionais conhecidas e versão do modelo/baseline.
- **Saída:** Alerta possível, score identificado como calibrado ou não, trechos/regiões candidatos, evidências e incerteza (**CA-014**, **CA-015**).
- **Invariante:** Não acessa rótulos, parâmetros ocultos ou dados posteriores ao instante de inferência.

#### E. Simulação Hidráulica (`SimulationEngine`)
- **Assinatura:** `run_simulation(cenario_id: str) -> list[ResultadoSimulacao]`
- **Entrada:** Identificador do cenário (base ou alternativo).
- **Saída:** Resultados nodais de pressão e lineares de vazão/velocidade rotulados como `simulado` (Etapa B) ou `ilustrativo` (Etapa A).

### 5.3 Camada 5: Assistente de IA com LLM Local

O assistente interage estritamente por mensagens estruturadas e chamada de ferramentas (Tool Calling / Function Calling):

#### Requisição de Consulta ao Assistente (`AssistantQueryRequest`)
```json
{
  "mensagem_usuario": "Quais são as evidências de vazamento no trecho T-004 e por que ele está sob suspeita?",
  "contexto_ativo": {
    "tela_atual": "Tela 1 - Monitoramento",
    "setor_id": "setor-alpha",
    "elemento_selecionado_id": "T-004",
    "tipo_elemento": "trecho"
  },
  "historico_conversa": []
}
```

#### Resposta do Assistente (`AssistantQueryResponse`)
```json
{
  "resposta_texto": "O trecho T-004 é candidato sob suspeita com base na ocorrência OCO-2026-001. A evidência primária é a queda atípica de 4.2 mca no sensor S-001 (nó N-002) registrada em 28/10 às 08:10. Contudo, a telemetria montante (sensor S-002) está inoperante há 24h, tornando esta hipótese indistinguível de um aumento de consumo no nó N-005 com a instrumentação atual.",
  "fatos_recuperados": [
    { "entidade": "Ocorrência", "id": "OCO-2026-001", "origem": "scada_telemetria" },
    { "entidade": "Sensor", "id": "S-002", "status": "sem_comunicacao" }
  ],
  "limitacoes_declaradas": [
    "Dados ausentes de macromedição devido a falha do sensor S-002",
    "Localização baseada em propagação hidráulica; posição pontual requer inspeção de campo"
  ],
  "acoes_sugeridas": [
    { "rotulo": "Investigar no Simulador", "acao": "abrir_tela_2", "cenario_id": "C-ALT-01" },
    { "rotulo": "Solicitar Inspeção Acústica", "acao": "abrir_modal_inspecao", "trecho_id": "T-004" }
  ]
}
```

#### Regras de Permissão de Ferramentas para o Assistente:
1. `buscar_trecho(id)`: Permitido (Read-Only)
2. `buscar_leituras(sensor_id, intervalo)`: Permitido (Read-Only)
3. `buscar_ocorrencia(id)`: Permitido (Read-Only)
4. `preparar_cenario_rascunho(base_id, alteracoes)`: Permitido (Gera rascunho sem aplicar)
5. `executar_comando_valvula()`: **TERMINANTEMENTE PROIBIDO**
6. `encerrar_ocorrencia()`: **PROIBIDO** (Exige ação explícita do operador)
7. `calcular_pressao()`: **PROIBIDO** (Deve delegar ao motor de simulação)

### 5.4 Tarefa persistente (`AnalyticalTask`)

> **Status de versão:** v2 aplicada (TOP-01). Provisória (DEC-032, grupo m; DEC-041, DEC-042, DEC-044). Histórico na §6.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | string | ✅ | Identificador estável da tarefa |
| `tipo` | enum (`ingestao`, `deteccao`, `localizacao`, `priorizacao`, `simulacao`, `treinamento`, `backup`, `liberacao_replay`, `controle_replay`, `avaliacao_hipoteses`) | ✅ | Tipo de trabalho. v2: `liberacao_replay` (tick do replay, DEC-041), `controle_replay` (comandos do operador, DEC-042) e `avaliacao_hipoteses` (indistinguibilidade fora da renderização, DEC-044) |
| `origem` | enum (`agendador`, `interface`, `assistente`) | ✅ | Quem registrou a tarefa |
| `parametros` | object | ✅ | Parâmetros validados, sem segredos |
| `prioridade` | integer | ✅ | Ordem relativa de execução (maior primeiro) |
| `janela_id` | string/null | ❌ | Lote ou janela temporal associada |
| `chave_idempotencia` | string | ✅ | Chave única para evitar efeitos duplicados |
| `estado` | enum (`pendente`, `executando`, `concluida`, `falhou`, `aguardando_nova_tentativa`, `cancelada`) | ✅ | Estado na fila |
| `criada_em` | datetime | ✅ | Registro (ISO 8601 com timezone) |
| `iniciada_em` | datetime/null | ❌ | Início da última tentativa |
| `concluida_em` | datetime/null | ❌ | Término (`concluida`, `falhou` ou `cancelada`) |
| `tentativas` | integer | ✅ | Tentativas já iniciadas |
| `limite_tentativas` | integer | ✅ | Máximo de tentativas |
| `proxima_tentativa_em` | datetime/null | ❌ | Backoff para erro temporário |
| `executor_id` | string/null | ❌ | Executor que reivindicou a tarefa |
| `heartbeat_em` | datetime/null | ❌ | Último sinal do executor (recuperação de tarefa abandonada) |
| `rede_versao` | string/null | ❌ | Reprodutibilidade: versão da rede |
| `modelo_versao` | string/null | ❌ | Reprodutibilidade: versão do modelo |
| `resultado_ref` | string/null | ❌ | Referência persistida do resultado |
| `artefato_ref` | string/null | ❌ | Referência do artefato (§5.5) |
| `erro_resumido` | string/null | ❌ | Diagnóstico sem segredos |
| `log_ref` | string/null | ❌ | Referência do log |

O worker reivindica a tarefa por operação atômica e não mantém transação aberta durante processamento longo. A chave de idempotência e as restrições de unicidade evitam efeitos duplicados; isso não implica execução exatamente uma vez.

Na v2, as linhas que agrupavam campos (`criada_em`, `iniciada_em`, `concluida_em`; `tentativas`, `limite_tentativas`; `executor_id`, `heartbeat_em`; e os pares de versões, referências e diagnóstico) foram separadas em uma linha por campo, com a obrigatoriedade e a nulabilidade de cada uma, sem mudar o significado (PATCH). Chaves de idempotência das tarefas do replay: `replay:{replay_id}:{indice_devido}` (`liberacao_replay`, origem `agendador`) e `controle:{replay_id}:{acao}:{revision}` (`controle_replay`, origem `interface`) (`contracts/replay-temporal.md` v2).

### 5.5 Metadados de artefato (`AnalysisArtifact`)

> **Status de versão:** v2 aplicada (TOP-01). Provisória (DEC-032, grupo n; DEC-033). Histórico na §6.

Artefatos `.inp`, modelos, resultados grandes e manifestos devem registrar `id`, localização persistente, versão, hash, criado_em, origem, execução_id, rede/modelo/configuração associados e classificação de proveniência (`real`, `simulado`, `sintetico`, `ilustrativo`). O arquivo fica fora do banco; o registro é append-only.

| Campo | Tipo | Obrigatório | Descrição |
|---|---|---|---|
| `id` | string | ✅ | Identificador do artefato |
| `localizacao` | string | ✅ | Localização persistente (ex.: `artefatos/<tipo>/<sha256>.<ext>` sob o diretório de dados) |
| `versao` | string | ✅ | Versão do artefato |
| `sha256` | string | ✅ | Hash SHA-256 do conteúdo (64 hexadecimais minúsculos) |
| `criado_em` | datetime | ✅ | Criação (ISO 8601 com timezone) |
| `origem` | string | ✅ | Componente que gerou o artefato (`componente@versão`) |
| `proveniencia` | enum (`real`, `simulado`, `sintetico`, `ilustrativo`) | ✅ | Classificação de proveniência do conjunto (DEC-033, eixo b) |
| `execucao_id` | string/null | ❌ | Execução associada (ID da `AnalyticalTask`) |
| `rede_versao` | string/null | ❌ | Rede associada |
| `modelo_versao` | string/null | ❌ | Modelo associado |
| `configuracao_versao` | string/null | ❌ | Configuração associada (ex.: versão das regras) |

v2: a classificação passa de `real`, `simulado`, `sintetico`, `estimado` para `real`, `simulado`, `sintetico`, `ilustrativo` — `estimado` é origem de valor, não classe de conjunto (C-12; DEC-033). A tabela de campos formaliza, sem acrescentar informação, a lista da v1.

---

## 6. Histórico de versões

Único changelog do contrato (DEC-032, item 1; não existe `contracts/CHANGELOG.md`). Cada linha é uma mudança, com a seção, a decisão, o passo que a aplicou e a compatibilidade (MAJOR, MINOR ou PATCH, conforme `docs/plano/03-contrato-dados.md` §3.2, item 2). As decisões da v2 são provisórias até a ratificação do PO (DEC-019); a reversão de uma delas é um commit de correção guiado pelo §9 do `PROJECT_STATE.md`.

| Mudança | Seção | DEC | Passo | Compatibilidade |
|---|---|---|---|---|
| v1: contrato inicial (entidades §2, mapeamento §4, serviços §5) | todas | — | commit `6058838` (2026-10-31) | — |
| `AnalyticalTask.tipo` + `liberacao_replay`, `controle_replay` e `avaliacao_hipoteses` (grupo m); campos agrupados separados em uma linha por campo, com obrigatoriedade e nulabilidade explícitas | §5.4 | DEC-032 (m), DEC-041, DEC-042, DEC-044 — provisórias | TOP-01 (M2) | MINOR (valores de enum novos; consumidores atualizados no mesmo commit: `src/domain/tarefas.py`, revisão `0002_tarefas_artefatos`, `test_contrato_modelos`); a separação das linhas é PATCH |
| `AnalysisArtifact`: classificação de proveniência `real`, `simulado`, `sintetico`, `ilustrativo` (sai `estimado`, que é origem de valor; grupo n); tabela de campos que formaliza a lista da v1 | §5.5 | DEC-032 (n), DEC-033 — provisórias | TOP-01 (M2) | MAJOR (valor de enum removido; sem consumidores antes da TOP-01) |
