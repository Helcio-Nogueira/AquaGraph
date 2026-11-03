"""TOP-01 (cap. 2 §2.5.1, §2.5.6, §2.6.3 e §2.6.4; `contracts/README.md` §5.4/§5.5 v2; CA-037, CA-041): fila
persistente e metadados de artefato no PostgreSQL.

Camada "persistência (implementações)" (cap. 2 §2.3.1): `sqlalchemy` Core e `psycopg`, sobre as `sa.Table` de
`tabelas.py` (espelho da revisão `0002_tarefas_artefatos`). O schema vem do `search_path` do engine.

`TarefasPostgres` — `TaskRepository` (`src/persistence/ports.py`). Cada operação é **uma** transação curta, sem
transação aberta durante o processamento da tarefa:
- `enqueue`: `INSERT … ON CONFLICT (chave_idempotencia) DO NOTHING RETURNING`; o evento de registro é gravado pelo
  gatilho `analytical_tasks_evento_de_registro` da revisão `0002b` (REV-M2.a, achado A2: o Web App não tem INSERT em
  `analytical_task_events`). Sem linha devolvida, a tarefa existente é lida pela chave (`(existente, False)`). Duas
  chamadas simultâneas com a mesma chave se serializam no índice único: a segunda espera a primeira e devolve a
  existente. PK repetida com outra chave -> `TarefaJaRegistrada`. Funciona com o login do Web App (`aquagraph_app`:
  SELECT e INSERT em `analytical_tasks`), que pela RLS da `0002b` só registra o pedido `controle_replay` da UI.
- `claim`: `SELECT … ORDER BY prioridade DESC, criada_em, id LIMIT 1 FOR UPDATE SKIP LOCKED` da próxima tarefa
  reivindicável, transição pura `reivindicar` (`src/domain/tarefas.py`) e `UPDATE` + evento, na mesma transação:
  duas reivindicações simultâneas nunca pegam a mesma tarefa, e uma linha bloqueada por outra transação é pulada,
  sem espera (CA-037). Uma linha que não vira `AnalyticalTask` ou que não pode ser reivindicada (REV-M2.a, achado A3:
  "registro inválido") vai para `falhou` na própria transação, com um evento e o log `tarefa.registro_invalido`, e a
  reivindicação segue para a próxima: a fila não fica envenenada.
- `list_recent`: pula, com o mesmo log, a linha que não vira `AnalyticalTask`.
- `complete`, `fail`, `cancel`: `SELECT … FOR UPDATE` da tarefa, transição pura e `UPDATE` + evento.
- `heartbeat`: um `UPDATE … WHERE estado = 'executando' AND executor_id = :executor` (sem evento).
- `recover_abandoned`: `SELECT … WHERE estado = 'executando' AND heartbeat_em <= agora - prazo FOR UPDATE SKIP
  LOCKED`, transição `recuperar` e `UPDATE` + evento de cada uma (CA-041).
O evento de cada transição recebe `seq = max(seq) + 1` da tarefa, calculado sob o bloqueio da linha da tarefa.
Os instantes vêm do chamador (`agora`, com timezone), como na memória.

`ArtefatosPostgres` — `ArtifactRepository`: INSERT append-only; PK ou UNIQUE (`sha256`, `localizacao`) repetidos
(SQLSTATE 23505) -> `ArtefatoJaRegistrado`, sem efeito.

`HeartbeatsPostgres` — `HeartbeatRepository` (TOP-15; cap. 2 §2.6.3 e §2.7.3): `beat` é um
`INSERT … ON CONFLICT (componente, instancia) DO UPDATE` em `process_heartbeats` (papel `aquagraph_worker`), com
`visto_em` = o `agora` do processo que envia o sinal; `status` lê a view `v_status_sistema` (revisão `0002a`), que o
login do Web App também lê — a tabela-base fica fora do alcance dele (cap. 2 §2.6.4).
"""

from collections.abc import Mapping
from datetime import datetime, timedelta
import logging

import psycopg
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Connection, Engine

from src.domain import tarefas as fila
from src.domain.tarefas import (
    AnalysisArtifact, AnalyticalTask, ArtefatoJaRegistrado, EventoTarefa, TarefaInexistente, TarefaJaRegistrada,
    TransicaoTarefaInvalida,
)
from src.persistence.ports import SinalProcesso, conferir_limite_execucao, conferir_tipos
from src.persistence.postgres import tabelas


VIOLACAO_UNICIDADE = "23505"
CHAVE_PRIMARIA_TAREFAS = "analytical_tasks_pkey"
REGISTRO_INVALIDO = "registro inválido"
"""Início do `erro_resumido` de uma linha que o claim leva a `falhou` sem executá-la (REV-M2.a, achado A3)."""
LIMITE_ERRO_RESUMIDO = 500

_T = tabelas.analytical_tasks
_E = tabelas.analytical_task_events
_A = tabelas.analysis_artifacts
_H = tabelas.process_heartbeats
_CAMPOS_TAREFA = tuple(campo for campo in _T.c.keys() if campo != "limite_execucao_s")

log = logging.getLogger("aquagraph.fila")


def _exigir_engine(engine: object) -> Engine:
    if not isinstance(engine, Engine):
        raise TypeError("engine deve ser um sqlalchemy.engine.Engine (src/persistence/postgres/engine.py)")
    return engine


def _erro_do_driver(erro: BaseException) -> psycopg.Error | None:
    original = getattr(erro, "orig", None)
    return original if isinstance(original, psycopg.Error) else None


def _tarefa(linha: Mapping) -> AnalyticalTask:
    return AnalyticalTask(**{campo: linha[campo] for campo in _CAMPOS_TAREFA})


def _valores(tarefa: AnalyticalTask) -> dict:
    return {campo: getattr(tarefa, campo) for campo in _CAMPOS_TAREFA}


class TarefasPostgres:
    """`TaskRepository` sobre o PostgreSQL (worker e agendador: `aquagraph_worker`; pedidos: `aquagraph_app`)."""

    def __init__(self, engine: Engine) -> None:
        self._engine = _exigir_engine(engine)

    # -- auxiliares ----------------------------------------------------------------------------

    @staticmethod
    def _seq_seguinte(conexao: Connection, tarefa_id: str) -> int:
        """`seq` do próximo evento da tarefa: o último + 1 (sob o bloqueio da linha da tarefa)."""
        return conexao.execute(sa.select(sa.func.coalesce(sa.func.max(_E.c.seq), 0) + 1)
                               .where(_E.c.tarefa_id == tarefa_id)).scalar_one()

    def _evento(self, conexao: Connection, antes: AnalyticalTask, depois: AnalyticalTask, em: datetime) -> None:
        """Evento de uma transição (o de registro é do gatilho da `0002b`)."""
        conexao.execute(sa.insert(_E).values(
            tarefa_id=depois.id, seq=self._seq_seguinte(conexao, depois.id), de=antes.estado, para=depois.estado,
            em=em, executor_id=depois.executor_id, detalhe=fila.detalhe_do_evento(antes, depois)))

    def _descartar_invalida(self, conexao: Connection, linha: Mapping, erro: Exception, agora: datetime) -> None:
        """Linha reivindicável que não vira `AnalyticalTask` (ou não pode ser reivindicada): `falhou` sem execução,
        com o motivo em `erro_resumido` e um evento, na transação do claim (REV-M2.a, achado A3). Os CHECKs da 0002 e
        da 0002b aceitam o resultado: `falhou` com `concluida_em`, `erro_resumido` e sem `proxima_tentativa_em`."""
        motivo = " ".join(f"{REGISTRO_INVALIDO}: {type(erro).__name__}: {erro}".split())[:LIMITE_ERRO_RESUMIDO]
        tarefa_id = linha["id"]
        conexao.execute(sa.update(_T).where(_T.c.id == tarefa_id).values(
            estado="falhou", concluida_em=agora, proxima_tentativa_em=None, erro_resumido=motivo))
        conexao.execute(sa.insert(_E).values(
            tarefa_id=tarefa_id, seq=self._seq_seguinte(conexao, tarefa_id), de=linha["estado"], para="falhou",
            em=agora, executor_id=None, detalhe=motivo))
        log.warning("registro inválido na fila levado a falhou", extra={
            "evento": "tarefa.registro_invalido", "tarefa_id": tarefa_id, "tipo": linha["tipo"], "erro": motivo})

    def _gravar(self, conexao: Connection, antes: AnalyticalTask, depois: AnalyticalTask,
                em: datetime) -> AnalyticalTask:
        valores = {campo: valor for campo, valor in _valores(depois).items() if campo != "id"}
        conexao.execute(sa.update(_T).where(_T.c.id == depois.id).values(**valores))
        self._evento(conexao, antes, depois, em)
        return depois

    @staticmethod
    def _bloquear(conexao: Connection, tarefa_id: str) -> AnalyticalTask:
        linha = conexao.execute(sa.select(*(_T.c[c] for c in _CAMPOS_TAREFA)).where(_T.c.id == tarefa_id)
                                .with_for_update()).mappings().one_or_none()
        if linha is None:
            raise TarefaInexistente(f"tarefa inexistente: {tarefa_id}")
        return _tarefa(linha)

    def _transicao(self, tarefa_id: str, agora: datetime, aplicar) -> AnalyticalTask:
        with self._engine.connect() as conexao, conexao.begin():
            atual = self._bloquear(conexao, tarefa_id)
            return self._gravar(conexao, atual, aplicar(atual), agora)

    def _selecionar(self):
        return sa.select(*(_T.c[c] for c in _CAMPOS_TAREFA))

    # -- porta TaskRepository -----------------------------------------------------------------

    def enqueue(self, tarefa: AnalyticalTask, *,
                limite_execucao_s: int | None = None) -> tuple[AnalyticalTask, bool]:
        fila.conferir_nova(tarefa)
        conferir_limite_execucao(limite_execucao_s)
        comando = (pg_insert(_T).values(**_valores(tarefa), limite_execucao_s=limite_execucao_s)
                   .on_conflict_do_nothing(index_elements=[_T.c.chave_idempotencia])
                   .returning(*(_T.c[c] for c in _CAMPOS_TAREFA)))
        with self._engine.connect() as conexao:
            try:
                with conexao.begin():
                    linha = conexao.execute(comando).mappings().one_or_none()
                    if linha is None:                              # chave já registrada: nenhum efeito
                        existente = conexao.execute(self._selecionar().where(
                            _T.c.chave_idempotencia == tarefa.chave_idempotencia)).mappings().one()
                        return _tarefa(existente), False
                    registrada = _tarefa(linha)                    # o evento de registro vem do gatilho (0002b)
            except sa.exc.IntegrityError as erro:
                driver = _erro_do_driver(erro)
                if (driver is not None and driver.sqlstate == VIOLACAO_UNICIDADE
                        and driver.diag.constraint_name == CHAVE_PRIMARIA_TAREFAS):
                    raise TarefaJaRegistrada(f"tarefa já registrada com outra chave: {tarefa.id}") from None
                raise
        return registrada, True

    def claim(self, executor_id: str, agora: datetime,
              tipos: frozenset[str] | None = None) -> AnalyticalTask | None:
        tipos = conferir_tipos(tipos)
        fila.exigir_agora(agora)
        consulta = self._selecionar().where(sa.or_(
            _T.c.estado == "pendente",
            sa.and_(_T.c.estado == "aguardando_nova_tentativa", _T.c.proxima_tentativa_em <= agora)))
        if tipos is not None:
            consulta = consulta.where(_T.c.tipo.in_(sorted(tipos)))
        consulta = (consulta.order_by(_T.c.prioridade.desc(), _T.c.criada_em, _T.c.id).limit(1)
                    .with_for_update(skip_locked=True))
        while True:              # cada volta leva uma linha inválida a `falhou` (sai da fila) ou devolve o resultado
            with self._engine.connect() as conexao, conexao.begin():
                linha = conexao.execute(consulta).mappings().one_or_none()
                if linha is None:
                    return None
                try:
                    atual = _tarefa(linha)
                except (ValueError, TypeError) as erro:     # a linha não vira AnalyticalTask
                    self._descartar_invalida(conexao, linha, erro, agora)
                    continue
                try:
                    reivindicada = fila.reivindicar(atual, executor_id, agora)
                except TransicaoTarefaInvalida as erro:     # ex.: aguardando sem tentativas restantes
                    self._descartar_invalida(conexao, linha, erro, agora)
                    continue
                return self._gravar(conexao, atual, reivindicada, agora)

    def heartbeat(self, tarefa_id: str, executor_id: str, agora: datetime) -> bool:
        fila.exigir_agora(agora)
        with self._engine.connect() as conexao, conexao.begin():
            return conexao.execute(sa.update(_T).where(
                _T.c.id == tarefa_id, _T.c.estado == "executando", _T.c.executor_id == executor_id,
            ).values(heartbeat_em=agora)).rowcount == 1

    def complete(self, tarefa_id: str, executor_id: str, agora: datetime, *,
                 resultado_ref: str | None, artefato_ref: str | None) -> AnalyticalTask:
        return self._transicao(tarefa_id, agora, lambda atual: fila.concluir(
            atual, executor_id, agora, resultado_ref=resultado_ref, artefato_ref=artefato_ref))

    def fail(self, tarefa_id: str, executor_id: str, agora: datetime, *, erro_resumido: str,
             log_ref: str | None, nova_tentativa_em: datetime | None) -> AnalyticalTask:
        return self._transicao(tarefa_id, agora, lambda atual: fila.falhar(
            atual, executor_id, agora, erro_resumido=erro_resumido, log_ref=log_ref,
            nova_tentativa_em=nova_tentativa_em))

    def recover_abandoned(self, agora: datetime, prazo: timedelta) -> list[str]:
        fila.exigir_agora(agora)
        fila.exigir_prazo(prazo)
        consulta = (self._selecionar().where(_T.c.estado == "executando", _T.c.heartbeat_em <= agora - prazo)
                    .order_by(_T.c.id).with_for_update(skip_locked=True))
        with self._engine.connect() as conexao, conexao.begin():
            atuais = [_tarefa(linha) for linha in conexao.execute(consulta).mappings()]
            novas = [fila.recuperar(atual, agora, prazo) for atual in atuais]   # tudo validado antes de gravar
            for atual, nova in zip(atuais, novas):
                self._gravar(conexao, atual, nova, agora)
        return [atual.id for atual in atuais]

    def cancel(self, tarefa_id: str, agora: datetime, motivo: str) -> AnalyticalTask:
        return self._transicao(tarefa_id, agora, lambda atual: fila.cancelar(atual, agora, motivo))

    def get(self, tarefa_id: str) -> AnalyticalTask | None:
        with self._engine.connect() as conexao:
            linha = conexao.execute(self._selecionar().where(_T.c.id == tarefa_id)).mappings().one_or_none()
        return None if linha is None else _tarefa(linha)

    def list_recent(self, *, limite: int = 50) -> list[AnalyticalTask]:
        fila.exigir_limite(limite)
        consulta = self._selecionar().order_by(_T.c.criada_em.desc(), _T.c.id.desc()).limit(limite)
        with self._engine.connect() as conexao:
            linhas = conexao.execute(consulta).mappings().all()
        tarefas = []
        for linha in linhas:
            try:
                tarefas.append(_tarefa(linha))
            except (ValueError, TypeError) as erro:         # registro inválido (achado A3): pulado, com log
                log.warning("registro inválido na fila ignorado na listagem", extra={
                    "evento": "tarefa.registro_invalido", "tarefa_id": linha["id"], "tipo": linha["tipo"],
                    "erro": " ".join(f"{type(erro).__name__}: {erro}".split())[:LIMITE_ERRO_RESUMIDO]})
        return tarefas

    def eventos(self, tarefa_id: str) -> list[EventoTarefa]:
        consulta = sa.select(_E).where(_E.c.tarefa_id == tarefa_id).order_by(_E.c.seq)
        with self._engine.connect() as conexao:
            return [EventoTarefa(**linha) for linha in conexao.execute(consulta).mappings()]

    def limite_execucao_s(self, tarefa_id: str) -> int | None:
        with self._engine.connect() as conexao:
            linha = conexao.execute(sa.select(_T.c.limite_execucao_s).where(_T.c.id == tarefa_id)).one_or_none()
        if linha is None:
            raise TarefaInexistente(f"tarefa inexistente: {tarefa_id}")
        return linha.limite_execucao_s


class ArtefatosPostgres:
    """`ArtifactRepository` sobre o PostgreSQL (append-only; papéis `aquagraph_worker` e `aquagraph_prep`)."""

    def __init__(self, engine: Engine) -> None:
        self._engine = _exigir_engine(engine)

    def register(self, artefato: AnalysisArtifact) -> None:
        if not isinstance(artefato, AnalysisArtifact):
            raise TypeError("register recebe um AnalysisArtifact (src/domain/tarefas.py)")
        valores = {campo: getattr(artefato, campo) for campo in _A.c.keys()}
        with self._engine.connect() as conexao:
            try:
                with conexao.begin():
                    conexao.execute(sa.insert(_A).values(**valores))
            except sa.exc.IntegrityError as erro:
                driver = _erro_do_driver(erro)
                if driver is not None and driver.sqlstate == VIOLACAO_UNICIDADE:
                    raise ArtefatoJaRegistrado(f"artefato já registrado (append-only): {artefato.id}") from None
                raise

    def get(self, artefato_id: str) -> AnalysisArtifact | None:
        with self._engine.connect() as conexao:
            linha = conexao.execute(sa.select(_A).where(_A.c.id == artefato_id)).mappings().one_or_none()
        return None if linha is None else AnalysisArtifact(**linha)


class HeartbeatsPostgres:
    """`HeartbeatRepository` sobre o PostgreSQL: grava em `process_heartbeats` (`aquagraph_worker`) e lê pela view
    `v_status_sistema` (também pelo login do Web App)."""

    STATUS = sa.text("SELECT componente, instancia, pid, host, iniciado_em, visto_em, versao_codigo "
                     "FROM v_status_sistema ORDER BY componente, instancia")

    def __init__(self, engine: Engine) -> None:
        self._engine = _exigir_engine(engine)

    def beat(self, componente: str, instancia: str, agora: datetime, *, pid: int, host: str,
             iniciado_em: datetime, versao_codigo: str | None = None) -> None:
        sinal = SinalProcesso(componente=componente, instancia=instancia, pid=pid, host=host,
                              iniciado_em=iniciado_em, visto_em=agora, versao_codigo=versao_codigo)
        valores = {campo: getattr(sinal, campo) for campo in _H.c.keys()}
        comando = pg_insert(_H).values(**valores)
        comando = comando.on_conflict_do_update(
            index_elements=[_H.c.componente, _H.c.instancia],
            set_={campo: comando.excluded[campo] for campo in ("pid", "host", "iniciado_em", "visto_em",
                                                                "versao_codigo")})
        with self._engine.connect() as conexao, conexao.begin():
            conexao.execute(comando)

    def status(self) -> list[SinalProcesso]:
        with self._engine.connect() as conexao:
            return [SinalProcesso(**linha) for linha in conexao.execute(self.STATUS).mappings()]
