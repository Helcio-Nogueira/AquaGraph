"""TNET3-09 (cap. 2 §2.5.3; spec F11 §6.2, §6.3 e §8; contrato do replay v2; DEC-017; DEC-041, itens 2–4; DEC-042).

`ReplayService`: o serviço transacional do replay. Orquestra o núcleo puro `ReplayClock`
(`src/replay/clock.py`) e a porta `ReplayRepository` (`src/persistence/ports.py`): cada operação é **uma**
chamada a `ReplayRepository.aplicar`, que bloqueia a execução (`SELECT … FOR UPDATE` no PostgreSQL; a trava
na memória), reidrata o relógio, aplica a transição pura e grava liberações, cursor, `revision` e transição
na mesma transação. O serviço não conhece SQL nem a implementação (camada "services", cap. 2 §2.3.1).

- `criar(preparation_id, solicitado_por=…)`: nova execução `pendente` com **novo ID** (`replay-<uuid4>`),
  nunca reaproveitado; com outra ativa, `ReproducaoAtivaExistente` (DEC-042, item 4). Recomeçar é sempre
  criar outra execução (CA-052).
- `aplicar_controle(replay_id, acao, …)`: os comandos do operador — `iniciar` (libera a amostra 0),
  `pausar` (processa o tick devido e congela o tempo), `retomar` (conserva a fração do minuto) e `encerrar`
  (estado terminal `encerrada`, que não é falha; DEC-042). Comando inválido para o estado (ex.: `iniciar` numa
  execução terminal) -> ValueError do núcleo, sem efeito.
- `liberar(replay_id)`: o tick do worker. Idempotente: repetido no mesmo instante, ou por duas conexões ao
  mesmo tempo, não libera nada de novo (uma só gravação). Relógio real que **recua** (`agora < last_real_at`):
  o evento é registrado (log `replay.relogio_retrocedeu`, nível WARNING) e o tick é pulado sem gravar nada e
  **sem** contar como falha (DEC-041, item 4b). Exceção na transação (rollback): conta como tick com falha;
  no terceiro seguido da mesma execução, ela vai para `falhou`, com o motivo em `erro` (DEC-041, item 4b). A contagem
  (REV-M2.a, achado A4) é a maior entre a sequência deste processo e as tentativas que a fila já gravou para a tarefa
  `liberacao_replay` do tick (`tarefa_id`): as tentativas são persistentes, então valem entre workers e reinícios —
  com dois workers alternando, a terceira tentativa da mesma liberação já conta 3.
- `falhar(replay_id, motivo)`: `pendente`/`executando`/`pausada` -> `falhou` (log `replay.falhou`, ERROR).

Relógio: `relogio=None` (padrão operacional) deixa o instante a cargo do repositório — `clock_timestamp()` do
PostgreSQL, lido dentro da transação (relógio único, DEC-041, item 2). Um relógio injetado (testes) é passado
como `agora` em cada operação.

`aplicar_controle` e `liberar` recebem argumentos explícitos em vez de uma `AnalyticalTask`; os handlers da
TOP-06.a fazem a ponte (`controle_replay` -> `aplicar_controle`, `liberacao_replay` -> `liberar`, com `tarefa_id`).

Ponte com a fila (TOP-01; cap. 2 §2.5.3; DEC-041, item 3; DEC-042), pela porta `TaskRepository` (`repos.tarefas`):
- `pedir(replay_id, acao, solicitado_por=…)`: registra uma tarefa `controle_replay` (origem `interface`), com
  `chave_idempotencia = "controle:{replay_id}:{acao}:{revision}"` — o mesmo pedido repetido no mesmo estado (duplo
  clique, CLI repetida) é uma só tarefa; depois que o estado muda, um novo pedido é outra tarefa. Execução terminal
  -> ValueError, sem registrar nada (recomeçar exige nova execução). O worker aplica o comando (TOP-06.a).
- `registrar_liberacoes_devidas()`: rotina do agendador (1 s; TOP-06.c). Para cada execução em `executando`,
  calcula o índice devido sob o bloqueio da execução (uma transição que **só mede**: nada é gravado, a `revision`
  não muda) e, se ele passou do cursor, registra uma `liberacao_replay` (origem `agendador`) com
  `chave_idempotencia = "replay:{replay_id}:{indice_devido}"`. Devolve só as tarefas **novas**: chamadas repetidas
  (ou dois agendadores) não multiplicam tarefas. Relógio real que recua: nada é registrado. Se a tarefa da chave
  devida já terminou em `falhou` ou `cancelada` e o índice continua devido (REV-M2.a, achado A4: a liberação esgotou as
  tentativas sem que o tick levasse a execução a `falhou` — ex.: o próprio `falhar` falhou, ou as tentativas se
  esgotaram por abandono), nenhuma outra tarefa pode liberar esse índice (a chave é a mesma; na última amostra ele
  nunca muda): a execução vai para `falhou`, com a tarefa citada (DEC-041, item 4b), em vez de ficar em `executando`
  para sempre.
- O instante de registro (`criada_em`) vem do relógio injetado ou, com `relogio=None`, do relógio do sistema em
  UTC: só carimba o registro; o tempo do replay continua sendo o do repositório.

- `estado_ativo()` (TNET3-10): leitura da UI e dos serviços pela porta `ReplayReadRepository`
  (`repos.replay_leitura`), restrita ao cursor (RNF-014). Quem só consulta (o Web App) pode montar o serviço só
  com `replay_leitura`; os comandos exigem `repos.replay`.
- `estado_operacional()` (TOP-15; cap. 2 §2.7.3; CA-042): o `EstadoOperacionalDTO` da faixa — `estado_ativo()` mais
  o processamento, pela porta `HeartbeatRepository` (`repos.heartbeats`; no PostgreSQL, a view `v_status_sistema`,
  que o login do Web App lê). O limiar fica **aqui**, não na UI: `processamento = "indisponivel"` quando o sinal mais
  recente de um worker (componente `worker`) tem mais de `[operacao] worker_sem_sinal_s` (10 s) — ou quando nenhum
  worker deu sinal —, com `segundos_sem_sinal`. A idade é medida com o relógio injetado ou, com `relogio=None`, com
  o relógio do sistema em UTC: o mesmo relógio de parede que o worker usa ao gravar `visto_em` (os processos rodam
  na mesma máquina). Sinal do agendador não conta como processamento. Só consulta: nada é gravado.

Eventos de log (cap. 2 §2.7.3; `src/observabilidade.py`): `replay.pedido` (`pedir`), `replay.tick` (`liberar`),
`replay.falhou` (`falhar`) e `tarefa.enfileirada` (`registrar_liberacoes_devidas`, só as tarefas novas).

Interfaces da UI (DF-01; DEC-054): `LeituraReproducao` (`estado_ativo`, `estado_operacional`), que este serviço
satisfaz e o relógio de demonstração do perfil `demo` também, e `ControleDemonstracao` (pausar, retomar e reiniciar a
reprodução da demonstração), só do perfil `demo`.
"""

from collections.abc import Callable
from datetime import datetime, timezone
import logging
from typing import Literal, Protocol, runtime_checkable
import uuid

from src.domain.replay import EstadoOperacionalDTO, EstadoReproducao, ReproducaoInexistente
from src.domain.tarefas import PRIORIDADE_REPLAY, AnalyticalTask, nova_tarefa
from src.observabilidade import COMPONENTE_WORKER
from src.persistence.ports import Relogio, Repositorios
from src.replay.clock import ESTADOS_ATIVOS, ReplayClock


ACOES_CONTROLE = ("iniciar", "pausar", "retomar", "encerrar")
"""Comandos do operador (DEC-042, item 1). Não há reiniciar, mudança de velocidade nem salto no tempo."""

Acao = Literal["iniciar", "pausar", "retomar", "encerrar"]

LIMITE_TICKS_COM_FALHA = 3
"""DEC-041, item 4b: três ticks seguidos com falha na mesma execução levam a `falhou`."""

PREFIXO_ID = "replay-"
MOTIVO_LIBERACAO = "liberacao_replay"
MOTIVO_MEDICAO = "medir indice devido (sem gravar)"


def chave_liberacao(replay_id: str, indice_devido: int) -> str:
    """Chave de idempotência da `liberacao_replay` (DEC-041, item 3; `contracts/replay-temporal.md` v2)."""
    return f"replay:{replay_id}:{indice_devido}"


def chave_controle(replay_id: str, acao: str, revision: int) -> str:
    """Chave de idempotência do `controle_replay`: um pedido por ação e por estado gravado (`revision`)."""
    return f"controle:{replay_id}:{acao}:{revision}"

log = logging.getLogger("aquagraph.replay")


@runtime_checkable
class LeituraReproducao(Protocol):
    """O que a UI consome do replay (DF-01; cap. 4 §4.4.2, linha `replay`): só leitura, restrita ao cursor.

    Implementado pelo `ReplayService` montado só com a leitura (`ui/state.leitura_replay`, perfis `memoria` e
    `postgres`) e, no perfil `demo`, pelo relógio de demonstração do processo (`src/demo/relogio.py`; DEC-054).
    """

    def estado_ativo(self) -> EstadoReproducao | None:
        ...

    def estado_operacional(self) -> EstadoOperacionalDTO:
        ...


@runtime_checkable
class ControleDemonstracao(Protocol):
    """Controle da reprodução pelo operador da demonstração (DF-01; perfil `demo`, DEC-054): pausar, retomar e
    reiniciar o relógio de demonstração do processo, compartilhado entre as sessões. Reiniciar é sempre uma
    **nova** reprodução, com novo ID, a partir da amostra 0 (CA-052). O painel "Controle da demonstração" (DF-02, só
    com `AQUAGRAPH_MODO_OPERADOR=1`) o usa; nos perfis `memoria` e `postgres`, o operador registra tarefas
    `controle_replay` por `ReplayService.pedir` (DEC-042).

    `ajustar_velocidade` (DF-02): muda o ritmo das próximas liberações da demonstração, sem salto no tempo (o cursor e
    a fração decorrida se conservam); `velocidades` são as opções que o painel oferece. Desvio declarado da DEC-042,
    item 1 (60× fixo), restrito ao perfil `demo`."""

    @property
    def segundos_por_amostra(self) -> int:
        ...

    @property
    def velocidades(self) -> tuple[int, ...]:
        ...

    def ajustar_velocidade(self, segundos_por_amostra: int, *, solicitado_por: str) -> EstadoReproducao:
        ...

    def pausar(self, *, solicitado_por: str) -> EstadoReproducao:
        ...

    def retomar(self, *, solicitado_por: str) -> EstadoReproducao:
        ...

    def reiniciar(self, *, solicitado_por: str) -> EstadoReproducao:
        ...


def novo_replay_id() -> str:
    """ID de execução novo e nunca reaproveitado (`replay-<uuid4 hex>`; CA-052)."""
    return f"{PREFIXO_ID}{uuid.uuid4().hex}"


def _retomar(relogio: ReplayClock, agora: datetime) -> tuple[ReplayClock, tuple[int, ...]]:
    return relogio.resume(agora), ()


def _encerrar(relogio: ReplayClock, agora: datetime) -> tuple[ReplayClock, tuple[int, ...]]:
    return relogio.encerrar(agora), ()


_TRANSICOES_CONTROLE: dict[str, Callable[[ReplayClock, datetime], tuple[ReplayClock, tuple[int, ...]]]] = {
    "iniciar": lambda relogio, agora: relogio.start(agora),
    "pausar": lambda relogio, agora: relogio.pause(agora),
    "retomar": _retomar,
    "encerrar": _encerrar,
}


def _texto(valor: object, nome: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser texto não vazio")
    return valor


class ReplayService:
    """Serviço transacional do replay (cap. 2 §2.5.3). Uma instância por processo (worker, ferramentas)."""

    def __init__(self, repos: Repositorios, relogio: Relogio | None = None, regras=None) -> None:
        if getattr(repos, "replay", None) is None and getattr(repos, "replay_leitura", None) is None:
            raise TypeError("repos deve ter o repositório do replay (ReplayRepository em repos.replay) ou o de "
                            "leitura (ReplayReadRepository em repos.replay_leitura, para quem só consulta)")
        if relogio is not None and not callable(relogio):
            raise TypeError("relogio deve ser None (relógio único do repositório) ou chamável")
        self._repos = repos
        self._relogio = relogio
        self._regras = regras                       # [operacao] worker_sem_sinal_s: estado_operacional (TOP-15)
        self._falhas_seguidas: dict[str, int] = {}  # ticks seguidos com falha, por execução (neste processo; a fila
        #                                             guarda as tentativas de cada tarefa: _tentativas_gravadas)

    # -- auxiliares ----------------------------------------------------------------------------

    def _agora(self) -> datetime | None:
        if self._relogio is None:
            return None                             # o repositório lê o relógio único (clock_timestamp())
        agora = self._relogio()
        if not isinstance(agora, datetime) or agora.utcoffset() is None:
            raise ValueError("o relógio injetado deve devolver datetime com timezone")
        return agora

    # -- comandos ------------------------------------------------------------------------------

    def criar(self, preparation_id: str, *, solicitado_por: str) -> str:
        """Nova execução `pendente` sobre a preparação, com novo ID; devolve o ID (CA-052)."""
        _texto(preparation_id, "preparation_id")
        _texto(solicitado_por, "solicitado_por")
        replay_id = novo_replay_id()
        self._repos.replay.criar(replay_id, preparation_id, solicitado_por=solicitado_por, agora=self._agora())
        log.info("reprodução criada", extra={"evento": "replay.criado", "replay_id": replay_id})
        return replay_id

    def aplicar_controle(self, replay_id: str, acao: Acao, *, solicitado_por: str,
                         tarefa_id: str | None = None) -> tuple[int, ...]:
        """Aplica um comando do operador numa transação; devolve os índices liberados (`iniciar`, `pausar`)."""
        _texto(replay_id, "replay_id")
        _texto(solicitado_por, "solicitado_por")
        transicao = _TRANSICOES_CONTROLE.get(acao)
        if transicao is None:
            raise ValueError(f"ação de controle desconhecida: {acao!r} (aceitas: {', '.join(ACOES_CONTROLE)})")
        _, liberadas = self._repos.replay.aplicar(replay_id, transicao, agora=self._agora(),
                                                  motivo=f"{acao} por {solicitado_por}", tarefa_id=tarefa_id)
        log.info("controle aplicado", extra={"evento": "replay.controle", "replay_id": replay_id, "acao": acao,
                                             "liberadas": list(liberadas)})
        return liberadas

    def liberar(self, replay_id: str, *, tarefa_id: str | None = None) -> tuple[int, ...]:
        """Tick do worker: libera as amostras devidas, numa transação; devolve os índices liberados."""
        _texto(replay_id, "replay_id")
        retrocesso: list[tuple[datetime, datetime]] = []

        def tick(relogio: ReplayClock, agora: datetime) -> tuple[ReplayClock, tuple[int, ...]]:
            if relogio.last_real_at is not None and agora < relogio.last_real_at:
                retrocesso.append((agora, relogio.last_real_at))   # registrado abaixo; nada é gravado
                return relogio, ()
            return relogio.tick(agora)

        try:
            relogio, liberadas = self._repos.replay.aplicar(replay_id, tick, agora=self._agora(),
                                                            motivo=MOTIVO_LIBERACAO, tarefa_id=tarefa_id)
        except ReproducaoInexistente:
            raise
        except Exception as erro:                                  # rollback já feito pelo repositório
            return self._tick_com_falha(replay_id, erro, tarefa_id)
        if retrocesso:
            agora, ultimo = retrocesso[0]
            log.warning("relógio real retrocedeu; tick pulado sem efeito", extra={
                "evento": "replay.relogio_retrocedeu", "replay_id": replay_id,
                "agora": agora.isoformat(), "last_real_at": ultimo.isoformat()})
            return ()
        self._falhas_seguidas.pop(replay_id, None)
        if liberadas:
            log.info("amostras liberadas", extra={"evento": "replay.tick", "replay_id": replay_id,
                                                  "liberadas": list(liberadas), "cursor": relogio.cursor})
        return liberadas

    def _tentativas_gravadas(self, tarefa_id: str | None) -> int:
        """Tentativas que a fila já gravou para a tarefa do tick (a reivindicação conta a atual); 0 sem tarefa, sem a
        fila ou se a leitura falhar (o banco pode ser a causa da falha do tick)."""
        tarefas = getattr(self._repos, "tarefas", None)
        if tarefa_id is None or tarefas is None:
            return 0
        try:
            tarefa = tarefas.get(tarefa_id)
        except Exception:                                          # noqa: BLE001 — vale a contagem do processo
            return 0
        return 0 if tarefa is None else tarefa.tentativas

    def _tick_com_falha(self, replay_id: str, erro: Exception, tarefa_id: str | None) -> tuple[int, ...]:
        falhas = max(self._falhas_seguidas.get(replay_id, 0) + 1, self._tentativas_gravadas(tarefa_id))
        self._falhas_seguidas[replay_id] = falhas
        log.warning("tick com falha", extra={"evento": "replay.tick_falhou", "replay_id": replay_id,
                                             "falhas_seguidas": falhas, "erro": f"{type(erro).__name__}: {erro}"})
        if falhas < LIMITE_TICKS_COM_FALHA:
            raise erro
        self.falhar(replay_id, f"{falhas} ticks seguidos com falha (DEC-041, item 4b); último erro: "
                               f"{type(erro).__name__}: {erro}", tarefa_id=tarefa_id)
        self._falhas_seguidas.pop(replay_id, None)       # só depois de gravar `falhou` (se falhar, a contagem fica)
        return ()

    def falhar(self, replay_id: str, motivo: str, *, tarefa_id: str | None = None) -> None:
        """Leva a execução a `falhou`, com `motivo` em `erro` (DEC-041, item 4). Execução terminal: ValueError."""
        _texto(replay_id, "replay_id")
        _texto(motivo, "motivo")
        self._repos.replay.aplicar(replay_id, lambda relogio, agora: (relogio.falhar(agora, motivo), ()),
                                   agora=self._agora(), motivo=f"falhou: {motivo}", tarefa_id=tarefa_id)
        log.error("reprodução falhou", extra={"evento": "replay.falhou", "replay_id": replay_id, "erro": motivo})

    # -- ponte com a fila (TOP-01) -------------------------------------------------------------

    def _instante_registro(self) -> datetime:
        return self._agora() or datetime.now(timezone.utc)

    def _tarefas(self):
        tarefas = getattr(self._repos, "tarefas", None)
        if tarefas is None:
            raise TypeError("registrar tarefas exige a fila (TaskRepository em repos.tarefas)")
        return tarefas

    def pedir(self, replay_id: str, acao: Acao, *, solicitado_por: str) -> AnalyticalTask:
        """Registra o comando do operador como tarefa `controle_replay` (DEC-042) e devolve a tarefa registrada."""
        _texto(replay_id, "replay_id")
        _texto(solicitado_por, "solicitado_por")
        if acao not in ACOES_CONTROLE:
            raise ValueError(f"ação de controle desconhecida: {acao!r} (aceitas: {', '.join(ACOES_CONTROLE)})")
        tarefas = self._tarefas()
        if getattr(self._repos, "replay", None) is not None:
            estado = self.estado(replay_id)
        else:                                                   # Web App em modo operador: só as views
            estado = self._repos.replay_leitura.estado(replay_id)
        if estado.state not in ESTADOS_ATIVOS:
            raise ValueError(f"reprodução {replay_id} em estado terminal ({estado.state}); recomeçar exige nova "
                             "reprodução (CA-052)")
        tarefa = nova_tarefa(
            "controle_replay", "interface",
            {"replay_id": replay_id, "acao": acao, "solicitado_por": solicitado_por},
            chave_idempotencia=chave_controle(replay_id, acao, estado.revision), agora=self._instante_registro(),
            prioridade=PRIORIDADE_REPLAY)
        registrada, criada = tarefas.enqueue(tarefa)
        log.info("controle pedido", extra={"evento": "replay.pedido", "replay_id": replay_id, "acao": acao,
                                           "tarefa_id": registrada.id, "nova": criada})
        return registrada

    def indice_devido(self, replay_id: str) -> tuple[int, int] | None:
        """`(índice devido, cursor)` da execução em `executando`, medido sob o bloqueio dela, sem gravar nada;
        None se ela não está em `executando` ou se o relógio real recuou."""
        _texto(replay_id, "replay_id")
        medido: list[tuple[int, int]] = []

        def medir(relogio: ReplayClock, agora: datetime) -> tuple[ReplayClock, tuple[int, ...]]:
            if relogio.state == "executando" and agora >= relogio.last_real_at:
                avancado, _ = relogio.tick(agora)
                medido.append((avancado.cursor, relogio.cursor))
            return relogio, ()                                  # só mede: sem efeito, nada é gravado

        self._repos.replay.aplicar(replay_id, medir, agora=self._agora(), motivo=MOTIVO_MEDICAO)
        return medido[0] if medido else None

    def registrar_liberacoes_devidas(self) -> list[AnalyticalTask]:
        """Rotina do agendador: registra a `liberacao_replay` devida de cada execução em `executando`; devolve as
        tarefas novas (chamada repetida, sem nova amostra devida, não registra nada)."""
        tarefas = self._tarefas()
        novas: list[AnalyticalTask] = []
        for replay_id in self._repos.replay.em_execucao():
            medido = self.indice_devido(replay_id)
            if medido is None or medido[0] <= medido[1]:
                continue
            devido = medido[0]
            tarefa = nova_tarefa(
                "liberacao_replay", "agendador", {"replay_id": replay_id, "indice_devido": devido},
                chave_idempotencia=chave_liberacao(replay_id, devido), agora=self._instante_registro(),
                prioridade=PRIORIDADE_REPLAY)
            registrada, criada = tarefas.enqueue(tarefa)
            if criada:
                novas.append(registrada)
                log.info("liberação registrada", extra={"evento": "tarefa.enfileirada", "tipo": registrada.tipo,
                                                        "replay_id": replay_id, "indice_devido": devido,
                                                        "tarefa_id": registrada.id})
            elif registrada.estado in ("falhou", "cancelada"):
                self._liberacao_esgotada(replay_id, devido, registrada)
        return novas

    def _liberacao_esgotada(self, replay_id: str, devido: int, tarefa: AnalyticalTask) -> None:
        """A tarefa da chave devida terminou sem liberar o índice, que continua devido: nenhuma outra pode liberá-lo
        (a chave é a mesma), então a execução vai para `falhou` (DEC-041, item 4b; REV-M2.a, achado A4)."""
        erro = " ".join(str(tarefa.erro_resumido or "").split())[:200]
        motivo = (f"liberação da amostra {devido} terminou em {tarefa.estado} sem liberá-la (tarefa {tarefa.id}, "
                  f"{tarefa.tentativas} tentativa(s)); DEC-041, item 4b; último erro: {erro or 'não informado'}")
        try:
            self.falhar(replay_id, motivo, tarefa_id=tarefa.id)
        except ValueError:                       # já terminal (outro processo a levou a falhou ou a encerrou)
            log.info("liberação esgotada numa reprodução já terminal", extra={
                "evento": "replay.liberacao_esgotada", "replay_id": replay_id, "tarefa_id": tarefa.id})

    # -- leitura do worker -------------------------------------------------------------------

    def estado(self, replay_id: str) -> EstadoReproducao:
        """Estado gravado da execução (leitura do worker); inexistente -> `ReproducaoInexistente`."""
        estado = self._repos.replay.obter(replay_id)
        if estado is None:
            raise ReproducaoInexistente(f"reprodução inexistente: {replay_id}")
        return estado

    # -- leitura da UI e dos serviços (TNET3-10) -----------------------------------------------

    def estado_ativo(self) -> EstadoReproducao | None:
        """A reprodução compartilhada de referência, pela porta de leitura restrita ao cursor (cap. 2 §2.5.3).

        Vem de `ReplayReadRepository.ativo()` (no PostgreSQL, a view `v_replay_ativo`, que o login do Web App
        lê): estado, cursor e `sample_count`, instante simulado do cursor e última atualização (`last_real_at`).
        Só consulta: não libera, não avança o relógio e não grava nada (DEC-015; CA-019). None sem execução.
        """
        leitura = getattr(self._repos, "replay_leitura", None)
        if leitura is None:
            raise TypeError("estado_ativo exige o repositório de leitura (ReplayReadRepository em repos.replay_leitura)")
        return leitura.ativo()

    def _limite_sem_sinal_s(self) -> float:
        if self._regras is None:
            raise TypeError("estado_operacional exige as regras ([operacao] worker_sem_sinal_s; cap. 2 §2.7.3)")
        return float(self._regras["operacao"]["worker_sem_sinal_s"])

    def estado_operacional(self) -> EstadoOperacionalDTO:
        """Reprodução de referência + processamento, para a faixa da Tela 1 (cap. 2 §2.7.3; CA-042).

        `processamento = "indisponivel"` quando o heartbeat mais recente de um worker tem mais de
        `[operacao] worker_sem_sinal_s` (ou não há nenhum); `segundos_sem_sinal` é a idade desse heartbeat (None se
        nenhum worker deu sinal; um `visto_em` no futuro conta como 0). Só consulta.
        """
        sinais = getattr(self._repos, "heartbeats", None)
        if sinais is None:
            raise TypeError("estado_operacional exige os sinais de vida (HeartbeatRepository em repos.heartbeats)")
        limite = self._limite_sem_sinal_s()
        replay = self.estado_ativo()
        agora = self._instante_registro()
        vistos = [sinal.visto_em for sinal in sinais.status() if sinal.componente == COMPONENTE_WORKER]
        segundos = None if not vistos else max(0.0, (agora - max(vistos)).total_seconds())
        ativo = segundos is not None and segundos <= limite
        return EstadoOperacionalDTO(replay=replay, processamento="ativo" if ativo else "indisponivel",
                                    segundos_sem_sinal=segundos, limite_sem_sinal_s=limite, consultado_em=agora)
