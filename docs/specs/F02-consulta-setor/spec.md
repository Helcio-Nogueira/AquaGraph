# F02 — Consultar Rede por Setor

## Objetivo

Permitir ao usuário navegar pela rede de abastecimento selecionando setores e visualizando indicadores, sensores e ocorrências no contexto do setor escolhido.

## Usuário

Profissional de saneamento (engenheiro de operação, técnico de manutenção).

## Pré-condições

- Dados demonstrativos carregados (F01 concluída).
- A Net3 completa deve ser exibida como um único setor operacional
  demonstrativo; o MVP não particiona sua topologia em subsetores.

## Comportamento

1. **Exibir mapa com visão geral** da cidade/região.
2. **Listar setores disponíveis** com indicadores resumidos:
   - Número de sensores
   - Número de alertas
   - Número de ocorrências abertas
3. **Ao selecionar um setor:**
   - Mapa centraliza e destaca os limites do setor (se geometria disponível).
   - Trechos do setor são exibidos no mapa.
   - Sensores do setor são exibidos com indicação de status.
   - Painel de indicadores atualiza com dados do setor.
   - Lista de ocorrências filtra para o setor.
   - Resumo de alertas filtra para o setor.
4. **Camadas disponíveis:** cadastro, pressão, vazão, sensores, ocorrências, qualidade dos dados.
5. **Resumo de alertas:**
   - Sensores sem comunicação
   - Leituras desatualizadas
   - Ocorrências abertas

## Regras

- Seleção de setor é **exclusiva** (um setor por vez).
- Todos os painéis e indicadores devem estar **sincronizados** com o setor selecionado.
- Se geometria do setor não disponível, usar bounding box dos trechos.
- Trecho sem coordenadas não aparece no mapa mas aparece na lista.

## Estados de Erro

| Situação | Tratamento |
|---|---|
| Setor sem trechos cadastrados | Exibir mensagem informativa |
| Setor sem sensores | Indicar "Nenhum sensor neste setor" |
| Falha no carregamento do mapa | Exibir dados em formato lista |

## Critérios de Aceite

| ID | Descrição | Verificação |
|---|---|---|
| CA-001 | Troca de setor: ao trocar de setor, TUDO sincroniza | Mapa, painel de indicadores, lista de ocorrências e resumo de alertas refletem o novo setor |
| CA-004 | Sensor sem comunicação: aparece no resumo de alertas | Sensor com `status_comunicacao != "ativo"` listado nos alertas do setor |
| CA-003 | Leitura desatualizada: indicação visual distinta | Leituras com `atualidade = "desatualizada"` exibidas com marcação visual diferenciada |

## Fora do Escopo

- Edição de cadastro.
- Seleção de múltiplos setores simultâneos.
- Filtros avançados por atributo.
