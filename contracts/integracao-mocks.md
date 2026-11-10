# Integração complementar Net3 — versão 1.1

Escopo solicitado pelo PO: integrar os mocks PND-019 à ingestão F01, PostgreSQL
e uma UI Streamlit de consulta. Fatia T01-04/06/07/08/10, T03-01/02/03/05;
não conclui adaptadores GIS/SCADA nem funcionalidades completas F02/F03.

## Contrato de preparação

`ComplementaryAdapter.load(directory, inp, provenance)` verifica versão 1,
gerador 1.0.0, fonte mock, setor net3, semente inteira, referência com timezone,
hash Net3 e hashes/contagens dos cinco JSONs. Usa somente IDs Pipe do adaptador
WNTR; normaliza datas em UTC. Inspeções/intervenções respeitam as dataclasses.
Registros inválidos permanecem no relatório com payload/motivo; referências sem
correspondência são preservadas como `sem_vinculo=true`, nunca inferidas.
IDs duplicados permanecem como registros conflitantes, sem escolher um vencedor.
Relatório: fonte, data_importacao, adapter_version, rejeitados, conflitos,
sem_vinculo e contagens. Repetição de ID/hash não duplica nem atualiza timestamp.

DTO auxiliar `IntegratedDataset`: manifest, records, report, manifest_sha256.
Cada record: kind (`atributos`, `eventos`, `inspecoes`, `intervencoes`,
`sensores_acusticos`), record_id, trecho_id, known_at, data, sem_vinculo, conflito.
`data` preserva os campos do mock. Atributos associados recebem
`modelo_hidraulico` com endpoints, diâmetro mm e extensão m da Net3, origem
modelo_net3; geometria permanece ausente. Não se força construção de Trecho ou
Sensor canônicos com geometria fictícia; contratos existentes não são alterados.

## Persistência — migração 003

Tabelas privadas append-only `complementary_datasets` e `complementary_records`.
Dataset ligado à preparação hidráulica por FK e hash da rede; chave por
preparation_id/manifest_sha256. Importação via função SECURITY DEFINER com
proprietário NOLOGIN, papel preparer, transação e lock por chave idempotente.
Mesmo ID/hash com conteúdo normalizado divergente é erro; não sobrescrever.
Registros rejeitados ficam no relatório privado, incluindo sua origem.

View security_barrier `aq_operational.complementary_records` une dataset à
preparação do replay e a uma amostra efetivamente liberada. Expõe registro
somente se known_at <= simulated_at dessa amostra, respeitando cursor/rede.
Nenhum leitor recebe referência completa, relatório privado, função de importação
ou credenciais de administrador. Papéis existentes preservados.

## Consulta e UI

`NetworkQueryService.snapshot(replay_id, dataset_id)` retorna em uma consulta SQL
status, última amostra liberada, nós/ligações dessa amostra e registros visíveis.
Setor único net3; sem consulta direta a aq_private ou arquivos completos pela UI.
Registros conflitantes/órfãos ficam separados, sem associação forçada.
Pressão vem dos nós; vazão/velocidade das ligações. Origem `simulado` e instante
simulado visíveis; cadastro/histórico rotulados `mock`. Ausentes aparecem como
Desconhecido. Não há leitura acústica nem estimativa de risco.
Atualização da tela só consulta: não importa, simula, inicia replay ou worker.
Sem amostra liberada: cadastro/histórico também ocultos, aviso explícito.

## Aceite

- Manifesto/hash inválido recusado antes de conectar; registro inválido retido.
- Datas UTC, idade/cronologia coerentes; desconhecidos preservados.
- Duplicatas e vínculos ausentes relatados sem perda silenciosa.
- PostgreSQL real: importação atômica/idempotente, isolamento de preparação,
  referência imutável, papéis restritos e conhecimento futuro não acessível.
- UI real Streamlit/AppTest: seleção de replay/dataset/trecho, Desconhecido,
  origens e histórico correto; rerun não muda cursor nem consulta WNTR.
- Sem novas medições, geometria, calibração, alteração da Net3 ou estado observado.

## Adendo 1.1 — Tela 1 esquemática e navegação no snapshot

`NetworkQueryService.schematic_layout(network_sha256)` lê a referência estática
identificada e exige hash igual ao da amostra. O adaptador WNTR devolve apenas
Pipes com coordenadas finitas: start_node_id, end_node_id e coordinates contendo
extremidades e todos os vértices do INP, em ordem. Não é GeoJSON/WGS84.
Sem traçado compatível, a UI mantém a lista; sem leitura, o traçado continua
selecionável. Inventário estático não é leitura operacional futura.

`pipe_detail(snapshot, pipe_id, layout=None)` preserva os campos anteriores e
acrescenta pipe_id e node_ids. Sem resultado da ligação, extremidades podem vir
do traçado ou cadastro, para identificar pressões nodais disponíveis sem inferir
vazão/velocidade. Ausência de grandeza é informada por campo, nunca zero fictício.

Seleção por mapa e lista escreve o mesmo selected_pipe. Ficha e detalhes usam
o mesmo snapshot local capturado por replay_id/dataset_id/sample_index e
simulated_at. Com "Acompanhar ao vivo" desligado, interações e “Voltar ao mapa”
não recarregam a última amostra; somente troca de replay/dataset ou “Atualizar
consulta” pede snapshot novo. Com a chave ligada (padrão para reprodução
`executando`, DEC-028, provisória), o snapshot segue o cursor: quando sai amostra
nova, a página inteira recarrega com a última amostra liberada (mapa, ficha,
detalhes e painéis no mesmo instante), sem avançar o relógio.
A seleção permanece na atualização se o trecho continuar disponível. Mudança
de contexto reinicia a ficha e fecha o detalhe, evitando misturar reproduções.
O serviço snapshot mantém o contrato de consulta da última amostra liberada
(ou de uma amostra liberada indicada); fixação durante navegação, quando a chave
está desligada, é responsabilidade do estado da UI.

Mapa dominante e ficha lateral seguem docs/design/frontend-reference.png;
indicadores de risco/clima/alertas daquela imagem não são fabricados. Plotly
usa pontos de interação no interior das polilinhas, sem atalhar os vértices.
IDs são validados contra a lista de Pipes do contexto, não inferidos por nomes.
Coordenadas cartográficas somente com CRS validado. Tela 2 permanece especificada
em F05/T05-08–12, sem implementação de simulação nesta entrega.
