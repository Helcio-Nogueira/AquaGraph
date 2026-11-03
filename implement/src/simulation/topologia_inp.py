"""DF-01 (DEC-029, DEC-054; cap. 3 §3.3.4–§3.3.7 e §3.4; cap. 4 §4.5.1): leitura mínima, sem WNTR, da topologia de um
`.inp` do EPANET — IDs nativos, tipos, coordenadas de desenho e atributos do modelo em SI.

A sintaxe do arquivo do motor fica isolada aqui, na camada de simulação (AGENTS §3, regra 4; cap. 2 §2.3.1): quem
consome recebe valores puros (`TopologiaInp`), sem nenhum detalhe de seção ou unidade do EPANET. Não importa `wntr`
(a lista fechada de `wntr` continua sendo `wntr_adapter.py` e `preparation.py`) e não aplica regra de negócio nem ID
canônico (DEC-030 fica com quem consome).

Lê [OPTIONS] (`Units`), [JUNCTIONS], [RESERVOIRS], [TANKS], [PIPES], [PUMPS], [VALVES], [STATUS], [COORDINATES] e
[VERTICES]. Com unidades de vazão americanas (`CFS`, `GPM`, `MGD`, `IMGD`, `AFD`), comprimentos, cotas, cargas e
níveis vêm em pés e diâmetros de tubulação em polegadas, convertidos para metros e milímetros como o WNTR faz ao
carregar o modelo (a Net3 usa `GPM`: `T-151` = 1.650 ft = 502,92 m, DN 8 in = 203,2 mm; cap. 3 §3.5.2). As
coordenadas de [COORDINATES] são de desenho, sem escala nem georreferência (DEC-029): passam sem conversão.
Tubulação com `CV` falha explicitamente (o contrato não tem campo para ela; cap. 3 §3.4.2).

Uso provisório: o perfil `demo` (DF-01) desenha a Net3 a partir deste leitor. A TNET3-11 (M3) gera a `topologia-v1`
pelo adaptador WNTR (`tools/export_net3_topology.py`); a partir daí, a demo passa a ler a `topologia-v1` e este leitor
serve só de conferência (ou sai, se a TNET3-11 decidir).
"""

from dataclasses import dataclass
import hashlib
import math
from pathlib import Path


PES_EM_METROS = 0.3048
POLEGADAS_EM_MM = 25.4
UNIDADES_AMERICANAS = frozenset({"CFS", "GPM", "MGD", "IMGD", "AFD"})
UNIDADES_SI = frozenset({"LPS", "LPM", "MLD", "CMH", "CMD"})
SECOES = frozenset({"OPTIONS", "JUNCTIONS", "RESERVOIRS", "TANKS", "PIPES", "PUMPS", "VALVES", "STATUS",
                    "COORDINATES", "VERTICES"})


class TopologiaInvalida(ValueError):
    """O `.inp` não tem a forma esperada (seção, coluna, número, nó sem coordenada, `CV`…): nada é devolvido."""


@dataclass(frozen=True, kw_only=True)
class NoInp:
    """Nó do `.inp` (tipos com os nomes do WNTR, como em `nodes.csv`: `Junction`, `Tank`, `Reservoir`)."""

    id: str
    tipo: str
    x: float
    y: float
    elevacao_m: float | None                 # reservatório: None (o EPANET só tem carga)
    carga_m: float | None = None             # só reservatório
    nivel_inicial_m: float | None = None     # só tanque
    nivel_min_m: float | None = None
    nivel_max_m: float | None = None
    diametro_m: float | None = None


@dataclass(frozen=True, kw_only=True)
class LigacaoInp:
    """Ligação do `.inp` (`Pipe`, `Pump`, `Valve`). `no_inicial`/`no_final` são os nós de referência do modelo, não o
    sentido hidráulico (cap. 3 §3.3.5). `pontos`: nó inicial, vértices e nó final, em coordenadas de desenho."""

    id: str
    tipo: str
    no_inicial: str
    no_final: str
    pontos: tuple[tuple[float, float], ...]
    extensao_m: float | None = None          # tubulação
    diametro_mm: float | None = None         # tubulação e válvula
    rugosidade: float | None = None          # tubulação (coeficiente da fórmula de perda do modelo)
    estado_inicial: str | None = None        # tubulação: aberto | fechado; bomba: ligada | desligada


@dataclass(frozen=True, kw_only=True)
class TopologiaInp:
    """Topologia lida: nós e ligações na ordem do arquivo, o SHA-256 dos bytes do `.inp` e a extensão do desenho."""

    sha256: str
    unidades_vazao: str
    nos: tuple[NoInp, ...]
    ligacoes: tuple[LigacaoInp, ...]
    extensao: tuple[float, float, float, float]   # (x mínimo, y mínimo, x máximo, y máximo) das coordenadas


def _linhas_por_secao(texto: str) -> dict[str, list[list[str]]]:
    secoes: dict[str, list[list[str]]] = {}
    atual = None
    for bruta in texto.splitlines():
        linha = bruta.split(";", 1)[0].strip()
        if not linha:
            continue
        if linha.startswith("["):
            if not linha.endswith("]"):
                raise TopologiaInvalida(f"cabeçalho de seção malformado: {linha!r}")
            atual = linha[1:-1].strip().upper()
            secoes.setdefault(atual, [])
            continue
        if atual is None:
            raise TopologiaInvalida(f"linha fora de seção: {linha!r}")
        if atual in SECOES:
            secoes[atual].append(linha.split())
    return secoes


def _numero(texto: str, onde: str) -> float:
    try:
        valor = float(texto)
    except ValueError as erro:
        raise TopologiaInvalida(f"{onde}: número inválido {texto!r}") from erro
    if not math.isfinite(valor):
        raise TopologiaInvalida(f"{onde}: número não finito {texto!r}")
    return valor


def _colunas(campos: list[str], minimo: int, onde: str) -> list[str]:
    if len(campos) < minimo:
        raise TopologiaInvalida(f"{onde}: esperadas ao menos {minimo} colunas, lidas {len(campos)}")
    return campos


def _unidades(secoes: dict[str, list[list[str]]]) -> str:
    for campos in secoes.get("OPTIONS", []):
        if campos[0].upper() == "UNITS":
            unidade = _colunas(campos, 2, "[OPTIONS] Units")[1].upper()
            if unidade not in UNIDADES_AMERICANAS | UNIDADES_SI:
                raise TopologiaInvalida(f"[OPTIONS] Units desconhecida: {unidade!r}")
            return unidade
    return "GPM"                                            # padrão do EPANET 2.2


def ler_topologia_inp(caminho: Path) -> TopologiaInp:
    """Lê a topologia do `.inp` em `caminho` (cap. 3 §3.4). Qualquer divergência de forma → `TopologiaInvalida`."""
    dados = Path(caminho).read_bytes()
    try:
        texto = dados.decode("utf-8")
    except UnicodeDecodeError as erro:
        raise TopologiaInvalida(f"{caminho}: o .inp deve ser texto UTF-8/ASCII") from erro
    secoes = _linhas_por_secao(texto)
    unidade = _unidades(secoes)
    comprimento = PES_EM_METROS if unidade in UNIDADES_AMERICANAS else 1.0
    diametro = POLEGADAS_EM_MM if unidade in UNIDADES_AMERICANAS else 1.0

    coordenadas: dict[str, tuple[float, float]] = {}
    for campos in secoes.get("COORDINATES", []):
        no_id, x, y = _colunas(campos, 3, "[COORDINATES]")[:3]
        coordenadas[no_id] = (_numero(x, f"[COORDINATES] {no_id}"), _numero(y, f"[COORDINATES] {no_id}"))
    vertices: dict[str, list[tuple[float, float]]] = {}
    for campos in secoes.get("VERTICES", []):
        ligacao_id, x, y = _colunas(campos, 3, "[VERTICES]")[:3]
        vertices.setdefault(ligacao_id, []).append((_numero(x, f"[VERTICES] {ligacao_id}"),
                                                     _numero(y, f"[VERTICES] {ligacao_id}")))

    def ponto(no_id: str) -> tuple[float, float]:
        if no_id not in coordenadas:
            raise TopologiaInvalida(f"nó {no_id!r} sem coordenada em [COORDINATES]")
        return coordenadas[no_id]

    nos: list[NoInp] = []
    for campos in secoes.get("JUNCTIONS", []):
        no_id, elevacao = _colunas(campos, 2, "[JUNCTIONS]")[:2]
        nos.append(NoInp(id=no_id, tipo="Junction", x=ponto(no_id)[0], y=ponto(no_id)[1],
                         elevacao_m=_numero(elevacao, f"[JUNCTIONS] {no_id}") * comprimento))
    for campos in secoes.get("RESERVOIRS", []):
        no_id, carga = _colunas(campos, 2, "[RESERVOIRS]")[:2]
        nos.append(NoInp(id=no_id, tipo="Reservoir", x=ponto(no_id)[0], y=ponto(no_id)[1], elevacao_m=None,
                         carga_m=_numero(carga, f"[RESERVOIRS] {no_id}") * comprimento))
    for campos in secoes.get("TANKS", []):
        no_id, elevacao, inicial, minimo, maximo, diam = _colunas(campos, 6, "[TANKS]")[:6]
        onde = f"[TANKS] {no_id}"
        nos.append(NoInp(id=no_id, tipo="Tank", x=ponto(no_id)[0], y=ponto(no_id)[1],
                         elevacao_m=_numero(elevacao, onde) * comprimento,
                         nivel_inicial_m=_numero(inicial, onde) * comprimento,
                         nivel_min_m=_numero(minimo, onde) * comprimento,
                         nivel_max_m=_numero(maximo, onde) * comprimento,
                         diametro_m=_numero(diam, onde) * comprimento))
    ids_nos = [no.id for no in nos]
    if len(set(ids_nos)) != len(ids_nos):
        raise TopologiaInvalida("ID de nó repetido no .inp")

    estado_bomba = {campos[0]: campos[1].lower() for campos in secoes.get("STATUS", []) if len(campos) >= 2}
    ligacoes: list[LigacaoInp] = []

    def pontos(ligacao_id: str, inicial: str, final: str) -> tuple[tuple[float, float], ...]:
        return (ponto(inicial), *vertices.get(ligacao_id, ()), ponto(final))

    for campos in secoes.get("PIPES", []):
        ligacao_id, inicial, final, extensao, diam, rugosidade = _colunas(campos, 6, "[PIPES]")[:6]
        onde = f"[PIPES] {ligacao_id}"
        estado = campos[7].upper() if len(campos) >= 8 else "OPEN"
        if estado == "CV":
            raise TopologiaInvalida(f"{onde}: tubulação com CV não é suportada pelo contrato (cap. 3 §3.4.2)")
        if estado not in ("OPEN", "CLOSED"):
            raise TopologiaInvalida(f"{onde}: estado inicial desconhecido {estado!r}")
        ligacoes.append(LigacaoInp(id=ligacao_id, tipo="Pipe", no_inicial=inicial, no_final=final,
                                   pontos=pontos(ligacao_id, inicial, final),
                                   extensao_m=_numero(extensao, onde) * comprimento,
                                   diametro_mm=_numero(diam, onde) * diametro,
                                   rugosidade=_numero(rugosidade, onde),
                                   estado_inicial="aberto" if estado == "OPEN" else "fechado"))
    for campos in secoes.get("PUMPS", []):
        ligacao_id, inicial, final = _colunas(campos, 3, "[PUMPS]")[:3]
        ligacoes.append(LigacaoInp(id=ligacao_id, tipo="Pump", no_inicial=inicial, no_final=final,
                                   pontos=pontos(ligacao_id, inicial, final),
                                   estado_inicial="desligada" if estado_bomba.get(ligacao_id) == "closed"
                                   else "ligada"))
    for campos in secoes.get("VALVES", []):
        ligacao_id, inicial, final, diam = _colunas(campos, 4, "[VALVES]")[:4]
        ligacoes.append(LigacaoInp(id=ligacao_id, tipo="Valve", no_inicial=inicial, no_final=final,
                                   pontos=pontos(ligacao_id, inicial, final),
                                   diametro_mm=_numero(diam, f"[VALVES] {ligacao_id}") * diametro))
    ids_ligacoes = [ligacao.id for ligacao in ligacoes]
    if len(set(ids_ligacoes)) != len(ids_ligacoes):
        raise TopologiaInvalida("ID de ligação repetido no .inp")
    conhecidos = set(ids_nos)
    for ligacao in ligacoes:
        if ligacao.no_inicial not in conhecidos or ligacao.no_final not in conhecidos:
            raise TopologiaInvalida(f"ligação {ligacao.id!r} cita nó inexistente")
    if not nos:
        raise TopologiaInvalida(f"{caminho}: nenhum nó lido")

    xs = [no.x for no in nos]
    ys = [no.y for no in nos]
    return TopologiaInp(sha256=hashlib.sha256(dados).hexdigest(), unidades_vazao=unidade, nos=tuple(nos),
                        ligacoes=tuple(ligacoes), extensao=(min(xs), min(ys), max(xs), max(ys)))
