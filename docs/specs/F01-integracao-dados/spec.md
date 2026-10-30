# F01 — Integrar e Normalizar Dados Demonstrativos

## Objetivo

Carregar dados demonstrativos de múltiplas fontes (GIS, SCADA, Manutenção, Modelo Hidráulico) em um modelo unificado com identificadores consistentes, proveniência rastreável e qualidade explícita.

## Usuário

Todos os módulos do sistema (consumidor interno).

## Pré-condições

- Para T01-01, os arquivos mock não são necessários. Para T01-02 a T01-05,
  arquivos JSON/GeoJSON concretos deverão existir em `mocks/`; na auditoria
  atual eles ainda estão ausentes.
- Contratos de dados documentados em `contracts/README.md`.

## Comportamento

1. **Ler arquivos de cada fonte demonstrativa** — cada fonte possui adaptador próprio que interpreta seu formato.
2. **Validar registros contra o contrato** — campos obrigatórios, tipos e ranges definidos em `contracts/README.md`.
3. **Normalizar unidades** — pressão em mca, vazão em L/s, distâncias em metros, datas em ISO 8601 UTC.
4. **Mapear identificadores entre fontes** usando tabela de correspondência explícita.
5. **Detectar e registrar conflitos** — mesmo ativo, atributos divergentes entre fontes.
6. **Sinalizar registros inválidos** sem descartá-los.
7. **Preservar registros sem vínculo conhecido** — não associar por proximidade ou nome similar.
8. **Registrar proveniência** — fonte, data de importação, versão do adaptador.
9. **Garantir que reprocessamento não duplique registros.**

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
- Importação incremental em tempo real.
