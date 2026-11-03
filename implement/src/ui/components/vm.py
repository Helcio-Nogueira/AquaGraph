"""TUI-03 / DF-02 (cap. 4 §4.4.3): view-models de apresentação — dataclasses congeladas só com strings formatadas,
tokens por nome e números de controle (ex.: cursor). Nunca entidades de domínio nem DTOs de serviço.

Fluxo (cap. 4 §4.4.2): serviço → DTO pronto → `vm_*` (função pura, junto de cada componente) → view-model →
componente. As funções `vm_*` formatam e mapeiam enum → rótulo/token; não calculam limiar, severidade, atualidade,
ordem, faixa, delta nem classe de Δ. Os componentes recebem só view-models e devolvem chaves de ação.

Os view-models do mapa (`MapaVM`, `LegendaVM`) e das séries (`SerieVM`) entram com os componentes que os desenham
(DF-03: `map_viewer`, `legend`, `reading_timeline`).
"""

from dataclasses import dataclass
from typing import Literal


SeveridadeUI = Literal["critico", "alto", "atencao", "normal", "informativo"]
TipoSelo = Literal["simulado", "modelo", "sintetico", "ilustrativo", "experimental", "estimado"]
TipoEstado = Literal["vazio", "carregando", "executando", "pendente", "falha", "indisponivel", "ilustrativo",
                     "concluido"]
Natureza = Literal["modelo", "cadastro", "estimativa", "desconhecido", "nao_informado", "nao_aplicavel", "simulado"]

NIVEIS_SEVERIDADE: tuple[str, ...] = ("critico", "alto", "atencao", "normal", "informativo")
TIPOS_SELO: tuple[str, ...] = ("simulado", "modelo", "sintetico", "ilustrativo", "experimental", "estimado")
TIPOS_ESTADO: tuple[str, ...] = ("vazio", "carregando", "executando", "pendente", "falha", "indisponivel",
                                 "ilustrativo", "concluido")


@dataclass(frozen=True)
class RefElemento:
    """Elemento selecionável (mapa, listas, banner): tipo e ID canônico (DEC-030)."""

    tipo: Literal["no", "trecho", "sensor", "ocorrencia"]
    id: str


@dataclass(frozen=True)
class AcaoVM:
    """Ação oferecida por um bloco. O rótulo sempre vem de `textos.py`; primária ⇒ key `ag-cta-<chave>`."""

    chave: str
    rotulo: str
    icone: str | None = None
    primaria: bool = False
    motivo_desabilitada: str | None = None


@dataclass(frozen=True)
class SeloVM:
    """Selo de proveniência de um bloco (cap. 4 §4.2.3): o texto aparece sempre; `detalhes` vão para o popover."""

    tipo: TipoSelo
    texto: str
    detalhes: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class EstadoVM:
    """Estado explícito de um bloco (cap. 4 §4.8): nunca um zero ou um vazio no lugar do dado ausente."""

    tipo: TipoEstado
    titulo: str
    texto: str = ""
    acoes: tuple[str, ...] = ()                   # chaves de ação; o rótulo vem de textos.ACOES


@dataclass(frozen=True)
class KpiVM:
    """Cartão de KPI da F02 (`st.metric(border=True)`): valor já formatado; sem delta nem tendência."""

    rotulo: str
    valor: str
    detalhe: str = ""
    ajuda: str | None = None


@dataclass(frozen=True)
class QualidadeVM:
    """Quádrupla de qualidade (RNF-003; cap. 4 §4.2.4): origem e as três dimensões, sempre visíveis; exceções como
    chips fantasma `(tipo, texto)`. A proveniência fica no `SeloVM` do bloco, nunca aqui."""

    origem: str
    disponibilidade: str
    validade: str
    atualidade: str
    excecoes: tuple[tuple[str, str], ...] = ()    # tipo ∈ desatualizada | suspeita | indisponivel | invalida


@dataclass(frozen=True)
class BannerVM:
    """Banner prioritário (cap. 4 §4.2.2): só com alerta ≥ `alerta` ou falha de dados; o selo é obrigatório quando o
    item é mock ou experimental."""

    nivel: Literal["critico", "alto", "atencao", "normal", "informativo", "falha"]
    titulo: str
    texto: str
    acao: AcaoVM | None = None
    selo: SeloVM | None = None


@dataclass(frozen=True)
class LinhaAlertaVM:
    """Linha da aba Detecta (cap. 4 §4.6.3)."""

    severidade: SeveridadeUI
    tipo_rotulo: str
    texto: str
    quando: str
    selo: SeloVM | None
    ref: RefElemento | None


@dataclass(frozen=True)
class AtributoVM:
    """Atributo do painel de detalhes: rótulo, valor formatado (ou o texto da ausência) e a natureza do valor."""

    rotulo: str
    valor: str
    natureza: Natureza
    nota: str | None = None                       # hipótese de um valor estimado, nota do modelo


@dataclass(frozen=True)
class SecaoVM:
    """Bloco do painel (ex.: "Modelo Net3", "Cadastro complementar"), com um selo por bloco."""

    titulo: str
    atributos: tuple[AtributoVM, ...]
    selo: SeloVM | None = None
    qualidade: QualidadeVM | None = None


@dataclass(frozen=True)
class DetalheVM:
    """Painel de detalhes por tipo de elemento (trecho, nó, sensor, ocorrência)."""

    ref: RefElemento
    titulo: str
    subtitulo: str
    secoes: tuple[SecaoVM, ...]
    acoes: tuple[AcaoVM, ...] = ()
    severidade: SeveridadeUI | None = None


@dataclass(frozen=True)
class LinhaRankingVM:
    """Linha da fila preventiva F07, na ordem do serviço (sem %, sem barra de progresso)."""

    posicao: str
    trecho: str
    categoria: str
    pontuacao: str
    incerteza: str
    n_ausentes: str
    selo_incerteza: SeloVM | None = None


@dataclass(frozen=True)
class EventoLinhaTempoVM:
    """Item da linha do tempo (aba Aprende)."""

    quando: str
    titulo: str
    texto: str
    atual: bool = False
    versao: str = ""
    selos: tuple[SeloVM, ...] = ()


@dataclass(frozen=True)
class TabelaVM:
    """Tabela genérica (`st.dataframe` com `TextColumn`): números já formatados em pt-BR; `chaves` identifica cada
    linha para a seleção (mesma ordem de `linhas`, que é a ordem do serviço)."""

    colunas: tuple[str, ...]
    linhas: tuple[tuple[str, ...], ...]
    chaves: tuple[str, ...] = ()
    vazio: EstadoVM | None = None                 # o que mostrar sem linhas (nunca uma tabela vazia sem texto)


@dataclass(frozen=True)
class ReproducaoVM:
    """Faixa de reprodução (cap. 4 §4.4.3 e §4.6.7), montada por `replay_bar.vm_reproducao` a partir do
    `EstadoOperacionalDTO`. Rótulos vazios = nada a mostrar (antes do início não há amostra nem instante)."""

    estado: str                                   # state da reprodução ou "nao_iniciada" (sem execução)
    estado_rotulo: str
    amostra_rotulo: str
    instante_rotulo: str
    velocidade_rotulo: str
    processamento: str                            # "ativo" | "indisponivel" (decidido no serviço)
    processamento_rotulo: str
    fracao_liberada: float                        # 0–1: posição do cursor na série, nunca além dele
    cursor: int                                   # -1 antes da primeira amostra
    marcas: tuple[tuple[str, float], ...]         # (D1…Dn, posição 0–1 na trilha): divisas dos dias simulados
    selo: SeloVM | None                           # proveniência da reprodução, só no popover; None sem amostra
    estado_bloco: EstadoVM | None                 # vazio ou falha (processamento), abaixo da faixa
    sem_atualizacao_rotulo: str = ""              # vazio até 90 s sem consulta bem-sucedida (TUI-04)


@dataclass(frozen=True)
class ControleVM:
    """Painel "Controle da demonstração" (DEC-042; DF-02): ações possíveis no estado atual, a velocidade corrente e
    as opções oferecidas pelo serviço `ControleDemonstracao`."""

    acoes: tuple[AcaoVM, ...]
    velocidade: int
    velocidades: tuple[int, ...]
    rotulos_velocidade: tuple[str, ...]
