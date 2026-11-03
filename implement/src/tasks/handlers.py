"""TOP-06.a (cap. 2 §2.5.6 e §2.5.3; `contracts/README.md` §5.4 v2; `contracts/replay-temporal.md` v2; DEC-041,
item 3; DEC-042): tipo de tarefa -> função que a executa (handlers).

Um handler recebe os `RecursosTarefas` do processo e a `AnalyticalTask` reivindicada, executa o efeito e devolve
um `ResultadoTarefa` (as referências gravadas pelo worker em `complete`). Não toca a fila: reivindicar, concluir e
falhar são do worker (`src/tasks/worker.py`).

Handlers desta fatia (as tarefas **leves** do replay, executadas no laço principal do worker, em ordem):
- `controle_replay` -> `ReplayService.aplicar_controle(replay_id, acao, solicitado_por=…, tarefa_id=…)`, com os
  parâmetros que `ReplayService.pedir` grava (`{replay_id, acao, solicitado_por}`; DEC-042, item 1). Numa nova
  tentativa (`tentativas > 1`), se uma transição do replay já cita a tarefa, o comando não é reaplicado
  (`resultado_ref` `…:ja_aplicado`): a reexecução depois de posse perdida não falha nem duplica efeito.
- `liberacao_replay` -> `ReplayService.liberar(replay_id, tarefa_id=…)`, com os parâmetros que
  `registrar_liberacoes_devidas` grava (`{replay_id, indice_devido}`; DEC-041, item 3). O índice devido é recalculado
  sob o bloqueio da execução: `indice_devido` só documenta o pedido. A ingestão das leituras (TNET3-12) entra aqui
  depois.
Os demais tipos (`simulacao`, `avaliacao_hipoteses`, `deteccao`…) entram em `HANDLERS` com a fatia que cria o
serviço correspondente (T05-10, T04-08, T10-09…); sem handler, o worker não reivindica o tipo.

Erros: `ErroDefinitivo` (parâmetros inválidos, reprodução inexistente, comando incompatível com o estado) faz o
worker falhar a tarefa **sem** nova tentativa; qualquer outra exceção é temporária (nova tentativa com backoff,
enquanto houver tentativas).

`RecursosTarefas` (desvio mínimo do cap. 2 §2.5.6, que tipa o handler com `ContextoAplicacao`): o handler recebe o
contexto **e** os serviços montados uma vez por processo. O `ReplayService` precisa ser uma instância única no
worker: a contagem dos ticks seguidos com falha (DEC-041, item 4b; `LIMITE_TICKS_COM_FALHA`) é por instância e tem
de valer entre tarefas. Este módulo também não pode importar `src.bootstrap` (cap. 2 §2.3.1).
"""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from src.domain.replay import ReproducaoInexistente
from src.domain.tarefas import TIPOS_LEVES, TIPOS_TAREFA, AnalyticalTask
from src.persistence.ports import Relogio
from src.services.replay_service import ACOES_CONTROLE, ReplayService


class ErroDefinitivo(Exception):
    """Falha que nova tentativa não resolve: o worker grava `falhou` sem agendar nova tentativa."""


@dataclass(frozen=True, kw_only=True)
class ResultadoTarefa:
    """O que o worker grava em `complete` (`contracts/README.md` §5.4: `resultado_ref`, `artefato_ref`)."""

    resultado_ref: str | None = None
    artefato_ref: str | None = None


@dataclass(frozen=True, kw_only=True)
class RecursosTarefas:
    """Dependências dos handlers num processo (worker ou filho): o contexto e os serviços de instância única."""

    contexto: Any                      # ContextoAplicacao (src/bootstrap.py): config, regras, repos, relogio
    replay: ReplayService


Handler = Callable[[RecursosTarefas, AnalyticalTask], ResultadoTarefa]


def montar_recursos(contexto: Any, *, relogio_replay: Relogio | None = None) -> RecursosTarefas:
    """Serviços dos handlers sobre `contexto.repos`, montados uma vez por processo.

    `relogio_replay=None` (operação) deixa o instante do replay a cargo do repositório — `clock_timestamp()` no
    PostgreSQL, relógio único (DEC-041, item 2). Os testes injetam um relógio.
    """
    repos = getattr(contexto, "repos", None)
    if repos is None:
        raise TypeError("contexto deve ter repos (Repositorios, src/persistence/ports.py)")
    return RecursosTarefas(contexto=contexto,
                           replay=ReplayService(repos, relogio=relogio_replay, regras=getattr(contexto, "regras", None)))


# -- auxiliares ---------------------------------------------------------------------------------


def _parametro_texto(tarefa: AnalyticalTask, nome: str) -> str:
    valor = tarefa.parametros.get(nome)
    if not isinstance(valor, str) or not valor.strip():
        raise ErroDefinitivo(f"tarefa {tarefa.tipo} sem o parâmetro {nome!r} (texto não vazio)")
    return valor


def _faixa(liberadas: tuple[int, ...]) -> str:
    """Índices liberados (sempre contíguos) como `a..b`, ou `nenhuma`."""
    if not liberadas:
        return "nenhuma"
    return f"{liberadas[0]}..{liberadas[-1]}"


def referencia_replay(replay_id: str, liberadas: tuple[int, ...], acao: str | None = None) -> str:
    """`resultado_ref` das tarefas do replay: a execução, o comando (se houver) e os índices liberados."""
    meio = f":{acao}" if acao else ""
    return f"replay:{replay_id}{meio}:liberadas={_faixa(liberadas)}"


def _controle_ja_aplicado(recursos: RecursosTarefas, replay_id: str, tarefa_id: str) -> bool:
    """Numa nova tentativa, o comando desta tarefa já foi gravado? Todo comando aplicado muda o estado e grava uma
    transição cujo motivo cita a tarefa (`motivo_transicao`); assim a reexecução (pelo menos uma vez) não reaplica
    nem falha por "comando incompatível" um comando que já surtiu efeito."""
    repositorio = getattr(recursos.contexto.repos, "replay", None)
    if repositorio is None:
        return False
    marca = f"(tarefa {tarefa_id})"
    try:
        return any(transicao.motivo.endswith(marca) for transicao in repositorio.transicoes(replay_id))
    except ReproducaoInexistente:
        return False


# -- handlers das tarefas leves do replay ---------------------------------------------------------


def executar_controle(recursos: RecursosTarefas, tarefa: AnalyticalTask) -> ResultadoTarefa:
    """`controle_replay`: aplica o comando do operador numa transação (DEC-042)."""
    replay_id = _parametro_texto(tarefa, "replay_id")
    acao = _parametro_texto(tarefa, "acao")
    solicitado_por = _parametro_texto(tarefa, "solicitado_por")
    if acao not in ACOES_CONTROLE:
        raise ErroDefinitivo(f"ação de controle desconhecida: {acao!r} (aceitas: {', '.join(ACOES_CONTROLE)})")
    if tarefa.tentativas > 1 and _controle_ja_aplicado(recursos, replay_id, tarefa.id):
        return ResultadoTarefa(resultado_ref=f"replay:{replay_id}:{acao}:ja_aplicado")
    try:
        liberadas = recursos.replay.aplicar_controle(replay_id, acao, solicitado_por=solicitado_por,
                                                     tarefa_id=tarefa.id)
    except ReproducaoInexistente as erro:
        raise ErroDefinitivo(str(erro)) from erro
    except ValueError as erro:                       # comando incompatível com o estado: nada foi gravado
        raise ErroDefinitivo(f"{acao} recusado: {erro}") from erro
    return ResultadoTarefa(resultado_ref=referencia_replay(replay_id, liberadas, acao))


def executar_liberacao(recursos: RecursosTarefas, tarefa: AnalyticalTask) -> ResultadoTarefa:
    """`liberacao_replay`: o tick do worker (DEC-041, item 3). Idempotente: repetido, não libera nada de novo.

    Exceção na transação: `ReplayService.liberar` conta o tick com falha e a repassa (tarefa com nova tentativa);
    no terceiro seguido, leva a execução a `falhou` e devolve sem liberar (a tarefa conclui).
    """
    replay_id = _parametro_texto(tarefa, "replay_id")
    try:
        liberadas = recursos.replay.liberar(replay_id, tarefa_id=tarefa.id)
    except ReproducaoInexistente as erro:
        raise ErroDefinitivo(str(erro)) from erro
    return ResultadoTarefa(resultado_ref=referencia_replay(replay_id, liberadas))


HANDLERS: Mapping[str, Handler] = MappingProxyType({
    "liberacao_replay": executar_liberacao,   # leve, no laço principal: ReplayService.liberar (+ ingestão, TNET3-12)
    "controle_replay": executar_controle,     # leve, no laço principal: ReplayService.aplicar_controle (DEC-042)
})
"""Tipo de tarefa -> handler (cap. 2 §2.5.6). Cada fatia acrescenta o handler do tipo que cria. Toda tarefa leve
(`TIPOS_LEVES`) tem handler aqui; o worker confere isso ao nascer."""


def conferir_handlers(handlers: Mapping[str, Handler]) -> Mapping[str, Handler]:
    """Tabela de handlers válida: chaves são tipos de tarefa, valores são chamáveis e as leves estão todas."""
    desconhecidos = sorted(set(handlers) - set(TIPOS_TAREFA))
    if desconhecidos:
        raise ValueError(f"handlers para tipos fora do contrato §5.4: {desconhecidos}")
    faltando = sorted(set(TIPOS_LEVES) - set(handlers))
    if faltando:
        raise ValueError(f"tarefas leves sem handler: {faltando}")
    if not all(callable(handler) for handler in handlers.values()):
        raise TypeError("cada handler deve ser chamável (recursos, tarefa) -> ResultadoTarefa")
    return MappingProxyType(dict(handlers))
