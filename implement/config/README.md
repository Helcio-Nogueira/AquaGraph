# `implement/config/` — regras versionadas

| Campo | Valor |
|---|---|
| **Criado em** | T00-17 (2026-11-02) |
| **Fontes** | `docs/decisoes.md` DEC-019 (item 3a) e DEC-050; `docs/plano/01-decisoes.md` §1.5; `docs/plano/02-arquitetura.md` §2.2.2, §2.5.8 e §2.7.2 |
| **Leitor** | `src/config.py` — `carregar_regras(versao, diretorio)` (biblioteca padrão, `tomllib`) |

Esta pasta guarda os **parâmetros numéricos e textuais provisórios** de que as análises dependem
(limiares, faixas, severidades, sementes). Pela DEC-019 (item 3a), eles ficam **só aqui**: nenhum
módulo de `src/` repete um desses valores no código. Todos são provisórios e aguardam ratificação
do PO (PND-020); reverter uma DEC é trocar o valor numa nova versão das regras.

## 1. Arquivos

| Arquivo | Conteúdo | Tarefa |
|---|---|---|
| `regras-v1.toml` | Conteúdo inicial copiado do cap. 1 §1.5 | T00-17 |
| `marcos.toml` | CAs de saída de cada marco (espelho da tabela 5.5.1 de `docs/plano/05-marcos.md`), lidos por `tools/matriz_ca.py`; o `tests/test_matriz_ca.py` confere o espelho | T00-14 |
| `gerador_mocks.toml` | Parâmetros do gerador de mocks (DEC-038) | TMOCK-02 (planejado) |

## 2. Semântica das seções de `regras-v1.toml`

| Seção | DEC ou fonte | Para que serve |
|---|---|---|
| `[meta]` | DEC-019 | `versao_regras`, igual ao nome do arquivo; cada análise grava esse valor |
| `[atualidade]` | DEC-036 | Limiares de leitura desatualizada (> 2 h) e sem comunicação (> 24 h), em tempo simulado |
| `[validacao_fisica]` | DEC-034; cap. 3 §3.9.1 | Faixas físicas válidas e suspeitas (pressão, nível, velocidade, cota, dimensões) |
| `[discriminacao]` | DEC-044 e DEC-046; cap. 3 §3.9.6 | Limiares de observabilidade (pressão, vazão) e a estatística usada |
| `[tela2]` | DEC-043 | Horizonte da Tela 2 (`cursor`; `completo` para reverter) |
| `[simulacao]` | DEC-045 | Modo de execução, tempo limite, tentativas e referência mínima para variação % |
| `[tarefas]` | cap. 2 §2.5.6 | Limite de tempo por tipo de tarefa e tentativas (propostos, não validados) |
| `[operacao]` | cap. 2 §2.7.3 (CA-042) | Tempo sem heartbeat do worker para o processamento ficar "indisponivel" |
| `[severidade]` | DEC-042 | Severidade de cada tipo de evento (`informativo < atencao < alerta < critico`) e mínimo do banner |
| `[f06]` | DEC-046 | Corte de prioridade "alta" no planejamento de sensores |
| `[f07]` | DEC-047 | Datas de referência e de corte, hiperparâmetros, ajustes, frações por categoria e imputação |
| `[f08]` | DEC-048 | Mínimo de caracteres da justificativa de descarte |
| `[f10]` | DEC-049 | Detecção experimental: desligada por padrão, semente, eventos, janela e limiares |
| `[f09]` | DEC-050 | Assistente: desligado por padrão, endpoint, modelo, tempo limite e concorrência |

O valor de cada parâmetro está comentado no próprio TOML, com a DEC que o define.

## 3. Tipos e validação

O `carregar_regras` confere, contra `ESQUEMA_REGRAS` de `src/config.py`:

- todas as seções e todas as chaves presentes, sem chave desconhecida (erro de digitação vira falha);
- o tipo de cada parâmetro: inteiro (booleano não vale como inteiro), número (inteiro do TOML vira
  `float`), texto, booleano, faixa `[mín, máx]` (vira `tuple[float, float]`, com mín ≤ máx), lista de
  números de tamanho fixo (`tuple`), tabela com chaves fixas (`limite_s`, `fracoes_categoria`);
- vocabulários fechados: severidades da DEC-042, `[tela2] horizonte`, `[simulacao] modo` e
  `[f07] piso_categoria_incerteza`;
- datas da `[f07]`: texto ISO 8601 **com fuso**, entregue como `datetime` com `tzinfo`;
- `[meta] versao_regras` igual ao nome do arquivo.

As seções são devolvidas somente leitura (`MappingProxyType`). Uso: `regras["atualidade"]["limiar_desatualizada_h"]`.

## 4. Versionamento

1. Uma versão já usada por alguma análise **não é editada**. Mudar um parâmetro é criar
   `regras-vN.toml` (próximo N), com `[meta] versao_regras = "regras-vN"`.
2. Cada parâmetro novo ou alterado leva o comentário da DEC que o justifica (DEC-019, item 3a).
3. Parâmetro novo exige atualizar `ESQUEMA_REGRAS` e `tests/test_config.py` no mesmo commit.
4. A versão em uso vem de `AQUAGRAPH_REGRAS` (padrão `regras-v1`); cada análise grava `versao_regras`
   para que o resultado possa ser reproduzido com as mesmas regras.
5. Toda mudança é registrada no mapa de reversão do `PROJECT_STATE.md` §9.

## 5. Precedência com variáveis de ambiente

Em geral, as regras não são sobrepostas por variáveis: elas são versionadas. As exceções previstas são:

| Parâmetro das regras | Variável que o sobrepõe | Fonte |
|---|---|---|
| `[f09] habilitado` | `AQUAGRAPH_ASSISTENTE_HABILITADO` (0/1) — interruptor único | DEC-050, item 3 |
| `[f09] url`, `modelo`, `timeout_s`, `concorrencia` | `AQUAGRAPH_OLLAMA_URL`, `_MODELO`, `_TIMEOUT_S`, `_CONCORRENCIA` | DEC-050, item 3 |
| `[tarefas] limite_tentativas` (tentativas do worker) | `AQUAGRAPH_TAREFA_TENTATIVAS` | cap. 2 §2.7.2 |

A ordem é: variável do processo > `implement/.env` > TOML. Detalhes em `implement/README.md` §3.

## 6. Segredos

Nenhum arquivo desta pasta contém senha, token ou credencial (DEC-019; DEC-026, item 4). O token do
Ollama (`AQUAGRAPH_OLLAMA_TOKEN`) só existe na implantação e só é lido do ambiente do processo.
