"""TNET3-04: núcleo determinístico do relógio; não persiste nem agenda tarefas."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal


@dataclass(frozen=True)
class ReplayClock:
    """Estado imutável, com cursor avançado somente por ação explícita do worker.

    Persistência futura deve gravar estado e liberações atomicamente. Um objeto
    em memória não fornece controle de acesso ou durabilidade operacional.
    """

    replay_id: str
    preparation_id: str
    sample_count: int
    state: Literal["pendente", "executando", "pausada", "concluida", "falhou"] = field(default="pendente", init=False)
    cursor: int = field(default=-1, init=False)
    active_elapsed: timedelta = field(default=timedelta(0), init=False)
    last_real_at: datetime | None = field(default=None, init=False)

    def __post_init__(self):
        if not self.replay_id.strip() or not self.preparation_id.strip():
            raise ValueError("IDs explícitos obrigatórios")
        if type(self.sample_count) is not int or self.sample_count < 1:
            raise ValueError("sample_count deve ser inteiro positivo")

    def _next(self, **changes) -> "ReplayClock":
        from copy import copy
        result = copy(self)
        for name, value in changes.items():
            object.__setattr__(result, name, value)
        return result

    def _check_time(self, now: datetime) -> None:
        if not isinstance(now, datetime) or now.utcoffset() is None:
            raise ValueError("Relógio exige datetime com timezone")
        if self.last_real_at is not None and now < self.last_real_at:
            raise ValueError("Relógio real retrocedeu")

    def start(self, now: datetime) -> tuple["ReplayClock", tuple[int, ...]]:
        self._check_time(now)
        if self.state != "pendente":
            raise ValueError("Novo início exige nova reprodução")
        return self._next(state="concluida" if self.sample_count == 1 else "executando",
                          cursor=0, last_real_at=now), (0,)

    def tick(self, now: datetime) -> tuple["ReplayClock", tuple[int, ...]]:
        self._check_time(now)
        if self.state != "executando":
            return self, ()
        elapsed = self.active_elapsed + (now - self.last_real_at)
        due = min(elapsed // timedelta(seconds=60), self.sample_count - 1)
        released = tuple(range(self.cursor + 1, due + 1))
        return self._next(active_elapsed=elapsed, last_real_at=now, cursor=due,
                          state="concluida" if due == self.sample_count - 1 else "executando"), released

    def pause(self, now: datetime) -> tuple["ReplayClock", tuple[int, ...]]:
        if self.state != "executando":
            raise ValueError("Somente reprodução executando pode ser pausada")
        advanced, released = self.tick(now)
        if advanced.state == "concluida":
            return advanced, released
        return advanced._next(state="pausada"), released

    def resume(self, now: datetime) -> "ReplayClock":
        self._check_time(now)
        if self.state != "pausada":
            raise ValueError("Somente reprodução pausada pode ser retomada")
        return self._next(state="executando", last_real_at=now)

    def require_released(self, sample_index: int) -> None:
        """Consulta não avança relógio: índice futuro/negativo é rejeitado."""
        if type(sample_index) is not int or sample_index < 0 or sample_index > self.cursor:
            raise ValueError("Amostra ainda não liberada ou índice inválido")
