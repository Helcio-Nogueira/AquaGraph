# Tarefas: F11 — Reprodução Temporal Persistente da Net3

> **Caminhos relativos a `implement/` (DEC-024).** `src/…` = `implement/src/…`, `tests/…` = `implement/tests/…` e `tools/…` = `implement/tools/…`; `contracts/` e `docs/` continuam na raiz do repositório (`docs/plano/02-arquitetura.md` §2.2.6).
>
> O prefixo **TNET3** é mantido (DEC-041, item 8). As tarefas TNET3-05…TNET3-12 reproduzem a tabela
> do plano em `docs/plano/05-marcos.md` §5.4.2, que continua sendo a fonte do backlog; o inventário
> das TNET3-01…04 vem de §5.3.3. Estados no vocabulário da DEC-020; o estado corrente de cada passo
> fica no `PROJECT_STATE.md` §4.

## 1. Quadro de tarefas

| ID | Tarefa | Responsável | Dependência | Arquivos esperados | Evidência de conclusão | Estado em 2026-11-02 | Marco |
|---|---|---|---|---|---|---|---|
| **TNET3-01** | Obter, inspecionar e validar a Net3 (PND-010/016) | Simulação e Análise | WNTR 1.5.0 instalado | `tools/validate_net3.py`, `data/reference/net3/{Net3.inp,provenance.json,LICENSE-WNTR.md,README.md,.gitattributes}`, `data/reference/net3/validation/`, `data/reference/net3/validation-detailed/` | Registro retroativo em §2 | **Feita** (trabalho equivalente, `49cd26f`; registrada nesta spec) | M1 (registro) |
| **TNET3-02** | Manifesto reprodutível e execução experimental controlada (CA-017) | Simulação e Análise | TNET3-01, T05-02 | Manifestos de validação existentes; `src/simulation/wntr_adapter.py` e `tests/test_net3_experiment_manifest.py` com T05-02/T05-10 | Experimento com alterações registra origem/hash, unidades, contagens, condições, parâmetros, semente, motor, alterações e falhas; sem o arquivo, fica bloqueado | **Parcial**: referência sem alterações coberta por `validation-detailed` e `reference-v1`; execução com alterações inexistente | M8 |
| **TNET3-03** | Preparação completa `reference-v1` (CA-021) | Simulação e Análise | TNET3-01 | `src/simulation/preparation.py`, `tools/prepare_net3.py`, `data/prepared/net3/reference-v1/`, `tests/test_hydraulic_preparation.py` | 6 testes verdes; manifesto `passed`; 169 amostras, 16.393 linhas de nó, 20.111 de ligação | **Feita** (`0e6d380`) | — |
| **TNET3-04** | Núcleo determinístico do relógio | Simulação e Análise | TNET3-03 | `src/replay/clock.py`, `tests/test_replay_clock.py`, `tests/test_replay_clock_persistencia.py` | `ReplayClock.reidratar`, `falhar`, `encerrar` (v2), parâmetros 60/3600 explícitos (DEC-017), os 6 testes atuais continuando verdes | **Concluída** (M2, passo 1; `git log --grep TNET3-04`): os 6 testes de `test_replay_clock.py` sem edição e 19 novos em `test_replay_clock_persistencia.py` | M2 |
| **TNET3-05** | Spec, plan e tasks da reprodução temporal (C-44) | Especificação e Produto | T00-06 | `docs/specs/F11-reproducao-temporal/{spec,plan,tasks}.md`; linha nova em `docs/specs/README.md` | TNET3-01…12 formalizadas, rastreadas a RF-016/RF-012 e CA-019/CA-021, com registro retroativo da TNET3-01 | **Concluída** (M1, passo 1; `git log --grep TNET3-05`) | M1 |
| **TNET3-06** | Padrões seguros dos utilitários Net3 (C-26) | Simulação e Análise | — | `tools/validate_net3.py` | `--output` obrigatório e sempre diretório novo; `--acquire` não dispara validação num diretório existente; teste manual registrado com saída fora do repositório | Concluída (`git log --grep TNET3-06`) | M1 |
| **TNET3-07** | Esquema PostgreSQL do replay | Dados e Integração | TOP-05 | `migrations/versions/0001_replay_temporal.py` (Alembic, SQL explícito) com grants aos papéis do bootstrap; `contracts/replay-temporal.md` v2 (DEC-041) | 7 tabelas (4 `hydraulic_*`, `replay_runs` com `encerrada`, `replay_releases`, `replay_transitions`), função imutável `id_canonico(tipo, nativo)`, views `security_barrier` com o ID canônico sem depender da `network_elements` (DEC-030) e grants `app`/`worker`/`prep`; `test_pg_replay_views.py` prova que o papel de aplicação não lê as tabelas-base e que `id_canonico` coincide com `src/domain/ids.py` nos 216 elementos | Concluída (M1, passo 7; `git log --grep TNET3-07`). **Ressalva:** a paridade do `id_canonico` foi verificada contra a tabela de prefixos da DEC-030 declarada no teste; a comparação com `src/domain/ids.py` fica pendente até a TCV-02.a (M3), quando o módulo existir (`PROJECT_STATE.md` §6, "Referência do `id_canonico`"). Revisão independente do M1 (REV-M1): a revisão `migrations/versions/0001a_replay_ativo_pendente.py` corrige a ordem de `v_replay_ativo` (a execução ativa, inclusive `pendente`, e depois a mais recente; spec §6.2 e §6.4) | M1 |
| **TNET3-08** | Importação transacional e append-only da preparação | Dados e Integração | TNET3-07, T00-18 | `src/replay/preparacao.py`, `src/persistence/postgres/replay.py` (`PreparationRepository`), `tools/importar_preparacao.py`, `src/simulation/preparation.py` gravando JSON com LF | `test_replay_preparacao.py`, `test_contrato_replay.py` e `test_pg_repositorios.py`: aceita `reference-v1` (169/97/119/16.393/20.111); recusa status ≠ `passed`, hash divergente, contagem errada e reimportação; rollback total; `manifest_sha256` = SHA-256 dos bytes LF versionados com normalização CRLF→LF em memória (`331762ce…` nesta cópia CRLF); **sem** `-text` nos manifestos já versionados e **sem** regravar a cópia de trabalho (`git status` limpo; DEC-041) | Concluída (M1, passo 8; `git log --grep TNET3-08`) | M1 |
| **TNET3-09** | Serviço transacional do replay | Simulação e Análise | TNET3-04, TNET3-08 | `src/services/replay_service.py` (`ReplayService`), `src/domain/replay.py` | `test_replay_service.py` (memória) e `test_pg_repositorios.py` (PostgreSQL): `SELECT FOR UPDATE` + `revision`; liberações, cursor e revisão na mesma transação; tick repetido não duplica; duas conexões concorrentes produzem um único efeito; transição para `falhou` e, pelo `encerrar`, para `encerrada`; relógio real que recua é registrado e pulado, sem levar a `falhou`; novo início exige novo ID (CA-052) | **Concluída** (M2, passo 2; `git log --grep TNET3-09`): `ReplayService` (`criar`, `aplicar_controle`, `liberar`, `falhar`) sobre a porta `ReplayRepository` (`src/persistence/ports.py`, `memory.py`, `postgres/replay.py`); 21 testes em `test_replay_service.py` (memória) e o mesmo mixin + 3 do banco em `test_pg_repositorios.py`. Antes da fila (TOP-01), os métodos recebem argumentos explícitos; `pedir`/`registrar_liberacoes_devidas` ficam para a TOP-01/TOP-06, `estado_ativo` para a TNET3-10 e as entradas (a) e (c) em `falhou` para a partida pela CLI (TOP-07) e a ingestão (TNET3-12) (`PROJECT_STATE.md` §8) | M2 |
| **TNET3-10** | Consultas restritas ao cursor | Dados e Integração | TNET3-09 | `ReplayReadRepository` (`src/persistence/postgres/replay.py`), views `v_replay_*`/`v_resultados_*_liberados` e `ReplayService.estado_ativo` | `test_pg_replay_views.py`: índice maior que o cursor nunca é devolvido, nem pelo serviço nem pelas views (RNF-014); estado, instante simulado e última atualização expostos para a UI | **Concluída** (M2, passo 3; `git log --grep TNET3-10`): porta `ReplayReadRepository` (`src/persistence/ports.py`) com `ReplayLeituraPostgres` (só as 5 views `security_barrier`, pelo login `aquagraph_app_login`) e `ReplayLeituraMemoria`; `ResultadoNoLiberado`/`ResultadoLigacaoLiberado` em `src/domain/replay.py`; `ReplayService.estado_ativo`. Views da 0001/0001a sem revisão nova. Mixin `ContratoReplayLeitura`: 8 testes na memória (+5 próprios) e no PostgreSQL (+1), e 2 testes sobre a liberação plantada além do cursor em `test_pg_replay_views.py` | M2 |
| **TNET3-11** | Topologia Net3 exportada pelo adaptador WNTR (entrada do gerador de mocks) | Simulação e Análise | TCV-02 | `src/simulation/wntr_adapter.py` (versão inicial: construtor e `export_topology`), `tools/export_net3_topology.py`, `data/prepared/net3/topologia-v1/` (com `-text` desde a criação) | `test_net3_topology.py`: 97 nós e 119 ligações; hash conferido com `provenance.json`; coordenadas de desenho com `crs=None`; DN, extensão e cotas em SI; tipos WNTR mapeados para `N-`/`TQ-`/`RSV-`/`T-`/`B-` (DEC-030); nenhum `import wntr` fora de `src/simulation` | Planejada | M3 |
| **TNET3-12** | Ingestão da liberação: leituras e eventos derivados | Simulação e Análise | TNET3-09, TOP-06, TOP-08, TCV-04, TMOCK-04, T01-03 | `src/services/simulated_telemetry.py` (`ingerir`, `readings`), chamado pelo handler da `liberacao_replay` | `test_simulated_telemetry.py`: ao fim da reprodução, 1.014 leituras (821 disponíveis, 193 indisponíveis: S-002 169 e S-003 24, nas lacunas recorrentes) e 42 eventos derivados `informativo`; `origem="simulada"`, classe `simulado`; lacuna do perfil vira leitura indisponível, sem valor inventado; nada além do cursor; `ingested_at` preenchido (DEC-035, DEC-041) | Planejada | M4 |

## 2. Registro retroativo da TNET3-01

A TNET3-01 não aparecia em nenhum documento (cap. 5 §5.3.3, evidência E5), mas o trabalho
equivalente foi feito e versionado antes deste plano. Este registro o formaliza, **sem refazê-lo**.

| Item | Registro |
|---|---|
| Entrega | Obtenção, inspeção e validação da Net3 (PND-010/016; `docs/implantacao.md` §5.1, passos 1–9) |
| Commit | `49cd26f` — "feat(net3): add verified hydraulic reference and evidence" (2026-11-01) |
| Arquivos | `implement/tools/validate_net3.py`; `implement/data/reference/net3/` (`Net3.inp`, `provenance.json`, `LICENSE-WNTR.md`, `README.md`, `.gitattributes`); evidências `validation/` e `validation-detailed/` (manifesto, relatório EPANET e resumo SI) |
| Origem | Cópia da biblioteca do WNTR 1.5.0 instalado (`wntr/library/networks/Net3.inp`), conferida com o `RECORD` da distribuição; commit upstream `null` (a distribuição não informa) |
| Integridade (conferida em 2026-11-02, só leitura) | `sha256sum Net3.inp` = `ea3e825c4fef0b5cba47fb06301bc85253f18b6364dc96c44d9fb492c40faa52`, igual a `provenance.json` e a `input_sha256`/`network_version` do manifesto `validation-detailed`; o `.inp` tem `-text` |
| Inspeção | `counts_observed`: 92 junções, 2 reservatórios, 3 tanques (97 nós), 117 tubulações, 2 bombas, 0 válvulas (119 ligações), 216 elementos, 5 padrões, 2 curvas, 18 controles |
| Validação | Os dois manifestos (`validation/` e `validation-detailed/`) com `status = "passed"`, `warnings` e `failures` vazios e `random_seed = null`; EPS de 169 amostras horárias (0 a 604.800 s); `timeseries_summary_si.csv` com SHA-256 `179d8f65…0455` idêntico nas duas execuções; 8 amostras de pressão negativa no nó 10 preservadas (mínimo −0,6586 m em 169.200 s) |
| Reexecução | Na sonda de ambiente do planejamento (cap. 5 §5.3.1, E6), `validate_net3.py` foi reexecutado em diretório novo fora do repositório, com o mesmo resumo SHA `179d8f65…`. Esse material não é versionado (`PROJECT_STATE.md` §3); a evidência versionada é a do commit `49cd26f` |
| Limites | Não é adaptador do produto nem execução experimental com alterações (isso é a TNET3-02). Até a TNET3-06, o `--output` padrão apontava para `validation/`, que já existe; desde ela, o diretório de saída é obrigatório e sempre novo, e a recusa vem antes do `--acquire` (C-26) |
| Critérios atendidos | Parte de CA-021 (origem, versão, data, hash, licença, unidades, elementos, padrões, controles, duração e passos registrados) e pré-condição de CA-017 |

## 3. Rastreabilidade

| Requisito | CA | Tarefas (implementação → verificação) | Testes | Marco |
|---|---|---|---|---|
| RF-016 | **CA-019** | TNET3-04, TNET3-07…TNET3-10, TOP-06, TOP-07, TUI-04 → TVAL-01, TVAL-02 | `test_replay_clock.py` (existente), `test_replay_service.py`, `test_pg_replay_views.py`, `test_e2e_replay_pg.py`, `test_ui_replay_bar.py`, `test_ui_tela1.py` | M2, M5 |
| RF-012 | **CA-021** | TNET3-01, TNET3-03, TNET3-08 → TNET3-08 | `test_hydraulic_preparation.py` (existente), `test_replay_preparacao.py` | M1 |
| RF-012 | CA-017 | TNET3-01, T05-02, T05-10 → TNET3-02 | `test_net3_experiment_manifest.py`, `test_simulation_task.py` | M8 |
| RF-001, RF-014 | CA-040 | TNET3-08 (preparação); T01-12 (mocks) → T01-10 | `test_replay_preparacao.py`, `test_ingestion_task.py` | M1, M4 |
| RF-014 | CA-041 | TNET3-09, TOP-01, TOP-06 → TVAL-01, TVAL-06 | `test_e2e_replay_pg.py`, `test_task_queue.py`, `test_operacao_local.py` | M2, M14 |
| RF-016 | CA-051 | TNET3-10, TUI-04 | `test_ui_replay_bar.py`, `test_e2e_replay_pg.py` | M2, M5 |
| RF-016, RF-017 | CA-052 | TNET3-09, T05-09 → TVAL-03 | `test_replay_service.py`, `test_simulation_isolation.py` | M2, M10 |
| RNF-014 | CA-019 | TNET3-10, TVAL-02 | `test_pg_replay_views.py`, `test_ui_tela1.py` | M2, M5 |
| RNF-013 | CA-019, CA-021 | TNET3-08 | `test_replay_preparacao.py` | M1 |

Fonte: `docs/plano/05-marcos.md` §5.7.2 (matriz prevista). A matriz verificada é o relatório de
aceite de cada marco (`implement/reports/aceite/Mx.md`, T00-14).

## 4. Diagrama de dependências

```mermaid
flowchart TD
    N01["TNET3-01: obter e validar Net3 (feita)"]
    N02["TNET3-02: experimento controlado (parcial)"]
    N03["TNET3-03: preparação reference-v1 (feita)"]
    N04["TNET3-04: núcleo do relógio"]
    N05["TNET3-05: esta spec"]
    N06["TNET3-06: utilitários seguros"]
    N07["TNET3-07: esquema 0001"]
    N08["TNET3-08: importação"]
    N09["TNET3-09: ReplayService"]
    N10["TNET3-10: consultas ≤ cursor"]
    N11["TNET3-11: topologia-v1"]
    N12["TNET3-12: ingestão"]
    TOP05["TOP-05: migrações e acessos"]
    T0018["T00-18: portas e bootstrap"]
    TOP06["TOP-06: worker e agendador"]
    T0502["T05-02: adaptador WNTR"]
    TCV02["TCV-02: identidade e topologia"]
    TCV04["TCV-04 / TMOCK-04 / T01-03 / TOP-08"]

    N01 --> N03 --> N04 --> N09
    N01 --> N02
    T0502 --> N02
    TOP05 --> N07 --> N08 --> N09 --> N10
    T0018 --> N08
    TCV02 --> N11
    N09 --> N12
    TOP06 --> N12
    TCV04 --> N12
```

## 5. Tarefas de outras trilhas que completam os critérios desta spec

| ID | Entrega | Marco |
|---|---|---|
| TOP-03, TOP-04, TOP-05 | Instância verificada, driver e conexão, migrações, bootstrap, `aquagraph_test` e `CasoPostgres` | M1 |
| T00-18 | Portas de persistência, repositórios em memória e `bootstrap.py` | M1 |
| TOP-01 | Fila `AnalyticalTask` com `liberacao_replay` e `controle_replay` (contrato §5.4/§5.5 v2) | M2 |
| TOP-06 (.a–.d), TOP-07, TOP-15 | Worker, agendador, lançador, `replay_ctl.py`, logs, heartbeats e `estado_operacional()` | M2 |
| TUI-02, TUI-04 | Faixa mínima (M2) e completa (M5) | M2, M5 |
| TVAL-01, TVAL-02, TVAL-03 | E2E do replay com banco; Tela 1 sem dado futuro; isolamento da Tela 2 | M2, M5, M10 |
| T05-02, T05-09, T05-10 | Adaptador WNTR, persistência de cenários e execução como tarefa | M8 |
