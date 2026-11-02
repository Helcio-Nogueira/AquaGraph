# AquaGraph — Estado do Projeto

> **Leia este arquivo primeiro.** Ele mostra onde o trabalho parou e qual é o próximo
> passo. É atualizado a cada passo concluído (1 passo = 1 commit), no formato de
> [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.11. Plano completo:
> [PLANO_MESTRE.md](PLANO_MESTRE.md). Regras obrigatórias: [AGENTS.md](AGENTS.md).

---

## 1. Onde estamos agora

| Campo | Valor |
|---|---|
| **Última atualização** | 2026-11-02 |
| **Branch de trabalho** | `feature/mvp-aquagraph` (base `main` @ `0e6d380`) |
| **Marco atual** | M0 — Fundação e governança · passo 12/15 concluído |
| **Passo deste commit** | T00-13 — conformidade entre contrato e modelos (`docs/plano/05-marcos.md` §5.4.1; `docs/plano/03-contrato-dados.md` §3.2, itens 1 e 7, e §3.10, linha "T00-13 (CD-01)": sobre o contrato v1, sem refatorar `models.py`; `docs/decisoes.md` DEC-032, itens 1 e 3; `docs/testing.md` §8): `implement/tests/test_contrato_modelos.py` (só biblioteca padrão; lê `contracts/README.md` §2 como texto — tabelas "Campos", "Enumerações", "Subestruturas" e "Subestrutura: …" das seções 2.1 Setor … 2.13 AvaliaçãoPrioridade — e compara com as 20 dataclasses de `implement/src/domain/models.py` (13 entidades + 7 subestruturas): nome, obrigatoriedade (✅ = sem default; "Condicional" segue a coluna Nulável), nulabilidade (Nulável ✅ = admite `None`) e conjunto de valores dos enums (`Literal`); lê a linha de status de versão por seção do contrato v2 ("v2 aplicada (TCV-xx)" / "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx"; sem linha = v1) e compara cada seção com as dataclasses da versão vigente (`MAPA_POR_VERSAO`); verde no contrato v1 real e acusando cada divergência plantada; 21 testes, 7 com `@rastreia("AGENTS-3.7", "T00-13")`) (`git log --grep T00-13`) |
| **Hash do passo anterior** | `331c752` |
| **Próximo passo exato** | **M0 · passo 13/15 · T01-11** `test(dominio)`: testes das invariantes do modelo, complemento da T01-01 (linha T01-11 de `docs/plano/05-marcos.md` §5.4.8; linha T01-01 de §5.3.2; cap. 2 §2.8, árvore de `tests/`; invariantes das seções 2.2–2.13 de `contracts/README.md`, que `implement/src/domain/models.py` valida na construção). Arquivo: `implement/tests/test_domain_invariants.py` (unittest, só biblioteca padrão e `src.domain.models`; dados de teste sintéticos e rotulados; nomes `test_<funcionalidade>_<cenário>_<resultado>`; sem alterar `models.py` nem o contrato). Critério de pronto: cobertas as invariantes de No (`elevacao_m` × `elevacao_origem`), Trecho (nó montante ≠ jusante; `material` nulo exige `desconhecido`; `estimativa` exige `material_hipotese`), Sensor (exatamente uma localização; unidade compatível com a grandeza), geometria (Point/LineString/Polygon, faixas WGS84, anel fechado), ordem de datas (EventoOperacional, Intervencao, AvaliacaoPrioridade `validade_ate` > `data_avaliacao`; timezone obrigatório), Cenario (referência sem base nem alterações; derivado com base), RecomendacaoSensor (ao menos um cenário; instalação com localização) e as faixas [0,1] (`confianca`, `score`, `ganho_observabilidade`, `score_prioridade`, `propensao_falha_12m`); suíte verde (`test_arquitetura` e `test_contrato_modelos` incluídos). Limitação conhecida a registrar, não a corrigir: `_check_geometry` aceita coordenadas de desenho da Net3 como lon/lat (tratamento na TCV-02) |

---

## 2. Como retomar uma sessão

1. Abrir o repositório e conferir a branch (Git Bash):
   ```bash
   cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph"
   git checkout feature/mvp-aquagraph
   git status
   git log --oneline -5
   ```
2. Ler, nesta ordem: este arquivo → o marco atual em `docs/plano/05-marcos.md` §5.6 →
   o capítulo do tema da tarefa em `docs/plano/` → `AGENTS.md`.
3. Subir o PostgreSQL local, que não inicia sozinho após reiniciar o Windows. Depois,
   conferir o ambiente e rodar a suíte (resultado esperado: todos os testes OK):
   ```bash
   cd implement
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Status
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File tools/postgres_dev.ps1 -Action Start   # se estiver parado
   PYTHONIOENCODING=utf-8 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/verificar_ambiente.py --lock   # "ok": true e saída 0 (DEC-025, item 3)
   /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
   ```
4. Executar o **próximo passo exato** da §1 seguindo o procedimento comum
   (`docs/plano/05-marcos.md` §5.5.3): stage seletivo, `git diff --cached` sem segredos e
   commit no formato de §5.11.3. Ao terminar cada passo, atualizar as §§1, 4, 6, 7, 8 e 9
   deste arquivo **no mesmo commit**.

---

## 3. Ambiente de desenvolvimento verificado

| Item | Valor |
|---|---|
| Sistema | Windows 11, PowerShell 5.1 + Git Bash, 15,8 GB RAM, sem GPU dedicada |
| Python | 3.12.0 no venv **fora do OneDrive**: `C:\Users\lucas\.venvs\aquagraph` (o `python` do PATH é 3.13 e não deve ser usado) |
| Pacotes | wntr 1.5.0, networkx 3.7, numpy 2.5.4, pandas 3.1.0, scipy 1.18.1, matplotlib 3.11.2, six 1.17.0 (exigido pelo WNTR, que não o declara), streamlit 1.66.1 (com pydeck 0.9.3 e altair 6.3.0), pytest 9.2.0 (opcional). Pins das diretas em `implement/requirements.txt` e lock completo em `implement/requirements-lock.txt` (T00-11): o venv de trabalho é o lock mais o pytest e as dependências dele (`iniconfig`, `pluggy`, `Pygments`, `colorama`); `tools/verificar_ambiente.py --lock` → `"ok": true` |
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 87 tests ... OK` (~15–17 s) |
| PostgreSQL | **17.11, instalado em 2026-11-02** via `implement/tools/setup_postgres_dev.ps1`: `127.0.0.1:55432`, banco `aquagraph_dev`, usuário `aquagraph_dev`, só loopback, sem serviço Windows. Binários, dados e credenciais ficam em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, fora do repositório. SHA-256 do ZIP `80379b2c…f82f`, igual ao de `implement/tools/POSTGRES-DEV.md`. Smoke test aprovado. Não sobrescrever `implement/data/environment/postgres-dev-validation.json` (evidência do PO): a evidência desta máquina vai em arquivo separado (TOP-03, M1) |
| Ollama / LLM | Ausente. F09 fica para o M16, e a instalação depende de nova confirmação do usuário |
| Docker | Ausente (não é necessário no escopo local) |
| Material de planejamento | Cópia local, **não versionada**, dos relatórios de leitura e dos experimentos de planejamento: `C:\Users\lucas\.aquagraph\planejamento-2026-11-02\` (ex.: spike do mapa e capturas via CDP). Não é evidência: cada experimento é refeito no repositório pela tarefa correspondente |

Cuidados conhecidos:
- `core.autocrlf=true`: artefatos com SHA-256 em manifesto precisam de regra `-text` no `.gitattributes` (DEC-041: hash LF calculado em memória).
- No PowerShell 5.1, `python -c "..."` perde as aspas. Prefira scripts `.py` ou o Git Bash. Não gere arquivos com `>` no PowerShell 5.1 (sai em UTF-16).
- `validate_net3.py` e `prepare_net3.py` só escrevem num `--output` novo. Em verificações, use um diretório fora do repositório e nunca rode `--acquire` sem necessidade.

---

## 4. Progresso por marco

| Marco | Objetivo | Estado | Passos (feitos/total) | Último commit conhecido | Push (hash) |
|---|---|---|---|---|---|
| M0 | Fundação e governança | 🟡 em andamento | 12/15 | este (T00-13) | — |
| M1 | PostgreSQL local e base fixa Net3 persistida | ⚪ | 0/9 | — | — |
| M2 | Reprodução persistente + primeira fatia de UI | ⚪ | 0/14 | — | — |
| M3 | Contrato v2, topologia e dados demonstrativos | ⚪ | 0/15 | — | — |
| M4 | F01 — modelo digital integrado | ⚪ | 0/14 | — | — |
| M5 | Tela 1 v1 (mapa, F02, faixa completa) | ⚪ | 0/14 | — | — |
| M6 | F03 — inspeção de trecho | ⚪ | 0/9 | — | — |
| M7 | F07 — priorização preventiva | ⚪ | 0/12 | — | — |
| M8 | Motor de simulação Net3/WNTR | ⚪ | 0/11 | — | — |
| M9 | F04 — investigação de ocorrência | ⚪ | 0/8 | — | — |
| M10 | F05 — Tela 2 (cenários) | ⚪ | 0/10 | — | — |
| M11 | F06 — planejamento de sensores | ⚪ | 0/11 | — | — |
| M12 | F08 — registro de campo | ⚪ | 0/10 | — | — |
| M13 | F10 — detecção experimental | ⚪ | 0/11 | — | — |
| M14 | Verificação integrada e roteiro | ⚪ | 0/8 | — | — |
| M15 | Implantação preparada | ⚪ | 0/6 | — | — |
| M16 | F09 opcional e sincronização final | ⚪ | 0/12 | — | — |
| **Total** | | | **12/189** | | |

Legenda: ⚪ não iniciado · 🟡 em andamento · ✅ concluído e verificado · ⛔ bloqueado

### Tarefas do marco atual (M0)

Estados conforme a DEC-020: `Planejada`, `Pronta`, `Em execução`, `Bloqueada`, `Em revisão`, `Concluída`, `Verificada`, `Integrada`.

| Passo | ID | Descrição | Estado | Commit |
|---|---|---|---|---|
| — | T00-01 | `CLAUDE.md` + `PROJECT_STATE.md` (retomada entre sessões) | Concluída | `078a34e` |
| 1 | T00-02 | Plano mestre e capítulos em `docs/plano/` | Concluída | `760bd39` |
| 2 | T00-03 | DECs de governança e fundação em `docs/decisoes.md` | Concluída | `cf6a56d` |
| 3 | T00-04 | DECs de dados, domínio e replay; PNDs novas | Concluída | `1f7101a` |
| 4 | T00-05 | DECs de features, UI e escopo; cap. 1 reduzido às tabelas | Concluída | `54d89ad` |
| 5 | T00-06 | Renumeração de CA/RF, matriz e índice de specs | Concluída | `db83ecb` |
| 6 | T00-07 | Auditoria, pendências e coordenação sincronizadas | Concluída | `6a958f1` |
| 7 | T00-09 | Raiz do código e propriedade (AGENTS.md §4-A, agents/README, specs/README) | Concluída | `0c04895` |
| 8 | T00-10 | `testing.md`, `development.md`, ADR marcado "não usado" | Concluída | `d52f581` |
| 9 | T00-11 | `requirements.txt` + lock, `.gitattributes`, `verificar_ambiente.py` | Concluída | `7a694d0` |
| 10 | T00-17 | `src/config.py`, `config/regras-v1.toml`, `.env.example` | Concluída | `9a2f711` |
| 11 | T00-12 | Teste de arquitetura (`test_arquitetura.py`, `apoio.py` com `rastreia`) | Concluída | `331c752` |
| 12 | T00-13 | Conformidade contrato ↔ modelos (`test_contrato_modelos.py`) | Concluída | este — `git log --grep T00-13` |
| 13 | T01-11 | Invariantes do modelo | Pronta | — |
| 14 | T00-14 | Relatório de aceite (`matriz_ca.py`, `config/marcos.toml`) | Planejada | — |
| 15 | — | Fechamento do M0 + 1º push (`git push -u origin feature/mvp-aquagraph`) | Planejada | — |

---

## 5. Decisões do usuário (2026-11-02)

1. As decisões reservadas ao PO (Helcio Nogueira) são adotadas como **provisórias**, com
   status "Provisória — aguarda ratificação do PO", e implementadas de forma fácil de
   reverter (DEC-019).
2. PostgreSQL 17 dev autorizado nesta máquina (DEC-026), já instalado.
3. F09 (assistente com Ollama + Nemotron 3 Nano 4B) fica para o fim; o núcleo funciona sem
   ele. A instalação do Ollama depende de nova confirmação (DEC-050).
4. Commits atômicos na branch `feature/mvp-aquagraph`; push ao fim de cada marco
   verificado; nada na `main`. Deploy em VPS **não** autorizado: só preparar artefatos (DEC-020, DEC-053).
5. Visual agradável, limpo, sem informação desnecessária e funcional. A imagem
   `docs/design/frontend-reference.png` é só inspiração (DEC-052).

---

## 6. Bloqueios e pendências abertas

| ID | Bloqueio ou pendência | Impacto | Ação | Condição de retomada |
|---|---|---|---|---|
| PND-020 | DEC-019..DEC-053 aguardam ratificação do PO (pendência aberta em `docs/pendencias.md` na T00-04, com a lista à parte de desvios) | Uma decisão rejeitada exige um commit de correção guiado pela §9 | Seguir com as provisórias; registrar commits na §9 | Ratificação ou rejeição do PO |
| Desvio C-08 (DEC-031) | Entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (resolução recomendada) e nenhuma válvula experimental | Reversão **cara** depois da TCV-02.b (M3) | Pedir ao PO a confirmação desse ponto antes da TCV-02.b | Confirmação do PO ou volta para `tipo_ligacao` antes do M3 |
| Desvios C-22 (DEC-045) e C-07 (DEC-030) | "Pendente de execução" derivado; vínculo narrativo no catálogo de fixtures | Reversão barata | Informar o PO | Ratificação |
| R12 | Permissão de push em `origin` ainda não testada | Fechamento dos marcos | Testar no fechamento do M0; nunca `--force` | Push aceito |
| PND-012/013/014 | VPS, domínio, backups externos e Tailscale | M15 só prepara artefatos | Nada a executar sem autorização | Autorização do PO/usuário |
| DEC-050 | Instalação do Ollama/Nemotron (F09) | M16 | Perguntar ao usuário ao chegar no M16 | Confirmação do usuário |

---

## 7. Histórico de sessões

| Data | Sessão | O que foi feito | Commits |
|---|---|---|---|
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real; raiz do código `implement/` e propriedade de pastas aplicadas (AGENTS.md §4-A, agents/README, specs/README e tasks.md); estratégia real de testes e desenvolvimento documentada (`docs/testing.md`, `docs/development.md`) e pasta de ADR marcada "não usado"; dependências fixadas (`requirements.txt` + lock gerado por `gerar_lock.py`), `.gitattributes` e `verificar_ambiente.py`, com instalação comprovada num venv descartável em `%TEMP%` só a partir do lock; configuração e regras versionadas (`regras-v1.toml` do cap. 1 §1.5, `src/config.py`, `.env.example`, `implement/README.md` e `config/README.md`); teste de arquitetura por `ast` (`test_arquitetura.py`, verde no `src` real e falhando numa amostra negativa) e decorador `rastreia` (`tests/apoio.py`); conformidade contrato v1 ↔ `models.py` (`test_contrato_modelos.py`, verde no contrato real e acusando cada divergência plantada) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, `6a958f1`, `0c04895`, `d52f581`, `7a694d0`, `9a2f711`, `331c752`, T00-13 |

---

## 8. Último relatório de entrega

Passo: M0 · 12/15 · tarefa T00-13 · commit: este (`git log --grep T00-13`) · passo anterior: `331c752` · 2026-11-02
Tarefa(s): T00-13 · Papel exercido: Validação (linha T00-13 de `docs/plano/05-marcos.md` §5.4.1) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-13 — conformidade entre contrato e modelos (`docs/plano/03-contrato-dados.md` §3.2, itens 1 e 7, e §3.10, linha "T00-13 (CD-01)": sobre o contrato v1, sem refatorar `models.py` em pacote; `docs/decisoes.md` DEC-032, itens 1 e 3; `docs/testing.md` §8). `implement/tests/test_contrato_modelos.py` (só biblioteca padrão, `tests/apoio.py` e `src.domain.models`) lê `contracts/README.md` §2 como texto: em cada seção 2.1 Setor … 2.13 AvaliaçãoPrioridade, a tabela "Campos", a tabela "Enumerações" (só as de cabeçalho `Campo | Valores Permitidos`; a tabela "Significado de incerteza cadastral" da 2.13 é ignorada) e as subestruturas ("Subestruturas", com rótulos `**Nome:**`, e "Subestrutura: Nome"), inclusive os enums em linha (`enum (…)`). Compara cada tabela com a dataclass mapeada em `MAPA_POR_VERSAO` (13 entidades + 7 subestruturas): **nome** (conjunto de campos igual); **obrigatoriedade** (✅ = sem default; ❌ = com default; "Condicional" segue a coluna Nulável: ❌ = sem default, ✅ = com default); **nulabilidade** (Nulável ✅ = a anotação admite `None` ou é `Any`; Nulável ❌ = não admite; nas subestruturas, que não têm a coluna, só quando o tipo declara `null`, ex.: `float/string/null`); **enums** (conjunto de valores igual ao do `Literal`; `Literal` sem enum no contrato, ou o contrário, é divergência). Também exige que toda dataclass de `models.py` esteja mapeada a uma tabela, e o contrário. **Status de versão por seção** (DEC-032, item 1): o leitor procura, no texto da seção antes do primeiro "####", "v2 aplicada (TCV-xx)" ou "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx". Sem a linha, a seção é do contrato v1 atual; duas linhas são erro; uma seção "v2 aplicada" sem mapeamento v2 no teste é divergência, que pede contrato, `models.py` e mapa no mesmo commit (AGENTS.md §3, regra 7). Cada divergência sai como `<seção> <tabela> × <dataclass>: campo <nome>: <motivo>`. São 21 testes em duas classes: `ContratoModelosConformidadeTests` (5: conformidade v1; cobertura das 20 dataclasses; linha de base do leitor — 13 seções, 7 subestruturas, 177 campos, 27 enums, 3 condicionais; todas as seções v1 sem linha de status; leitura dos enums) e `ContratoModelosDivergenciaPlantadaTests` (16: divergências plantadas em memória no texto real do contrato ou numa dataclass sintética, status de versão e guarda de dependências). Sete testes levam `@rastreia("AGENTS-3.7", "T00-13")`, como sugere o cap. 2 §2.3.2 (regra 7 → `test_contrato_modelos`).
2. **Arquivos alterados:** `implement/tests/test_contrato_modelos.py` (novo), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1) | Resultado observado | Evidência |
   |---|---|---|
   | Campos e enums das tabelas de `contracts/README.md` §2 iguais aos das dataclasses | Zero divergências nas 13 seções e 7 subestruturas do contrato v1 real (177 campos, 27 enums); as 20 dataclasses de `models.py` mapeadas, nenhuma sobrando | `test_contrato_v1_campos_obrigatoriedade_nulabilidade_e_enums_iguais_as_dataclasses`, `test_contrato_toda_dataclass_do_modelo_tem_tabela_no_contrato` e `test_contrato_leitor_encontra_secoes_subestruturas_campos_e_enums_da_v1` passaram |
   | Falha numa divergência plantada (lado do contrato) | Cada alteração em memória do texto real acusa exatamente a divergência esperada: valor de enum removido (`Sensor.status_comunicacao`) e acrescentado num enum em linha (`Evidencia.tipo`); ✅→❌ em `Setor.nome`; Nulável ✅→❌ em `Trecho.material`; Condicional com Nulável trocado (`No.elevacao_origem`); campo renomeado (`RecomendacaoSensor.grandeza`) e campo novo (`Leitura.serie_id`); enum que virou string (`EventoOperacional.severidade`); subestrutura nova sem dataclass; seção removida | 9 testes `test_divergencia_…` sobre o texto do contrato passaram, comparando a lista completa de mensagens |
   | Falha numa divergência plantada (lado do modelo) | Dataclass sintética divergente da tabela real da 2.1 acusada campo a campo (campo extra, default indevido, `None` não admitido, `Literal` sem enum); dataclass mapeada ausente no módulo acusada; numa **cópia** de `models.py` em `%TEMP%`, sem `"desativado"` e com `virtual: bool = False`, as duas divergências são acusadas, e o `models.py` real continua com zero | `test_divergencia_em_dataclass_sintetica_acusada` e `test_divergencia_dataclass_ausente_no_modulo_acusada` passaram; script fora do repositório (`plantar_models.py`, no scratchpad da sessão) → `real: []`; `plantado: 2.4 Sensor × Sensor: campo status_comunicacao: valores do enum divergem (só no contrato: ['desativado']; só na dataclass: [])`; `plantado: 2.4 Sensor × Sensor: campo virtual: Obrigatório ✅ exige sem default` |
   | Preparado para o status de versão por seção (DEC-032, item 1) | "v2 aplicada (TCV-02.a)" sem mapa v2 → divergência; com mapa v2 sintético → compara com a dataclass v2; "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-08" → compara com v1; duas linhas → `ValueError`; contrato real sem linha → todas as seções v1 | 4 testes `test_status_…` e `test_contrato_v1_atual_sem_linha_de_status_todas_as_secoes_v1` passaram |
   | Sem dependência nova | Só biblioteca padrão, `apoio` e `src`; `verificar_ambiente.py` verde | `test_guarda_sem_dependencia_nova_so_biblioteca_padrao` passou; `-B tools/verificar_ambiente.py --lock` → `"ok": true`, saída 0 |
   | Suíte verde, com `test_arquitetura` incluído | 108 testes, 0 pulados | `Ran 108 tests in 30.622s` / `OK` |
   | Escopo (§5.10.2, item 1) | Só o arquivo da linha T00-13 e o `PROJECT_STATE.md`; contrato e `models.py` intocados | `git status --short` |
   | Bytes do arquivo novo | UTF-8 sem BOM, sem CR | `head -c 3 \| od` → `22 22 22`; contagem de CR → 0 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv de trabalho) | passou | `Ran 108 tests in 30.622s` / `OK` (87 existentes + 21 novos; 0 pulados) |
   | `-B -m unittest discover -s tests -p "test_contrato_modelos.py" -v` | passou | `Ran 21 tests in 0.171s` / `OK` |
   | `plantar_models.py` (cópia de `models.py` com divergência plantada, fora do repositório; só evidência) | acusou, como esperado | 2 divergências na cópia; 0 no `models.py` real |
   | `-B tools/verificar_ambiente.py --lock` | passou | `"ok": true`, saída 0 |

   Verificações não executadas: o caminho "v2 aplicada" só foi exercido com texto e dataclass sintéticos, porque o contrato real ainda não tem linha de status nem seção v2 (passa a ser exercido na TCV-02.a).
5. **Limitações e pendências:**
   - Interpretações mínimas do plano, documentadas no próprio teste: (a) "Condicional" não tem forma própria numa dataclass, então vale a coluna Nulável (❌ = sem default, como `No.elevacao_origem`; ✅ = com default, como `Sensor.localizacao_no_id`), e a condição em si é invariante (T01-11); (b) as tabelas de subestrutura não têm a coluna Nulável, por isso só se compara a nulabilidade quando o tipo declara `null`; (c) a linha de status de versão é procurada só no texto da seção antes do primeiro "####". O formato exato da linha só será fixado na TCV-02.a: se divergir das duas frases da DEC-032, o leitor e o teste mudam no mesmo commit.
   - O teste não compara o tipo base de cada campo (ex.: `float` × `integer`, `list[Evidencia]`), as unidades nem os valores default; o plano pede nome, obrigatoriedade, nulabilidade e enums.
   - A linha de base do leitor (177 campos, 27 enums, 3 condicionais, 7 subestruturas) é do contrato v1 e muda em cada passo TCV, junto com `MAPA_POR_VERSAO`.
   - `docs/testing.md` (§4, linha "Contrato": "Planejado [T00-13, T00-18]"; §8: "[T00-13]") e `docs/development.md` (§5.3, nota sobre as guardas: "`test_contrato_modelos` na T00-13") ainda tratam o teste como futuro. A sincronização fica para a próxima revisão documental, fora da lista de arquivos deste passo.
6. **Mudanças de contrato ou decisões necessárias:** nenhuma mudança de contrato (`contracts/README.md` e `implement/src/domain/models.py` intocados). O teste implementa a DEC-032, itens 1 (status de versão por seção) e 3 (teste de conformidade), provisória e aguardando ratificação do PO (PND-020).
   Impacto em migrações: nenhum.

---

## 9. Decisões provisórias e mapa de reversão

O texto integral de cada DEC está só em `docs/decisoes.md` §2 (copiado do cap. 1 nas
tarefas T00-03, T00-04 e T00-05); `docs/plano/01-decisoes.md` guarda só as tabelas §1.4–§1.12. Esta tabela é o **mapa de reversão** (DEC-019): sempre que
um passo implementar uma decisão, registre aqui o ID da tarefa, o commit e os arquivos.

| DEC | Chave | Status | Desvio da resolução recomendada? | Commits (tarefa → hash) | Arquivos e módulos que a implementam |
|---|---|---|---|---|---|
| DEC-019 | politica-provisorias | Decisão do usuário/colaborador (decisão 1) | Não | T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-10 → `d52f581` (descrição); T00-17 → `9a2f711` (item 3a) | `docs/decisoes.md` (§1: dois status novos; DEC-019); `docs/pendencias.md` (PND-020 aberta, com a lista à parte de desvios C-08, C-22 e C-07); `docs/development.md` §6 (decisões provisórias e mapa de reversão no `PROJECT_STATE.md` §9) (T00-10); item 3a: `implement/config/regras-v1.toml` (parâmetros provisórios do cap. 1 §1.5, cada seção comentada com a sua DEC; `[meta] versao_regras`), `implement/config/README.md` (semântica e versionamento: versão usada não se edita, `regras-vN.toml` novo), `implement/src/config.py` (`carregar_regras` com `tomllib`, `ESQUEMA_REGRAS`, `versao_regras` igual ao nome do arquivo) e `implement/tests/test_config.py` (T00-17) |
| DEC-020 | papeis-branch-push | Misto, por item: itens 3 e 4, Decisão do usuário/colaborador (decisões 4 e 7); itens 1, 2 e 5–7, Provisória — aguarda ratificação do PO (PO nº 1), adotados pelas decisões 4 e 7 do usuário | Não | T00-01 → `078a34e`; T00-03 → `cf6a56d`; T00-07 → `6a958f1`; T00-09 → `0c04895`; T00-10 → `d52f581` (descrição do processo) | `CLAUDE.md`, `docs/decisoes.md`; `docs/coordenacao-agentes.md` (cabeçalho; §4 e §11: nota "suspenso nesta execução — DEC-020", branch única `feature/mvp-aquagraph`; §6 sem estado próprio; §8: estados `Concluída` e `Verificada`; §12: commits pelo executor único) (T00-07); `AGENTS.md` §4 (nota: IDs `TASK-012`/`US-003`/`REQ-001` ilustrativos, item 6) e `agents/README.md` (nota de IDs no Papel 1, item 6; caminhos `implement/src/**` e `implement/tests/**`, nota de caminhos e tabela "Complemento da propriedade" copiada do item 7, com nota do executor único, item 1) (T00-09); `docs/development.md` §5 (um passo = uma tarefa = um commit) e §7 (branch `feature/mvp-aquagraph`, commit atômico com o ID, push só no fim do marco, formato da mensagem da §5.11.3) (T00-10) |
| DEC-021 | registro-decisoes-canonico | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d`; T00-05 → `54d89ad`; T00-10 → `d52f581` (itens 2 e 3) | `docs/decisoes.md` (registro único; notas "Atualização (2026-11-02)" nas DECs antigas; série DEC-019..DEC-053 completa na T00-05); item 2: `docs/architecture/decisions/README.md` (aviso "Não usado — registro canônico em `docs/decisoes.md` (DEC-021)"; texto anterior mantido como histórico; `0000-template.md` intacto); item 3: `docs/testing.md` e `docs/development.md` reescritos em pt-BR com o processo real; `docs/development.md` §6 (registro único e formato do item 4) (T00-10) |
| DEC-022 | arquivo-estado | Misto, por item: cadência (item 2), Decisão do usuário/colaborador (decisão 7); itens 1–6, Provisória — aguarda ratificação do PO (PO nº 28), adotados pela decisão 7 do usuário | Não | T00-01 → `078a34e`; T00-02 → `760bd39`; T00-03 → `cf6a56d`; T00-04 → `1f7101a`; T00-05 → `54d89ad`; T00-06 → `db83ecb`; T00-07 → `6a958f1`; T00-09 → `0c04895` | `PROJECT_STATE.md`, `CLAUDE.md`, `PLANO_MESTRE.md`, `docs/plano/`, `docs/decisoes.md`; `docs/pendencias.md` (PND-010/PND-016: artefatos versionados); `docs/plano/01-decisoes.md` reduzido às §1.4–§1.12 (texto das DECs só em `docs/decisoes.md`) e descrição do cap. 1 no `PLANO_MESTRE.md` (T00-05); `docs/plano/05-marcos.md` l. 503 (critério de saída do M0 reescrito para não encontrar a si mesmo, T00-06); itens 5 e 6, sincronização documental (T00-07): `docs/auditoria.md` (§7 "Sincronização do estado em 2026-11-02" e notas "Atualizado em 2026-11-02" nas §§1–6, só com acréscimos), `docs/pendencias.md` (notas nas PND-010/016 e PND-017, citação do antigo cap. 1 §1.3 → `docs/decisoes.md` §2, seção "sincronização do estado (T00-07)"), `docs/coordenacao-agentes.md` (§1 notas e classificação, §3 Papel 4, §6 apontando para o `PROJECT_STATE.md`, §9 e §10 notas); item 5, `AGENTS.md` (T00-09): segundo "## 4." renomeado "## 4-A. Stack Verificada" sem renumerar §5 e §6, com nota de numeração |
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → `6a958f1` (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração); T00-10 → `d52f581` (descrição) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma); `docs/testing.md` §1 (rótulo "Verificado em demonstração … não é validação operacional") e §7 (numeração dos alvos de `@rastreia` e matriz prevista CA-001…CA-022, CA-037…CA-054) (T00-10) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-09 → `0c04895` (aplicação); T00-10 → `d52f581` (descrição); T00-12 → `331c752` (item 2: guarda executável) | `docs/decisoes.md` (DEC-024; nota na DEC-005); `AGENTS.md` §4-A (nota "Raiz do código"; Frontend "Web App Python em `implement/src/ui/`") e §5 (`implement/requirements.txt`); `agents/README.md` (caminhos `implement/src/**`/`implement/tests/**`; `src/domain/models/**` → `implement/src/domain/**`; `src/components/**` → `implement/src/ui/components/**`); `docs/specs/README.md` §1 e §3 (caminhos relativos a `implement/`); nota de topo "Caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md` (T00-09); `docs/development.md` §3 (raiz `implement/`, imports `from src.`, sem `__init__.py`, comandos a partir de `implement/`) e `docs/testing.md` §2 (T00-10); item 2: `implement/tests/test_arquitetura.py` (`violacoes_init_py`: nenhum `__init__.py` em `src/`; `violacoes_imports_relativos`; imports internos só como `src.<camada>`, e módulo fora das camadas acusado) (T00-12) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (documentação do setup); T00-11 → `7a694d0` (item 3: `verificar_ambiente.py`) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002); `docs/development.md` §2.1 (venv fora do OneDrive, Python 3.12.x, nunca o `python` do PATH, `-B`, cuidados do Git Bash e do PowerShell 5.1, `verificar_ambiente.py` [T00-11]) e `docs/testing.md` §2 (T00-10); item 3: `implement/tools/verificar_ambiente.py` (Python 3.12, pins de `requirements.txt` e, com `--lock`, do lock × `importlib.metadata.version`, `import wntr`/`streamlit` e dos pacotes de banco/agendador/sklearn quando fixados, `src`/`tests` concorrentes no site-packages, JSON e saída 1 se divergir; PostgreSQL e migrações declarados "não verificados" até o M1) e `implement/tests/test_verificar_ambiente.py`; §2 deste arquivo (comando no início da sessão) (T00-11) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (item 3 e regras de teste do item 4, documentados); T00-17 → `9a2f711` (itens 4 e 6: configuração) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018); `docs/testing.md` §6 (banco `aquagraph_test`, `CasoPostgres`, pulo com motivo explícito, falha com `AQUAGRAPH_EXIGIR_PG=1`, testes nunca ligam o servidor, `pgpass-processos.conf`, `NullPool`) e `docs/development.md` §2.3 (controle explícito, segredos fora do Git, evidência separada) (T00-10); `implement/.env.example` (`AQUAGRAPH_DB_*`, `PGPASSFILE` → `pgpass-processos.conf`, pools 2/2) e `implement/src/config.py` (`ConfiguracaoBanco`; sem senha no código; no perfil `dev`, `pgpass-processos.conf` padrão ao lado do `runtime.json`, nunca o `pgpass.conf` do superusuário; `sem_pool` no perfil `teste`) (T00-17) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011); T00-09 → `0c04895` (AGENTS.md); T00-10 → `d52f581` (item 4 e política, documentados); T00-11 → `7a694d0` (item 7 e 1º commit de ambiente da tabela de pacotes; AGENTS.md §4-A); T00-12 → `331c752` (itens 2–4: guarda executável) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente); `AGENTS.md` §4-A (subtabela "Planejadas (DEC-027, provisória)": cada pacote só passa a "Verificada" no commit que o instala e testa) e §5 (pins em `implement/requirements.txt`) (T00-09); `docs/testing.md` §2 (`unittest` como executor; pytest opcional, fora de `requirements.txt`, nenhum teste importa `pytest`; `AppTest` sem dependência nova) e `docs/development.md` §2.2 (critério do mínimo necessário, pins, lock por `gerar_lock.py`) (T00-10); `implement/requirements.txt` (9 diretas do 1º commit de ambiente: `wntr`, `numpy`, `pandas`, `scipy`, `networkx`, `matplotlib`, `six`, `python-dateutil`, `streamlit`; sem pytest), `implement/requirements-lock.txt` (44 pins), `implement/tools/gerar_lock.py`, `implement/.gitattributes` (`requirements*.txt text eol=lf`), `implement/tests/test_verificar_ambiente.py` (BOM, NUL e CR rejeitados; pins × lock) e `AGENTS.md` §4-A (`six`, `python-dateutil` e `streamlit` passam de "Planejadas" para "Verificada") (T00-11); itens 2–4: `implement/tests/test_arquitetura.py` (`TERCEIROS_PERMITIDOS`: `sqlalchemy`/`psycopg` só nas implementações de persistência, `apscheduler` só em `tasks/scheduler.py`, `sklearn` só em `analysis/`; o próprio teste e `implement/tests/apoio.py` só com a biblioteca padrão e `unittest`) (T00-12) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → `db83ecb` (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-10 → `d52f581` (documentação do teste de conformidade); T00-13 → este (item 1: status de versão por seção; item 3: teste de conformidade) | `docs/decisoes.md` (DEC-032); `docs/testing.md` §8 (`test_contrato_modelos`: tabelas de `contracts/README.md` §2 × dataclasses; status de versão por seção) (T00-10); itens 1 e 3: `implement/tests/test_contrato_modelos.py` (`ler_contrato` lê as tabelas de §2 e a linha de status de versão por seção; `divergencias_do_contrato` compara nome, obrigatoriedade, nulabilidade e enums com as dataclasses de `implement/src/domain/models.py` da versão vigente, por `MAPA_POR_VERSAO`; contrato v1 sem linha de status = v1; "v2 aplicada" sem mapa v2 é divergência) (T00-13) |
| DEC-033 | taxonomia-proveniencia | Provisória — aguarda ratificação do PO (PO nº 8), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-033) |
| DEC-034 | pressoes-negativas | Provisória — aguarda ratificação do PO (PO nº 11), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-034); `implement/config/regras-v1.toml` `[validacao_fisica]` (T00-17) |
| DEC-035 | fonte-leituras-tela1 | Provisória — aguarda ratificação do PO (PO nº 9), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (fuso de exibição) | `docs/decisoes.md` (DEC-035); `implement/.env.example` (`AQUAGRAPH_FUSO_EXIBICAO=UTC`) e `implement/src/config.py` (`Configuracao.fuso_exibicao`, validado com `zoneinfo`) (T00-17) |
| DEC-036 | limiares-atualidade | Provisória — aguarda ratificação do PO (PO nº 10), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-036); `docs/pendencias.md` (PND-005 resolvida provisoriamente); `implement/config/regras-v1.toml` `[atualidade]` (2 h / 24 h em tempo simulado) (T00-17) |
| DEC-037 | fixtures-catalogo | Provisória — aguarda ratificação do PO (PO nº 5, parte fixtures), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-037); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-038 | gerador-mocks | Provisória — aguarda ratificação do PO (PO nº 26), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-038); `docs/pendencias.md` (PND-019 resolvida provisoriamente quanto aos parâmetros) |
| DEC-039 | sem-vinculo | Provisória — aguarda ratificação do PO (PO nº 24), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-039) |
| DEC-040 | persistencia-postgres | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro) | `docs/decisoes.md` (DEC-040; DEC-006 anotada como substituída) |
| DEC-041 | replay-persistente | Provisória — aguarda ratificação do PO, adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-041); `docs/pendencias.md` (PND-017) |
| DEC-042 | controle-replay | Provisória — aguarda ratificação do PO (PO nº 23), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-042); `implement/config/regras-v1.toml` `[severidade]` (vocabulário `informativo < atencao < alerta < critico` validado em `src/config.py`) (T00-17) |
| DEC-043 | horizonte-tela2 | Provisória — aguarda ratificação do PO (PO nº 27), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-17 → `9a2f711` (parâmetro) | `docs/decisoes.md` (DEC-043); `implement/config/regras-v1.toml` `[tela2] horizonte = "cursor"` (T00-17) |
| DEC-044 | f04-investigacao | Provisória — aguarda ratificação do PO (PO nº 14), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-044); `implement/config/regras-v1.toml` `[discriminacao]` (T00-17) |
| DEC-045 | f05-cenarios | Provisória — aguarda ratificação do PO (PO nº 15), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-22: "pendente de execução" derivado em `VisaoCenario`) | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-045, item 1: desvio C-22); `docs/pendencias.md` (PND-020, lista de desvios); `implement/config/regras-v1.toml` `[simulacao]` (T00-17) |
| DEC-046 | f06-sensores | Provisória — aguarda ratificação do PO (PO nº 16), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-046); `implement/config/regras-v1.toml` `[discriminacao]` e `[f06]` (T00-17) |
| DEC-047 | f07-modelo | Provisória — aguarda ratificação do PO (PO nº 12), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro; nota na Fronteira F07); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-047); `docs/pendencias.md` (PND-011 atualizada; PND-022 aberta); `agents/README.md` (Fronteira F07: nota "Provisoriamente (DEC-047) …"); `implement/config/regras-v1.toml` `[f07]` (datas lidas como `datetime` com fuso) (T00-17) |
| DEC-048 | f08-estados | Provisória — aguarda ratificação do PO (PO nº 13), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetro) | `docs/decisoes.md` (DEC-048); `implement/config/regras-v1.toml` `[f08]` (T00-17) |
| DEC-049 | f10-escopo | Provisória — aguarda ratificação do PO (PO nº 18), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-17 → `9a2f711` (parâmetros) | `docs/decisoes.md` (DEC-049); `implement/config/regras-v1.toml` `[f10]` (`habilitado = false`) (T00-17) |
| DEC-050 | f09-escopo | Misto, por item: item 2 (instalar o Ollama só com nova confirmação), Decisão do usuário/colaborador (decisão 3); item 1, Provisória — aguarda ratificação do PO (PO nº 17), adotado pela decisão 3 do usuário; itens 3–8, Provisória — aguarda ratificação do PO (PO nº 17), adotados pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro); T00-09 → `0c04895` (AGENTS.md); T00-17 → `9a2f711` (item 3: interruptor único e endpoint) | `docs/decisoes.md` (DEC-050); `AGENTS.md` §4-A (linha do Ollama: não instalado; F09 opcional e por último; instalação só com nova confirmação) (T00-09); item 3: `implement/config/regras-v1.toml` `[f09]` (`habilitado = false`), `implement/.env.example` (`AQUAGRAPH_ASSISTENTE_HABILITADO=0`, `AQUAGRAPH_OLLAMA_*`; token nunca no arquivo) e `implement/src/config.py` (`ConfiguracaoAssistente`: `AQUAGRAPH_ASSISTENTE_HABILITADO` e `AQUAGRAPH_OLLAMA_*` sobrepõem `[f09]`; `AQUAGRAPH_OLLAMA_TOKEN` só do ambiente e fora do `repr`) (T00-17) |
| DEC-051 | textos-ui | Provisória — aguarda ratificação do PO (PO nº 21; resolve também o C-29), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-051) |
| DEC-052 | referencia-visual | Provisória — aguarda ratificação do PO (PO nº 22), adotada pela decisão 5 do usuário | Não | T00-05 → `54d89ad` (registro) | `docs/decisoes.md` (DEC-052) |
| DEC-053 | escopo-final-implantacao | Provisória — aguarda ratificação do PO (PO nº 25) em todos os itens (1–4), adotados pelas decisões 4 e 6 do usuário; o item 4 restringe e vale de qualquer forma (AGENTS.md §2.12) | Não | T00-04 → `1f7101a` (PNDs); T00-05 → `54d89ad` (registro); T00-07 → `6a958f1` (coordenação) | `docs/decisoes.md` (DEC-053); `docs/pendencias.md` (PND-012/013/014: artefatos preparados sem execução); `docs/coordenacao-agentes.md` (§1 e §6: "infraestrutura local" separada de "implantação externa"; só a VPS fica bloqueada) |
