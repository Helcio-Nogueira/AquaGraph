"""T00-18 (cap. 2 §2.5.1; DEC-040): portas de persistência (Protocolos) usadas por serviços e tarefas.

Camada "Persistência (portas)" do cap. 2 §2.3.1: só biblioteca padrão e `src.domain`/`src.replay`.
Os serviços (`src/services/`) e as tarefas (`src/tasks/`) conhecem a persistência **só** por este
módulo; as implementações (`memory.py`, `postgres/*`) são escolhidas pela raiz de composição
(`src/bootstrap.py`).

Estado: existem `EntityRepository` (entidades contratuais com histórico append-only; T00-18),
`PreparationRepository` (preparações hidráulicas validadas, append-only; TNET3-08), `ReplayRepository`
(escrita transacional do replay; TNET3-09), `ReplayReadRepository` (leitura restrita ao cursor; TNET3-10),
`TaskRepository` e `ArtifactRepository` (fila persistente e metadados de artefato; TOP-01), `HeartbeatRepository`
(sinais de vida dos processos, `process_heartbeats`; TOP-15) e o agregado `Repositorios` com `transacao()`. As demais portas do cap. 2 §2.5.1
dependem de tipos que ainda não existem no domínio e entram com a fatia que cria esses tipos,
estendendo este módulo, `memory.py` e o mixin de `tests/test_repositorios_memoria.py`:

| Porta (cap. 2 §2.5.1)        | Atributo em `Repositorios` | Tarefa que a acrescenta                         |
|------------------------------|----------------------------|-------------------------------------------------|
| `PreparationRepository`      | `preparacoes`              | TNET3-08 (`PreparacaoValidada`) — **feita**      |
| `ReplayRepository`           | `replay`                   | TNET3-09 — **feita** (sem `marcar_ingerida`/`marcar_analisada`: TNET3-12 e F10) |
| `ReplayReadRepository`       | `replay_leitura`           | TNET3-10 (views ≤ cursor) — **feita**            |
| `TaskRepository`             | `tarefas`                  | TOP-01 (`src/domain/tarefas.py`) — **feita**     |
| `ArtifactRepository`         | `artefatos`                | TOP-01 — **feita**                               |
| `ImportRepository`           | `importacoes`              | TOP-08.c (`src/domain/integracao.py`, TCV-04)    |
| `MappingRepository`          | `mapeamentos`              | TOP-08.c                                         |
| `NetworkElementRepository`   | `elementos`                | TOP-08.a                                         |
| `ScenarioRunRepository`      | `cenarios`                 | T05-09 (`src/domain/hidraulica.py`, T05-01)      |
| `HeartbeatRepository`        | `heartbeats`               | TOP-15 (`SinalProcesso`) — **feita**             |

Semântica comum (vale para toda implementação; o mixin de contrato verifica):
- Datas são `datetime` **com timezone**. O relógio é injetado (`Relogio`), nunca lido do sistema
  dentro do repositório.
- Entradas e saídas são cópias: alterar o objeto recebido ou devolvido não altera o repositório.
- Nada é sobrescrito nem apagado (imutabilidade do estado observado; DEC-040): uma mudança é uma
  nova versão.
- `Repositorios.transacao()` agrupa operações numa transação: se o bloco levanta exceção, nenhuma
  escrita feita dentro dele permanece.
"""

from collections.abc import Callable, Sequence
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Generic, Protocol, TypeVar, runtime_checkable

from src.domain.replay import (
    AmostraLiberada, EstadoReproducao, ResultadoLigacaoLiberado, ResultadoNoLiberado, TransicaoReproducao,
)
from src.domain.tarefas import TIPOS_TAREFA, AnalysisArtifact, AnalyticalTask, EventoTarefa
from src.replay.clock import ReplayClock
from src.replay.preparacao import PreparacaoValidada


E = TypeVar("E")

Relogio = Callable[[], datetime]
"""Relógio injetado (cap. 2 §2.5): devolve o instante atual **com timezone**."""

Transicao = Callable[[ReplayClock, datetime], tuple[ReplayClock, tuple[int, ...]]]
"""Transição pura do replay (cap. 2 §2.5.1): recebe o relógio reidratado e o instante, devolve o novo
relógio e os índices liberados (operações de `ReplayClock`: `start`, `tick`, `pause`, `falhar`…)."""

PROVENIENCIAS = ("real", "simulado", "sintetico", "ilustrativo")
"""Classes de proveniência do conjunto (DEC-033, eixo b). `real` não ocorre no MVP."""


@dataclass(frozen=True, kw_only=True)
class VersaoEntidade(Generic[E]):
    """Uma versão do histórico append-only de uma entidade contratual (cap. 2 §2.5.1)."""

    entidade: E
    versao: int                  # 1, 2, 3… por ID, sem lacunas
    proveniencia: str            # DEC-033: real | simulado | sintetico | ilustrativo
    motivo: str                  # por que a versão foi registrada (importação, correção de laudo…)
    registrado_por: str          # processo, ferramenta ou pessoa que registrou
    registrado_em: datetime      # instante do relógio injetado, com timezone
    lote_id: str | None          # lote de importação; None em versões que não vêm de lote


@runtime_checkable
class EntityRepository(Protocol):
    """Entidades contratuais (`src/domain/models.py`). IDs globalmente únicos entre todos os tipos.

    Nada é sobrescrito: cada mudança é uma nova versão (`append_version`), e a anterior continua
    consultável em `history`.

    `ate` é o instante simulado do cursor (não-futuro; cap. 2 A9, §2.5.1 e §2.6.3; RNF-014): com ele,
    só ficam visíveis as entidades cuja versão vigente tem instante de referência do evento
    (`instante_referencia`: o carimbo de tempo próprio de cada tipo, como `Leitura.timestamp` ou
    `Ocorrencia.timestamp_deteccao`) nulo ou `<= ate`. **Não** é o instante de registro
    (`registrado_em`, relógio de parede). O mapeamento tipo → campo de referência e o filtro entram
    na TOP-08.b (`entity_versions.instante_referencia`, `conversao.py` e `v_entidades_visiveis`),
    com a extensão de `memory.py` e do mixin; até lá, toda implementação levanta
    `NotImplementedError` para `ate` diferente de None.
    """

    def add(self, entity: object, *, proveniencia: str, motivo: str, registrado_por: str,
            lote_id: str | None = None) -> None:
        """Registra a versão 1. ID repetido (em qualquer tipo) -> ValueError, sem efeito."""
        ...

    def append_version(self, entity: object, *, motivo: str, registrado_por: str) -> int:
        """Registra uma nova versão de uma entidade existente do mesmo tipo e devolve o número dela.

        A proveniência é herdada da versão anterior; `lote_id` fica None. ID inexistente -> ValueError.
        """
        ...

    def get(self, entity_type: type[E], entity_id: str, *, ate: datetime | None = None) -> E | None:
        """Versão vigente (a última); None se o ID não existe nesse tipo. `ate` != None: TOP-08.b."""
        ...

    def list_entities(self, entity_type: type[E], *, setor_id: str | None = None,
                      ate: datetime | None = None) -> list[E]:
        """Versões vigentes do tipo, na ordem de registro da versão 1; `setor_id` filtra pelo campo."""
        ...

    def history(self, entity_type: type[E], entity_id: str) -> list[VersaoEntidade[E]]:
        """Todas as versões, da 1 à última; lista vazia se o ID não existe nesse tipo."""
        ...


@runtime_checkable
class PreparationRepository(Protocol):
    """Preparações hidráulicas validadas (`hydraulic_*`; cap. 2 §2.5.1 e §2.6.2; DEC-041, item 6).

    Append-only: uma preparação registrada nunca é substituída, alterada nem apagada.
    """

    def importar(self, preparacao: PreparacaoValidada) -> str:
        """Registra a preparação e todas as suas linhas numa **única transação** e devolve o ID.

        - Reimportação (mesmo ID ou mesmo `manifest_sha256`, com o mesmo conteúdo ou não) ->
          `PreparacaoJaRegistrada`, **sem nenhum efeito** (CA-040). Desvio registrado do cap. 2 §2.5.1
          ("mesmo hash -> no-op"): a spec F11 §6.1/§8, o M1 e a DEC-041 (item 6) pedem a recusa explícita.
        - Restrição violada (ex.: bomba com velocidade, tipo fora do enum, linha repetida) ->
          `PreparacaoInvalida`; erro no meio -> rollback total: nada da preparação fica registrado.
        - Objeto que não é `PreparacaoValidada` -> TypeError.
        """
        ...

    def obter(self, preparation_id: str) -> PreparacaoValidada | None:
        """A preparação registrada (com as linhas, `diretorio=None`), igual à importada; None se ausente."""
        ...


def conferir_transicao(atual: ReplayClock, novo: ReplayClock, liberadas: tuple[int, ...]) -> None:
    """O que toda implementação de `ReplayRepository.aplicar` confere antes de gravar (cap. 2 §2.5.1).

    O relógio devolvido é da mesma execução e as liberações são exatamente `cursor+1 … novo cursor`
    (contíguas, sem repetir nem pular; o cursor nunca recua). Violação -> ValueError, sem efeito.
    """
    if not isinstance(novo, ReplayClock):
        raise ValueError("a transição deve devolver um ReplayClock")
    if (novo.replay_id, novo.preparation_id, novo.sample_count) != (atual.replay_id, atual.preparation_id,
                                                                    atual.sample_count):
        raise ValueError("a transição devolveu o relógio de outra execução")
    if tuple(liberadas) != tuple(range(atual.cursor + 1, novo.cursor + 1)):
        raise ValueError(f"liberações {tuple(liberadas)} não são as contíguas de {atual.cursor} a {novo.cursor}")


def tem_efeito(atual: ReplayClock, novo: ReplayClock, liberadas: tuple[int, ...]) -> bool:
    """Se a transição precisa ser gravada: liberou amostras ou mudou o estado (ou o `erro`).

    Um tick que só acumula tempo ativo, sem liberar nada, **não** é gravado: em `executando` o tempo ativo
    cresce linearmente com o relógio real (`active_elapsed + (agora - last_real_at)`), então o próximo tick
    chega ao mesmo índice devido a partir do estado gravado. Assim, ticks repetidos — no mesmo instante ou
    com `clock_timestamp()` alguns milissegundos depois, por outra conexão — não gravam nada nem mudam a
    `revision`: um único efeito.
    """
    return bool(liberadas) or (novo.state, novo.erro) != (atual.state, atual.erro)


def motivo_transicao(motivo: str, tarefa_id: str | None) -> str:
    """Motivo gravado em `replay_transitions`, com a tarefa (`controle_replay`/`liberacao_replay`) se houver."""
    return motivo if tarefa_id is None else f"{motivo} (tarefa {tarefa_id})"


@runtime_checkable
class ReplayRepository(Protocol):
    """Escrita do replay (`replay_runs`, `replay_releases`, `replay_transitions`; cap. 2 §2.5.1 e §2.6.2).

    Usada só pelo worker e pelas ferramentas (papel `aquagraph_worker`); o Web App lê pelas views
    (`ReplayReadRepository`, TNET3-10). Relógio único (DEC-041, item 2): `agora=None` usa o relógio do
    repositório — `clock_timestamp()` do PostgreSQL, lido dentro da transação, depois do bloqueio; na
    memória, o relógio injetado. Um `agora` explícito (testes) precisa ter timezone.

    `marcar_ingerida`/`marcar_analisada` (cap. 2 §2.5.1) entram com a ingestão (TNET3-12) e a F10.
    """

    def criar(self, replay_id: str, preparation_id: str, *, solicitado_por: str,
              agora: datetime | None = None) -> EstadoReproducao:
        """Registra a execução em `pendente` (cursor -1, `revision` 0) e a transição de criação, numa transação.

        - ID já usado, em qualquer estado -> `ReproducaoJaRegistrada` (novo início exige novo ID; CA-052);
        - outra execução ativa (`pendente`/`executando`/`pausada`) -> `ReproducaoAtivaExistente` (DEC-042, item 4);
        - preparação não importada -> `PreparacaoNaoRegistrada`. Em todos os casos, sem nenhum efeito.
        """
        ...

    def aplicar(self, replay_id: str, transicao: Transicao, *, agora: datetime | None = None,
                motivo: str, tarefa_id: str | None = None) -> tuple[ReplayClock, tuple[int, ...]]:
        """Aplica uma transição pura numa **única transação** e devolve `(novo relógio, índices liberados)`.

        `SELECT … FOR UPDATE` da execução; `ReplayClock.reidratar`; `transicao(relogio, agora)`; depois, na
        mesma transação: as liberações contíguas (`available_at = agora`), o novo estado (cursor, tempo
        ativo, `last_real_at`, `started_at` no início, `erro`), `revision + 1` (UPDATE condicionado à
        `revision` lida: `ConflitoRevisao` se mudou) e, se o estado mudou, uma linha em `replay_transitions`.
        - Transição sem efeito (nada liberado e o mesmo estado; `tem_efeito`): nada é gravado, a `revision`
          não muda e o relógio gravado é devolvido — por isso um tick repetido não duplica nada.
        - Índices liberados que não sejam exatamente `cursor+1 … novo cursor`, ou outro replay/preparação no
          relógio devolvido -> ValueError, sem efeito (o cursor nunca recua).
        - Exceção da transição ou do banco: rollback, nada gravado. Execução inexistente -> `ReproducaoInexistente`.
        `tarefa_id` (a tarefa `controle_replay`/`liberacao_replay`, a partir da TOP-01) vai para o motivo
        da transição.
        """
        ...

    def obter(self, replay_id: str) -> EstadoReproducao | None:
        """Estado gravado da execução (leitura do worker, nas tabelas-base); None se ausente."""
        ...

    def liberacoes(self, replay_id: str) -> list[AmostraLiberada]:
        """Liberações gravadas da execução, por índice crescente (auditoria do worker)."""
        ...

    def transicoes(self, replay_id: str) -> list[TransicaoReproducao]:
        """Linhas de `replay_transitions` da execução, por `revision` crescente."""
        ...

    def em_execucao(self) -> list[str]:
        """IDs das execuções em `executando` (o agendador registra a liberação devida delas; TOP-06)."""
        ...


def filtros_leitura(indices: Sequence[int] | None, ids: Sequence[str] | None, *,
                    nome_ids: str) -> tuple[tuple[int, ...] | None, tuple[str, ...] | None]:
    """Normaliza os filtros opcionais de `ReplayReadRepository.resultados_*` (mesma regra em toda implementação).

    `None` = sem filtro; sequência vazia = nenhum resultado. Índices são `int` (não `bool`); IDs são textos — um
    texto solto (ex.: `"N-10"`) é recusado com TypeError, para não ser lido como sequência de caracteres.
    """
    if indices is not None:
        if isinstance(indices, (str, bytes)) or not all(
                isinstance(indice, int) and not isinstance(indice, bool) for indice in indices):
            raise TypeError("indices deve ser None ou uma sequência de int")
        indices = tuple(sorted(set(indices)))
    if ids is not None:
        if isinstance(ids, (str, bytes)) or not all(isinstance(valor, str) for valor in ids):
            raise TypeError(f"{nome_ids} deve ser None ou uma sequência de IDs (str), não um texto solto")
        ids = tuple(sorted(set(ids)))
    return indices, ids


@runtime_checkable
class ReplayReadRepository(Protocol):
    """Leitura do replay para telas e análises (cap. 2 §2.5.1 e §2.6.1, item 5; DEC-041, item 7; RNF-014).

    **Nada além do cursor é visível**: por construção, não há método que alcance amostra não liberada. No
    PostgreSQL, a implementação consulta **só** as 5 views `security_barrier` (`v_replay_estado`,
    `v_replay_ativo`, `v_amostras_liberadas`, `v_resultados_nos_liberados`, `v_resultados_ligacoes_liberados`),
    que filtram `sample_index <= cursor`, e funciona com o login do Web App (`aquagraph_app_login`), que não lê
    as tabelas-base; na memória, o mesmo filtro é aplicado às liberações (defesa redundante, como nas views).

    Estado exposto para a UI (`EstadoReproducao`): `state`, `cursor`/`sample_count`, `instante_simulado_cursor`
    (o "agora" simulado; None antes do início) e a última atualização, `last_real_at` (instante real da última
    gravação: liberação ou mudança de estado; None antes do início).
    """

    def ativo(self) -> EstadoReproducao | None:
        """A reprodução de referência, como em `v_replay_ativo` (0001a): a ativa (`pendente`, `executando` ou
        `pausada`; no máximo uma) e, sem ativa, a mais recente por `COALESCE(started_at, created_at)`, com
        desempate por `created_at` e ID; None se não há nenhuma execução."""
        ...

    def estado(self, replay_id: str) -> EstadoReproducao:
        """Estado da execução, como em `v_replay_estado`; inexistente -> `ReproducaoInexistente`."""
        ...

    def amostras_liberadas(self, replay_id: str) -> list[AmostraLiberada]:
        """Amostras liberadas com `sample_index <= cursor`, por índice crescente; lista vazia se não há nenhuma."""
        ...

    def resultados_nos(self, replay_id: str, *, indices: Sequence[int] | None = None,
                       nos: Sequence[str] | None = None) -> list[ResultadoNoLiberado]:
        """Resultados de nós das amostras liberadas (`<= cursor`), por (índice, ID canônico em ordem binária).

        `indices` restringe as amostras (um índice além do cursor simplesmente não aparece); `nos` restringe pelo
        **ID canônico** (`N-…`, `TQ-…`, `RSV-…`; DEC-030). Filtros validados por `filtros_leitura`.
        """
        ...

    def resultados_ligacoes(self, replay_id: str, *, indices: Sequence[int] | None = None,
                            ligacoes: Sequence[str] | None = None) -> list[ResultadoLigacaoLiberado]:
        """Como `resultados_nos`, para as ligações; `ligacoes` filtra pelo ID canônico (`T-…`, `B-…`, `V-…`)."""
        ...


@runtime_checkable
class TaskRepository(Protocol):
    """Fila persistente de `AnalyticalTask` (`analytical_tasks` + `analytical_task_events`; cap. 2 §2.5.1, §2.5.6
    e §2.6.3; `contracts/README.md` §5.4 v2; CA-037, CA-041).

    Cada operação é **uma** transação curta: bloqueia a tarefa (trava na memória; `SELECT … FOR UPDATE`, ou
    `FOR UPDATE SKIP LOCKED` na reivindicação, no PostgreSQL), aplica a transição pura de `src/domain/tarefas.py`
    e grava a tarefa e o evento juntos. Nenhuma transação fica aberta durante o processamento. Entrega **pelo
    menos uma vez**: os efeitos são idempotentes (chave única; efeitos chaveados pela tarefa).
    Erros de transição (estado ou executor errado) -> `TransicaoTarefaInvalida`; ID inexistente ->
    `TarefaInexistente`; em ambos, nada é gravado. Instantes (`agora`) precisam de timezone.
    """

    def enqueue(self, tarefa: AnalyticalTask, *,
                limite_execucao_s: int | None = None) -> tuple[AnalyticalTask, bool]:
        """Registra a tarefa nova (`pendente`) e o evento de registro; devolve `(tarefa registrada, criada?)`.

        Mesma `chave_idempotencia` já registrada -> `(a existente, False)`, sem nenhum efeito (mesmo com outros
        campos). Mesmo ID com outra chave -> `TarefaJaRegistrada`. Tarefa que não é nova -> ValueError.
        `limite_execucao_s` (coluna fora do contrato; cap. 2 §2.6.3) vem de `[tarefas] limite_s` das regras.
        """
        ...

    def claim(self, executor_id: str, agora: datetime,
              tipos: frozenset[str] | None = None) -> AnalyticalTask | None:
        """Reivindica atomicamente a próxima tarefa reivindicável (`reivindicavel`, `ordem_da_fila`), opcionalmente
        só dos `tipos`; None se não há. No PostgreSQL, `FOR UPDATE SKIP LOCKED`: duas reivindicações simultâneas
        nunca pegam a mesma tarefa, e uma tarefa bloqueada por outra transação é pulada, sem espera."""
        ...

    def heartbeat(self, tarefa_id: str, executor_id: str, agora: datetime) -> bool:
        """Atualiza `heartbeat_em` se a tarefa está `executando` por este executor; False caso contrário (ex.: a
        tarefa foi recuperada como abandonada — o executor deve parar). Sem evento."""
        ...

    def complete(self, tarefa_id: str, executor_id: str, agora: datetime, *,
                 resultado_ref: str | None, artefato_ref: str | None) -> AnalyticalTask:
        """`executando` (pelo mesmo executor) -> `concluida`."""
        ...

    def fail(self, tarefa_id: str, executor_id: str, agora: datetime, *, erro_resumido: str,
             log_ref: str | None, nova_tentativa_em: datetime | None) -> AnalyticalTask:
        """`executando` -> `aguardando_nova_tentativa` (com `nova_tentativa_em` e tentativas restantes) ou `falhou`."""
        ...

    def recover_abandoned(self, agora: datetime, prazo: timedelta) -> list[str]:
        """Reconcilia as tarefas `executando` sem heartbeat há `prazo` ou mais (CA-041): voltam à fila
        (`aguardando_nova_tentativa`, imediata) ou, sem tentativas restantes, `falhou`; devolve os IDs, ordenados.
        Tarefas bloqueadas por outra transação ficam para a próxima rodada."""
        ...

    def cancel(self, tarefa_id: str, agora: datetime, motivo: str) -> AnalyticalTask:
        """`pendente`/`aguardando_nova_tentativa` -> `cancelada`."""
        ...

    def get(self, tarefa_id: str) -> AnalyticalTask | None:
        ...

    def list_recent(self, *, limite: int = 50) -> list[AnalyticalTask]:
        """As `limite` tarefas mais recentes, por `criada_em` decrescente (desempate pelo ID decrescente)."""
        ...

    def eventos(self, tarefa_id: str) -> list[EventoTarefa]:
        """Eventos append-only da tarefa, por `seq` crescente (1, 2, 3…); lista vazia se a tarefa não existe."""
        ...

    def limite_execucao_s(self, tarefa_id: str) -> int | None:
        """`limite_execucao_s` gravado no registro (None = sem limite; leitura do worker, TOP-06);
        ID inexistente -> `TarefaInexistente`."""
        ...


@runtime_checkable
class ArtifactRepository(Protocol):
    """Metadados de artefato (`analysis_artifacts`; `contracts/README.md` §5.5 v2). Append-only."""

    def register(self, artefato: AnalysisArtifact) -> None:
        """Registra; mesmo ID ou mesmo (`sha256`, `localizacao`) -> `ArtefatoJaRegistrado`, sem efeito."""
        ...

    def get(self, artefato_id: str) -> AnalysisArtifact | None:
        ...


def conferir_tipos(tipos: object) -> frozenset[str] | None:
    """Filtro de tipos de `TaskRepository.claim`: None ou conjunto de tipos do contrato (texto solto recusado)."""
    if tipos is None:
        return None
    if isinstance(tipos, (str, bytes)) or not all(isinstance(tipo, str) for tipo in tipos):
        raise TypeError("tipos deve ser None ou um conjunto de tipos de tarefa (str)")
    tipos = frozenset(tipos)
    desconhecidos = tipos - set(TIPOS_TAREFA)
    if desconhecidos:
        raise ValueError(f"tipos de tarefa desconhecidos: {sorted(desconhecidos)}")
    return tipos


def conferir_limite_execucao(limite_execucao_s: object) -> int | None:
    if limite_execucao_s is not None and (type(limite_execucao_s) is not int or limite_execucao_s <= 0):
        raise ValueError("limite_execucao_s deve ser None ou inteiro positivo")
    return limite_execucao_s


@dataclass(frozen=True, kw_only=True)
class SinalProcesso:
    """Último sinal de vida de um processo (`process_heartbeats`; cap. 2 §2.6.3 e §2.7.3; TOP-15).

    `componente` (`worker`, `agendador`) e `instancia` (ex.: `worker-<máquina>-<pid>`) formam a chave; `visto_em` é o
    instante do último sinal, do relógio do processo que o enviou (com timezone).
    """

    componente: str
    instancia: str
    pid: int
    host: str
    iniciado_em: datetime
    visto_em: datetime
    versao_codigo: str | None = None

    def __post_init__(self) -> None:
        for nome in ("componente", "instancia", "host"):
            valor = getattr(self, nome)
            if not isinstance(valor, str) or not valor.strip():
                raise ValueError(f"{nome} deve ser texto não vazio")
        if type(self.pid) is not int or self.pid <= 0:
            raise ValueError("pid deve ser inteiro positivo")
        for nome in ("iniciado_em", "visto_em"):
            valor = getattr(self, nome)
            if not isinstance(valor, datetime) or valor.utcoffset() is None:
                raise ValueError(f"{nome} deve ser datetime com timezone")
        if self.versao_codigo is not None and (not isinstance(self.versao_codigo, str)
                                               or not self.versao_codigo.strip()):
            raise ValueError("versao_codigo deve ser None ou texto não vazio")


@runtime_checkable
class HeartbeatRepository(Protocol):
    """Sinais de vida dos processos (`process_heartbeats` e a view `v_status_sistema`; cap. 2 §2.5.1, §2.6.3 e
    §2.7.3; CA-042). O worker e o agendador enviam um sinal a cada `heartbeat_s` (5 s); o limiar de "sem sinal" fica
    no serviço (`ReplayService.estado_operacional`, `[operacao] worker_sem_sinal_s`), não aqui nem na UI.

    Mutável (uma linha por `(componente, instancia)`, sobrescrita a cada sinal). No PostgreSQL, `beat` grava na
    tabela (papel `aquagraph_worker`) e `status` lê a view `v_status_sistema`, que o login do Web App também lê.
    """

    def beat(self, componente: str, instancia: str, agora: datetime, *, pid: int, host: str,
             iniciado_em: datetime, versao_codigo: str | None = None) -> None:
        """Registra (ou atualiza) o sinal de vida do processo, com `visto_em = agora`. Valores inválidos
        (texto vazio, pid não positivo, instante sem timezone) -> ValueError, sem efeito."""
        ...

    def status(self) -> list[SinalProcesso]:
        """Os sinais de todos os processos, por `(componente, instancia)`; lista vazia se nenhum deu sinal."""
        ...


@runtime_checkable
class Repositorios(Protocol):
    """Agregado de repositórios de um contexto de aplicação (cap. 2 §2.5.1).

    Cada fatia acrescenta aqui o atributo da porta que cria (tabela no topo deste módulo).
    """

    entidades: EntityRepository
    preparacoes: PreparationRepository
    replay: ReplayRepository
    replay_leitura: ReplayReadRepository
    tarefas: TaskRepository
    artefatos: ArtifactRepository
    heartbeats: HeartbeatRepository

    def transacao(self) -> AbstractContextManager["Repositorios"]:
        """Tudo dentro do bloco é uma transação: exceção no bloco desfaz todas as escritas dele."""
        ...
