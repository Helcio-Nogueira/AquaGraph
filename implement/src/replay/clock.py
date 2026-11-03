"""TNET3-04: núcleo determinístico do relógio; não persiste nem agenda tarefas.

Parâmetros explícitos (DEC-017; DEC-041, item 2): `acceleration` (60) e `sample_step_s` (3600)
vêm da execução; o período real de cada amostra é `sample_step_s / acceleration` (60 s).
Acréscimos aditivos do M2 (cap. 2 §2.5.3; contrato do replay v2): `reidratar` reconstrói o valor
a partir do estado persistido em `replay_runs`; `falhar` e `encerrar` levam aos estados terminais
`falhou` e `encerrada`.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Literal


ACELERACAO_PADRAO = 60
"""DEC-017: 1 hora simulada = 60 segundos reais (fator de aceleração 60; `replay_runs.acceleration`)."""

PASSO_AMOSTRA_S_PADRAO = 3600
"""DEC-017: amostras horárias (`hydraulic_preparations.sample_step_s`)."""

ESTADOS = ("pendente", "executando", "pausada", "concluida", "encerrada", "falhou")
"""Os 6 estados de `replay_runs.state` (contrato do replay v2: `encerrada` acrescentado; DEC-041, item 4)."""

ESTADOS_ATIVOS = ("pendente", "executando", "pausada")
"""Estados que ainda podem mudar; os demais são terminais (DEC-042, item 4)."""

Estado = Literal["pendente", "executando", "pausada", "concluida", "encerrada", "falhou"]


def _inteiro_positivo(valor, nome: str) -> None:
    if type(valor) is not int or valor < 1:
        raise ValueError(f"{nome} deve ser inteiro positivo")


def _exigir_timezone(now: datetime) -> None:
    if not isinstance(now, datetime) or now.utcoffset() is None:
        raise ValueError("Relógio exige datetime com timezone")


@dataclass(frozen=True)
class ReplayClock:
    """Estado imutável, com cursor avançado somente por ação explícita do worker.

    Persistência futura deve gravar estado e liberações atomicamente. Um objeto
    em memória não fornece controle de acesso ou durabilidade operacional.
    """

    replay_id: str
    preparation_id: str
    sample_count: int
    acceleration: int = field(default=ACELERACAO_PADRAO, kw_only=True)
    sample_step_s: int = field(default=PASSO_AMOSTRA_S_PADRAO, kw_only=True)
    state: Estado = field(default="pendente", init=False)
    cursor: int = field(default=-1, init=False)
    active_elapsed: timedelta = field(default=timedelta(0), init=False)
    last_real_at: datetime | None = field(default=None, init=False)
    erro: str | None = field(default=None, init=False)

    def __post_init__(self):
        if not self.replay_id.strip() or not self.preparation_id.strip():
            raise ValueError("IDs explícitos obrigatórios")
        _inteiro_positivo(self.sample_count, "sample_count")
        _inteiro_positivo(self.acceleration, "acceleration")
        _inteiro_positivo(self.sample_step_s, "sample_step_s")
        if self.sample_step_s % self.acceleration:
            raise ValueError("sample_step_s / acceleration deve ser um número inteiro de segundos reais")

    @property
    def periodo_real(self) -> timedelta:
        """Tempo real ativo entre duas amostras: `sample_step_s / acceleration` (60 s na DEC-017)."""
        return timedelta(seconds=self.sample_step_s // self.acceleration)

    @classmethod
    def reidratar(cls, replay_id: str, preparation_id: str, sample_count: int, *, state: str,
                  cursor: int, active_elapsed: timedelta, last_real_at: datetime | None,
                  acceleration: int = ACELERACAO_PADRAO, sample_step_s: int = PASSO_AMOSTRA_S_PADRAO,
                  erro: str | None = None) -> "ReplayClock":
        """Reconstrói o relógio a partir do estado persistido (`replay_runs`), sem avançar nada.

        Aceita só estados que as operações deste núcleo produzem: `-1 <= cursor < sample_count`,
        estado compatível com o cursor, cursor igual ao índice devido pelo tempo ativo
        (`min(active_elapsed // periodo_real, sample_count - 1)`), `last_real_at` com timezone
        (ausente só antes do início) e `erro` presente só em `falhou`. Qualquer outra combinação
        é recusada com `ValueError`, sem correção silenciosa.
        """
        base = cls(replay_id, preparation_id, sample_count,
                   acceleration=acceleration, sample_step_s=sample_step_s)
        if state not in ESTADOS:
            raise ValueError(f"Estado desconhecido: {state!r}")
        if type(cursor) is not int or not -1 <= cursor < sample_count:
            raise ValueError("cursor deve ser inteiro com -1 <= cursor < sample_count")
        if not isinstance(active_elapsed, timedelta) or active_elapsed < timedelta(0):
            raise ValueError("active_elapsed deve ser timedelta não negativo")
        if last_real_at is not None:
            _exigir_timezone(last_real_at)

        ultima = sample_count - 1
        if state == "pendente" and cursor != -1:
            raise ValueError("Estado pendente exige cursor -1")
        if state == "concluida" and cursor != ultima:
            raise ValueError("Estado concluida exige cursor na última amostra")
        if state in ("executando", "pausada") and not 0 <= cursor < ultima:
            raise ValueError(f"Estado {state} exige 0 <= cursor < última amostra")
        if state in ("encerrada", "falhou") and cursor >= ultima:
            raise ValueError(f"Estado {state} não alcança a última amostra (seria concluida)")

        if cursor == -1:
            if active_elapsed != timedelta(0) or last_real_at is not None:
                raise ValueError("Antes do início não há tempo ativo nem último instante real")
        else:
            if last_real_at is None:
                raise ValueError("Reprodução iniciada exige last_real_at com timezone")
            if cursor != min(active_elapsed // base.periodo_real, ultima):
                raise ValueError("cursor incompatível com o tempo ativo")

        if state == "falhou":
            if not isinstance(erro, str) or not erro.strip():
                raise ValueError("Estado falhou exige erro")
        elif erro is not None:
            raise ValueError("erro só é registrado no estado falhou")

        return base._next(state=state, cursor=cursor, active_elapsed=active_elapsed,
                          last_real_at=last_real_at, erro=erro)

    def _next(self, **changes) -> "ReplayClock":
        from copy import copy
        result = copy(self)
        for name, value in changes.items():
            object.__setattr__(result, name, value)
        return result

    def _check_time(self, now: datetime) -> None:
        _exigir_timezone(now)
        if self.last_real_at is not None and now < self.last_real_at:
            raise ValueError("Relógio real retrocedeu")

    def _terminar(self, now: datetime, estado: str, erro: str | None) -> "ReplayClock":
        # Transição terminal: não consome tempo nem libera amostras; cursor, tempo ativo e
        # last_real_at ficam como estavam. Por isso um relógio real que recuou não a impede.
        _exigir_timezone(now)
        if self.state not in ESTADOS_ATIVOS:
            raise ValueError(f"Reprodução em estado terminal ({self.state}); recomeçar exige novo ID")
        return self._next(state=estado, erro=erro)

    def falhar(self, now: datetime, motivo: str) -> "ReplayClock":
        """`pendente`/`executando`/`pausada` -> `falhou`, guardando o motivo em `erro` (DEC-041, item 4)."""
        if not isinstance(motivo, str) or not motivo.strip():
            raise ValueError("Falha exige motivo")
        return self._terminar(now, "falhou", motivo)

    def encerrar(self, now: datetime) -> "ReplayClock":
        """`pendente`/`executando`/`pausada` -> `encerrada` (v2): decisão do operador, não falha (DEC-042)."""
        return self._terminar(now, "encerrada", None)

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
        due = min(elapsed // self.periodo_real, self.sample_count - 1)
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
