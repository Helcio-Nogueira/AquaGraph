# Estratégia de testes e validação

| Campo | Valor |
|---|---|
| **Status** | Vigente — reescrito na T00-10 (2026-11-02) |
| **Fontes** | `docs/plano/02-arquitetura.md` §2.6.7 e §2.8; `docs/plano/05-marcos.md` §5.5.3, §5.7.2 e §5.10; `docs/decisoes.md` DEC-021 (item 3), DEC-023, DEC-025, DEC-026 (item 3), DEC-027 (item 4) e DEC-032 |
| **Dono** | Papel 5 — Validação (`agents/README.md`) |

> Este documento descreve o processo real de testes do AquaGraph. Ferramentas e auxiliares que ainda
> não existem no repositório estão marcados com a tarefa que os cria (ex.: "[T00-12]"). Até essa tarefa
> ser concluída, o item é **planejado**, não disponível. Estado de hoje: **22 testes** em 4 arquivos
> (`test_data_store.py` 7, `test_hydraulic_preparation.py` 6, `test_incerteza_cadastral.py` 3,
> `test_replay_clock.py` 6).

---

## 1. Princípios

- Verificar comportamento observável e invariantes de dados, não detalhes internos.
- **Teste pulado nunca é relatado como passado** (cap. 2 §2.8.4).
- Nenhum dado de teste se apresenta como medição real (AGENTS.md §2, regra 8). Fixtures são sintéticas e identificadas como tal.
- Demonstração não é validação operacional (AGENTS.md §2, regra 10). Um CA verificado com a Net3 ou com mocks é registrado como "Verificado em demonstração (Net3 simulada + dados sintéticos) — não é validação operacional" (DEC-023).
- Resultados não são inventados (AGENTS.md §2, regra 11): o que não foi executado é declarado "não executado", com o motivo.

## 2. Executor e ambiente

- **Executor:** `unittest`, da biblioteca padrão (DEC-027, item 4). O pytest 9.2.0 instalado no venv é **opcional**: não entra em `requirements.txt` e nenhum teste importa `pytest`.
- **Python:** o venv externo ao OneDrive, com Python 3.12.x (DEC-025). Nesta máquina: `C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe`. O `python` do PATH é 3.13 e **não** deve ser usado.
- **Diretório de execução:** sempre `implement/`, a raiz Python (DEC-024). Os testes ficam em `implement/tests/test_*.py`, sem `__init__.py`, e importam o código com `from src.<pacote> import …`.
- **`-B`** em todo comando, para não gerar `__pycache__` dentro do OneDrive.
- **Auxiliares comuns:** `tests/apoio.py` [T00-12; ampliado em T00-18, TOP-04/05 e TUI-02] reúne `rastreia()`, `pg_disponivel()`, `CasoPostgres`, `CasoUI`, `contexto_memoria()`, `fixture()` e fábricas sintéticas. É importado como `from apoio import …`, o que exige rodar por `discover -s tests`; um arquivo único roda com `-p`.

## 3. Comandos

Git Bash, a partir da raiz do repositório (cap. 2 §2.8.4):

```bash
cd implement
# suíte completa (hoje: 22 testes; ~12–38 s nesta máquina)
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
# um arquivo
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -p "test_arquitetura.py" -v
# fechamento de marco: integração PostgreSQL obrigatória (pulado ≠ aprovado)
AQUAGRAPH_EXIGIR_PG=1 /c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/matriz_ca.py --marco M1   # sai com 1 se um CA de saída do M1 não passou
```

PowerShell 5.1, a partir de `implement/` (mesmos comandos):

```powershell
$py = 'C:\Users\lucas\.venvs\aquagraph\Scripts\python.exe'
& $py -B -m unittest discover -s tests -v
& $py -B -m unittest discover -s tests -p "test_arquitetura.py" -v
$env:AQUAGRAPH_EXIGIR_PG = '1'; & $py -B -m unittest discover -s tests -v; Remove-Item Env:AQUAGRAPH_EXIGIR_PG
```

Disponibilidade:

| Comando | Disponível |
|---|---|
| Suíte completa e arquivo único (`-p`) | Hoje |
| `-p "test_arquitetura.py"` | A partir da T00-12 (o arquivo ainda não existe; o exemplo vale para qualquer `test_*.py`) |
| `AQUAGRAPH_EXIGIR_PG=1` | Só tem efeito a partir dos primeiros testes de PostgreSQL (TOP-04/TOP-05, M1) |
| `tools/matriz_ca.py` | A partir da T00-14 |

No PowerShell 5.1, não use `python -c` com aspas nem o redirecionamento `>` para gerar arquivos (sai em UTF-16); prefira scripts `.py`.

## 4. Níveis

Tabela do cap. 2 §2.8.1, com a coluna "Situação" acrescentada para indicar o que já existe.

| Nível | Onde | Banco | Ferramenta | Exemplo | Situação |
|---|---|---|---|---|---|
| Unidade | `test_<modulo>_*.py`, funções puras e serviços | memória | unittest | `test_scenario_diff`, `test_normalization` | Existe (`test_replay_clock`, `test_data_store`, `test_incerteza_cadastral`) |
| Contrato | `test_contrato_*.py`, mixin de repositórios | memória e PG | unittest + leitura de `contracts/*.md` | `test_contrato_modelos`, `test_repositorios_memoria` | Planejado [T00-13, T00-18] |
| Integração PostgreSQL | `test_pg_*.py` | `aquagraph_test`, schema temporário | unittest + `CasoPostgres` | `test_pg_replay_views`, `test_pg_task_queue` | Planejado [TOP-04, TOP-05; M1] |
| Hidráulica real | `test_hydraulic_preparation`, `test_wntr_adapter` | — | WNTR 1.5.0 (EPS real em diretório temporário) | referência intacta; bomba sem velocidade | Existe (`test_hydraulic_preparation`) |
| UI | `test_ui_*.py` | memória | `streamlit.testing.v1.AppTest`, sem nova dependência | contexto injetado por `session_state`, textos canônicos, ausência de zero em pendente | Planejado [TUI-02; M2] |
| E2E de fluxo | `test_full_cycle.py`, `test_e2e_replay_pg.py` | memória e PG | unittest + `InlineExecutor` + relógio injetado | Detecta → Localiza → Investiga → Prioriza → Aprende | Planejado [T08-07, TVAL-01] |
| Arquitetura | `test_arquitetura.py` | — | ast | cap. 2 §2.3.3 | Planejado [T00-12] |

A árvore completa de `implement/tests/`, com a tarefa que cria cada arquivo, está no cap. 2 §2.2.5.

## 5. Convenções

- **Arquivos.** Os nomes das specs são preservados (cap. 2 §2.2.5). Testes novos seguem `test_<área>.py`; os que dependem de PostgreSQL usam o prefixo `test_pg_`; os de UI, `test_ui_`.
- **Métodos.** `test_<funcionalidade>_<cenário>_<resultado_esperado>` (`agents/README.md`). Exemplo: `test_trecho_incompleto_exibe_desconhecido_sem_zero`. A regra vale para os testes novos (`docs/plano/05-marcos.md` §5.10.2, item 3).
- **Dados.** Fixtures sintéticas em código ou em `tests/fixtures/`. Os mocks do produto vêm do gerador. Nenhum dado de teste se apresenta como medição real (AGENTS.md §2, regra 8).
- **Relógio.** Sempre injetado. Nenhum teste dorme 60 s.
- **Helpers.** `tests/apoio.py` é importado como `from apoio import …` (seção 2).
- **Saídas.** Testes e verificações gravam em diretório temporário fora do repositório. `validate_net3.py` e `prepare_net3.py` só escrevem num `--output` novo; nunca rode `--acquire` sem necessidade.

### 5.1 Testes de UI com `AppTest`

A UI (Streamlit) é testada com `streamlit.testing.v1.AppTest`, que vem com o Streamlit fixado e dispensa pacote extra (DEC-027). Regras do cap. 2 §2.8.2 [a partir da TUI-02]:

- Use caminho absoluto: `AppTest.from_file(str(Path(__file__).resolve().parents[1] / "src/ui/app.py"))`. Caminhos relativos são resolvidos contra o arquivo de teste.
- Injete o contexto antes do `run()`: `at.session_state["_aquagraph_contexto"] = contexto_memoria(cursor=24)`.
- Herde `CasoUI` (`tests/apoio.py`), cujo `setUp` chama `st.cache_data.clear()` e `st.cache_resource.clear()`: o cache é global ao processo, e o AppTest roda todos os testes no mesmo processo. As chaves de cache da UI incluem `ctx.identidade` (cap. 4 §4.5.6).
- Navegue com `at.switch_page("pages/tela2_simulacao.py")` ou clicando no botão.
- Testes de UI rodam no perfil `memoria`, sem PostgreSQL (cap. 2 §2.6.7).

## 6. Banco de teste isolado (PostgreSQL)

Vale a partir do M1 (TOP-04, TOP-05). Fontes: cap. 2 §2.6.7 e DEC-026, itens 3 e 4.

| Situação | Como roda | O que cobre |
|---|---|---|
| **Sem PostgreSQL** (sempre) | Perfil `memoria`: `RepositoriosMemoria`, `InlineExecutor`, relógio injetado | Domínio, serviços, replay (núcleo e serviço), fila, worker (ciclo), UI (AppTest) e E2E de fluxo |
| **Com PostgreSQL** (`test_pg_*`, `test_e2e_replay_pg`) | Banco **`aquagraph_test`**, nunca `aquagraph_dev`, acessado pelo `pgpass-processos.conf` (DEC-026, item 4). Schema `t_<classe>_<uuid8>` criado no `setUpClass` com `alembic upgrade head` e removido com `DROP SCHEMA … CASCADE` no `tearDownClass`; engines com `NullPool` e `dispose()` no `tearDownClass` | Paridade dos repositórios (mesmo mixin), SKIP LOCKED, unicidade, gatilhos append-only, RLS por tipo, views não-futuro, privilégios por `SET ROLE aquagraph_app` e pelo login `aquagraph_app_login`, COPY da preparação; conexões de `aquagraph_dev` em `pg_stat_activity` voltam ao número inicial ao fim da classe |
| PostgreSQL indisponível | `unittest.SkipTest("PostgreSQL indisponível …")`. Com `AQUAGRAPH_EXIGIR_PG=1`, o teste **falha** em vez de pular | Nenhum teste pulado conta como aprovado. A evidência de marco roda com `AQUAGRAPH_EXIGIR_PG=1` |

Regras:

- Os testes de integração herdam `CasoPostgres` (`tests/apoio.py`) e usam o banco `aquagraph_test`, criado pelo bootstrap (`tools/db_bootstrap.py`, TOP-05) e acessível pelo arquivo de senhas dos processos. **Pulam com motivo explícito** quando o servidor está parado e **falham** com `AQUAGRAPH_EXIGIR_PG=1`.
- O fechamento de um marco que dependa do banco exige que esses testes **rodem**, não que sejam pulados. Uma tarefa que toca o banco não pode ter teste de banco pulado (`docs/plano/05-marcos.md` §5.10.2, item 3).
- Os testes **nunca** ligam o servidor. Ele é ligado e desligado só por `tools\postgres_dev.ps1 -Action Start|Stop|Check` (DEC-026, item 3).
- Nenhum teste recebe o `pgpass.conf` do setup (que tem a senha do superusuário). `PGPASSFILE` aponta para `pgpass-processos.conf`, fora do repositório; nenhuma credencial vai para o Git.
- Orçamento de conexões: `NullPool` nos testes, com `engine.dispose()` ao fim de cada classe (DEC-026, item 6).

Resumo do auxiliar (cap. 2 §2.6.7):

```python
# tests/apoio.py (resumo)
class CasoPostgres(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not pg_disponivel():                       # conecta em aquagraph_test com timeout de 2 s; resultado memorizado
            if os.environ.get("AQUAGRAPH_EXIGIR_PG") == "1":
                raise AssertionError("PostgreSQL exigido (AQUAGRAPH_EXIGIR_PG=1) e indisponível")
            raise unittest.SkipTest("PostgreSQL indisponível em 127.0.0.1:55432")
        cls.schema = f"t_{cls.__name__.lower()[:20]}_{uuid.uuid4().hex[:8]}"
        migrar(cls.schema)                            # alembic.command.upgrade(cfg, "head") com attributes["schema"]
        cls.contexto = contexto_postgres(cls.schema, papel="aquagraph_worker", sem_pool=True)   # NullPool
    @classmethod
    def tearDownClass(cls):
        remover_schema(cls.schema)
        cls.contexto.descartar_engines()              # engine.dispose(); pg_stat_activity volta ao número inicial
```

## 7. Rastreio CA → teste

### 7.1 Tag de CA

Todo teste que verifica um critério de aceite leva a **tag de CA** junto do próprio teste:

- **Forma executável (canônica):** o decorador `@rastreia("CA-007", "T04-06")` de `tests/apoio.py` [T00-12]. O primeiro argumento é o alvo; o segundo, o ID da tarefa. Alvos aceitos: `CA-NNN`, `RNF-NNN` e `AGENTS-3.x` (regras do AGENTS.md §3, usadas pelo `test_arquitetura`). A numeração dos CAs vem da DEC-023.
- **Docstring:** a docstring do teste descreve, em linguagem natural, o cenário do CA que ele verifica. Ela é leitura para pessoas; para a matriz, só conta o decorador.

```python
from apoio import rastreia

class TestIndistinguivel(unittest.TestCase):
    @rastreia("CA-007", "T04-06")
    def test_hipoteses_sem_diferenca_mensuravel_marca_indistinguiveis(self):
        """CA-007: hipóteses sem diferença mensurável nos sensores são marcadas como indistinguíveis."""
```

(Exemplo ilustrativo de forma; o teste real do CA-007 é criado na T04-06.)

Hoje nenhum dos 22 testes tem tag de CA: o decorador só passa a existir na T00-12.

### 7.2 Matriz e relatório de aceite

`tools/matriz_ca.py` [T00-14] lê os testes por `ast` e gera a matriz em `implement/reports/matriz-ca.md` (ou `--saida`). Saída:

- **sem `--marco`:** relatório informativo, sai com 0; CA sem teste aparece como "sem teste";
- **com `--marco Mx`:** sai com **1 só** quando um CA listado como critério de saída de Mx em `implement/config/marcos.toml` não tem teste aprovado **ou** tem teste pulado; os demais CAs aparecem como "sem teste" ou "fora do marco" sem afetar o código de saída;
- em qualquer modo, alvo de `@rastreia` inexistente (ex.: `CA-999`) é listado como "alvo inválido" e, com `--marco`, também faz sair com 1.

O `test_matriz_ca` cobre os dois modos (linha de base do M0 sai com 0 mesmo com os CAs de produto sem teste; marco com CA de saída sem teste ou pulado sai com 1). No fechamento de marco, o relatório vai para `implement/reports/aceite/<marco>.md`:

```bash
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/matriz_ca.py --marco Mx --saida reports/aceite/Mx.md
```

### 7.3 Matriz prevista

Copiada do cap. 2 §2.8.3. É a matriz **prevista**; o relatório de aceite de cada marco é a matriz **verificada** (`docs/plano/05-marcos.md` §5.7.2).

| CA | Teste(s) | Nível |
|---|---|---|
| CA-001 contexto único net3 | `test_sector_switch.py`, `test_ui_tela1.py` | serviço + UI |
| CA-002 cadastro incompleto | `test_pipe_incomplete.py`, `test_ui_tela1.py` | serviço + UI |
| CA-003 leitura desatualizada | `test_reading_stale.py` | serviço (tempo simulado) |
| CA-004 sensor sem comunicação | `test_alert_service.py` | serviço |
| CA-005 sem vínculo preservado | `test_integration.py`, `test_ui_tela1.py` (painel Integração) | integração + UI |
| CA-006 cenário pendente | `test_scenario_pending.py`, `test_ui_tela2.py` | serviço + UI |
| CA-007 hipóteses indistinguíveis | `test_indistinguishable.py` | serviço (WNTR real) |
| CA-008 sensor sem ganho | `test_sensor_no_gain.py` | serviço |
| CA-009 incompleto não reduz prioridade | `test_priority_incomplete.py` (+ `test_priority_explain.py`) | serviço |
| CA-010 inspeção inconclusiva | `test_inspection_inconclusive.py` | serviço |
| CA-011/012/013 assistente | `test_assistant_integration.py` | serviço (cliente LLM falso **identificado como falso**) |
| CA-014/015 F10 | `test_detection_split.py`, `test_localization_uncertainty.py` | análise |
| CA-016 ActiveSensing | `test_active_sensing.py` (T06-08; RF-011 incluído pela DEC-046; adiável só com registro) | serviço |
| CA-017 manifesto reprodutível | `test_hydraulic_preparation.py` (existe), `test_replay_preparacao.py` | hidráulica + contrato |
| CA-018 allowlist e fallback | `test_assistant_tools.py` (T09-07) | serviço |
| CA-019 (§2) replay determinístico | `test_replay_clock*.py`, `test_replay_service.py`, `test_pg_replay_views.py`, `test_e2e_replay_pg.py` | unidade → E2E PG |
| CA-020 (§2) isolamento da Tela 2 | `test_simulation_isolation.py` | serviço + PG |
| CA-021 (§2) preparação e proveniência | `test_hydraulic_preparation.py`, `test_wntr_adapter.py` | hidráulica |
| CA-022 (§2) coerência dos mocks | `test_gerador_mocks.py` | unidade |
| CA-037 tarefa atômica | `test_task_queue.py`, `test_pg_task_queue.py` | unidade + PG |
| CA-038 núcleo sem notebook | `test_nucleo_sem_assistente.py` | integração |
| CA-039 rotinas sem navegador | `test_scheduler.py` | integração |
| CA-040 reimportação | `test_integration.py`, `test_pg_repositorios.py` (preparação) | integração |
| CA-041 reinício e recuperação | `test_worker.py`, `test_pg_task_queue.py` | integração |
| CA-042 falha ≠ ausência | `test_alert_service.py`, `test_ui_tela1.py` | serviço + UI |
| CA-043 simulação longa | `test_worker.py` (limite e kill do filho), `test_ui_tela2.py` (status) | integração + UI |
| CA-044, CA-046 sem SLM | `test_ui_tela2.py`, `test_ui_shell.py` | UI |
| CA-045 notebook desconectado | `test_worker.py` (o worker não depende do assistente) | integração |
| CA-047 endpoint privado | `test_llm_client.py` (timeout, semáforo, token). A rede privada fica **a verificar na VPS** | unidade |
| CA-048…CA-054 | `deploy/` + checklist. **Não executáveis localmente** (Docker ausente; deploy não autorizado) | documental |

O rastreio completo RF/RNF → feature → CA → tarefa → teste fica em `docs/plano/05-marcos.md` §5.7.2; os itens fora da execução local, em §5.7.3.

## 8. Guardas permanentes

Dois testes protegem a arquitetura e o contrato e precisam estar verdes em todo passo (`docs/plano/05-marcos.md` §5.10.2, item 4):

- **Conformidade contrato ↔ `models.py`** — `tests/test_contrato_modelos.py` [T00-13] (DEC-032, itens 1 e 3). Lê as tabelas de campos de `contracts/README.md` §2 e compara com as dataclasses de `src/domain/models.py`: nome, obrigatoriedade, nulabilidade e enum. Falha em qualquer divergência silenciosa (C-28). Quando o contrato v2 trouxer o status de versão por seção ("v2 aplicada (TCV-xx)" ou "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx"), o teste lê essa linha e compara a seção com as dataclasses **da versão vigente**. Uma mudança de contrato atualiza, no mesmo commit, o contrato, `models.py`, os testes e os exemplos (AGENTS.md §3, regra 7).
- **Arquitetura** — `tests/test_arquitetura.py` [T00-12]. Verifica por `ast`, sem dependência nova, as regras de dependência entre camadas (cap. 2 §2.3 e `docs/plano/05-marcos.md` §5.4.9), ligadas às regras do AGENTS.md §3 (alvos `AGENTS-3.x`).

## 9. Evidência de cada passo

A evidência de cada passo (AGENTS.md §4) registra (cap. 2 §2.8.4):

- o comando;
- as contagens `Ran N`, `OK`/`FAILED` e `skipped=K`;
- a matriz CA quando houver mudança de critério.

Teste pulado nunca é relatado como passado. Verificações que não rodaram aparecem como "não executado", com o motivo (`docs/plano/05-marcos.md` §5.10.2, item 10). O formato do relatório do passo, no `PROJECT_STATE.md` §8 e na mensagem de commit, está em `docs/plano/05-marcos.md` §5.11.

No **fechamento de marco** (`docs/plano/05-marcos.md` §5.5.3):

1. rodar a suíte com `AQUAGRAPH_EXIGIR_PG=1` (a partir do M1);
2. gerar o relatório de aceite com `tools/matriz_ca.py --marco Mx --saida reports/aceite/Mx.md`; se algum CA de saída do marco não tiver teste aprovado ou tiver teste pulado, o comando sai com 1 e o marco não fecha;
3. registrar, no relatório do marco (`implement/reports/marcos/Mx.md`), trechos reais da saída e a lista de testes pulados (zero nos de banco).

O processo de desenvolvimento em que esses testes se encaixam (ambiente, ciclo do passo, definição de pronto e commits) está em [development.md](development.md).
