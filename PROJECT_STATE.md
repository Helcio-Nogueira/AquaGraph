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
| **Marco atual** | M0 — Fundação e governança · passo 14/15 concluído |
| **Passo deste commit** | T00-14 — relatório de aceite rastreável, RNF-005 (`docs/plano/05-marcos.md` §5.4.1, linha T00-14; cap. 2 §2.8.3; `docs/testing.md` §7.2; tabela 5.5.1): `implement/tools/matriz_ca.py` lê por `ast` os `@rastreia` de `implement/tests/` (alvos `CA-`, `RNF-` e `AGENTS-3.x`; catálogo de alvos existentes lido de `docs/validacao.md`, `docs/requirements.md` e `AGENTS.md` §3), executa num processo filho só os testes anotados e gera a matriz alvo → testes → resultado (`reports/matriz-ca.md` sem `--marco`, `reports/aceite/<marco>.md` com `--marco`, ou `--saida`); `implement/config/marcos.toml` espelha a tabela 5.5.1 (M0 sem CA de saída; M14 herda as saídas de M1–M13; M15 com CA-047…CA-054 documentais e só o CA-050 exigido); `implement/tests/test_matriz_ca.py` (25 testes) cobre os dois modos com testes sintéticos fora do repositório e roda a linha de base real do M0 (saída 0); 7 mutantes da ferramenta detectados (`git log --grep T00-14`) |
| **Hash do passo anterior** | `936813f` |
| **Próximo passo exato** | **M0 · passo 15/15 · Fechamento do M0** (`docs/plano/05-marcos.md` §5.6, M0: passo 15, critérios de saída e demonstração; procedimento de fechamento em §5.5.3; relatório de marco em §5.11.4; R12 e CT-07 em §5.8/§5.9). Ações: (1) suíte completa a partir de `implement/` (no M0 ainda sem `AQUAGRAPH_EXIGIR_PG=1`, que vale a partir do M1) e `PY -B tools/matriz_ca.py --marco M0 --saida reports/aceite/M0.md` → saída 0, gerando `implement/reports/aceite/M0.md`; (2) demonstração: `PY -B tools/verificar_ambiente.py`, instalação num venv descartável em `%TEMP%` com `pip install -r requirements-lock.txt`, `import wntr` e a suíte; (3) critérios de saída: suíte verde com `test_verificar_ambiente`, `test_config`, `test_arquitetura`, `test_contrato_modelos`, `test_domain_invariants` e `test_matriz_ca`; `git grep -n "CA-001 a CA-01[8]"` vazio; cada CA com um único significado; §9 deste arquivo completa; (4) `implement/reports/marcos/M0.md` com as 6 seções de §5.11.4 (cópia do relatório de aceite e evidências da demonstração); (5) M0 marcado como concluído aqui (tarefas `Verificada`) e commit no formato de §5.11.3; (6) `git fetch origin`, `git log --oneline HEAD..origin/main` (registrar divergência) e `git push -u origin feature/mvp-aquagraph` — a permissão de push é verificada aqui (R12; se recusado, CT-07: manter os commits locais, registrar e pedir permissão; nunca `--force`). O hash do push e o estado `Integrada` vão para o primeiro passo do M1 |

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
| Testes | unittest, a partir de `implement/`: `-B -m unittest discover -s tests -v` → `Ran 194 tests ... OK` (~20–31 s) |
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
| M0 | Fundação e governança | 🟡 em andamento | 14/15 | este (T00-14) | — |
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
| **Total** | | | **14/189** | | |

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
| 12 | T00-13 | Conformidade contrato ↔ modelos (`test_contrato_modelos.py`) | Concluída | `25aebb1` |
| 13 | T01-11 | Invariantes do modelo (`test_domain_invariants.py`) | Concluída | `936813f` |
| 14 | T00-14 | Relatório de aceite (`matriz_ca.py`, `config/marcos.toml`, `test_matriz_ca.py`) | Concluída | este — `git log --grep T00-14` |
| 15 | — | Fechamento do M0 + 1º push (`git push -u origin feature/mvp-aquagraph`) | Pronta | — |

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
| 2026-11-02 | 1 | Clone; branch `feature/mvp-aquagraph`; leitura integral do repositório (10 agentes); venv Python 3.12 e 22 testes verificados; decisões do usuário registradas; PostgreSQL 17.11 dev instalado; plano mestre elaborado (linha de base em 5 capítulos, revisão adversarial) e versionado; DECs de governança e fundação registradas; DECs de dados, domínio e replay registradas e PNDs atualizadas (PND-020/021/022 abertas); DECs de features, UI e escopo registradas e cap. 1 reduzido às tabelas; renumeração de CA e RF da DEC-023 aplicada (validação, requisitos, implantação §9 e índice de specs); auditoria, pendências e coordenação sincronizadas com o estado real; raiz do código `implement/` e propriedade de pastas aplicadas (AGENTS.md §4-A, agents/README, specs/README e tasks.md); estratégia real de testes e desenvolvimento documentada (`docs/testing.md`, `docs/development.md`) e pasta de ADR marcada "não usado"; dependências fixadas (`requirements.txt` + lock gerado por `gerar_lock.py`), `.gitattributes` e `verificar_ambiente.py`, com instalação comprovada num venv descartável em `%TEMP%` só a partir do lock; configuração e regras versionadas (`regras-v1.toml` do cap. 1 §1.5, `src/config.py`, `.env.example`, `implement/README.md` e `config/README.md`); teste de arquitetura por `ast` (`test_arquitetura.py`, verde no `src` real e falhando numa amostra negativa) e decorador `rastreia` (`tests/apoio.py`); conformidade contrato v1 ↔ `models.py` (`test_contrato_modelos.py`, verde no contrato real e acusando cada divergência plantada); invariantes do modelo testadas (`test_domain_invariants.py`, 61 testes, 25 mutantes de `models.py` detectados numa cópia fora do repositório); relatório de aceite rastreável (`tools/matriz_ca.py`, `config/marcos.toml` espelhando a tabela 5.5.1, `test_matriz_ca.py`; linha de base do M0 com saída 0) | `078a34e`, `02377f8`, `760bd39`, `cf6a56d`, `1f7101a`, `54d89ad`, `db83ecb`, `6a958f1`, `0c04895`, `d52f581`, `7a694d0`, `9a2f711`, `331c752`, `25aebb1`, `936813f`, T00-14 |

---

## 8. Último relatório de entrega

Passo: M0 · 14/15 · tarefa T00-14 · commit: este (`git log --grep T00-14`) · passo anterior: `936813f` · 2026-11-02
Tarefa(s): T00-14 · Papel exercido: Validação (linha T00-14 de `docs/plano/05-marcos.md` §5.4.1) · Branch: `feature/mvp-aquagraph`

1. **Tarefas concluídas:** T00-14 — relatório de aceite rastreável (RNF-005). `implement/tools/matriz_ca.py` (só biblioteca padrão) lê por `ast`, sem importar, as anotações `@rastreia` dos `test*.py` (literais classificados pelos mesmos padrões de `tests/apoio.py`; argumento não literal ou identificador desconhecido viram "alvo inválido"); confere a existência de cada alvo num catálogo lido dos documentos canônicos (`docs/validacao.md`: CA-001…CA-022 e CA-037…CA-054; `docs/requirements.md`: RNF-001…RNF-014; `AGENTS.md` §3: AGENTS-3.1…3.9); executa num processo filho só os testes cujas funções estão anotadas (descoberta da pasta inteira, para pegar também mixins herdados; saída dos testes capturada; `SkipTest` no `setUpClass`/`setUpModule` atribuído aos testes da classe/módulo; módulo que não importa vira "erro"; função anotada fora de `TestCase` vira "não executado"; proteção contra recursão por `AQUAGRAPH_MATRIZ_CA_PROFUNDIDADE`); e gera o Markdown alvo → testes (`@rastreia`) → tarefas → resultado, com resumo, CAs de saída do marco, testes pulados com motivo, testes com falha/erro e alvos inválidos. Sem `--marco`: `reports/matriz-ca.md` (ou `--saida`), saída 0. Com `--marco Mx`: `reports/aceite/Mx.md` (ou `--saida`), saída 1 só se um CA de saída do Mx não tiver teste aprovado (sem teste, falha, erro ou não executado) ou tiver teste pulado, ou houver alvo inválido; os demais CAs aparecem como "fora do marco". Marco inexistente ou `marcos.toml` inválido: saída 2. `implement/config/marcos.toml` copia literalmente as células da tabela 5.5.1 (objetivo, passos, CAs de saída) e separa `cas_saida`, `qualificadores`, `documentais`, `inclui_saidas_de` e `nota`.
2. **Arquivos alterados:** `implement/tools/matriz_ca.py` (novo), `implement/config/marcos.toml` (novo), `implement/tests/test_matriz_ca.py` (novo), `implement/config/README.md` (modificado: linha do `marcos.toml` deixa de ser "planejado"), `implement/README.md` (modificado: comando da matriz sem o marcador [T00-14], destino padrão e pastas `config/` e `tools/`), `PROJECT_STATE.md` (modificado).
3. **Critérios verificados e evidências:**

   | Critério ("Pronto quando", `docs/plano/05-marcos.md` §5.4.1, linha T00-14; cap. 2 §2.8.3) | Resultado observado | Evidência |
   |---|---|---|
   | Gera `implement/reports/aceite/<marco>.md` com CA → testes (`@rastreia`; alvos `CA-`, `RNF-`, `AGENTS-3.x`) → resultado | Com `--marco`, o destino padrão é `reports/aceite/<marco>.md`; o relatório lista os 63 alvos do catálogo (40 CA / 14 RNF / 9 AGENTS-3.x) com testes, tarefas e resultado | `test_destino_padrao_aceite_por_marco_e_matriz_informativa`; `PY -B tools/matriz_ca.py --marco M0 --saida <scratchpad>/M0.md` (fora do repositório, para não antecipar o artefato do fechamento) |
   | CA sem teste aparece como "sem teste" | CA-011 sintético e os 40 CAs reais aparecem como "sem teste" | `test_relatorio_informativo_lista_sem_teste_e_pulados_com_motivo`; `test_linha_de_base_m0_real_…`; M0 real: `CAs sem teste: 40 de 40` |
   | Testes pulados são listados | Pulo por `skipTest`, por `@unittest.skip` e por `SkipTest` no `setUpClass` listados com o motivo | `test_execucao_sintetica_estado_de_cada_teste_anotado`; `test_relatorio_informativo_…` |
   | Alvo inexistente aparece como "alvo inválido" (qualquer modo) | `CA-999` listado nos dois modos; informativo sai 0; com `--marco M1` (CA-001 aprovado) sai 1 | `test_alvo_inexistente_listado_como_alvo_invalido_nos_dois_modos` |
   | Sem `--marco`: informativo, saída 0 | Saída 0 mesmo com testes falhando, pulados e sem teste | `test_principal_sem_marco_com_falhas_grava_relatorio_e_sai_zero`; real: `matriz_ca: modo informativo (saída 0)` |
   | Com `--marco Mx`: sai 1 **só** se CA de saída sem teste aprovado, com teste pulado ou alvo inválido | Aprovado → 0 (inclusive por mixin herdado); pulado (3 formas), falha, erro, subteste com falha, módulo que não importa, função fora de `TestCase` e sem teste → 1; `inclui_saidas_de` herda o pulado; CA fora do marco falhando não afeta (M0 sintético → 0); marco inexistente → 2 | 6 testes de `ModoMarcoTests`; real: `--marco M1` → saída 1 (`CA-021`, `CA-040`, `CA-048: CA de saída sem teste`) |
   | Linha de base do M0 sai com 0 | `marco M0 aprovado (saída 0); alvos com teste aprovado: 11/63; testes anotados executados: 29; pulados: 0; alvos inválidos: 0` (~3 s) | `test_linha_de_base_m0_real_cas_de_produto_sem_teste_sai_zero` (subprocesso real) e execução manual com `--saida` no scratchpad |
   | `marcos.toml` espelha a tabela 5.5.1 | M0…M16 com objetivo, passos e texto iguais às células (soma 189); todo CA citado na célula está em `cas_saida` ou `documentais`; M0 sem CA de saída; M14 = CA-038/044/053 + saídas de M1–M13; M15 exige só CA-050 | 5 testes de `MarcosTomlTests` (inclui 8 `marcos.toml` inválidos rejeitados) |
   | `test_matriz_ca` cobre os dois modos e detecta regressões | 25 testes; 7 mutantes da ferramenta (pulado aprovado, alvo inválido ignorado, sem teste aprovado, `setUpClass` ignorado, catálogo aberto, marco sempre 0, `inclui_saidas_de` ignorado), cada um numa cópia fora do repositório, derrubaram testes | script `mutantes_matriz.py` (scratchpad da sessão) → `mutantes: 7 sobreviventes: []` |
   | Sem dependência nova | Só biblioteca padrão (`ast`, `tomllib`, `unittest`, `subprocess` …) | `test_ferramenta_sem_dependencia_nova_so_biblioteca_padrao`; `-B tools/verificar_ambiente.py --lock` → `"ok": true`, saída 0 |
   | Escopo (§5.10.2, item 1) | Só os 3 arquivos da linha T00-14, os 2 READMEs de pacote (comportamento novo) e o `PROJECT_STATE.md`; `implement/reports/` intocado | `git status --short` |
   | Bytes dos arquivos novos | UTF-8 sem BOM, sem CR | `head -c 3 \| od` → `22 22 22` (`.py`) e `23 20 41` (`.toml`); contagem de CR → 0 |

4. **Testes executados e resultado:**

   | Teste ou comando | Resultado | Saída relevante |
   |---|---|---|
   | `-B -m unittest discover -s tests -v` (a partir de `implement/`, venv de trabalho) | passou | `Ran 194 tests in 19.703s` / `OK` (169 existentes + 25 novos; 0 pulados; `test_arquitetura`, `test_contrato_modelos` e `test_domain_invariants` verdes) |
   | `-B -m unittest discover -s tests -p "test_matriz_ca.py" -v` | passou | `Ran 25 tests in 6.190s` / `OK` |
   | `PYTHONIOENCODING=utf-8 PY -B tools/matriz_ca.py --marco M0 --saida <scratchpad>/M0.md` | saída 0 | `marco M0 aprovado (saída 0); alvos com teste aprovado: 11/63; testes anotados executados: 29; pulados: 0; alvos inválidos: 0` |
   | `PY -B tools/matriz_ca.py --saida <scratchpad>/matriz-ca.md` | saída 0 | `modo informativo (saída 0)` |
   | `PY -B tools/matriz_ca.py --marco M1 --saida <scratchpad>/M1.md` | saída 1 (esperado) | `CA-021`, `CA-040`, `CA-048: CA de saída sem teste` |
   | `mutantes_matriz.py` (7 cópias com uma regra desligada, fora do repositório; só evidência) | todos detectados | `mutantes: 7 sobreviventes: []` |
   | `-B tools/verificar_ambiente.py --lock` | passou | `"ok": true`, saída 0 |

   Verificações não executadas: geração de `implement/reports/aceite/M0.md` dentro do repositório — fica para o passo 15 (fechamento do M0, §5.5.3, item 1); aqui o relatório foi gerado só no scratchpad. Testes de banco não se aplicam (a tarefa não toca o PostgreSQL).
5. **Limitações e pendências:**
   - O resultado de um CA é o pior estado entre os seus testes: basta um teste anotado falhar ou ser pulado para o CA não ser "passou". Os qualificadores da 5.5.1 ("parcial", "backend", "completo") são só informativos: a ferramenta não distingue a parte do CA; quem distingue são os testes que cada tarefa cria.
   - M14: "Todos os CAs do escopo local" foi operacionalizado em `marcos.toml` como as saídas de M1–M13 (`inclui_saidas_de`), com nota no arquivo; CAs condicionais do §5.7.3 (ex.: CA-014) seguem como saída do M13 e são tratados no próprio marco. Revisar no M14 se o PO pedir outra leitura.
   - Só os testes anotados são executados pela ferramenta (a suíte completa roda à parte); a coleta segue o padrão `test*.py` da pasta, sem subpastas (como o `discover -s tests` atual, sem pacotes).
   - O teste da linha de base real (`LinhaDeBaseM0Tests`) não leva `@rastreia` de propósito: a ferramenta executa os testes anotados, e um teste anotado que a chamasse sobre a própria pasta entraria em recursão (barrada por `PROFUNDIDADE_MAXIMA = 3`).
   - Os títulos do catálogo são cortados em 90 caracteres no relatório. No Git Bash, use `PYTHONIOENCODING=utf-8` para ver os acentos da saída de terminal (o arquivo Markdown é sempre UTF-8).
   - `docs/testing.md` §7.2 cita só o destino informativo padrão (`reports/matriz-ca.md`); o destino padrão com `--marco` (`reports/aceite/<marco>.md`, da linha T00-14) está no `implement/README.md` e na docstring da ferramenta. Sincronizar `docs/testing.md` na próxima revisão documental, fora da lista de arquivos deste passo.
6. **Mudanças de contrato ou decisões necessárias:** nenhuma (contrato e `src/` intocados). Nenhuma DEC nova; a §9 registra a parte executável da DEC-023 (catálogo na numeração CA-001…CA-022 e CA-037…CA-054) e da DEC-026, item 3 (teste pulado não fecha marco).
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
| DEC-023 | numeracao-ca-rf | Provisória — aguarda ratificação do PO (PO nº 2), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-06 → `db83ecb` (aplicação); T00-07 → `6a958f1` (conferência em `docs/auditoria.md` e `docs/pendencias.md`, sem renumeração); T00-10 → `d52f581` (descrição); T00-14 → este (guarda executável da numeração) | `docs/decisoes.md` (DEC-023); `docs/validacao.md` (§1: numeração e vocabulário único de status; §2 "CA-001 a CA-022", rastreio de CA-019/CA-020 a RF-016/RF-017; matriz com CA-001…CA-022 e CA-037…CA-054; §5 "CA-037 a CA-054"); `docs/requirements.md` (§3.1 e §3.2: RF-016/RF-017; RF-014 → CA-037, RF-015 → CA-038; status no vocabulário único; seções 1–4 na ordem do item 5); `docs/implantacao.md` §9 ("CA-037–054"); `docs/specs/README.md` (índice com os IDs novos e trilhas transversais); `docs/architecture/SDD.md` (l. 43, faixa de CAs); `docs/plano/05-marcos.md` (critério de saída do M0: busca que não encontra a si mesma); `docs/testing.md` §1 (rótulo "Verificado em demonstração … não é validação operacional") e §7 (numeração dos alvos de `@rastreia` e matriz prevista CA-001…CA-022, CA-037…CA-054) (T00-10); guarda executável (T00-14): `implement/tools/matriz_ca.py` (`ler_catalogo`: CAs existentes lidos de `docs/validacao.md` na numeração da DEC-023 — CA-001…CA-022 e CA-037…CA-054; alvo de `@rastreia` fora dela, ex.: `CA-023` ou `CA-999`, é "alvo inválido" e reprova o marco) e `implement/tests/test_matriz_ca.py` (`test_catalogo_real_cas_rnfs_e_regras_agents_completos`) |
| DEC-024 | raiz-codigo | Provisória — aguarda ratificação do PO (PO nº 3), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-09 → `0c04895` (aplicação); T00-10 → `d52f581` (descrição); T00-12 → `331c752` (item 2: guarda executável) | `docs/decisoes.md` (DEC-024; nota na DEC-005); `AGENTS.md` §4-A (nota "Raiz do código"; Frontend "Web App Python em `implement/src/ui/`") e §5 (`implement/requirements.txt`); `agents/README.md` (caminhos `implement/src/**`/`implement/tests/**`; `src/domain/models/**` → `implement/src/domain/**`; `src/components/**` → `implement/src/ui/components/**`); `docs/specs/README.md` §1 e §3 (caminhos relativos a `implement/`); nota de topo "Caminhos relativos a `implement/` (DEC-024)" nos 10 `docs/specs/*/tasks.md` (T00-09); `docs/development.md` §3 (raiz `implement/`, imports `from src.`, sem `__init__.py`, comandos a partir de `implement/`) e `docs/testing.md` §2 (T00-10); item 2: `implement/tests/test_arquitetura.py` (`violacoes_init_py`: nenhum `__init__.py` em `src/`; `violacoes_imports_relativos`; imports internos só como `src.<camada>`, e módulo fora das camadas acusado) (T00-12) |
| DEC-025 | venv-externo | Misto, por item: caminho do venv nesta máquina, Decisão do usuário/colaborador (local); regra geral do item 1 e itens 2–5, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 1 do usuário | Não | T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (documentação do setup); T00-11 → `7a694d0` (item 3: `verificar_ambiente.py`) | (ambiente local; §3); `docs/decisoes.md` (DEC-025; nota na DEC-002); `docs/development.md` §2.1 (venv fora do OneDrive, Python 3.12.x, nunca o `python` do PATH, `-B`, cuidados do Git Bash e do PowerShell 5.1, `verificar_ambiente.py` [T00-11]) e `docs/testing.md` §2 (T00-10); item 3: `implement/tools/verificar_ambiente.py` (Python 3.12, pins de `requirements.txt` e, com `--lock`, do lock × `importlib.metadata.version`, `import wntr`/`streamlit` e dos pacotes de banco/agendador/sklearn quando fixados, `src`/`tests` concorrentes no site-packages, JSON e saída 1 se divergir; PostgreSQL e migrações declarados "não verificados" até o M1) e `implement/tests/test_verificar_ambiente.py`; §2 deste arquivo (comando no início da sessão) (T00-11) |
| DEC-026 | postgres-local | Misto, por item: item 1, Decisão do usuário/colaborador (decisão 2); itens 2–6, Provisória — aguarda ratificação do PO (PO nº 19), adotados pela decisão 2 do usuário | Não | instância instalada fora do repositório (registrada em `02377f8`); T00-03 → `cf6a56d` (registro); T00-10 → `d52f581` (item 3 e regras de teste do item 4, documentados); T00-17 → `9a2f711` (itens 4 e 6: configuração); T00-14 → este (item 3, parte executável no relatório de aceite) | (ambiente local; §3); `docs/decisoes.md` (DEC-026; nota na DEC-018); `docs/testing.md` §6 (banco `aquagraph_test`, `CasoPostgres`, pulo com motivo explícito, falha com `AQUAGRAPH_EXIGIR_PG=1`, testes nunca ligam o servidor, `pgpass-processos.conf`, `NullPool`) e `docs/development.md` §2.3 (controle explícito, segredos fora do Git, evidência separada) (T00-10); `implement/.env.example` (`AQUAGRAPH_DB_*`, `PGPASSFILE` → `pgpass-processos.conf`, pools 2/2) e `implement/src/config.py` (`ConfiguracaoBanco`; sem senha no código; no perfil `dev`, `pgpass-processos.conf` padrão ao lado do `runtime.json`, nunca o `pgpass.conf` do superusuário; `sem_pool` no perfil `teste`) (T00-17); item 3 ("o fechamento de um marco … exige que esses testes rodem, não que sejam pulados"), parte executável: `implement/tools/matriz_ca.py` (teste pulado — inclusive por `SkipTest` no `setUpClass`, como o `CasoPostgres` fará — nunca conta como aprovado; com `--marco Mx`, CA de saída com teste pulado faz sair com 1) e `implement/tests/test_matriz_ca.py` (`test_marco_ca_de_saida_com_teste_pulado_reprovado`) (T00-14) |
| DEC-027 | dependencias | Provisória — aguarda ratificação do PO (PO nº 20), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-03 → `cf6a56d` (registro); T00-04 → `1f7101a` (PND-011); T00-09 → `0c04895` (AGENTS.md); T00-10 → `d52f581` (item 4 e política, documentados); T00-11 → `7a694d0` (item 7 e 1º commit de ambiente da tabela de pacotes; AGENTS.md §4-A); T00-12 → `331c752` (itens 2–4: guarda executável) | `docs/decisoes.md` (DEC-027; notas nas DEC-002, DEC-005 e DEC-013); `docs/pendencias.md` (PND-011: dependência scikit-learn decidida provisoriamente); `AGENTS.md` §4-A (subtabela "Planejadas (DEC-027, provisória)": cada pacote só passa a "Verificada" no commit que o instala e testa) e §5 (pins em `implement/requirements.txt`) (T00-09); `docs/testing.md` §2 (`unittest` como executor; pytest opcional, fora de `requirements.txt`, nenhum teste importa `pytest`; `AppTest` sem dependência nova) e `docs/development.md` §2.2 (critério do mínimo necessário, pins, lock por `gerar_lock.py`) (T00-10); `implement/requirements.txt` (9 diretas do 1º commit de ambiente: `wntr`, `numpy`, `pandas`, `scipy`, `networkx`, `matplotlib`, `six`, `python-dateutil`, `streamlit`; sem pytest), `implement/requirements-lock.txt` (44 pins), `implement/tools/gerar_lock.py`, `implement/.gitattributes` (`requirements*.txt text eol=lf`), `implement/tests/test_verificar_ambiente.py` (BOM, NUL e CR rejeitados; pins × lock) e `AGENTS.md` §4-A (`six`, `python-dateutil` e `streamlit` passam de "Planejadas" para "Verificada") (T00-11); itens 2–4: `implement/tests/test_arquitetura.py` (`TERCEIROS_PERMITIDOS`: `sqlalchemy`/`psycopg` só nas implementações de persistência, `apscheduler` só em `tasks/scheduler.py`, `sklearn` só em `analysis/`; o próprio teste e `implement/tests/apoio.py` só com a biblioteca padrão e `unittest`) (T00-12) |
| DEC-028 | setor-unico | Provisória — aguarda ratificação do PO (PO nº 5), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-06 → `db83ecb` (CA-001 sem Alpha/Beta) | `docs/decisoes.md` (DEC-028); `docs/validacao.md` (matriz do CA-001: "Teste E2E do contexto único `net3`"; §1: "isolamento entre referência e cenários"; CA-001 item 3 sem Alpha/Beta) |
| DEC-029 | mapa-esquematico | Provisória — aguarda ratificação do PO (PO nº 4), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-029); `docs/pendencias.md` (PND-021) |
| DEC-030 | ids-net3 | Provisória — aguarda ratificação do PO (PO nº 5, parte IDs), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-07: vínculo narrativo no catálogo de fixtures) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-030, item 7: desvio C-07); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-031 | bombas-valvulas | Provisória — aguarda ratificação do PO (PO nº 6), adotada pela decisão 1 do usuário (DEC-019) | **Sim** (C-08: entidades `Bomba`/`Valvula`; sem válvula experimental) | T00-04 → `1f7101a` (registro) | `docs/decisoes.md` (DEC-031, item 5: desvio C-08); `docs/pendencias.md` (PND-020, lista de desvios) |
| DEC-032 | contrato-v2 | Provisória — aguarda ratificação do PO (PO nº 7), adotada pela decisão 1 do usuário (DEC-019) | Não | T00-04 → `1f7101a` (registro); T00-10 → `d52f581` (documentação do teste de conformidade); T00-13 → `25aebb1` (item 1: status de versão por seção; item 3: teste de conformidade) | `docs/decisoes.md` (DEC-032); `docs/testing.md` §8 (`test_contrato_modelos`: tabelas de `contracts/README.md` §2 × dataclasses; status de versão por seção) (T00-10); itens 1 e 3: `implement/tests/test_contrato_modelos.py` (`ler_contrato` lê as tabelas de §2 e a linha de status de versão por seção; `divergencias_do_contrato` compara nome, obrigatoriedade, nulabilidade e enums com as dataclasses de `implement/src/domain/models.py` da versão vigente, por `MAPA_POR_VERSAO`; contrato v1 sem linha de status = v1; "v2 aplicada" sem mapa v2 é divergência) (T00-13) |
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
