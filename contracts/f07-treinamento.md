# F07 — Dataset supervisionado de falha em 12 meses, v1

Contrato auxiliar de T07-01/T07-08/PND-011. Não altera `Trecho`,
`AvaliacaoPrioridade`, mocks, banco nem consultas da Tela 1.

Um evento histórico isolado não é exemplo negativo ou positivo de previsão.
Cada linha representa um ativo no instante em que a previsão seria emitida.
As seis features são conhecidas até esse instante; o desfecho é observado no
intervalo `(snapshot_at, snapshot_at + 12 meses de calendário]`.

## Entrada JSON

- `contract_version`: 1; `id`: identidade do dataset; `source`: `real` ou
  `sintetico`, nunca inferido pelo conteúdo.
- `as_of`: limite de conhecimento do dataset; `split_at`: início temporal do
  conjunto de teste, ambos ISO 8601 com timezone.
- `rows`: lista com chave única `(asset_id, snapshot_at)`.
- Por linha: `asset_id`, `snapshot_at`, `features`, `outcome`.
- `features`: exatamente `material`, `idade_anos`, `diametro_mm`, `extensao_m`,
  `falhas_anteriores`, `pressao_media_mca`. Cada entrada possui `value` e
  `known_at`. `value=null` preserva ausência. Unidade canônica no nome; material
  é texto, contagem é inteira não negativa; diâmetro/extensão positivos;
  idade não negativa; pressão finita pode ser negativa e não é truncada.
  `known_at <= snapshot_at`, inclusive para informação de ausência.
- `outcome`: `observed_from`, `observed_until`, `coverage_complete` (bool),
  `known_at` e `events`. Sem cobertura completa dos 12 meses, a linha fica
  **inelegível**, não recebe rótulo zero. Esse contrato é para classificação
  em horizonte fixo, não descarta censura silenciosamente como se fosse negativo.
- Cada evento: `id`, `type` (`rompimento`, `vazamento` ou
  `manutencao_preventiva`), `occurred_at`, `known_at`, `repair_id` (texto ou
  null). Só rompimento/vazamento **com reparo identificado**, dentro do
  horizonte, é falha qualificante. O desfecho e todos os seus eventos devem
  estar conhecidos até `as_of`; evento conhecido depois da ocorrência.

Não se monta automaticamente essa estrutura a partir dos mocks complementares:
eles não declaram cobertura de observação nem snapshots anteriores.

## Separação temporal

- **Treino:** horizonte completo da linha termina em ou antes de `split_at` e
  `outcome.known_at <= split_at`.
- **Teste:** `snapshot_at >= split_at`, com desfecho completo conhecido até
  `as_of`. O teste tem início em `[split_at, split_at + 12 meses)`.
- **Excluídas da separação:** demais origens (incluindo a faixa de 12 meses
  anterior ao teste cujo rótulo ainda olharia o período de teste). Nenhuma
  amostragem aleatória ou ajuste de imputação usando teste.
- Para liberar treino/avaliação estruturalmente, cada partição deve conter
  ambas as classes. Isso é condição mínima de execução, não suficiência
  estatística, representatividade ou calibração operacional.
- Mesmo ativo em instantes distintos é permitido para previsão de ativos
  existentes, mas seus períodos de desfecho de treino/teste não se sobrepõem.
  Isso não comprova generalização para ativos/redes nunca vistos.

Saída do validador: motivo por linha recusada/excluída, índices de treino/teste,
contagens por classe, hash da entrada quando executado pelo CLI, natureza do
dataset e estado `eligible`/`blocked`. Dataset sintético permanece identificado
e só suporta experimento sintético; não resolve elegibilidade operacional.
