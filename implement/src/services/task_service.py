"""TOP-01 (cap. 2 §2.5.5 "Fila" e §2.5.6; `contracts/README.md` §5.4 v2; CA-037): `TaskService`.

Ponto único de registro e consulta de tarefas para a UI, o agendador, o worker e as ferramentas
(`tools/tarefa.py`). Conhece a persistência só pela porta `TaskRepository` (`repos.tarefas`; camada
"services", cap. 2 §2.3.1).

- `enqueue(tipo, origem, parametros, chave_idempotencia=…)` (e `registrar`, que diz também se a tarefa é nova): monta a tarefa nova (`nova_tarefa`: `pendente`,
  0 tentativas, ID `tarefa-<uuid4>`, `criada_em` do relógio injetado) e a registra **de forma idempotente**: a
  mesma chave devolve a tarefa já registrada, sem nenhum efeito. O limite de tentativas padrão e o limite de
  execução por tipo vêm da configuração (`ConfiguracaoWorker.tentativas` e `.limites_s`, isto é,
  `[tarefas]` das regras versionadas; propostos, não validados).
- `status(tarefa_id)`, `recent(limite)` e `eventos(tarefa_id)`: consultas (estado, histórico append-only).

A reivindicação, o heartbeat, a conclusão, a falha e a reconciliação de abandonadas são do worker e do agendador
(TOP-06), direto na porta.

Log (cap. 2 §2.7.3; TOP-15): `tarefa.enfileirada` quando a tarefa é nova; `tarefa.repetida` quando a chave já estava
registrada.
"""

from collections.abc import Mapping
from datetime import datetime
import logging

from src.domain.tarefas import (
    LIMITE_TENTATIVAS_PADRAO, PRIORIDADE_PADRAO, AnalyticalTask, EventoTarefa, exigir_limite, nova_tarefa,
)
from src.persistence.ports import Relogio, Repositorios


log = logging.getLogger("aquagraph.tarefas")


class TaskService:
    """Registro idempotente e consulta da fila (cap. 2 §2.5.5). Uma instância por processo."""

    def __init__(self, repos: Repositorios, relogio: Relogio, *, limites_s: Mapping[str, int] | None = None,
                 limite_tentativas: int = LIMITE_TENTATIVAS_PADRAO) -> None:
        if getattr(repos, "tarefas", None) is None:
            raise TypeError("repos deve ter a fila (TaskRepository em repos.tarefas)")
        if not callable(relogio):
            raise TypeError("relogio deve ser chamável e devolver datetime com timezone")
        if type(limite_tentativas) is not int or limite_tentativas < 1:
            raise ValueError("limite_tentativas deve ser inteiro positivo")
        self._repos = repos
        self._relogio = relogio
        self._limites_s = dict(limites_s or {})
        self._limite_tentativas = limite_tentativas

    def _agora(self) -> datetime:
        agora = self._relogio()
        if not isinstance(agora, datetime) or agora.utcoffset() is None:
            raise ValueError("o relógio injetado deve devolver datetime com timezone")
        return agora

    def enqueue(self, tipo: str, origem: str, parametros: dict, *, chave_idempotencia: str,
                prioridade: int = PRIORIDADE_PADRAO, janela_id: str | None = None, rede_versao: str | None = None,
                modelo_versao: str | None = None, limite_tentativas: int | None = None) -> AnalyticalTask:
        """Registra a tarefa (ou devolve a já registrada com a mesma chave) e devolve a tarefa registrada."""
        return self.registrar(tipo, origem, parametros, chave_idempotencia=chave_idempotencia,
                              prioridade=prioridade, janela_id=janela_id, rede_versao=rede_versao,
                              modelo_versao=modelo_versao, limite_tentativas=limite_tentativas)[0]

    def registrar(self, tipo: str, origem: str, parametros: dict, *, chave_idempotencia: str,
                  prioridade: int = PRIORIDADE_PADRAO, janela_id: str | None = None, rede_versao: str | None = None,
                  modelo_versao: str | None = None,
                  limite_tentativas: int | None = None) -> tuple[AnalyticalTask, bool]:
        """Como `enqueue`, devolvendo também se a tarefa foi criada agora (False: a chave já estava registrada)."""
        tarefa = nova_tarefa(
            tipo, origem, parametros, chave_idempotencia=chave_idempotencia, agora=self._agora(),
            prioridade=prioridade, janela_id=janela_id, rede_versao=rede_versao, modelo_versao=modelo_versao,
            limite_tentativas=self._limite_tentativas if limite_tentativas is None else limite_tentativas)
        registrada, criada = self._repos.tarefas.enqueue(tarefa, limite_execucao_s=self._limites_s.get(tipo))
        log.info("tarefa registrada" if criada else "tarefa já registrada (mesma chave)", extra={
            "evento": "tarefa.enfileirada" if criada else "tarefa.repetida", "tarefa_id": registrada.id,
            "tipo": registrada.tipo, "chave_idempotencia": registrada.chave_idempotencia})
        return registrada, criada

    def status(self, tarefa_id: str) -> AnalyticalTask | None:
        return self._repos.tarefas.get(tarefa_id)

    def recent(self, limite: int = 50) -> list[AnalyticalTask]:
        return self._repos.tarefas.list_recent(limite=exigir_limite(limite))

    def eventos(self, tarefa_id: str) -> list[EventoTarefa]:
        return self._repos.tarefas.eventos(tarefa_id)
