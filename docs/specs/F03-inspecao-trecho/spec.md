# F03 — Inspecionar Trecho e Leituras

## Objetivo

Permitir ao usuário visualizar detalhes completos de um trecho específico da rede, incluindo cadastro, histórico de leituras, informações hidráulicas e qualidade dos dados.

## Usuário

Profissional de saneamento investigando condições de um segmento da rede.

## Pré-condições

- Setor selecionado (F02).
- Trecho existente com pelo menos cadastro básico.

## Comportamento

### 1. Seleção do trecho

Ao selecionar um trecho no mapa ou na lista, exibir painel de detalhes do trecho.

### 2. Cadastro do trecho

O painel mostra:

- Identificador interno.
- Identificadores nos sistemas de origem (se disponíveis).
- Geometria e nós de conexão (montante e jusante).
- Material, diâmetro, extensão, ano de instalação, profundidade — cada um com indicação se é **cadastro**, **estimativa** ou **desconhecido**.
- Setor ao qual pertence.
- Qualidade geral do cadastro (completo, parcial, estimado, desconhecido).
- Origem dos dados e última atualização.

### 3. Informações hidráulicas

- Pressão nas extremidades (nós montante e jusante) quando disponível.
- Vazão e velocidade no trecho quando disponível.
- Cada valor com sua **origem** (medida, estimada, simulada, ilustrativa) e **atualidade**.

### 4. Histórico temporal

- Gráfico de leituras dos sensores associados ao trecho ou seus nós.
- Comparação com comportamento de referência (se disponível).
- Cada ponto com indicação de origem e qualidade.

### 5. Histórico de intervenções

- Lista de intervenções realizadas no trecho.

## Regras

- Campos desconhecidos exibidos como **"Desconhecido"** — NUNCA como vazio, zero ou omitido.
- Estimativas identificadas com ícone/label e hipótese justificativa.
- Pressão nos nós, vazão e velocidade nas ligações (preservar representação hidráulica correta).
- Origem e atualidade de cada valor são independentes e sempre visíveis.

## Estados de Erro

| Situação | Tratamento |
|---|---|
| Trecho sem leituras | Exibir cadastro e informar "Sem leituras disponíveis" |
| Trecho sem histórico hidráulico | Informar "Dados hidráulicos não disponíveis" |
| Trecho com cadastro incompleto | Exibir o que existe, marcar ausências como "Desconhecido" |

## Critérios de Aceite

| ID | Descrição | Verificação |
|---|---|---|
| CA-002 | Cadastro incompleto: campos desconhecidos exibidos corretamente | Campos ausentes exibem "Desconhecido" com marcação visual, não ficam vazios ou com zero |
| CA-003 | Leitura desatualizada: marcação visual distinta preservando valor e origem | Leituras com `atualidade = "desatualizada"` têm indicação visual diferenciada sem perder valor original e origem |

## Fora do Escopo

- Edição de cadastro.
- Simulação a partir do painel de trecho (usa ação "Investigar no simulador").
