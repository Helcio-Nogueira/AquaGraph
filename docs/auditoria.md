# AquaGraph — Auditoria do Estado do Projeto

| Campo | Valor |
|---|---|
| Data da auditoria | 2026-11-01 — evidência técnica Net3 aprovada |
| Atualização | 2026-11-02 — estado sincronizado com o git na §7 (T00-07; DEC-022); 2026-11-03 — evidência nova do fechamento do M1 na §8 (FECHA-M1) |
| Escopo | Documentação SDD, contratos, mocks, código, testes e rede experimental |
| Método | Inspeção de arquivos rastreados, busca de referências e `git status` |

## 1. Resultado executivo

O projeto possui documentação SDD, modelos de domínio e DataStore em implement/src/.
Em 2026-11-01, a obtenção, inspeção e execução computacional local da Net3 foram
aprovadas como evidência técnica pelo Product Owner. O INP, a licença, a proveniência,
o utilitário de validação e as evidências estão em implement/data/reference/net3/
e implement/tools/validate_net3.py, ainda pendentes de versionamento nesta branch.

> **Atualizado em 2026-11-02 — ver DEC-022 e §7.** Esses artefatos estão versionados
> desde o commit `49cd26f`, e a preparação `reference-v1`, desde o `0e6d380`, que é a
> base da `main` e da branch `feature/mvp-aquagraph`.

Essa validação não constitui adaptador hidráulico integrado, exportação completa
de séries para o aplicativo, integração operacional ou replay implementado.
Também não comprova modelo preditivo treinado nem aceite operacional das telas.

Também não há evidência de VPS, Docker Compose, PostgreSQL operacional, Tailscale, Caddy, APScheduler, worker ou backup executado. A implantação híbrida está documentada como planejamento em [docs/implantacao.md](implantacao.md), não como ambiente disponível.

> **Atualizado em 2026-11-02 — ver DEC-026 e §7.** Existe PostgreSQL 17.11 **de
> desenvolvimento** instalado nesta máquina, fora do repositório; não é PostgreSQL
> operacional. Os demais itens do parágrafo acima continuam sem evidência.

As decisões aprovadas permanecem preservadas:

- Streamlit em [DEC-005](decisoes.md);
- F07 com Random Forest/análise de sobrevivência, horizonte de 12 meses e validação temporal em [DEC-008](decisoes.md);
- Ollama/Nemotron 3 Nano 4B em [DEC-010](decisoes.md);
- cinco papéis em [`agents/README.md`](../agents/README.md).

## 2. Classificação por domínio

| Domínio | Classificação | Evidência | Limitação |
|---|---|---|---|
| Governança SDD | Apenas documentado | `AGENTS.md`, `agents/README.md`, `docs/architecture/SDD.md` | Não há implementação para verificar integração |
| Contratos de dados | Apenas documentado | `contracts/README.md` descreve 13 entidades | Não há schemas executáveis ou validadores rastreados |
| Mocks complementares | Planejado; parcialmente ausente | `mocks/README.md` e fixtures GIS existentes | SCADA, manutenção e hidráulica ainda não estão completos |
| F01–F08 | Especificado; implementação parcial | `implement/src/domain` e `implement/src/persistence` | Adaptadores, telas e serviços permanecem ausentes |
| F07 | Decisão aceita; implementação ausente | `DEC-008`, `docs/specs/F07-*` | Não há base temporal ou modelo treinado |
| F09 | Especificado para incremento futuro | `docs/specs/F09-*`, `DEC-010` e `DEC-011` | Ollama e ferramentas não verificadas no repositório |
| F10 detecção/localização | Especificado nesta consolidação | `docs/specs/F10-deteccao-localizacao` | Sem dados, código ou métricas executadas |
| Net3/EPANET | Obtenção e validação local aprovadas; versionamento pendente | INP e manifesto em implement/data/reference/net3; WNTR 1.5.0 e EPS EPANET 2.2 verificados | Sem adaptador de produto, integração operacional ou replay; CRS desconhecido e pressões negativas registradas |
| Validação | Testes locais e Net3 verificados parcialmente | 10 testes existentes passaram; manifesto de validação Net3 disponível | Não verifica integração operacional, replay ou os critérios completos das telas |

> **Atualizado em 2026-11-02 — ver DEC-022 e §7.** Linha "Net3/EPANET": o versionamento
> está concluído (`49cd26f`, `0e6d380`). Linha "Validação": a suíte tem hoje 22 testes,
> não 10 (`Ran 22 tests … OK`). Linha "Governança SDD": o plano está versionado em
> `PLANO_MESTRE.md` e `docs/plano/`, e o estado vivo, no `PROJECT_STATE.md`.

## 3. Evidências da auditoria anterior (histórico)

- `git ls-files` lista apenas `implement/src/` e `implement/tests/` para código/testes; não há `.inp`, séries ou scripts Net3.
- `python -c "import wntr; print(wntr.__version__)"` falhou com `ModuleNotFoundError: No module named 'wntr'`; nenhuma instalação foi feita nesta tarefa.
- `git status --short` e `git diff --stat` para preservar alterações locais.
- Busca textual por Net3, F07, F09, ActiveSensing, Random Forest, Streamlit e Ollama.
- Inspeção de `README.md`, `contracts/README.md`, `mocks/README.md`, requisitos, decisões, roadmap e specs.
- Após a auditoria inicial, foi criado [`docs/coordenacao-agentes.md`](coordenacao-agentes.md)
  com a matriz operacional, backlog, isolamento e prompts da primeira tarefa.
- Foi criada a configuração curta [`/.github/copilot-instructions.md`](../.github/copilot-instructions.md),
  que referencia `AGENTS.md`; ela não despacha sessões nem configura o Codex.

> **Atualizado em 2026-11-02 — ver §5 e §7.** O `.inp` está versionado
> (`implement/data/reference/net3/Net3.inp`, commit `49cd26f`) e o WNTR 1.5.0 importa no
> venv externo (DEC-025).

## 4. Próximas tarefas executáveis

1. Versionar e integrar a referência Net3 e as evidências técnicas aprovadas de obtenção/inspeção.
2. Implementar o adaptador hidráulico do produto e a exportação completa de séries por elemento; o WNTR compatível e a EPS local de validação já foram verificados.
3. Definir o esquema PostgreSQL para referência completa, amostras liberadas e cursor de reprodução.
4. Criar os contratos executáveis e os mocks complementares F01.
5. Implementar o worker/agendador da Tela 1 com idempotência e sem acesso futuro.
6. Implementar a Tela 2 e o isolamento de snapshots/cenários.
7. Implementar F07 apenas com dataset elegível; mocks não comprovam calibração.
8. Implementar a allowlist de ferramentas F09 após os serviços centrais existirem.

> **Atualizado em 2026-11-02 — ver DEC-022 e §7.** O item 1 foi concluído (`49cd26f`,
> `0e6d380`). Esta lista é histórica: a ordem vigente das tarefas está no
> `PROJECT_STATE.md` (§1 e §4) e em `docs/plano/05-marcos.md` §5.6.

## 5. Evidência técnica Net3 aprovada em 2026-11-01

A atualização abaixo supera exclusivamente as antigas conclusões de ausência do
artefato e falha de importação WNTR. As demais áreas não foram revalidadas nesta
tarefa. Nenhuma instalação ou mudança de dependência foi realizada.

- **Origem:** biblioteca do WNTR 1.5.0 instalado. [Referência e procedimento](../implement/data/reference/net3/README.md), [proveniência](../implement/data/reference/net3/provenance.json) e licença preservados.
- **Integridade:** INP com 31.249 bytes, SHA-256 ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52, coincidente com o RECORD instalado e inalterado após execução.
- **Contagens observadas:** 97 nós (92 junções, 2 reservatórios, 3 tanques), 119 ligações (117 tubulações, 2 bombas), 0 válvulas. Rede conexa, com 5 padrões, 2 curvas e 18 controles.
- **Condições:** GPM, H-W, DDA, duração de 604.800 s e relatório horário. Coordenadas sem CRS; não interpretar diretamente como WGS84.
- **Execução:** WNTR 1.5.0 / EPANET 2.2, 169 amostras completas, valores finitos e variabilidade temporal. Sem avisos/erros reportados, error_code=None e convergência estrita habilitada no leitor.
- **Diagnóstico preservado:** 8 amostras de pressão negativa no nó 10, mínimo -0,6586295366 m em 47 h. Isso limita a interpretação operacional; os valores não foram corrigidos artificialmente.
- **Evidência detalhada:** [manifest.json](../implement/data/reference/net3/validation-detailed/manifest.json), [relatório EPANET](../implement/data/reference/net3/validation-detailed/epanet_report.rpt) e [resumo temporal SI](../implement/data/reference/net3/validation-detailed/timeseries_summary_si.csv).
- **Repetição:** resumos temporais coincidiram byte a byte entre as execuções locais; isso não garante igualdade binária em outros ambientes ou versões.
- **Regressão anterior:** 10 testes de domínio/DataStore passaram. A atualização documental não reexecutou a EPS ou esses testes.
- **Verificação do ambiente nesta atualização:** Python 3.12.10, venv ativo, WNTR 1.5.0 importado e Net3 carregada com 97 nós/119 ligações. pip check: No broken requirements found.
- **Aprovação:** registrada pelo Product Owner nesta sessão como evidência técnica; sem alegação de integração operacional ou replay concluído.
- **Estado Git:** branch feature/net3-obter-inp-validar-origem-estrutura-hidraulica, base main no commit 4e2883daead1c20c504705b743690a258b7e69c8. Artefatos e documentação ainda aguardam commit/integração.

> **Atualizado em 2026-11-02 — ver DEC-022 e §7.** Os artefatos foram versionados no
> commit `49cd26f`, hoje na `main`. Os "10 testes" da linha "Regressão anterior" eram a
> suíte daquela data; hoje são 22.

### Comandos de referência (diretório implement)

```powershell
..\.venv\Scripts\python.exe -B tools/validate_net3.py --acquire
..\.venv\Scripts\python.exe -B tools/validate_net3.py --output data/reference/net3/validation-detailed
..\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
..\.venv\Scripts\python.exe -m pip check
```

Os diretórios de validação já existem; para repetir o utilitário, indicar um novo
diretório com --output, preservando as evidências anteriores. O resumo temporal
não contém todas as séries por elemento e não implementa o replay da Tela 1.

> **Atualizado em 2026-11-02 — ver DEC-025.** Nesta execução, o interpretador é o venv
> externo `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe`, e não `..\.venv`.

## 6. Preparação hidráulica, relógio isolado e PostgreSQL de desenvolvimento
Atualização em 2026-11-01; não é evidência de integração operacional.

- **Referência:** Mantida a Net3 aprovada, SHA-256 ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52.
- **TNET3-03:** Preparação completa em implement/data/prepared/net3/reference-v1: 169 instantes, 97 nós/119 ligações por instante, 16.393 linhas nodais e 20.111 linhas de ligações. Manifesto registra fonte simulado, conversões, cenário, hash e origem temporal de demonstração.
- **Preservação:** As oito pressões negativas do nó 10 permanecem no dataset; bombas mantêm IDs/tipos e velocidade linear desconhecida não é preenchida com zero.
- **TNET3-04 parcial:** Núcleo do relógio testado em memória: 1 h simulada = 60 s reais, pausa/retomada, idempotência, proibição de consulta futura e conclusão sem loop. Não é worker ou replay persistente.
- **PostgreSQL dev:** Instância 17.11 em 127.0.0.1:55432, banco aquagraph_dev, UTC/UTF8, SCRAM-SHA-256 e usuário sem superprivilégios. Dados/credenciais fora do repositório/OneDrive. Nenhum serviço Windows ou PATH global criado.
- **Evidência ambiente:** [postgres-dev-validation.json](../implement/data/environment/postgres-dev-validation.json); conexão, gravação/leitura, rollback, rejeição de senha inválida e parada/reinício verificados.
- **Testes Python:** 22 passaram: 6 preparação, 6 relógio e 10 regressões anteriores.
- **Contratos/decisões:** [replay-temporal.md](../contracts/replay-temporal.md), DEC-017 e DEC-018. Modelos de domínio existentes não foram alterados; nenhuma dependência Python adicionada.
- **Pendências:** Aplicação do esquema, importação no PostgreSQL, cursor/liberação transacional, papel de consulta restrito, worker/agendador e integração da Tela 1. PND-017 continua aberta e CA-019 integral não foi demonstrado.
- **Estado:** Nova branch feature/net3-preparar-series-replay-temporal-60x, base 49cd26fce31c8dc9244bdf68f85e0d4c4eb12e3d, sem commit/merge/push nesta entrega.

> **Atualizado em 2026-11-02 — ver DEC-022 e §7.** A preparação foi versionada no commit
> `0e6d380`, que é a base da `main` e da branch `feature/mvp-aquagraph`. O
> `postgres-dev-validation.json` citado acima é evidência da máquina do PO; a instância
> desta máquina está na §7.

## 7. Sincronização do estado em 2026-11-02 (T00-07)

Seção acrescentada pela tarefa T00-07 (DEC-022, item 5). As seções 1–6 ficam como
registro histórico das datas indicadas nelas; quando divergem desta seção, vale esta.
Fonte de verdade: o git. O estado das tarefas não é mantido aqui: o registro central é o
[`PROJECT_STATE.md`](../PROJECT_STATE.md) (DEC-022, item 6). Esta seção não é evidência
de integração operacional, de replay persistente nem de validação operacional.

| Item | Estado verificado em 2026-11-02 | Evidência |
|---|---|---|
| Git e branch | Branch única `feature/mvp-aquagraph`, criada a partir da `main` em `0e6d380` (igual a `origin/main`). Nesta execução não há branch por tarefa: o padrão de `docs/coordenacao-agentes.md` §11 está suspenso (DEC-020, item 2). Nenhum push foi feito; o primeiro é no fechamento do M0 | `git branch --show-current`; `git rev-parse --short main origin/main`; `git log --oneline` |
| Net3 | Versionada: `.inp`, licença, proveniência, `tools/validate_net3.py` e evidências de validação no commit `49cd26f` (PND-010/PND-016); preparação completa `reference-v1` (TNET3-03) no commit `0e6d380`. Não há adaptador hidráulico do produto nem replay persistente (TNET3-04 parcial: só o relógio em memória) | `git ls-files implement/data/reference/net3 implement/data/prepared/net3` (19 arquivos); `git log --oneline -- implement/data/prepared/net3` → `0e6d380` |
| Testes | Suíte com **22 testes**, não 10: 7 DataStore, 3 incerteza cadastral, 6 preparação hidráulica e 6 relógio | A partir de `implement/`, com o venv externo (DEC-025): `-B -m unittest discover -s tests -v` → `Ran 22 tests … OK` |
| PostgreSQL | 17.11 dev instalado nesta máquina (registro no commit `02377f8`; DEC-026): `127.0.0.1:55432`, só loopback, sem serviço Windows; binários, dados e credenciais em `%LOCALAPPDATA%\AquaGraph\PostgreSQL-17.11-5`, fora do repositório. Ainda não há migrações no repositório. A evidência versionada desta máquina vem na TOP-03 (M1); `implement/data/environment/postgres-dev-validation.json` continua sendo evidência da máquina do PO | `tools/postgres_dev.ps1 -Action Status` → `pg_ctl: server is running`; `netstat -an` → `127.0.0.1:55432 … LISTENING` |
| Plano e estado | Plano versionado em `PLANO_MESTRE.md` e `docs/plano/01..05-*.md` (T00-02, `760bd39`); estado vivo no `PROJECT_STATE.md` (T00-01, `078a34e`) | `git log --oneline` |
| Decisões | DEC-019..DEC-053 (35 decisões) registradas em `docs/decisoes.md` como provisórias (T00-03 `cf6a56d`, T00-04 `1f7101a`, T00-05 `54d89ad`), aguardando ratificação do PO (PND-020) | `grep -c` dos títulos DEC-019..DEC-053 em `docs/decisoes.md` → 35 |
| Numeração de CA e RF | Renumeração da DEC-023 aplicada (T00-06, `db83ecb`): CA-019..CA-022 com o sentido de `docs/validacao.md` §2; lista operacional como CA-037..CA-054; RF-016 e RF-017 criados. As citações de CA-019 desta auditoria e de `docs/pendencias.md` já usam o sentido da §2 | `git grep -n "CA-0" -- docs/auditoria.md docs/pendencias.md` |
| Continua ausente | Adaptadores, serviços, UI, worker, agendador, migrações e mocks concretos (`git ls-files implement/src` só lista `domain/`, `persistence/`, `replay/` e `simulation/`; `git ls-files mocks` só lista o README). VPS, Docker, Tailscale, Caddy, backups externos e Ollama sem evidência (PND-012/013/014; DEC-050, DEC-053) | `git ls-files` |

Correções do estado declarado nas seções anteriores (o texto original foi mantido, com
notas "Atualizado em 2026-11-02"):

- "pendentes de versionamento" (§1), "versionamento pendente" (§2), "aguardam
  commit/integração" (§5) e "sem commit/merge/push" (§6): superados pelos commits
  `49cd26f` e `0e6d380`.
- "10 testes" (§2 e §5): era a suíte de 2026-11-01, antes da preparação e do relógio;
  hoje são 22.
- "não há `.inp`" (§3) e "PostgreSQL operacional" ausente (§1): o `.inp` está
  versionado; existe só o PostgreSQL de desenvolvimento.
- Item 1 das próximas tarefas (§4): concluído.

A mesma sincronização foi feita em `docs/pendencias.md` e em
`docs/coordenacao-agentes.md`, cujo backlog (§6) passou a apontar para o
`PROJECT_STATE.md`.

## 8. Fechamento do M1 em 2026-11-03 (FECHA-M1)

Seção acrescentada no fechamento do M1 (`docs/plano/05-marcos.md` §5.10.3: "`docs/auditoria.md`
atualizado quando há evidência nova verificável"). Vale sobre as seções anteriores no que diverge
delas. O estado das tarefas continua só no [`PROJECT_STATE.md`](../PROJECT_STATE.md); o relatório
completo do marco está em [`implement/reports/marcos/M1.md`](../implement/reports/marcos/M1.md). É
evidência de ambiente local e de persistência da base fixa Net3 **simulada**, não validação
operacional (AGENTS.md §2, regra 10).

| Item | Estado verificado em 2026-11-03 | Evidência |
|---|---|---|
| PostgreSQL desta máquina | 17.11 em `127.0.0.1:55432`, só loopback, `aquagraph_dev` sem superusuário, `createdb` nem `createrole`. A evidência versionada desta máquina existe desde a TOP-03 (`54b042f`): [`postgres-dev-validation-lucas.json`](../implement/data/environment/postgres-dev-validation-lucas.json). A do PO, [`postgres-dev-validation.json`](../implement/data/environment/postgres-dev-validation.json), continua intacta (nenhum commit do M1 a tocou). Corrige a frase "A evidência versionada desta máquina vem na TOP-03 (M1)" da §7 | `tools/postgres_dev.ps1 -Action Check` → "Check aprovado"; `netstat -an` → só `127.0.0.1:55432 … LISTENING`; `test_conexao_servidor_escuta_so_em_loopback_ca048_local` (CA-048 local) |
| Migrações | Alembic 1.20.1 com as revisões `0001_replay_temporal` e `0001a_replay_ativo_pendente`; aplicadas pela primeira vez no schema `aquagraph` do `aquagraph_dev` na demonstração do M1 (`alembic current` → `0001a (head)`). Os testes usam só schemas temporários do `aquagraph_test` | [`implement/reports/evidencias/M1/demonstracao.md`](../implement/reports/evidencias/M1/demonstracao.md) §3 |
| Base fixa Net3 persistida | `reference-v1` importada no `aquagraph_dev` numa transação append-only (papel `aquagraph_prep`): 1 preparação, 169 amostras, 16.393 linhas de nó e 20.111 de ligação, `network_sha256` = SHA-256 aprovado da Net3 (§5), `source = simulado` (CA-021). A segunda execução foi recusada ("recusada: preparação já registrada (append-only)", saída 1) sem nenhuma linha nova (CA-040) | Mesma evidência, §4; `tools/matriz_ca.py --marco M1` → saída 0 ([`implement/reports/aceite/M1.md`](../implement/reports/aceite/M1.md)) |
| Papel de aplicação | O login do Web App `aquagraph_app_login` recebe `permission denied` (42501) nas 7 tabelas-base e lê as views (RNF-014) | Mesma evidência, §5; `test_replay_login_do_app_nao_le_tabelas_base_e_le_as_views` |
| Testes | Suíte com 351 testes, 0 pulados com `AQUAGRAPH_EXIGIR_PG=1` (os testes de banco rodam contra a instância local) | `PY -B -m unittest discover -s tests -v` a partir de `implement/` |
| Continua ausente | Worker, agendador e fila de tarefas; reprodução temporal persistente em execução (cursor avançando); UI; repositórios PostgreSQL das entidades (TOP-08); VPS e implantação externa (DEC-053) | `git ls-files implement/src`; `PROJECT_STATE.md` §4 |
