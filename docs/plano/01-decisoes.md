# Capítulo 1 — Tabelas das decisões provisórias (DEC-019 a DEC-053)

> Versionado em `docs/plano/01-decisoes.md` pela T00-02 (o `PLANO_MESTRE.md` traz só resumo, marcos e links — DEC-022). Redigido em 2026-11-02 sobre a branch `feature/mvp-aquagraph` (HEAD `0e6d380`).
> **Reduzido às §1.4–§1.12 na T00-05 (2026-11-02).** O texto integral das DEC-019..DEC-053 vive **só** em [`docs/decisoes.md`](../decisoes.md) §2, o registro canônico (DEC-021), para onde foi copiado nas T00-03, T00-04 e T00-05; este capítulo não o duplica e guarda apenas as tabelas complementares (DEC-022). A numeração das seções restantes foi mantida, para que as citações "cap. 1 §1.x" e "`docs/plano/01-decisoes.md` §1.x" continuem válidas. Destino das seções removidas:
> - **§1.1 Finalidade e uso:** os dois status novos e a regra "cada item indica o seu status" estão em `docs/decisoes.md` §1; os campos comuns (Data, Responsável, Ratificação) estão repetidos em cada DEC; a política de provisórias está na DEC-019. A regra de precedência e a tabela de verificações do planejamento (citada pelas DEC-027 e DEC-031 como "§1.1") ficam preservadas logo abaixo, porque não são texto de DEC.
> - **§1.2 Formato de cada entrada:** transcrito na DEC-021, item 4; as convenções de caminhos `src/…`/`tests/…` relativos a `implement/` (DEC-024) e de parâmetros em `implement/config/regras-v1.toml` (DEC-019) estão na nota de abertura da série, em `docs/decisoes.md` §2.
> - **§1.3 Decisões (Blocos A–G):** `docs/decisoes.md` §2, DEC-019..DEC-053, em ordem numérica.
>
> **Consolidação (2026-11-02).** Capítulo conciliado com os caps. 2–5: entidades, campos, IDs da Net3 e fixtures seguem o cap. 3; módulos, caminhos e nomes de teste, o cap. 2; tarefas e marcos, o cap. 5; textos e telas, o cap. 4. A DEC-027 segue `docs/implantacao.md` §3 (documento de planejamento, não DEC) e a resolução recomendada do C-27; da DEC-013 (Aceita) vem só o APScheduler 3.x. Três DECs se afastam, na forma, da resolução recomendada (C-07, C-08, C-22): os desvios estão declarados nelas e listados na PND-020. As reconciliações estão na §1.12; a revisão final, no fim da §1.12.

## Preservado da antiga §1.1

- A série cobre as **28 decisões reservadas ao PO** do cruzamento (`cruzamento.md` §5) e os conflitos **C-01 a C-45** que exigem escolha, em **35 chaves → 35 decisões, DEC-019 a DEC-053**, sem reutilizar número. As §1.10 e §1.11 provam a cobertura.
- **Precedência** (cruzamento §1 + DEC-019), da maior para a menor: DEC "Aceita", DEC desta série, `contracts/*.md`, spec/plan mais recente, demais documentos. Quando uma DEC desta série toca uma DEC aceita, ela diz exatamente qual parte muda e gera uma nota de atualização (§1.4). Nada muda em silêncio (AGENTS.md §2.4 e §3.7).

**Verificações feitas para este capítulo (2026-11-02).** Experimentos descartáveis ficaram em `scratchpad/plan/experimentos/decisoes/`.

| Verificação | Comando ou fonte | Resultado observado |
|---|---|---|
| Versões no PyPI | `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe -m pip index versions <pacote>` | streamlit **1.66.1** (última; instalada), six **1.17.0**, python-dateutil **4.0.0**, psycopg / psycopg-binary **3.3.6**, scikit-learn **1.9.1**, APScheduler **3.11.3**, Alembic **1.20.1**, SQLAlchemy **2.1.6**, altair **6.3.0**, pydeck **0.9.3**, joblib **1.6.0**, threadpoolctl **3.7.0** |
| Resolução sem instalar | `pip install --dry-run --quiet --ignore-installed --only-binary=:all: -c constraints-stack.txt "<pacote>==<versão>" --report …` (restrições: os 6 pins da stack + six + python-dateutil 4.0.0 + streamlit 1.66.1) | Todos resolvem sem mexer nos pins. Há wheel `cp312-win_amd64` para psycopg-binary 3.3.6, scikit-learn 1.9.1 e SQLAlchemy 2.1.6. Os transitivos novos estão listados na DEC-027. |
| Dependências declaradas | `importlib.metadata.requires("streamlit")` | `altair>=5,<7` e `pydeck>=0.8.0b4,<1` são obrigatórias; `pandas<4,>=1.5.3`. O wntr 1.5.0 não declara `six`. O pandas 3.1.0 exige `python-dateutil>=2.9.0`. |
| Hash do manifesto (C-17) | `git show HEAD:<manifest.json> \| sha256sum` × `sha256sum <arquivo>` | `reference-v1/manifest.json`: blob `331762ce…` × cópia de trabalho `3e1df4b8…` (`i/lf w/crlf`). O mesmo ocorre em `reference/net3/validation/manifest.json`. **Confirmado.** |
| PostgreSQL local | `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5\runtime.json` (lido sem segredos) + `netstat -an` | PostgreSQL 17.11 (build 17.11-5), instalado em 2026-11-02T16:04:16Z. Escuta só no loopback, `127.0.0.1:55432` **LISTENING**. `smoke_test: passed`; sem serviço Windows. O SHA-256 do ZIP é igual ao da DEC-018. |
| `sys.path` do Streamlit | Leitura de `streamlit/web/bootstrap.py` (`_fix_sys_path`) | O Streamlit insere apenas a pasta do script. A raiz `implement/` entra no caminho por `python -m` executado com cwd = `implement/`. |
| WNTR 1.5.0 em cenários | Experimento paralelo do plano `exp01_wntr_api` (lido) | Funcionam: demanda ×1,5, emissor 0,001, tubulação 105 fechada, velocidade da bomba 10 = 0,8 e bomba 335 desligada com seus controles removidos. Cada EPS de 168 h leva ≈0,12–0,15 s. O `deepcopy` isola o modelo original. |
| psycopg × PostgreSQL 17.11 | Experimento paralelo do plano `exp05_postgres_rollback` (lido; venv isolado; tudo em ROLLBACK) | Conexão SCRAM via PGPASSFILE em 63 ms. A view de liberações expõe 0 linhas futuras. Tick com `FOR UPDATE` e controle otimista; tick repetido insere 0 linhas. O papel de app sem acesso à tabela completa recebe `InsufficientPrivilege`. |

---

## 1.4 Notas a acrescentar em DECs existentes (`docs/decisoes.md`)

| DEC existente | Nota "Atualização (2026-11-02)" |
|---|---|
| DEC-002 | Local do venv conforme DEC-025 (fora de pastas sincronizadas; `.venv` não usado); dependências e pins conforme DEC-027 (`implement/requirements.txt` + lock). |
| DEC-005 | Caminho `implement/src/ui/` (DEC-024); bibliotecas de visualização pydeck/altair, já dependências do Streamlit (DEC-027); mapa esquemático (DEC-029); nomes das telas conforme DEC-051. |
| DEC-006 | **Substituída** quanto à persistência operacional pela DEC-013, DEC-018 e DEC-040; o `DataStore` em memória continua para testes e validação de importação. |
| DEC-007 | WGS84 vale para dados georreferenciados (Etapa C). Redes sem CRS usam `Setor.sistema_coordenadas = "ESQUEMA:<setor>"` (DEC-029). |
| DEC-008 | Implementação no MVP conforme DEC-047: RF sobre base sintética rotulada "não validada"; sobrevivência adiada (PND-022); dependência scikit-learn decidida provisoriamente (DEC-027/DEC-047); a elegibilidade da base real (PND-011) continua aberta. |
| DEC-010 | Endpoint e modelo configuráveis (DEC-050); instalação só com nova confirmação do usuário. |
| DEC-013 | Desenho funcional mantido; o APScheduler 3.x desta DEC fica fixado em 3.11.3 (DEC-027). As demais bibliotecas de banco (SQLAlchemy, psycopg, Alembic) não vêm desta DEC: estão na DEC-027 (provisória), a partir de `docs/implantacao.md` §3. O relógio do replay libera amostras por tarefa `liberacao_replay` registrada pelo agendador (DEC-041). Implantação: artefatos preparados sem execução (DEC-053). |
| DEC-016 | Detalhes do contexto único conforme DEC-028. |
| DEC-017 | Vocabulário de persistência, tick como tarefa e estados de falha conforme DEC-041; controles conforme DEC-042. |
| DEC-018 | Segunda instância de desenvolvimento na máquina do colaborador, com evidência separada (DEC-026). |

## 1.5 Parâmetros provisórios — conteúdo inicial de `implement/config/regras-v1.toml`

```toml
[meta]
versao_regras = "regras-v1"               # DEC-019

[atualidade]                              # DEC-036 (tempo simulado)
regra_atualidade = "leitura_max_2h"
regra_comunicacao = "comunicacao_max_24h"
limiar_desatualizada_h = 2                # desatualizada se idade > 2 h
limiar_sem_comunicacao_h = 24             # sem_comunicacao se idade > 24 h

[validacao_fisica]                        # DEC-034; faixas do cap. 3 §3.9.1
regra_id = "validacao-fisica-v1"
pressao_simulada_minima_valida_mca = 0.0  # < 0 → "suspeita" (valor preservado; sem teto para dado simulado)
pressao_real_valida_mca = [0.0, 150.0]    # só proveniência "real" (Etapa C)
pressao_real_suspeita_mca = [-5.0, 200.0] # fora da válida e dentro desta → "suspeita"; fora → "invalida"
nivel_tanque_tolerancia_m = 0.5           # fora de [nivel_min_m, nivel_max_m] por até 0,5 m → "suspeita"
velocidade_valida_ms = [0.0, 3.0]
velocidade_suspeita_max_ms = 6.0
trace_pct = [0.0, 100.0]
cota_m = [-50.0, 3000.0]
diametro_max_mm = 3000.0
extensao_max_m = 50000.0
ano_instalacao_min = 1850
profundidade_max_m = 10.0

[discriminacao]                           # DEC-044 e DEC-046; parâmetros de observabilidade do cap. 3 §3.9.6
regra_id = "observabilidade-v1"
limiar_pressao_mca = 0.2
limiar_vazao_ls = 1.0
estatistica = "max_abs"

[tela2]                                   # DEC-043
horizonte = "cursor"                      # "completo" para reverter

[simulacao]                               # DEC-045
modo = "tarefa"                           # "sincrono" só em testes unitários
timeout_s = 120
limite_tentativas = 2
referencia_minima_percentual = 0.1        # |ref| mínimo para variação %

[tarefas]                                 # cap. 2 §2.5.6 (propostos, não validados)
limite_s = { simulacao = 120, avaliacao_hipoteses = 60, deteccao = 60, priorizacao = 300, treinamento = 900, ingestao = 300 }
limite_tentativas = 3                     # a simulação usa [simulacao].limite_tentativas

[operacao]                                # cap. 2 §2.7.3 (CA-042)
worker_sem_sinal_s = 10                   # heartbeat mais antigo → processamento "indisponivel" (calculado no serviço)

[severidade]                              # DEC-042
sensor_sem_comunicacao = "atencao"
sensor_intermitente = "informativo"
leitura_desatualizada = "informativo"
pressao_negativa_simulada = "informativo"
leitura_invalida = "alerta"
ocorrencia_deteccao_experimental = "atencao"  # ocorrência criada pela F10: teto, nunca banner
deteccao_experimental = "atencao"         # teto: nunca "critico"
evento_operacional_minimo = "atencao"     # eventos "informativo" não viram alerta (linha do tempo)
janela_evento_operacional_h = 1           # tempo simulado
reproducao_falhou = "critico"             # "encerrada" pelo operador não gera alerta
banner_minimo = "alerta"

[f06]                                     # DEC-046
prioridade_alta_min = 0.5                 # ganho ≥ 0,5 → "alta"; 0 < ganho < 0,5 → "media"

[f07]                                     # DEC-047
data_referencia = "2026-11-01T00:00:00+00:00"
data_corte_T = "2025-11-01T00:00:00+00:00"
primeiro_corte_treino = "2015-11-01T00:00:00+00:00"
random_state = 20261101
n_estimators = 300
min_samples_leaf = 5
class_weight = "balanced"
ajuste_por_fator_ausente = 0.10
ajuste_maximo = 0.30
fracoes_categoria = { critica = 0.10, alta = 0.15, media = 0.25, baixa = 0.25, insignificante = 0.25 }
piso_categoria_incerteza = "media"
validade_dias = 30
imputacao_idade_quantil = 0.75            # imputação conservadora (nunca reduz o risco)
imputacao_diametro_quantil = 0.25
imputacao_extensao_quantil = 0.50
imputacao_historico_quantil = 0.75
consequencia_quantil_alta = 0.75          # |Q| médio ≥ P75 → "alta"
consequencia_quantil_media = 0.50         # ≥ P50 → "media"

[f08]                                     # DEC-048
justificativa_min_caracteres = 10         # descarte (inspeção "normal")

[f10]                                     # DEC-049
habilitado = false
semente_eventos = 20261102
n_eventos = 60
divisao = [0.6, 0.2, 0.2]
janela_amostras = 6
k_sigma = 3.0
m_consecutivas = 2
similaridade_minima = 0.5
margem_minima_top2 = 0.05
top_candidatos = 5

[f09]                                     # DEC-050 (AQUAGRAPH_ASSISTENTE_HABILITADO sobrepõe "habilitado"; AQUAGRAPH_OLLAMA_* sobrepõem o resto)
habilitado = false
url = "http://127.0.0.1:11434"
modelo = "nemotron-3-nano:4b"
timeout_s = 30
concorrencia = 1
```

O `tests/test_config.py` verifica a presença e o tipo de **todas** as seções acima (`[meta]`, `[atualidade]`, `[validacao_fisica]`, `[discriminacao]`, `[tela2]`, `[simulacao]`, `[tarefas]`, `[operacao]`, `[severidade]`, `[f06]`, `[f07]`, `[f08]`, `[f10]`, `[f09]`) e que nenhum parâmetro numérico provisório citado nas DECs fica fora do arquivo (DEC-019, item 3a). Os parâmetros do gerador de mocks ficam em `implement/config/gerador_mocks.toml` (DEC-038): `versao_gerador`, `semente = 20261101`, `data_referencia`, `inicio_historico`, coortes de material, lacunas, meta de taxa de falha e perfis de sensores.

## 1.6 Pendências a registrar ou atualizar em `docs/pendencias.md`

| PND | Ação | DEC |
|---|---|---|
| PND-005 | → "Resolvida provisoriamente (2 h / 24 h em tempo simulado)" | DEC-036 |
| PND-010 / PND-016 | Texto: artefatos já versionados (`49cd26f`, `0e6d380`) — tarefa documental | DEC-022 |
| PND-011 | Texto atualizado (não por inferência silenciosa: coordenação §10): "dependência scikit-learn **decidida provisoriamente** (DEC-027/DEC-047); a **elegibilidade da base real continua aberta**; a F07 roda sobre base sintética rotulada e suas métricas não são evidência de desempenho". Esse registro, feito na T00-04, é pré-condição para instalar o scikit-learn na T07-09; sem ele, vale a CT-03 | DEC-047, DEC-027 |
| PND-012/013/014 | **Continuam abertas**; artefatos preparados sem execução | DEC-053 |
| PND-017 | Implementação local pelas tarefas TNET3-05 em diante | DEC-041 |
| PND-019 | → "Resolvida provisoriamente quanto aos parâmetros; geração pendente" | DEC-037, DEC-038 |
| **PND-020 (nova)** | Ratificação das decisões provisórias DEC-019..DEC-053 — responsável: Helcio Nogueira. Traz **à parte** a lista de desvios da resolução recomendada pelo verificador, para decisão explícita: (1) C-08, DEC-031 item 5 — entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (reversão de custo alto; pedido prioritário, antes da TCV-02.b) e nenhuma válvula experimental (custo baixo); (2) C-22, DEC-045 item 1 — "pendente de execução" derivado em `VisaoCenario`, não gravado em `Cenario.status` (custo baixo); (3) C-07, DEC-030 item 7 — vínculo narrativo → Net3 no catálogo de fixtures, não no `id_mapping.json` (custo baixo) | DEC-019 |
| **PND-021 (nova)** | Georreferência real da rede (CRS) — só com dados autorizados (Etapa C) | DEC-029 |
| **PND-022 (nova)** | Análise de sobrevivência da F07 (parte da DEC-008 adiada) | DEC-047 |

## 1.7 Itens a verificar (não verificados neste capítulo)

1. `python -m streamlit run src/ui/app.py` a partir de `implement/` resolve `from src…`: verificado em experimentos do planejamento (cap. 2 §2.11, E2; cap. 4 §4.6.1); falta confirmar no repositório, na TUI-02 (DEC-024).
2. `demanda_adicional_ls` no WNTR 1.5.0 (T05-02.b). O vazamento por divisão da tubulação (`vazamento_ls`) já foi exercitado no planejamento (`net3_cenarios_fixture.py`; `critica_viab/split_dq.py`: na metade que mantém o ID `151`, ΔQ = 0; na metade `151-B`, do lado de alimentação, ΔQ = 10 L/s); falta fixar e testar a regra de extração no produto (T05-02.d; DEC-031).
3. `OrthographicView` do pydeck com seleção `on_select`, eixo Y e zoom preservado: **aprovado em experimento de planejamento não versionado** (spike S-UI-01, cap. 4 §4.5.2; evidência só no scratchpad desta sessão). Precisa ser **reverificado** na TUI-01, que reexecuta o spike dentro do repositório (teste + log + capturas versionados) antes de qualquer componente de mapa; só então a nota "aprovado" entra na DEC-029 (DEC-029).
4. Instalação de `psycopg[binary]==3.3.6`, `SQLAlchemy==2.1.6`, `alembic==1.20.1`, `APScheduler==3.11.3` e `scikit-learn==1.9.1` **no venv de trabalho**: só o dry-run foi feito aqui. A pilha de banco foi exercitada num venv isolado (`exp04`, `exp05`).
5. Contagens efetivas do gerador (≈ 194 ordens de serviço, ≈ 166 falhas; registradas no manifesto) e reverificação das fixtures CA-007/CA-008 com o adaptador WNTR do produto (TMOCK-05). Os valores do cap. 3 §3.1 vieram de scripts de planejamento.
6. Reprodutibilidade do `requirements-lock.txt` em Linux (Docker ausente nesta máquina; DEC-053).
7. `deploy/**`: apenas revisão estática.

---

## 1.8 (a) Tabela chave → DEC (usada para substituir `{{DEC:chave}}` nos demais capítulos)

| Chave | DEC |
|---|---|
| `politica-provisorias` | **DEC-019** |
| `papeis-branch-push` | **DEC-020** |
| `registro-decisoes-canonico` | **DEC-021** |
| `arquivo-estado` | **DEC-022** |
| `numeracao-ca-rf` | **DEC-023** |
| `raiz-codigo` | **DEC-024** |
| `venv-externo` | **DEC-025** |
| `postgres-local` | **DEC-026** |
| `dependencias` | **DEC-027** |
| `setor-unico` | **DEC-028** |
| `mapa-esquematico` | **DEC-029** |
| `ids-net3` | **DEC-030** |
| `bombas-valvulas` | **DEC-031** |
| `contrato-v2` | **DEC-032** |
| `taxonomia-proveniencia` | **DEC-033** |
| `pressoes-negativas` | **DEC-034** |
| `fonte-leituras-tela1` | **DEC-035** |
| `limiares-atualidade` | **DEC-036** |
| `fixtures-catalogo` | **DEC-037** |
| `gerador-mocks` | **DEC-038** |
| `sem-vinculo` | **DEC-039** |
| `persistencia-postgres` | **DEC-040** |
| `replay-persistente` | **DEC-041** |
| `controle-replay` | **DEC-042** |
| `horizonte-tela2` | **DEC-043** |
| `f04-investigacao` | **DEC-044** |
| `f05-cenarios` | **DEC-045** |
| `f06-sensores` | **DEC-046** |
| `f07-modelo` | **DEC-047** |
| `f08-estados` | **DEC-048** |
| `f10-escopo` | **DEC-049** |
| `f09-escopo` | **DEC-050** |
| `textos-ui` | **DEC-051** |
| `referencia-visual` | **DEC-052** |
| `escopo-final-implantacao` | **DEC-053** |

## 1.9 (b) Tabela-resumo

| DEC | Tema | Conflitos | Decisão em uma linha |
|---|---|---|---|
| DEC-019 | Política de provisórias | — (cruzamento §5) | Decisões do PO adotadas como provisórias, registradas e reversíveis (parâmetros em `regras-v1.toml`). |
| DEC-020 | Papéis, branch, push | C-30 | Executor único com Papéis 1–5; branch `feature/mvp-aquagraph`; 1 tarefa = 1 commit; push por marco; nada na `main`. |
| DEC-021 | Registro canônico | C-28 | `docs/decisoes.md` é o único registro; pasta de ADR desativada; `testing.md`/`development.md` reescritos. |
| DEC-022 | Arquivo de estado | C-04, C-30 | `PROJECT_STATE.md` + `PLANO_MESTRE.md` na raiz; `CLAUDE.md` aponta; sincronização documental autorizada. |
| DEC-023 | Numeração CA/RF | C-01, C-02, C-31 | §2 mantém CA-019..022; §5 vira CA-037..054; RF §1 vira RF-016/RF-017; status unificado. |
| DEC-024 | Raiz do código | C-03 | `implement/` é a raiz Python; `src/`/`tests/` das specs são relativos a ela. |
| DEC-025 | venv | C-26 | venv fora do OneDrive, Python 3.12.x; `verificar_ambiente.py` além do `pip check`. |
| DEC-026 | PostgreSQL local | C-26 | Usa o PostgreSQL 17.11 dev desta máquina; evidência local separada; papéis por bootstrap. |
| DEC-027 | Dependências | C-27, C-26 | Pins exatos + lock (gerado em UTF-8/LF por `gerar_lock.py`); six, dateutil, streamlit, pydeck, altair; psycopg[binary], SQLAlchemy Core e Alembic (`implantacao.md` §3, C-27) e APScheduler 3.x (DEC-013) na infraestrutura local; sklearn na F07, condicionado ao registro da PND-011; websockets só para a ferramenta de capturas. |
| DEC-028 | Setor único | C-05 | Setor `net3` "Net3 — setor demonstrativo"; sem seletor; F02 e exemplos migrados. |
| DEC-029 | Mapa | C-06 | Mapa esquemático em coordenadas de desenho; `Setor.sistema_coordenadas = "ESQUEMA:net3"`; sem mapa-base nem georreferência sintética. |
| DEC-030 | IDs Net3 | C-07 | `N-`/`TQ-`/`RSV-`/`T-`/`B-`/`V-` + ID nativo, sensores `S-NNN`; `id_mapping.json` explícito (437 linhas); CSVs preparados intocados. |
| DEC-031 | Bombas e válvulas | C-08, C-09 | Entidades `Bomba` e `Valvula` (`Trecho` = tubulação; **desvio declarado** do `tipo_ligacao` recomendado); Tela 2 com demanda, emissor, vazamento em tubulação, fechar tubulação, bomba liga/desliga/velocidade; sem válvula experimental (desvio declarado). |
| DEC-032 | Contrato v2 | C-11, C-16, C-40 | Proposta única de 16 grupos de mudança, distribuídos pelos passos TCV (e TOP-01 para §5.4/§5.5), com status de versão por seção, changelog único no §6 do contrato e teste de conformidade contrato ↔ `models.py`. |
| DEC-033 | Proveniência | C-12, C-13 | Três eixos: origem do valor (`Leitura.origem` + `simulada`) × classe do conjunto no envelope `Proveniencia` {real, simulado, sintetico, ilustrativo} × rótulo de UI. |
| DEC-034 | Pressões negativas | C-15 | Sem coerção; pressão simulada < 0 = "suspeita"; [0, 150] só para dado real; convenções de sinal no contrato. |
| DEC-035 | Fonte da Tela 1 | C-13 | Leituras só do replay; agora = `data_hora_simulada` do cursor; mocks SCADA só metadados e perfis; exibição em UTC. |
| DEC-036 | Atualidade | C-14, PND-005 | 2 h desatualizada e 24 h sem comunicação, em tempo simulado, calculadas na consulta. |
| DEC-037 | Fixtures | C-10, C-09 | Catálogo único FX-01..FX-22 do cap. 3 (ramal `N-141→T-149→N-143→T-151→N-15`), escolhido por simulação WNTR e reverificado na TMOCK-05; testes resolvem pelo papel. |
| DEC-038 | Gerador de mocks | C-43, PND-019 | `aquagraph-mockgen` 1.0.0, semente 20261101, referência 2026-11-01, histórico desde 2006-01-01, saída byte-determinística com manifesto e hashes. |
| DEC-039 | Sem vínculo | C-36 | Quarentena `RegistroSemVinculo` + contagem própria no relatório; idempotência por lote; datas com fuso. |
| DEC-040 | Persistência | C-18 | PostgreSQL canônico do estado operacional; repositórios SQLAlchemy Core + psycopg; `DataStore` para testes; DEC-006 substituída. |
| DEC-041 | Replay persistente | C-17, C-44 | Vocabulário de `replay-temporal.md`; tick como tarefa; estado terminal `encerrada` separado de `falhou`; relógio que retrocede não conta como falha; hash LF calculado em memória, sem regravar a cópia de trabalho; spec F11/TNET3. |
| DEC-042 | Controle do replay | C-35 | Só o operador controla (CLI ou flag de ambiente), com `iniciar`/`pausar`/`retomar`/`encerrar` registrados como tarefas `controle_replay`; avaliadores só leitura; severidade e banner por regras versionadas, com selo de proveniência no banner; eventos `informativo` fora dos alertas. |
| DEC-043 | Horizonte da Tela 2 | C-45 | Referência e comparações só até o cursor; cada execução grava a série até `limite_amostra` (cursor na execução). |
| DEC-044 | F04 | C-21 | Estruturas a favor/contra/ausentes no contrato; confiança e score "não calibrados"; indistinguibilidade calculada (0,2 mca / 1,0 L/s). |
| DEC-045 | F05 | C-22, C-16 | Pendente derivado; Executar ou Carregar Ilustrativo; execução por tarefa no worker (processo filho); `run_simulation` com cabeçalho por execução + série; `ParecerTecnico`. |
| DEC-046 | F06 | C-23 | Limiares 0,2 mca / 1,0 L/s; max\|Δ\|; ganho = fração de pares novos discriminados; trecho permitido; RF-011/CA-016 incluídos. |
| DEC-047 | F07 | C-19, PND-011 | RF (DEC-008) sobre base sintética, T = 2025-11-01; ajuste +0,10 por fator ausente (máx. 0,30); categorias por quantil com piso; selo "não validado". |
| DEC-048 | F08 | C-20 | Enums do contrato canônicos; tabela de transições; `TransicaoStatus` append-only; laudos versionados; cadastro só por histórico. |
| DEC-049 | F10 | C-25 | Experimental: baseline 3σ/2 amostras + localização por assinatura (top-5, sim ≥ 0,5); 60 eventos independentes de classe `sintetico`; F10 fora da fonte da Tela 1 (painel sobre a divisão de teste); ocorrência automática com severidade `atencao`; RF depois. |
| DEC-050 | F09 | C-24 | Opcional e por último; instalar só com nova confirmação; endpoint configurável; servidor chama via urllib; allowlist só leitura + rascunho. |
| DEC-051 | Textos de UI | C-38, C-29 | `src/ui/components/textos.py` com strings canônicas; telas "Monitoramento Operacional" e "Simulação e Testes". |
| DEC-052 | Referência visual | C-34 | Imagem só como inspiração de tema e layout; descartar cidade real, seca/enchentes, clima, probabilidades e "ao vivo". |
| DEC-053 | Escopo final | C-41, C-42 | Finalizar = local completo + F10 + F09 opcional + artefatos `deploy/` sem execução; Caddy `basic_auth` para o Web App público. |

## 1.10 (c) Matriz decisão do PO nº 1..28 → DEC (cobertura total)

| Nº | Decisão do PO (cruzamento §5) | DEC |
|---|---|---|
| 1 | Autoridade, papéis do executor, branch de integração e padrão de branch | DEC-020 (+DEC-019) |
| 2 | Numeração de CA-019..CA-022 e RF-012/RF-013 duplicados | DEC-023 |
| 3 | Raiz canônica do código | DEC-024 |
| 4 | Representação espacial da Net3 sem CRS | DEC-029 |
| 5 | IDs canônicos Net3, mapeamento das fixtures, nome do setor `net3` | DEC-030, DEC-037, DEC-028 |
| 6 | Bombas/válvulas no contrato, alterações da Tela 2 e destino de CA-008/CA-012/CA-020 | DEC-031 |
| 7 | Aprovação do contrato v2 | DEC-032 |
| 8 | Taxonomia de origem/proveniência e rotulagem de leituras mock | DEC-033 |
| 9 | Fonte das leituras da Tela 1, "agora", linha do tempo e fuso | DEC-035 |
| 10 | PND-005: limiares 2 h / 24 h, tempo simulado ou real | DEC-036 |
| 11 | Pressões negativas e faixa [0, 150] | DEC-034 |
| 12 | F07: ML × fórmula, scikit-learn/SHAP, base sintética, T, ajuste, faixas, selo, consequência, exibição | DEC-047 (+DEC-027) |
| 13 | F08: enums, estado inicial, transições, justificativa, versionamento, cadastro × histórico | DEC-048 |
| 14 | F04/CA-007: estruturas, semântica de confiança/score, indistinguibilidade e limiar | DEC-044 |
| 15 | F05: pendente, ações, parecer, execução, payload de "Investigar no Simulador" | DEC-045 |
| 16 | F06: limiares sem_ganho/ΔQ, estatística, mais de 2 cenários, RF-011/CA-016 | DEC-046 |
| 17 | F09: escopo, endpoint, chamador, permissões, instalação do Ollama | DEC-050 |
| 18 | F10: escopo (baseline × RF), T10-01, eventos Net3 | DEC-049 |
| 19 | Ambiente: PostgreSQL dev nesta máquina, evidência separada, venv e Python | DEC-026, DEC-025 |
| 20 | Dependências e `requirements.txt`; pytest × unittest | DEC-027 |
| 21 | Textos canônicos de UI | DEC-051 |
| 22 | Imagem de referência | DEC-052 |
| 23 | Controles da reprodução e fonte da severidade/banner | DEC-042 |
| 24 | Destino dos registros sem vínculo | DEC-039 |
| 25 | Escopo de "finalizar", implantação externa e autenticação do Web App | DEC-053 |
| 26 | Parâmetros do gerador de mock data (PND-019) | DEC-038 |
| 27 | Horizonte da referência visível na Tela 2 | DEC-043 |
| 28 | Local e dono do arquivo de estado; sincronização documental ampla | DEC-022 |

Todas as 28 decisões têm DEC. As chaves sem decisão correspondente do PO (DEC-019, DEC-021, DEC-040, DEC-041) formalizam processo ou implementam DECs já aceitas.

## 1.11 Conflitos C-01..C-45 → DEC ou tarefa documental

| Conflito | Destino |
|---|---|
| C-01 Colisão CA-019..022 | DEC-023 |
| C-02 RF-012/013 duplicados, status | DEC-023 |
| C-03 Raiz do código | DEC-024 |
| C-04 Estados desatualizados | Resolvido por tarefa documental (autorizada pela DEC-022) |
| C-05 Setor único × Alpha/Beta | DEC-028 |
| C-06 CRS/mapa | DEC-029 |
| C-07 IDs Net3 | DEC-030 |
| C-08 Bombas/válvulas sem entidade | DEC-031 |
| C-09 Fixtures com válvulas | DEC-031 + DEC-037 |
| C-10 Fixtures divergentes | DEC-037 |
| C-11 Campos ausentes do contrato | DEC-032 |
| C-12 Taxonomia de proveniência | DEC-033 |
| C-13 Fonte das leituras da Tela 1 | DEC-035 (+DEC-033) |
| C-14 Atualidade | DEC-036 |
| C-15 Pressões negativas e sinais | DEC-034 |
| C-16 Série temporal × snapshot; `scenario.json` | DEC-032 (itens f, g) + DEC-045 |
| C-17 Replay: nomes, falhou, hash | DEC-041 |
| C-18 Persistência | DEC-040 |
| C-19 F07 | DEC-047 |
| C-20 F08 | DEC-048 |
| C-21 F04 | DEC-044 |
| C-22 F05 | DEC-045 |
| C-23 F06 | DEC-046 |
| C-24 F09 | DEC-050 |
| C-25 F10 | DEC-049 |
| C-26 Ambiente e ferramentas | DEC-025 + DEC-026 (correções de `validate_net3.py`/`verify_postgres_dev.ps1` como tarefas de ferramenta) |
| C-27 Dependências | DEC-027 |
| C-28 Registro duplo e testes genéricos | DEC-021 (reescrita de `testing.md` como tarefa documental) |
| C-29 Nomes das telas | DEC-051 (aplicação por tarefa documental) |
| C-30 Governança de processo | DEC-020 + DEC-022 |
| C-31 Rastreabilidade (matriz, índice) | Resolvido por tarefa documental, após a DEC-023 |
| C-32 Estrutura e numeração documental | Resolvido por tarefa documental |
| C-33 Nomes de motores e serviços | Resolvido por tarefa documental (tabela de equivalência fixada na DEC-032, item 4) |
| C-34 Imagem de referência | DEC-052 |
| C-35 Componentes de UI sem tarefa | DEC-042 (controles, severidade) + tarefas de UI do plano |
| C-36 F01: sem vínculo, reprocessamento, datas | DEC-039 |
| C-37 Lacunas de F02/F03 | Resolvido por tarefa documental (revisão contra DEC-032/035/042) |
| C-38 Textos de UI | DEC-051 |
| C-39 Fronteira Etapa A/B | Resolvido por tarefa documental (roadmap e arquitetura §7, conforme DEC-053) |
| C-40 Inconsistências internas do contrato | DEC-032 |
| C-41 Autenticação do Web App | DEC-053 |
| C-42 Escopo de "finalizar" | DEC-053 |
| C-43 Gerador de mocks e EventoOperacional | DEC-038 (+DEC-037) |
| C-44 Replay sem spec/tasks | DEC-041 (spec F11) |
| C-45 Horizonte da Tela 2 | DEC-043 |

## 1.12 Reconciliações da consolidação (2026-11-02)

Regra aplicada: prevalece o capítulo dono do tema (decisões → cap. 1; módulos, caminhos e testes → cap. 2; entidades, IDs da Net3 e fixtures → cap. 3; UI → cap. 4; tarefas e marcos → cap. 5). Acima dessa regra ficam uma DEC Aceita e a resolução recomendada pelo verificador (DEC-019). **Quando o capítulo dono se afastou da resolução recomendada, prevaleceu o capítulo dono, e o afastamento virou desvio declarado** na DEC correspondente e na lista da PND-020: C-08 (DEC-031, item 5), C-22 (DEC-045, item 1) e C-07 (DEC-030, item 7). Não há outro caso.

| Tema | Escolha consolidada | Fonte | Onde foi ajustado |
|---|---|---|---|
| Pilha de banco e agendador | SQLAlchemy 2.1 Core + psycopg 3.3 + Alembic 1.20 (planejamento de `implantacao.md` §3 e resolução recomendada do C-27) + APScheduler 3.11 (único item vindo da DEC-013) | `implantacao.md` §3, C-27, DEC-013 (só o APScheduler), cap. 2 | DEC-027 (provisória, sem precedência de DEC Aceita), DEC-040, nota da DEC-013 |
| Tick do replay | Tarefa `liberacao_replay` registrada pelo agendador a cada 1 s e executada no laço principal do worker; comandos do operador como tarefas `controle_replay` (sem tabela `replay_requests`) | DEC-041/042, `implantacao.md` §5.2 | cap. 2 |
| Encerrar reprodução | Comando `encerrar` → estado terminal `encerrada` (v2 do contrato do replay), distinto de `falhou` | revisão final | DEC-041, DEC-042, DEC-051; caps. 2 e 4 |
| Hash do manifesto | SHA-256 dos bytes LF versionados, calculado em memória (CRLF→LF); sem `-text` nos manifestos já versionados e sem regravar a cópia de trabalho | DEC-041 (revisão final) | caps. 2, 3 e 5 |
| Horizonte da Tela 2 | Série gravada até `limite_amostra` (cursor na execução); comparação nunca além do cursor | caps. 2 e 3 | DEC-043 |
| Arquivo de regras | `implement/config/regras-vN.toml` (um arquivo por versão), lido por `src/config.py` | DEC-019 (formato) + cap. 2 (módulo) | caps. 1, 2 e 3 |
| IDs Net3 | `N-`, `TQ-`, `RSV-`, `T-`, `B-`, `V-` + ID nativo; sensores `S-NNN` | cap. 3 | DEC-030; cap. 4 |
| Bombas e válvulas | Entidades `Bomba` e `Valvula`; `Trecho` = tubulação; tipo de ligação mantido nas séries, no `id_mapping` e em `network_elements` | cap. 3, contra a resolução recomendada do C-08 (desvio declarado) | DEC-031 (item 5), DEC-032; cap. 2; cap. 5 (TCV-02.b) |
| Coordenadas | `Setor.sistema_coordenadas = "ESQUEMA:net3"` | cap. 3 | DEC-028, DEC-029; cap. 4 |
| Origem das leituras do replay | `Leitura.origem = "simulada"`; envelope `Proveniencia` | cap. 3 | DEC-033, DEC-035; cap. 4 |
| Fixtures | Catálogo FX-01..FX-22 do cap. 3 §3.5.2 | cap. 3 | DEC-035, DEC-037, DEC-044, DEC-046, DEC-047; cap. 4 |
| Tipos do contrato v2 | `RelatorioImportacao`, `ConflitoImportacao`, `TransicaoStatus`, `Recomendacao`, `SerieResultado`; `ResultadoSimulacao` por execução; `substitui_id` | cap. 3 | DEC-032, DEC-039, DEC-044, DEC-045, DEC-048; cap. 2 |
| Assinaturas de motor (v2) | `run_simulation(cenario_id, limite_amostra) -> ResultadoSimulacao`; `evaluate_virtual_sensor(localizacao_id, tipo_sensor, cenario_ids, horizonte)`; `compare_scenarios(cenario_ids, horizonte)` | cap. 3 §3.3.17 | DEC-045, DEC-046; cap. 2 |
| Severidade de alertas | Tabela da DEC-042 (+ leitura inválida, detecção experimental, reprodução falhou) | DEC-042 | cap. 3 §3.3.16-B |
| Limiar de comunicação | `> 24 h` (estrito) | DEC-036 | cap. 3 §3.7.4 |
| Validade da avaliação F07 | `data_avaliacao + 30 dias` | DEC-047 | cap. 3 §3.7.5 |
| Severidade da fixture `OCO-2026-001` | `alerta`, com `origem_deteccao = "manual"` (relato) | DEC-042, DEC-044 | cap. 3 |
| Módulos | `src/tasks/{handlers,executor,worker,scheduler}.py`, `src/persistence/{ports,memory}.py` + `postgres/`, `src/services/replay_service.py`, `src/domain/ids.py`, `src/ui/components/{textos,replay_bar,chat_panel}.py`, `implement/migrations/` | cap. 2 | caps. 1, 3, 4 e 5 |
| Gerador de mocks | `implement/tools/gerar_mocks.py` + `tools/mockgen/`; testes em `tests/test_gerador_mocks.py` | cap. 2 (caminho) + cap. 3 (conteúdo) | DEC-038; caps. 3 e 5 |
| `models.py` | Continua módulo; tipos novos em módulos irmãos | DEC-024 + cap. 2 | cap. 3 |
| Pasta de implantação | `deploy/` na raiz | DEC-053 | cap. 2 |
| Evidência local do PostgreSQL | `implement/data/environment/postgres-dev-validation-lucas.json` | caps. 2 e 5 | DEC-026 |
| Spec da reprodução | `docs/specs/F11-reproducao-temporal/` (prefixo de tarefa TNET3) | DEC-041 | cap. 5 |
| WNTR no worker | Processo filho reutilizável com limite de tempo | cap. 2 | DEC-040 |
| Assistente e tarefas | Sem `AnalyticalTask(origem="assistente")` no MVP | DEC-050 | cap. 5 (T09-08) |
| Tipos de commit | `feat`, `fix`, `docs`, `test`, `refactor`, `chore`, `build`, `data`, `style` | caps. 1 e 5 | DEC-020; cap. 5 |
| Tarefas novas | T00-17, T00-18, TOP-15, TNET3-12, TUI-08, TMOCK-05 | cobertura dos caps. 1–4 | cap. 5 |

**Revisão final (2026-11-02).** Ajustes feitos depois da consolidação, a partir da revisão crítica; cada um está no texto da DEC citada:

| Tema | Mudança | DECs e capítulos |
|---|---|---|
| Status | Todo item que toca uma das 28 decisões do PO passou a "Provisória — aguarda ratificação do PO", com a decisão do usuário como origem; "Decisão do usuário" ficou só para o que é local | §1.1; DEC-020, 022, 026, 050, 052, 053 |
| Reversão | Sem a promessa "uma DEC por commit": reversão por commit de correção guiado pelo mapa do §9 do `PROJECT_STATE.md`; grupos do contrato distribuídos pelos passos TCV | DEC-019, DEC-032; caps. 3 e 5 |
| Banco local | `aquagraph_test` e `aquagraph_app_login` no arquivo de senhas dos processos, sem a senha do superusuário; bootstrap em fases (`CREATE DATABASE` fora de transação); RLS nas versões de entidade; orçamento de conexões | DEC-026, DEC-040; cap. 2 |
| Proveniência | Selo "Modelo Net3 — exemplo EPANET"; F10 com classe `sintetico`; selo no banner; quádrupla sem repetir a proveniência | DEC-033, 042, 049, 051; caps. 3 e 4 |
| F10 | Fora da fonte da Tela 1 (sem preparação de evento injetado); ocorrência automática com `atencao`; falso alarme medido nos controles de teste | DEC-035, 042, 049; caps. 4 e 5 |
| F04/F05 | Tarefa `avaliacao_hipoteses`; "Investigar no Simulador" reabre os cenários das hipóteses; candidatos sem score em lista não ordenada | DEC-044, DEC-045; caps. 2, 4 e 5 |
| F07 | Evento de falha pela definição do cap. 3; sem `pickle`/`joblib`; scikit-learn condicionado ao registro da PND-011; nota na Fronteira F07 de `agents/README.md` | DEC-047, DEC-027 |
| Dados | Lacunas recorrentes do S-003; leitura de borda declarada como valor sintético estimado | DEC-035, DEC-037, DEC-038; cap. 3 |
| Vocabulário | "Verificado em demonstração … — não é validação operacional"; M14 = "Verificação integrada" | DEC-023, DEC-019; cap. 5 |
