"""TNET3-09 e TNET3-10 (cap. 2 §2.2.3, §2.5.1 e §2.5.3; `contracts/replay-temporal.md` v2; DEC-041; DEC-042): tipos do replay.

Camada 3 (domínio): só biblioteca padrão. Valores imutáveis trocados entre o `ReplayService`
(`src/services/replay_service.py`), as portas (`src/persistence/ports.py`) e as implementações
(`src/persistence/memory.py`, `src/persistence/postgres/replay.py`). Não são entidades do contrato
v1/v2 (`contracts/README.md` §2): espelham colunas de `replay_runs`, `replay_releases` e
`replay_transitions`, com o vocabulário único do contrato do replay (DEC-041, item 1).

- `EstadoReproducao`: uma execução (as colunas de `v_replay_estado`).
- `AmostraLiberada`: uma liberação (as colunas de `v_amostras_liberadas`).
- `TransicaoReproducao`: uma linha append-only de `replay_transitions`.
- `ResultadoNoLiberado` e `ResultadoLigacaoLiberado` (TNET3-10): uma linha de resultado hidráulico de uma
  amostra **liberada** (as colunas de `v_resultados_nos_liberados` e `v_resultados_ligacoes_liberados`), com o
  ID canônico (DEC-030) ao lado do nativo. Só existem para índices `<= cursor` (RNF-014).
- Exceções de domínio: ID repetido (CA-052), segunda execução ativa (DEC-042, item 4), execução ou
  preparação inexistente e conflito de `revision` (controle otimista).

O `EstadoOperacionalDTO` (faixa: replay + processamento) entra na TOP-15 (cap. 2 §2.2.3).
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
    last_real_at: datetime | None            # última atualização: instante real da última gravação (TNET3-10)
    revision: int                           # controle otimista: +1 a cada efeito gravado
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


@dataclass(frozen=True, kw_only=True)
class ResultadoNoLiberado:
    """Resultado de um nó numa amostra liberada, como em `v_resultados_nos_liberados` (TNET3-10)."""

    replay_id: str
    sample_index: int                        # sempre <= cursor da execução (RNF-014)
    simulated_at: datetime                   # instante simulado da amostra (demonstrativo)
    no_id: str                               # ID canônico (DEC-030): N-, TQ- ou RSV- + nativo
    no_id_nativo: str                        # ID do `.inp`
    node_type: str                           # Junction | Reservoir | Tank
    pressao_mca: float                       # negativas preservadas, sem coerção
    carga_hidraulica_m: float
    demanda_ls: float
    qualidade_trace_pct: float


@dataclass(frozen=True, kw_only=True)
class ResultadoLigacaoLiberado:
    """Resultado de uma ligação numa amostra liberada, como em `v_resultados_ligacoes_liberados` (TNET3-10)."""

    replay_id: str
    sample_index: int                        # sempre <= cursor da execução (RNF-014)
    simulated_at: datetime
    ligacao_id: str                          # ID canônico (DEC-030): T-, B- ou V- + nativo
    ligacao_id_nativo: str
    link_type: str                           # Pipe | Pump | Valve
    no_montante_id_nativo: str
    no_jusante_id_nativo: str
    vazao_ls: float
    velocidade_ms: float | None              # bomba: None (vazio), nunca zero
    perda_carga_m: float
    estado_codigo: int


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
