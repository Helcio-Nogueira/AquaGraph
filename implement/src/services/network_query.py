"""DF-01 (cap. 2 §2.5.1 e §2.5.5; cap. 3 §3.3.3–§3.3.8 e §3.6; cap. 4 §4.4.2, §4.5 e §4.6.2; DEC-028, DEC-029,
DEC-033, DEC-035, DEC-054): consulta de rede da UI — Protocolo `NetworkQueryService` e os DTOs no mesmo módulo.

A UI consome `NetworkQueryService` (cap. 4 §4.4.2, linha `consulta`): topologia esquemática, estado hidráulico da
amostra do cursor, detalhe de elemento, resumo do setor (3 KPIs e banner) e estado da reprodução. Nesta fase, o perfil
`demo` (`src/demo/`) o implementa; a implementação real (T02-01, T02-02, T03-01, T04-01) entra neste módulo, com o
mesmo Protocolo, e substitui a demo sem reescrever telas (DEC-054, item 4). Mudar o Protocolo é mudança síncrona na
UI, nos testes e na demo (AGENTS §3, regra 7).

Métodos do cap. 2 §2.5.5: `get_sectors`, `get_sector_detail`, `get_pipe_detail`, `get_occurrence_detail`,
`get_replay_status` e `get_map_snapshot`. Acréscimos exigidos pela Tela 1 (cap. 4 §4.4.2: "topologia esquemática" e
"detalhe de elemento"; §4.6.2: painel por tipo — trecho, nó, sensor, ocorrência): `get_topology`, `get_node_detail` e
`get_sensor_detail`.

Regras comuns (a UI só formata; AGENTS §3, regra 1):
- contexto único `net3` (DEC-028); coordenadas de **desenho** (`ESQUEMA:net3`), sem georreferência (DEC-029);
- tudo no "agora" simulado = instante da amostra `cursor` (DEC-035); nada além do cursor (RNF-014); antes da primeira
  amostra, `instante_referencia` e os KPIs são None (nunca zero; CA-042);
- cada bloco de dados leva a sua `Proveniencia` (eixo B) e a `fonte`; cada atributo leva a sua origem (eixo A):
  atributos do `.inp` = `modelo` (classe `sintetico`, conjunto `net3-wntr-1.5.0-reference`), cadastro complementar =
  `cadastro`/`estimativa`/`desconhecido` (sintético), hidráulica = `simulada` (classe `simulado`; cap. 3 §3.6.4);
- IDs canônicos (DEC-030): `N-`, `TQ-`, `RSV-`, `T-`, `B-`, `V-` + ID nativo; sensores `S-…`; ocorrências `OCO-…`.

As origens de atributo usam o vocabulário `OrigemAtributo` do trecho (cap. 3 §3.3.5); a cota do nó, cujo vocabulário
no contrato é `medida`/`modelo`/`estimada`/`desconhecida` (§3.3.4), chega normalizada (`estimada` → `estimativa`,
`desconhecida` → `desconhecido`).
"""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
import math
from typing import Literal, Protocol, runtime_checkable

from src.domain.replay import EstadoReproducao
from src.services.alert_service import Alerta
from src.services.hydraulic_data import DadosHidraulicos, DadosHidraulicosNo
from src.services.proveniencia import FONTES, Proveniencia
from src.services.simulated_telemetry import LeituraTelemetria


Camada = Literal["pressao", "vazao", "cadastro", "prioridade"]
CAMADAS = ("pressao", "vazao", "cadastro", "prioridade")
"""Camadas temáticas do mapa (cap. 4 §4.6.2). `prioridade` é da F07 (DF-05)."""

ORIGENS_ATRIBUTO = ("modelo", "cadastro", "estimativa", "desconhecido")
QUALIDADES_CADASTRO = ("completo", "estimado", "parcial", "desconhecido")
TIPOS_NO = ("junção", "tanque", "reservatório")
TIPOS_LIGACAO = ("tubulacao", "bomba", "valvula")
ESTADOS_INSTANTANEO = ("disponivel", "nao_iniciada", "indisponivel")
SISTEMA_COORDENADAS_NET3 = "ESQUEMA:net3"
ATRIBUTOS_QUALIDADE_TRECHO = ("material", "diametro_mm", "extensao_m", "ano_instalacao", "profundidade_m")
"""Os 5 atributos que decidem a `qualidade_cadastro` do trecho (cap. 3 §3.3.5)."""


class ElementoInexistente(LookupError):
    """Setor, elemento, sensor ou ocorrência que a consulta não conhece."""


def _instante_opcional(valor: datetime | None, nome: str) -> None:
    if valor is not None and (not isinstance(valor, datetime) or valor.utcoffset() is None):
        raise ValueError(f"{nome} deve ser None ou datetime com timezone")


def _fonte(fonte: str) -> None:
    if fonte not in FONTES:
        raise ValueError(f"fonte fora do vocabulário (cap. 3 §3.6.3): {fonte!r}")


@dataclass(frozen=True, kw_only=True)
class Atributo:
    """Um atributo com a sua origem (eixo A, cap. 3 §3.6.1). `valor` None ⇔ origem `desconhecido`."""

    nome: str                                # chave do contrato: diametro_mm, extensao_m, material, elevacao_m…
    valor: float | int | str | None
    unidade: str | None
    origem: str
    hipotese: str | None = None              # obrigatória com origem `estimativa`

    def __post_init__(self) -> None:
        if self.origem not in ORIGENS_ATRIBUTO:
            raise ValueError(f"origem de atributo fora de {ORIGENS_ATRIBUTO}: {self.origem!r}")
        if (self.valor is None) != (self.origem == "desconhecido"):
            raise ValueError(f"{self.nome}: valor None ⇔ origem desconhecido")
        if self.origem == "estimativa" and not self.hipotese:
            raise ValueError(f"{self.nome}: atributo estimado exige hipótese (cap. 3 §3.3.5)")
        if isinstance(self.valor, float) and not math.isfinite(self.valor):
            raise ValueError(f"{self.nome}: valor não finito")


@dataclass(frozen=True, kw_only=True)
class BlocoAtributos:
    """Um bloco do painel de detalhes, com um selo (cap. 4 §4.6.2): `modelo_net3` ou `cadastro_complementar`."""

    bloco: Literal["modelo_net3", "cadastro_complementar"]
    atributos: tuple[Atributo, ...]
    fonte: str
    proveniencia: Proveniencia

    def __post_init__(self) -> None:
        _fonte(self.fonte)

    def atributo(self, nome: str) -> Atributo:
        for atributo in self.atributos:
            if atributo.nome == nome:
                return atributo
        raise KeyError(nome)


@dataclass(frozen=True, kw_only=True)
class SectorSummary:
    setor_id: str
    nome: str
    sistema_coordenadas: str
    versao_topologia: str                    # SHA-256 do .inp
    n_nos: int
    n_ligacoes: int
    proveniencia: Proveniencia


@dataclass(frozen=True, kw_only=True)
class ElementoRede:
    """Elemento da topologia esquemática (cap. 2 §2.5.1 `ElementoRede`: tipo, IDs e x/y de desenho)."""

    id: str                                  # canônico (DEC-030)
    id_nativo: str                           # ID do .inp
    familia: Literal["no", "ligacao"]
    tipo: str                                # junção | tanque | reservatório | tubulacao | bomba | valvula
    pontos: tuple[tuple[float, float], ...]  # nó: 1 ponto; ligação: nó inicial, vértices, nó final
    no_montante_id: str | None = None        # ligação: nó inicial do modelo (canônico)
    no_jusante_id: str | None = None         # ligação: nó final do modelo (canônico)
    diametro_mm: float | None = None         # tubulação: largura da linha no mapa (cap. 4 §4.5.3)

    def __post_init__(self) -> None:
        if self.familia == "no" and (self.tipo not in TIPOS_NO or len(self.pontos) != 1):
            raise ValueError(f"nó {self.id}: tipo fora de {TIPOS_NO} ou sem exatamente um ponto")
        if self.familia == "ligacao" and (self.tipo not in TIPOS_LIGACAO or len(self.pontos) < 2
                                          or not self.no_montante_id or not self.no_jusante_id):
            raise ValueError(f"ligação {self.id}: tipo fora de {TIPOS_LIGACAO}, menos de 2 pontos ou sem nós")


@dataclass(frozen=True, kw_only=True)
class TopologiaRede:
    """Topologia esquemática do setor: sem escala, sem norte, sem georreferência (DEC-029; cap. 4 §4.5.1)."""

    setor_id: str
    sistema_coordenadas: str                 # ESQUEMA:net3
    versao_topologia: str                    # SHA-256 do .inp (= network_sha256 da preparação)
    nos: tuple[ElementoRede, ...]
    ligacoes: tuple[ElementoRede, ...]
    extensao: tuple[float, float, float, float]
    fonte: str                               # net3_inp
    proveniencia: Proveniencia               # sintetico, net3-wntr-1.5.0-reference

    def __post_init__(self) -> None:
        _fonte(self.fonte)


@dataclass(frozen=True, kw_only=True)
class ValorElemento:
    """Valor de um elemento numa camada do mapa: número (pressão, vazão) ou classe (cadastro, prioridade)."""

    elemento_id: str
    valor: float | None = None
    classe: str | None = None
    validade: str | None = None              # pressão negativa: suspeita (DEC-034)


@dataclass(frozen=True, kw_only=True)
class InstantaneoMapa:
    """Valores de uma camada no instante do cursor (cap. 4 §4.5.6). Cores e faixas são da UI (domínios fixos)."""

    camada: str
    estado: str                              # disponivel | nao_iniciada | indisponivel
    indice_amostra: int | None
    instante_simulado: datetime | None
    unidade: str | None
    valores: tuple[ValorElemento, ...]
    fonte: str | None
    proveniencia: Proveniencia | None

    def __post_init__(self) -> None:
        if self.camada not in CAMADAS:
            raise ValueError(f"camada fora de {CAMADAS}: {self.camada!r}")
        if self.estado not in ESTADOS_INSTANTANEO:
            raise ValueError(f"estado fora de {ESTADOS_INSTANTANEO}: {self.estado!r}")
        if self.estado != "disponivel" and self.valores:
            raise ValueError("instantâneo sem dados não pode trazer valores (nunca zero no lugar da ausência)")
        _instante_opcional(self.instante_simulado, "instante_simulado")


@dataclass(frozen=True, kw_only=True)
class KpisSetor:
    """Os 3 KPIs da Tela 1 (cap. 4 §4.6.2): Sensores (com os sem comunicação), Alertas ativos, Ocorrências abertas."""

    sensores: int
    sensores_sem_comunicacao: int
    alertas_ativos: int
    ocorrencias_abertas: int


@dataclass(frozen=True, kw_only=True)
class SensorDetail:
    """Sensor do catálogo com o status avaliado no "agora" simulado (cap. 3 §3.3.8; cap. 4 §4.6.2)."""

    id: str
    tipo: str                                # pressao | vazao | nivel
    grandeza_observada: str
    unidade: str
    localizacao_no_id: str | None
    localizacao_trecho_id: str | None
    ponto: tuple[float, float]               # ponto do nó ou ponto médio do trecho (desenho)
    sentido_positivo: str | None             # vazão: montante_para_jusante | jusante_para_montante
    periodicidade_s: int
    tag_scada: str                           # sistema_origem_ids["scada"]
    status_cadastral: str                    # ativo | intermitente | desativado
    status_comunicacao: str | None           # avaliado no "agora"; None antes da primeira amostra
    status_avaliado_em: datetime | None
    ultima_comunicacao: datetime | None      # última leitura DISPONÍVEL até o "agora"
    ultima_leitura: LeituraTelemetria | None # a mais recente até o "agora" (pode ser indisponível)
    ultima_leitura_disponivel: LeituraTelemetria | None   # último valor, com a ressalva da atualidade (CA-004)
    regra_comunicacao: str
    regra_atualidade: str
    versao_regras: str
    fonte: str                               # mock_scada
    proveniencia: Proveniencia               # sintetico

    def __post_init__(self) -> None:
        _fonte(self.fonte)
        _instante_opcional(self.status_avaliado_em, "status_avaliado_em")
        _instante_opcional(self.ultima_comunicacao, "ultima_comunicacao")
        if (self.localizacao_no_id is None) == (self.localizacao_trecho_id is None):
            raise ValueError("sensor em nó XOR trecho (cap. 3 §3.3.8)")


@dataclass(frozen=True, kw_only=True)
class OccurrenceDetail:
    """Resumo de uma ocorrência (cap. 4 §4.6.2: "ocorrência: resumo + Abrir Investigação"). Hipóteses, evidências e
    recomendações são da investigação (`OccurrenceInvestigationService`, DF-04)."""

    id: str
    setor_id: str
    tipo: str
    status: str
    severidade: str
    origem_deteccao: str
    descricao: str
    timestamp_deteccao: datetime
    localizacao_ids: tuple[str, ...]         # elementos citados (ex.: N-15)
    trechos_candidatos: tuple[str, ...]      # em ordem de ID quando não há pontuação (cap. 4 §4.6.3)
    fonte: str                               # mock_manutencao
    proveniencia: Proveniencia

    def __post_init__(self) -> None:
        _fonte(self.fonte)


@dataclass(frozen=True, kw_only=True)
class SectorDetail:
    """Resumo do setor no "agora" simulado (cap. 4 §4.6.2): estado da reprodução, 3 KPIs, banner e sensores.

    DF-03: `situacoes_banner` — quantos alertas ativos exigem atenção (severidade ≥ `banner_minimo`, DEC-042), o
    número do título do banner ("N situações exigem atenção"); decidido aqui (`contar_situacoes`), nunca na UI. Zero ⇔
    sem banner."""

    setor_id: str
    nome: str
    reproducao: EstadoReproducao | None
    instante_referencia: datetime | None     # "agora" simulado; None antes da primeira amostra
    kpis: KpisSetor | None                   # None sem "agora" (nunca zero inventado; CA-042)
    banner: Alerta | None                    # maior severidade ≥ [severidade] banner_minimo (DEC-042)
    situacoes_banner: int                    # DF-03: alertas ≥ banner_minimo (0 ⇔ sem banner)
    sensores: tuple[SensorDetail, ...]
    versao_regras: str

    def __post_init__(self) -> None:
        _instante_opcional(self.instante_referencia, "instante_referencia")
        if (self.instante_referencia is None) != (self.kpis is None):
            raise ValueError("KPIs existem só com 'agora' simulado")
        if type(self.situacoes_banner) is not int or self.situacoes_banner < 0:
            raise ValueError("situacoes_banner deve ser inteiro não negativo")
        if (self.banner is None) != (self.situacoes_banner == 0):
            raise ValueError("banner existe ⇔ ao menos uma situação exige atenção (DEC-042)")


@dataclass(frozen=True, kw_only=True)
class PipeDetail:
    """Detalhe de uma ligação (F03; cap. 4 §4.6.2): blocos "Modelo Net3" e "Cadastro complementar" e a hidráulica
    no cursor."""

    id: str                                  # T-… ou B-…
    id_nativo: str
    tipo: str                                # tubulacao | bomba
    no_montante_id: str
    no_jusante_id: str
    modelo: BlocoAtributos
    cadastro: BlocoAtributos | None          # None em bomba (cadastro de tubulação não se aplica)
    qualidade_cadastro: str | None           # completo | estimado | parcial | desconhecido; None em bomba
    hidraulica: DadosHidraulicos | None      # amostra do cursor; None antes da primeira amostra
    sensores_ids: tuple[str, ...]
    ocorrencias_ids: tuple[str, ...]         # ocorrências que citam a ligação como candidata

    def __post_init__(self) -> None:
        if self.qualidade_cadastro is not None and self.qualidade_cadastro not in QUALIDADES_CADASTRO:
            raise ValueError(f"qualidade_cadastro fora de {QUALIDADES_CADASTRO}")


@dataclass(frozen=True, kw_only=True)
class NodeDetail:
    """Detalhe de um nó (cap. 4 §4.6.2: pressão, carga e demanda). A cota fica no bloco do modelo com a origem
    efetiva: `modelo`, `estimativa` com hipótese (o cadastro complementar a marca como estimada, ex.: `N-120`; cap. 3
    §3.8.4, lacuna 2) ou `desconhecido` (reservatório, que só tem carga)."""

    id: str
    id_nativo: str
    tipo: str                                # junção | tanque | reservatório
    modelo: BlocoAtributos
    qualidade_cadastro: str
    hidraulica: DadosHidraulicosNo | None
    sensores_ids: tuple[str, ...]

    def __post_init__(self) -> None:
        if self.qualidade_cadastro not in QUALIDADES_CADASTRO:
            raise ValueError(f"qualidade_cadastro fora de {QUALIDADES_CADASTRO}")


@runtime_checkable
class NetworkQueryService(Protocol):
    """Consulta de rede da UI (cap. 2 §2.5.5 + acréscimos da Tela 1). Só consulta: nada é gravado."""

    def get_sectors(self) -> list[SectorSummary]:
        """O setor único `net3` (DEC-028)."""
        ...

    def get_sector_detail(self, sector_id: str) -> SectorDetail:
        """Resumo do setor no "agora" (reprodução ativa resolvida internamente)."""
        ...

    def get_topology(self) -> TopologiaRede:
        """Topologia esquemática (estática por versão da rede; a UI a guarda em cache)."""
        ...

    def get_pipe_detail(self, pipe_id: str) -> PipeDetail:
        """Detalhe de tubulação (`T-…`) ou bomba (`B-…`), com a hidráulica do cursor."""
        ...

    def get_node_detail(self, node_id: str) -> NodeDetail:
        """Detalhe de nó (`N-…`, `TQ-…`, `RSV-…`), com a hidráulica do cursor."""
        ...

    def get_sensor_detail(self, sensor_id: str) -> SensorDetail:
        """Status, última comunicação e último valor do sensor no "agora" (CA-003, CA-004)."""
        ...

    def get_occurrence_detail(self, occurrence_id: str) -> OccurrenceDetail:
        """Resumo da ocorrência (só as registradas até o "agora")."""
        ...

    def get_replay_status(self) -> EstadoReproducao | None:
        """A reprodução de referência (como `ReplayReadRepository.ativo()`), ou None sem nenhuma."""
        ...

    def get_map_snapshot(self, camada: Camada) -> InstantaneoMapa:
        """Valores da camada na amostra do cursor (`cadastro` não depende do cursor)."""
        ...


def qualidade_cadastro_trecho(origens: Iterable[str]) -> str:
    """`qualidade_cadastro` do trecho a partir das origens dos 5 atributos (cap. 3 §3.3.5): `completo` (todos
    `cadastro`/`modelo`), `estimado` (≥ 1 `estimativa` e nenhum `desconhecido`), `parcial` (≥ 1 `desconhecido` e ≥ 1
    conhecido) ou `desconhecido` (todos desconhecidos)."""
    origens = tuple(origens)
    if len(origens) != len(ATRIBUTOS_QUALIDADE_TRECHO) or any(o not in ORIGENS_ATRIBUTO for o in origens):
        raise ValueError(f"esperadas as {len(ATRIBUTOS_QUALIDADE_TRECHO)} origens de {ATRIBUTOS_QUALIDADE_TRECHO}")
    desconhecidos = origens.count("desconhecido")
    if desconhecidos == len(origens):
        return "desconhecido"
    if desconhecidos:
        return "parcial"
    return "estimado" if "estimativa" in origens else "completo"


def qualidade_cadastro_no(origem_elevacao: str) -> str:
    """`qualidade_cadastro` do nó pela origem da cota (cap. 3 §3.3.4): `completo` (`modelo`/`cadastro`), `estimado`
    (`estimativa`) ou `parcial` (cota nula)."""
    if origem_elevacao not in ORIGENS_ATRIBUTO:
        raise ValueError(f"origem fora de {ORIGENS_ATRIBUTO}: {origem_elevacao!r}")
    return {"modelo": "completo", "cadastro": "completo", "estimativa": "estimado"}.get(origem_elevacao, "parcial")
