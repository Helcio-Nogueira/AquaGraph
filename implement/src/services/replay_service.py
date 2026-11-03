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
  no terceiro seguido da mesma execução, ela vai para `falhou`, com o motivo em `erro` (DEC-041, item 4b).
- `falhar(replay_id, motivo)`: `pendente`/`executando`/`pausada` -> `falhou` (log `replay.falhou`, ERROR).

Relógio: `relogio=None` (padrão operacional) deixa o instante a cargo do repositório — `clock_timestamp()` do
PostgreSQL, lido dentro da transação (relógio único, DEC-041, item 2). Um relógio injetado (testes) é passado
como `agora` em cada operação.

Antes da fila (TOP-01), os métodos recebem argumentos explícitos em vez de uma `AnalyticalTask`; os handlers
da TOP-06.a fazem a ponte (`controle_replay` -> `aplicar_controle`, `liberacao_replay` -> `liberar`, com
`tarefa_id`). `pedir` e `registrar_liberacoes_devidas` (enfileiram tarefas) entram com a TOP-01/TOP-06 e
`estado_operacional` com a TOP-15.

- `estado_ativo()` (TNET3-10): leitura da UI e dos serviços pela porta `ReplayReadRepository`
  (`repos.replay_leitura`), restrita ao cursor (RNF-014). Quem só consulta (o Web App) pode montar o serviço só
  com `replay_leitura`; os comandos exigem `repos.replay`.
"""

from collections.abc import Callable
from datetime import datetime
import logging
from typing import Literal
import uuid

from src.domain.replay import EstadoReproducao, ReproducaoInexistente
from src.persistence.ports import Relogio, Repositorios
from src.replay.clock import ReplayClock


ACOES_CONTROLE = ("iniciar", "pausar", "retomar", "encerrar")
"""Comandos do operador (DEC-042, item 1). Não há reiniciar, mudança de velocidade nem salto no tempo."""

Acao = Literal["iniciar", "pausar", "retomar", "encerrar"]

LIMITE_TICKS_COM_FALHA = 3
"""DEC-041, item 4b: três ticks seguidos com falha na mesma execução levam a `falhou`."""

PREFIXO_ID = "replay-"
MOTIVO_LIBERACAO = "liberacao_replay"

log = logging.getLogger("aquagraph.replay")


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
        self._falhas_seguidas: dict[str, int] = {}  # ticks seguidos com falha, por execução (neste processo)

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

    def _tick_com_falha(self, replay_id: str, erro: Exception, tarefa_id: str | None) -> tuple[int, ...]:
        falhas = self._falhas_seguidas.get(replay_id, 0) + 1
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
