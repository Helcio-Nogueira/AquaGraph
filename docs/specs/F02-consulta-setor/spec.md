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

### Recorte vigente da Tela 1 — mapa esquemático (DEC-022)

A referência visual é docs/design/frontend-reference.png: mapa como elemento
principal, ficha compacta lateral e demonstração/instante sempre visíveis. A UI
não inventa indicadores de clima, risco, sensores ou ocorrências daquela imagem.
Reprodução e dataset ficam em “Opções técnicas da demonstração”. Quando a
reprodução local net3-integracao-mocks-v1 existe, ela é a escolha inicial;
sem reprodução configurada, a escolha explícita continua necessária, sem
iniciar relógio ou simulação automaticamente.

O antigo aviso de mapa indisponível era incondicional: a UI não consultava o
layout. Agora, coordenadas de desenho disponíveis geram “Mapa esquemático da
Net3”, com extremos e vértices originais, sem fundo cartográfico ou WGS84.
Clicar na linha seleciona o Pipe, destaca-o e mostra ID, material, vazão/velocidade
em L/s e m/s e pressão em mca identificada por nó. Ausências são informadas por
grandeza. Geometria válida continua selecionável sem resultado hidráulico.

Mapa e lista alternativa compartilham uma seleção. Ficha, detalhe e mapa usam
o mesmo snapshot (replay, dataset, amostra e instante liberado), fixo durante
navegação; atualização explícita pode carregar outra amostra sem avançar o
replay. Troca de contexto fecha detalhes e reinicia seleção. “Ver mais opções”
abre F03 sem nova escolha; “Voltar ao mapa” preserva trecho e instante.
Contrato auxiliar: contracts/integracao-mocks.md 1.1. Alertas, sensores SCADA e
camadas completas do planejamento abaixo continuam pendentes.

### Recorte de 2026-11-10 — Tela 1 ao vivo (DEC-028/029, provisórias)

Branch `feature/tela1-ao-vivo`, integrada em `feature/ui-explicacoes-visual`, que aguarda
integração pelo PO. Muda dois pontos do recorte acima:

- **Escolha inicial da reprodução:** a `executando` com atividade recente do worker
  (últimos 30 s); senão `net3-integracao-mocks-v1`; senão nenhuma. Valor já escolhido na
  sessão prevalece.
- **Snapshot:** com "Acompanhar ao vivo" ligado (padrão para reprodução `executando`), a
  tela consulta o cursor a cada ~2 s e recarrega mapa, ficha, detalhe e painéis com a amostra
  nova, mantendo o trecho selecionado. Desligada, vale o comportamento acima ("Atualizar
  consulta"). Em nenhum caso a tela avança o relógio ou escreve no banco.

Acrescenta também: selo ao vivo, pausado ou "serviço de reprodução parado?" no cabeçalho;
faixa "Situações mais críticas · avaliação agendada" com o nível gravado pelo serviço
(Monitorar < 10 mca, Atenção do operador 10 a 20 mca, Acionar equipe técnica ≥ 20 mca,
heurística não calibrada) e histórico dos níveis; KPIs do modelo no subtítulo (117
tubulações, 65,7 km); "Como ler esta tela" e "Glossário" (TUI-01); legenda do mapa por
modo (TUI-02). O nível agendado não é alerta de sensor (CA-004 continua pendente).
Arquivos: `implement/src/ui/app.py`, `live_monitor.py`, `risk_panel.py`,
`schematic_map.py`, `help_texts.py`, `theme.py`; `NetworkQueryService.run_status` e
`risk_overview`. Evidências: `implement/reports/tela1-ao-vivo.md` e
`implement/reports/ui-explicacoes-visual.md`.

### Planejamento completo da consulta por setor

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
- Se geometria geográfica validada não existir, usar traçado esquemático de
  desenho, quando disponível; bounding box não converte coordenadas em WGS84.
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
| CA-001 | Contexto único da Net3, conforme DEC-016 | Mapa/ficha/detalhe compartilham replay/dataset/amostra; sincronização de todos os indicadores/alertas permanece critério da funcionalidade completa, sem setores Alpha/Beta |
| CA-004 | Sensor sem comunicação: aparece no resumo de alertas | Sensor com `status_comunicacao != "ativo"` listado nos alertas do setor |
| CA-003 | Leitura desatualizada: indicação visual distinta | Leituras com `atualidade = "desatualizada"` exibidas com marcação visual diferenciada |

## Fora do Escopo

- Edição de cadastro.
- Seleção de múltiplos setores simultâneos.
- Filtros avançados por atributo.
- Nesta entrega: mapa cartográfico sem CRS validado. A Tela 2 pertence a F05/F06.
