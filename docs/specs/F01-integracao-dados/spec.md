# F01 — Integrar e Normalizar Dados Demonstrativos

## Objetivo

Carregar dados demonstrativos de múltiplas fontes (GIS, SCADA, Manutenção, Modelo Hidráulico) em um modelo unificado com identificadores consistentes, proveniência rastreável e qualidade explícita.

## Usuário

Todos os módulos do sistema (consumidor interno).

## Pré-condições

- Para T01-01, os arquivos mock não são necessários. Para os adaptadores,
  devem existir artefatos identificados e arquivos complementares concretos.
  A Net3 `.inp` deve ser preservada separadamente do mock data cadastral.
- Contratos de dados documentados em `contracts/README.md`.

## Comportamento

1. **Ler fontes demonstrativas** — o adaptador hidráulico importa a Net3 por
   caminho local versionado; fontes complementares interpretam JSON/GeoJSON.
2. **Validar registros contra o contrato** — campos obrigatórios, tipos e ranges definidos em `contracts/README.md`.
3. **Normalizar unidades** — pressão em mca, vazão em L/s, distâncias em metros, datas em ISO 8601 UTC.
4. **Mapear identificadores entre fontes** usando tabela de correspondência explícita.
5. **Detectar e registrar conflitos** — mesmo ativo, atributos divergentes entre fontes.
6. **Sinalizar registros inválidos** sem descartá-los.
7. **Preservar registros sem vínculo conhecido** — não associar por proximidade ou nome similar.
8. **Registrar proveniência** — fonte, data de importação, versão do adaptador.
9. **Garantir que reprocessamento não duplique registros.**
10. **Registrar o manifesto Net3** com origem, versão/commit, data, hash, uso,
    unidades, elementos, padrões, controles, duração e passos de tempo.
11. **Distinguir modelo, resultado e mock:** atributos ausentes não são
    inseridos no `.inp`, e resultados simulados não são classificados como
    medições reais.

## Regras

- Campos desconhecidos permanecem desconhecidos (`null`), não são preenchidos com zero ou valor padrão.
- Estimativas devem ser identificadas (`origem=estimada`) com hipótese justificativa.
- Cada leitura mantém dimensões independentes: **origem**, **disponibilidade**, **validade**, **atualidade**, **qualidade**.
- Uma leitura "medida" importada com timestamp antigo deve ser marcada como `medida` + `desatualizada`.
- Um dado "estimado" **NÃO** se torna "medido" por ter vindo de uma importação.

## Estados de Erro

| Situação | Tratamento |
|---|---|
| Arquivo fonte ausente | Registrar erro, continuar com fontes disponíveis |
| Registro com campos obrigatórios ausentes | Rejeitar com motivo, contabilizar |
| Identificador duplicado na mesma fonte | Sinalizar conflito |
| Conflito entre fontes | Preservar ambos os valores com proveniência |

## Critérios de Aceite

| ID | Descrição | Verificação |
|---|---|---|
| CA-005 | Identificador sem correspondência: registros sem vínculo preservados e sinalizados | Registros órfãos presentes no modelo com flag `sem_vinculo=true` |
| — | Todos os registros carregados possuem fonte e timestamp de importação | Nenhum registro com `fonte` ou `data_importacao` nulos |
| — | Unidades normalizadas conforme padrão documentado | Pressão em mca, vazão em L/s, distâncias em metros, datas ISO 8601 UTC |
| — | Conflitos detectados e registrados (não resolvidos silenciosamente) | Relatório de importação lista conflitos com proveniência de cada lado |
| — | Reprocessamento do mesmo arquivo não duplica registros | Carregar mesma fonte duas vezes resulta na mesma contagem de registros |

## Fora do Escopo

- Conexão a APIs reais de GIS, SCADA ou manutenção.
- Resolução automática de conflitos.
- Importação incremental de telemetria real.
- Reprodução temporal operacional e execução de cenários da Tela 2, que serão
  especificadas nas camadas de persistência e simulação.
