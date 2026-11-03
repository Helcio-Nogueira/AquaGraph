"""TUI-03 / DF-02 (cap. 4 §4.4.3): view-models de apresentação — dataclasses congeladas só com strings formatadas,
tokens por nome e números de controle (ex.: cursor). Nunca entidades de domínio nem DTOs de serviço.

Fluxo (cap. 4 §4.4.2): serviço → DTO pronto → `vm_*` (função pura, junto de cada componente) → view-model →
componente. As funções `vm_*` formatam e mapeiam enum → rótulo/token; não calculam limiar, severidade, atualidade,
ordem, faixa, delta nem classe de Δ. Os componentes recebem só view-models e devolvem chaves de ação.

DF-03: os view-models do mapa (`CamadaMapaVM`, `MapaVM`, `ItemLegendaVM`, `LegendaVM`), da série (`PontoSerieVM`,
`SerieVM`), do chip de status (`ChipVM`) e os campos do painel por tipo de elemento (`DetalheVM.status`, `.alertas`,
`.serie`, `.aviso`; `SecaoVM.notas`, `.citacao`, `.estado`) — consumidos por `map_viewer`, `legend`,
`reading_timeline` e `pipe_inspector`.
"""

from dataclasses import dataclass
from datetime import datetime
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
    """Bloco do painel (ex.: "Modelo Net3", "Cadastro complementar"), com um selo por bloco.

    DF-03: `notas` (hipótese de um valor estimado, ressalva do último valor, nota do modelo), `citacao` (texto livre
    dos dados, sempre como citação escapada) e `estado` (ex.: "Dados hidráulicos não disponíveis")."""

    titulo: str
    atributos: tuple[AtributoVM, ...]
    selo: SeloVM | None = None
    qualidade: QualidadeVM | None = None
    notas: tuple[str, ...] = ()
    citacao: str | None = None
    estado: EstadoVM | None = None


@dataclass(frozen=True)
class ChipVM:
    """Chip do cabeçalho do painel (DF-03): severidade (cor do nível) ou status (neutro, `nivel` None)."""

    rotulo: str
    nivel: SeveridadeUI | None = None
    icone: str | None = None


@dataclass(frozen=True)
class PontoSerieVM:
    """Ponto da série (DF-03): instante simulado, valor (None = não se aplica) e o rótulo pt-BR do tooltip."""

    instante: datetime
    valor: float | None
    rotulo: str


@dataclass(frozen=True)
class SerieVM:
    """Série até o cursor (cap. 4 §4.4.3, `grafico_serie`): o domínio do eixo X termina no instante do cursor."""

    titulo: str
    unidade: str
    eixo_y: str
    pontos: tuple[PontoSerieVM, ...]
    dominio_x: tuple[datetime, datetime]          # (primeira amostra, amostra do cursor) — nunca além
    resumo: str
    selo: SeloVM | None = None
    referencia: tuple[PontoSerieVM, ...] = ()     # Tela 2 (DF-06): série de referência


@dataclass(frozen=True)
class DetalheVM:
    """Painel de detalhes por tipo de elemento (trecho, nó, sensor, ocorrência).

    DF-03: `status` (chips do cabeçalho), `alertas` (alertas ativos do elemento, do serviço), `serie` (trecho: série
    até o cursor) e `aviso` (o que ainda não existe nesta versão, sem simular conteúdo)."""

    ref: RefElemento
    titulo: str
    subtitulo: str
    secoes: tuple[SecaoVM, ...]
    acoes: tuple[AcaoVM, ...] = ()
    severidade: SeveridadeUI | None = None
    status: tuple[ChipVM, ...] = ()
    alertas: tuple[LinhaAlertaVM, ...] = ()
    serie: SerieVM | None = None
    aviso: str | None = None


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
    larguras: tuple[int, ...] = ()                # DF-03: px por coluna (vazio = automático); nada truncado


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


# -- Mapa e legenda (DF-03; cap. 4 §4.4.3, §4.5.3 e §4.5.5) --------------------------------------------------------


@dataclass(frozen=True)
class CamadaMapaVM:
    """Uma camada deck.gl do mapa (`id` do cap. 4 §4.5.3) com os dados prontos: x/y de desenho, RGBA de token e
    textos já formatados (o tooltip lê `titulo`, `linha1`, `linha2` e `prov`). Nada é calculado no navegador."""

    id: str
    dados: tuple[dict, ...]


@dataclass(frozen=True)
class MapaVM:
    """Mapa esquemático (`map_viewer.mapa_rede`): camadas de baixo para cima, vista inicial e o texto acessível."""

    camadas: tuple[CamadaMapaVM, ...]
    centro: tuple[float, float]
    zoom: float
    alt: str

    def camada(self, id_: str) -> CamadaMapaVM:
        for camada in self.camadas:
            if camada.id == id_:
                return camada
        raise KeyError(id_)


@dataclass(frozen=True)
class ItemLegendaVM:
    """Item da legenda: rótulo, cor (hex de token) e forma — nada só por cor (cap. 4 §4.9)."""

    rotulo: str
    cor: str
    forma: Literal["ponto", "linha", "anel", "tracejado", "x", "fora"]


@dataclass(frozen=True)
class LegendaVM:
    """Legenda abaixo do mapa (cap. 4 §4.5.5): só o que está visível — a camada temática (título com unidade,
    classes de domínio fixo, caso especial `< 0`), as sobreposições ligadas, a fonte com o instante e o selo do bloco;
    `estado` quando a camada não tem dados (indisponível, sem amostra) e `avisos` do que ainda não existe."""

    titulo: str
    itens: tuple[ItemLegendaVM, ...]
    sobreposicoes: tuple[ItemLegendaVM, ...]
    fonte: str
    selo: SeloVM | None = None
    estado: EstadoVM | None = None
    avisos: tuple[str, ...] = ()
