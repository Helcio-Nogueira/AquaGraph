"""TNET3-09 (cap. 2 §2.2.3, §2.5.1 e §2.5.3; `contracts/replay-temporal.md` v2; DEC-041; DEC-042): tipos do replay.

Camada 3 (domínio): só biblioteca padrão. Valores imutáveis trocados entre o `ReplayService`
(`src/services/replay_service.py`), as portas (`src/persistence/ports.py`) e as implementações
(`src/persistence/memory.py`, `src/persistence/postgres/replay.py`). Não são entidades do contrato
v1/v2 (`contracts/README.md` §2): espelham colunas de `replay_runs`, `replay_releases` e
`replay_transitions`, com o vocabulário único do contrato do replay (DEC-041, item 1).

- `EstadoReproducao`: uma execução (as colunas de `v_replay_estado`).
- `AmostraLiberada`: uma liberação (as colunas de `v_amostras_liberadas`).
- `TransicaoReproducao`: uma linha append-only de `replay_transitions`.
- Exceções de domínio: ID repetido (CA-052), segunda execução ativa (DEC-042, item 4), execução ou
  preparação inexistente e conflito de `revision` (controle otimista).

`ResultadoNoLiberado` e `ResultadoLigacaoLiberado` (leitura restrita ao cursor) entram na TNET3-10, e o
`EstadoOperacionalDTO` (faixa: replay + processamento) na TOP-15 (cap. 2 §2.2.3).
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, kw_only=True)
class EstadoReproducao:
    """Estado de uma execução (`replay_runs` + preparação), como em `v_replay_estado` (contrato v2)."""

    replay_id: str
    preparation_id: str
    scenario_id: str
    rede_versao: str                         # hydraulic_preparations.network_sha256
    state: str                               # pendente | executando | pausada | concluida | encerrada | falhou
    cursor: int                              # maior índice liberado; -1 antes do início
    sample_count: int
    started_at: datetime | None              # instante real do `iniciar` (relógio único)
    last_real_at: datetime | None
    revision: int                            # controle otimista: +1 a cada efeito gravado
    erro: str | None                         # só em `falhou`
    instante_simulado_cursor: datetime | None  # simulated_at da amostra `cursor`; None antes do início


@dataclass(frozen=True, kw_only=True)
class AmostraLiberada:
    """Uma amostra liberada (`replay_releases` + `hydraulic_samples`), como em `v_amostras_liberadas`."""

    replay_id: str
    sample_index: int
    elapsed_s: int
    simulated_at: datetime                   # instante simulado (demonstrativo), nunca o real
    available_at: datetime                   # instante real da liberação (relógio único)
    ingested_at: datetime | None             # None até a ingestão (TNET3-12); nunca inventado
    analyzed_at: datetime | None             # None até haver análise (F10); nunca inventado


@dataclass(frozen=True, kw_only=True)
class TransicaoReproducao:
    """Uma linha append-only de `replay_transitions`: mudança de estado de uma execução."""

    replay_id: str
    revision: int                            # revision da execução depois da mudança (0 na criação)
    de: str | None                           # None na criação
    para: str
    em: datetime
    motivo: str


class ReproducaoInexistente(LookupError):
    """Não há execução com esse ID."""


class PreparacaoNaoRegistrada(LookupError):
    """A execução pede uma preparação que não foi importada (TNET3-08)."""


class ReproducaoJaRegistrada(ValueError):
    """ID de execução repetido: novo início exige novo ID (DEC-017; CA-052)."""


class ReproducaoAtivaExistente(ValueError):
    """Já há uma execução ativa (`pendente`, `executando` ou `pausada`): só uma por vez (DEC-042, item 4)."""


class ConflitoRevisao(RuntimeError):
    """A `revision` da execução mudou entre a leitura bloqueada e a escrita (controle otimista)."""
