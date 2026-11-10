"""Modelos estáveis da F01, conforme contracts/README.md, seções 1–2.13.

Valores físicos já devem chegar nas unidades canônicas; este módulo não
normaliza unidades, datas, identificadores ou classificações de qualidade.
Datas são datetime com timezone. Campos opcionais desconhecidos ficam None.
Validação local ocorre na construção; unicidade, FKs e igualdade da unidade
da leitura com a do sensor dependem do contexto de integração/persistência.
Não há armazenamento global, inferência de vínculos ou cálculo hidráulico.

O enum incerteza_cadastral segue a DEC-014, sem classificação automática
nem redução automática da prioridade preventiva. Metadados de importação e sem_vinculo não são
acrescentados às entidades: o contrato não os define nesses schemas. A
integração deverá preservar essa proveniência.
"""

from dataclasses import dataclass, fields
from datetime import datetime
from types import UnionType
from typing import Any, Literal, TypedDict, get_args, get_origin, get_type_hints


class Point(TypedDict):
    type: Literal["Point"]
    coordinates: list[float]


class LineString(TypedDict):
    type: Literal["LineString"]
    coordinates: list[list[float]]


class Polygon(TypedDict):
    type: Literal["Polygon"]
    coordinates: list[list[list[float]]]


QualidadeCadastro = Literal["completo", "parcial", "estimado", "desconhecido"]


def _check_type(value: Any, annotation: Any, name: str) -> None:
    """Verifica os tipos declarados sem coerção nem preenchimento de dados."""
    if annotation is Any:
        return
    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is UnionType:
        for alternative in args:
            try:
                _check_type(value, alternative, name)
                return
            except (TypeError, ValueError):
                pass
        raise TypeError(f"{name}: tipo incompatível com {annotation}")
    if origin is Literal:
        if value not in args or type(value) is not type(args[0]):
            raise ValueError(f"{name}: esperado um de {args}")
    elif origin is list:
        if not isinstance(value, list):
            raise TypeError(f"{name}: esperado list")
        for item in value:
            _check_type(item, args[0], name)
    elif origin is dict:
        if not isinstance(value, dict):
            raise TypeError(f"{name}: esperado dict")
        for key, item in value.items():
            _check_type(key, args[0], name)
            _check_type(item, args[1], name)
    elif annotation in (Point, LineString, Polygon):
        if not isinstance(value, dict):
            raise TypeError(f"{name}: esperado objeto GeoJSON")
        for key, kind in get_type_hints(annotation).items():
            if key not in value:
                raise ValueError(f"{name}: campo GeoJSON ausente: {key}")
            _check_type(value[key], kind, f"{name}.{key}")
        _check_geometry(value, name)
    elif annotation is float:
        if type(value) not in (float, int):
            raise TypeError(f"{name}: esperado número")
    elif annotation in (int, bool):
        if type(value) is not annotation:
            raise TypeError(f"{name}: esperado {annotation.__name__}")
    elif not isinstance(value, annotation):
        raise TypeError(f"{name}: esperado {annotation}")
    if isinstance(value, datetime) and value.utcoffset() is None:
        raise ValueError(f"{name}: timezone obrigatório")


def _check_geometry(geometry: dict, name: str) -> None:
    def position(point: list[float]) -> None:
        if len(point) < 2 or not (-180 <= point[0] <= 180 and -90 <= point[1] <= 90):
            raise ValueError(f"{name}: coordenadas WGS84 inválidas")

    coordinates = geometry["coordinates"]
    match geometry["type"]:
        case "Point":
            position(coordinates)
        case "LineString":
            if len(coordinates) < 2:
                raise ValueError(f"{name}: LineString requer pelo menos dois pontos")
            for point in coordinates:
                position(point)
        case "Polygon":
            if not coordinates:
                raise ValueError(f"{name}: Polygon requer anel")
            for ring in coordinates:
                if len(ring) < 4 or ring[0] != ring[-1]:
                    raise ValueError(f"{name}: anel deve ser fechado com ao menos quatro posições")
                for point in ring:
                    position(point)


class _Model:
    def __post_init__(self) -> None:
        annotations = get_type_hints(type(self))
        for field in fields(self):
            _check_type(getattr(self, field.name), annotations[field.name], field.name)


@dataclass(kw_only=True)
class Setor(_Model):
    id: str
    nome: str
    fonte: str
    atualizado_em: datetime
    geometria_contorno: Polygon | None = None
    sistema_origem_id: str | None = None


@dataclass(kw_only=True)
class No(_Model):
    id: str
    setor_id: str
    coordenadas: Point
    elevacao_origem: Literal["medida", "estimada", "desconhecida"]
    tipo: Literal["junção", "reservatório", "tanque", "bomba_conexão"]
    fonte: str
    atualizado_em: datetime
    qualidade_cadastro: QualidadeCadastro
    elevacao_m: float | None = None
    sistema_origem_ids: dict[str, str] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if (self.elevacao_m is None) != (self.elevacao_origem == "desconhecida"):
            raise ValueError("elevacao_m e elevacao_origem incompatíveis")


@dataclass(kw_only=True)
class Trecho(_Model):
    """Comprimento e profundidade em m; diâmetro em mm."""

    id: str
    setor_id: str
    no_montante_id: str
    no_jusante_id: str
    geometria: LineString
    material_origem: Literal["cadastro", "estimativa", "desconhecido"]
    fonte: str
    atualizado_em: datetime
    qualidade_cadastro: QualidadeCadastro
    material: str | None = None
    material_hipotese: str | None = None
    diametro_mm: float | None = None
    extensao_m: float | None = None
    ano_instalacao: int | None = None
    profundidade_m: float | None = None
    sistema_origem_ids: dict[str, str] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.no_montante_id == self.no_jusante_id:
            raise ValueError("trecho não pode conectar um nó a si mesmo")
        if self.material is None and self.material_origem != "desconhecido":
            raise ValueError("material ausente exige origem desconhecido")
        if self.material_origem == "estimativa" and not (
            self.material_hipotese and self.material_hipotese.strip()
        ):
            raise ValueError("material estimado exige hipótese justificativa")


@dataclass(kw_only=True)
class Sensor(_Model):
    id: str
    tipo: str
    grandeza_observada: str
    unidade: str
    coordenadas: Point
    status_comunicacao: Literal["ativo", "intermitente", "sem_comunicacao", "desativado"]
    fonte: str
    virtual: bool
    localizacao_no_id: str | None = None
    localizacao_trecho_id: str | None = None
    ultima_comunicacao: datetime | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if (self.localizacao_no_id is None) == (self.localizacao_trecho_id is None):
            raise ValueError("sensor exige exatamente uma localização")
        units = {"pressão": "mca", "vazão": "L/s", "velocidade": "m/s",
                 "comprimento": "m", "extensão": "m", "diâmetro": "mm",
                 "profundidade": "m", "elevação": "m"}
        expected = units.get(self.grandeza_observada)
        if expected is not None and self.unidade != expected:
            raise ValueError(f"unidade de {self.grandeza_observada} deve ser {expected}")


@dataclass(kw_only=True)
class Leitura(_Model):
    """As dimensões de qualidade são independentes; indisponível admite NaN."""

    id: str
    sensor_id: str
    timestamp: datetime
    valor: float
    unidade: str
    origem: Literal["medida", "estimada", "interpolada", "default"]
    disponibilidade: Literal["disponivel", "indisponivel"]
    validade: Literal["valida", "suspeita", "invalida"]
    atualidade: Literal["atual", "desatualizada"]
    atualidade_regra: str
    fonte: str
    qualidade_notas: str | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.atualidade_regra.strip():
            raise ValueError("atualidade_regra deve identificar a regra aplicada")


@dataclass(kw_only=True)
class EventoOperacional(_Model):
    id: str
    setor_id: str
    tipo: Literal["manobra_valvula", "acionamento_bomba", "mudanca_regime",
                  "alerta_scada", "manutencao_programada", "outro"]
    descricao: str
    timestamp_inicio: datetime
    severidade: Literal["informativo", "atencao", "alerta", "critico"]
    fonte: str
    atualizado_em: datetime
    timestamp_fim: datetime | None = None
    componente_ids: list[str] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.timestamp_fim is not None and self.timestamp_fim < self.timestamp_inicio:
            raise ValueError("timestamp_fim anterior ao início")


@dataclass(kw_only=True)
class Evidencia(_Model):
    tipo: Literal["leitura", "evento", "relato", "simulacao"]
    referencia_id: str
    descricao: str
    timestamp: datetime


@dataclass(kw_only=True)
class Hipotese(_Model):
    id: str
    tipo: Literal["vazamento", "ruptura", "bloqueio", "demanda_anomala", "falha_sensor", "outro"]
    descricao: str
    confianca: float
    cenarios_associados: list[str] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.confianca <= 1:
            raise ValueError("confianca deve estar em [0, 1]")


@dataclass(kw_only=True)
class TrechoCandidato(_Model):
    trecho_id: str
    score: float
    justificativa: str

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.score <= 1:
            raise ValueError("score deve estar em [0, 1]")


@dataclass(kw_only=True)
class Ocorrencia(_Model):
    id: str
    setor_id: str
    tipo: Literal["anomalia_pressao", "anomalia_vazao", "vazamento_confirmado",
                  "ruptura", "qualidade_agua", "outro"]
    descricao: str
    status: Literal["aberta", "em_investigacao", "confirmada", "resolvida", "descartada"]
    timestamp_deteccao: datetime
    evidencias: list[Evidencia]
    fonte: str
    atualizado_em: datetime
    timestamp_resolucao: datetime | None = None
    hipoteses: list[Hipotese] | None = None
    trechos_candidatos: list[TrechoCandidato] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.evidencias:
            raise ValueError("ocorrência exige ao menos uma evidência")


@dataclass(kw_only=True)
class Inspecao(_Model):
    id: str
    trecho_id: str
    data_inspecao: datetime
    tipo_inspecao: Literal["visual", "acustica", "correlacao", "escavacao", "cctv", "outro"]
    resultado: Literal["normal", "anomalia_detectada", "vazamento_confirmado",
                       "ruptura_confirmada", "inconclusivo"]
    descricao: str
    responsavel: str
    fonte: str
    atualizado_em: datetime
    ocorrencia_id: str | None = None
    coordenadas_achado: Point | None = None
    fotos: list[str] | None = None


@dataclass(kw_only=True)
class Intervencao(_Model):
    id: str
    trecho_id: str
    tipo: Literal["reparo_pontual", "substituicao_trecho", "revestimento",
                  "manutencao_preventiva", "outro"]
    descricao: str
    data_inicio: datetime
    status: Literal["planejada", "em_execucao", "concluida", "cancelada"]
    responsavel: str
    fonte: str
    atualizado_em: datetime
    inspecao_id: str | None = None
    data_fim: datetime | None = None
    material_utilizado: str | None = None
    custo_estimado: float | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.data_fim is not None and self.data_fim < self.data_inicio:
            raise ValueError("data_fim anterior ao início")


@dataclass(kw_only=True)
class Alteracao(_Model):
    """Valores hipotéticos isolados: não aplica mudanças a ativos observados."""

    componente_tipo: Literal["no", "trecho", "sensor"]
    componente_id: str
    campo: str
    valor_novo: Any
    justificativa: str
    valor_original: Any = None


@dataclass(kw_only=True)
class Cenario(_Model):
    id: str
    nome: str
    descricao: str
    tipo: Literal["referencia", "hipotese_vazamento", "hipotese_ruptura",
                  "otimizacao", "manutencao", "outro"]
    setor_id: str
    timestamp_referencia: datetime
    status: Literal["rascunho", "pronto", "simulado", "arquivado"]
    criado_em: datetime
    atualizado_em: datetime
    cenario_base_id: str | None = None
    alteracoes: list[Alteracao] | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if self.tipo == "referencia":
            if self.cenario_base_id is not None or self.alteracoes:
                raise ValueError("referência não admite cenário base nem alterações")
        elif self.cenario_base_id is None:
            raise ValueError("cenário derivado exige cenário base")


@dataclass(kw_only=True)
class ResultadoNo(_Model):
    no_id: str
    pressao_mca: float
    carga_hidraulica_m: float | None = None
    demanda_ls: float | None = None


@dataclass(kw_only=True)
class ResultadoTrecho(_Model):
    trecho_id: str
    vazao_ls: float
    velocidade_ms: float | None = None
    perda_carga_m: float | None = None


@dataclass(kw_only=True)
class ResultadoSimulacao(_Model):
    id: str
    cenario_id: str
    timestamp_simulacao: datetime
    motor_simulacao: str
    convergiu: bool
    resultados_nos: list[ResultadoNo]
    resultados_trechos: list[ResultadoTrecho]
    fonte: str
    metricas_globais: dict[str, Any] | None = None


@dataclass(kw_only=True)
class RecomendacaoSensor(_Model):
    id: str
    tipo_recomendacao: Literal["instalacao", "realocacao", "remocao", "substituicao"]
    grandeza: str
    justificativa: str
    cenarios_avaliados: list[str]
    prioridade: Literal["alta", "media", "baixa"]
    criado_em: datetime
    localizacao_sugerida_no_id: str | None = None
    localizacao_sugerida_trecho_id: str | None = None
    ganho_observabilidade: float | None = None
    # Contrato 2.12 / §5.2B (DEC-030): None = não avaliado; True = ponto não distingue as hipóteses.
    sem_ganho: bool | None = None

    def __post_init__(self) -> None:
        super().__post_init__()
        if not self.cenarios_avaliados:
            raise ValueError("recomendação exige ao menos um cenário")
        if self.tipo_recomendacao == "instalacao" and (
            self.localizacao_sugerida_no_id is None
            and self.localizacao_sugerida_trecho_id is None
        ):
            raise ValueError("instalação exige ao menos uma localização")
        if self.ganho_observabilidade is not None and not 0 <= self.ganho_observabilidade <= 1:
            raise ValueError("ganho_observabilidade deve estar em [0, 1]")
        if self.sem_ganho is True:
            if self.ganho_observabilidade not in (None, 0, 0.0):
                raise ValueError("sem_ganho exige ganho_observabilidade nulo ou 0")
            if self.prioridade != "baixa":
                raise ValueError("sem_ganho exige prioridade baixa")
        if self.sem_ganho is False and self.ganho_observabilidade == 0:
            raise ValueError("ganho_observabilidade 0 contradiz sem_ganho false")


@dataclass(kw_only=True)
class FatorPrioridade(_Model):
    nome: str
    valor: float | str | None
    descricao: str
    peso: float | None = None


@dataclass(kw_only=True)
class AvaliacaoPrioridade(_Model):
    id: str
    trecho_id: str
    score_prioridade: float
    fatores: list[FatorPrioridade]
    categoria: Literal["critica", "alta", "media", "baixa", "insignificante"]
    recomendacao: str
    data_avaliacao: datetime
    validade_ate: datetime
    fonte: str
    modelo_id: str
    dataset_id: str
    horizonte_meses: int
    propensao_falha_12m: float
    fatores_ausentes: list[str]
    incerteza_cadastral: Literal["baixa", "media", "alta", "indeterminada"]

    def __post_init__(self) -> None:
        super().__post_init__()
        if not 0 <= self.score_prioridade <= 1:
            raise ValueError("score_prioridade deve estar em [0, 1]")
        if not 0 <= self.propensao_falha_12m <= 1:
            raise ValueError("propensao_falha_12m deve estar em [0, 1]")
        if self.validade_ate <= self.data_avaliacao:
            raise ValueError("validade_ate deve ser posterior a data_avaliacao")
        if self.horizonte_meses != 12:
            raise ValueError("horizonte_meses deve ser 12 para F07")
