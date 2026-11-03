"""DF-01 (DEC-037, DEC-038, DEC-054; cap. 3 §3.5, §3.6 e §3.8): catálogo sintético determinístico do perfil `demo`.

Tudo aqui é **sintético** (classe `sintetico`, selo "Sintético — dado demonstrativo"): cadastro complementar dos
trechos e dos nós, os 6 sensores e o perfil de telemetria (lacunas), a leitura de borda do S-002 e a ocorrência
`OCO-2026-001`. Nada representa cadastro, telemetria ou manutenção reais (AGENTS §2, regras 8–10). A hidráulica não
está aqui: vem da `reference-v1` (Net3/WNTR, classe `simulado`).

Ancoragem (cap. 3 §3.5.2, catálogo único de fixtures, DEC-037): ramal industrial `N-141 → T-149 → N-143 → T-151 →
N-15`, sensores `S-001`…`S-006` (cap. 3 §3.8.6), `OCO-2026-001` (§3.8.7), cadastro incompleto `T-169`, cota estimada
`N-120`, conflito de diâmetro `T-101`, pressão negativa `N-10`. `FIXTURES` reproduz os papéis FX-01…FX-22.

Determinismo (cap. 3 §3.8.1): semente **20261101**; sub-sementes `random.Random(f"{semente}/{dominio}/{chave}")`
(semente em texto = SHA-512, estável entre processos e máquinas); só `random()`, `uniform`, `choices` e `sample`,
sempre em iteração por ID canônico ordenado. Mesma entrada → mesmo catálogo, byte a byte. Regras de geração do
cadastro (cap. 3 §3.8.5): atribuições fixas do catálogo, material por DN, ano por material, profundidade por DN, e as
lacunas deliberadas (§3.8.4: `T-169` com material, ano e profundidade nulos; +2 trechos com material desconhecido, 3
com material estimado com hipótese, +4 com ano nulo e +12 com profundidade nula, sorteados fora dos papéis do
catálogo, em conjuntos disjuntos).

É a fonte provisória dos dados que o gerador de mocks (TMOCK-02, `tools/gerar_mocks.py`) produzirá em `../mocks`; os
marcos seguintes trocam esta fonte pelos mocks importados (DEC-054, item 4). `CONJUNTO_ID` e `GERADO_POR` identificam
este catálogo na proveniência; mudar a saída para a mesma semente exige mudar `VERSAO_GERADOR` (SemVer, MAJOR).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import random
from types import MappingProxyType

from src.services.proveniencia import Proveniencia


SEMENTE = 20261101
GERADOR = "aquagraph-demo"
VERSAO_GERADOR = "1.0.0"
CONJUNTO_ID = f"demo-net3@{VERSAO_GERADOR}+s{SEMENTE}"
GERADO_POR = f"{GERADOR}@{VERSAO_GERADOR}"
DATA_REFERENCIA = datetime(2026, 11, 1, tzinfo=timezone.utc)
"""= `simulated_start` da `reference-v1` (cap. 3 §3.7.5); conferida contra a preparação ao carregar a demo."""

FIXTURES = MappingProxyType({
    "FX-01": "net3", "FX-02": "N-15", "FX-03": "T-151", "FX-04": "T-149", "FX-05": "N-143", "FX-06": "N-127",
    "FX-07": "N-60", "FX-08": "N-15", "FX-09": "N-141", "FX-10": "T-169", "FX-11": "N-120", "FX-12": "N-10",
    "FX-13": "T-330", "FX-14": "B-335", "FX-15": "T-247", "FX-16": "T-101", "FX-17": "OS-999", "FX-18": "T-60",
    "FX-19": "TQ-1", "FX-20": "OCO-2026-001", "FX-21": "net3-reference-v1", "FX-22": "L-S-003-000",
})
"""Papéis do catálogo único de fixtures (cap. 3 §3.5.2) → elemento canônico."""

RAMAL_INVESTIGADO = ("N-141", "T-149", "N-143", "T-151", "N-15")
"""Zona da `OCO-2026-001` (cap. 3 §3.5.1): `T-149` e `T-151` são pontes; o ramal é alimentado só por `N-141`."""

ATRIBUICOES_FIXAS = MappingProxyType({
    "T-20": ("aco", 1985), "T-40": ("aco", 1985), "T-50": ("aco", 1985), "T-330": ("aco", 1985),
    "T-333": ("aco", 1985), "T-60": ("aco", 1972), "T-329": ("aco", 1972), "T-149": ("ferro_fundido", 1968),
    "T-151": ("ferro_ductil", 1998),
})
"""Material e ano fixos (cap. 3 §3.8.5). `T-169` fica com tudo nulo no cadastro (lacuna 1)."""

TRECHO_INCOMPLETO = "T-169"
NO_COTA_ESTIMADA = "N-120"
TRECHO_CONFLITO = "T-101"
DIAMETRO_CADASTRAL_CONFLITO_MM = 400.0
"""`T-101`: DN 400 no cadastro sintético × 457,2 no modelo (FX-16; o modelo prevalece para a simulação)."""

PAPEIS_DE_TRECHO = frozenset({*ATRIBUICOES_FIXAS, TRECHO_INCOMPLETO, TRECHO_CONFLITO, "T-247"})
"""Trechos com papel no catálogo: ficam fora do sorteio das lacunas dispersas."""

N_MATERIAL_DESCONHECIDO = 2
N_MATERIAL_ESTIMADO = 3
N_ANO_NULO = 4
N_PROFUNDIDADE_NULA = 12

HIPOTESE_MATERIAL = ("Material inferido pelo diâmetro e pela época de implantação, sem registro cadastral "
                     "(dado demonstrativo).")
HIPOTESE_COTA_N120 = ("Cota 0,00 m herdada do modelo, sem levantamento topográfico; tratada como estimativa "
                      "(dado demonstrativo).")

MATERIAIS_DN_GRANDE = (("aco", 0.40), ("ferro_ductil", 0.60))                                   # DN ≥ 500 mm
MATERIAIS_DN_MEDIO = (("ferro_fundido", 0.35), ("ferro_ductil", 0.40), ("cimento_amianto", 0.25))  # 260 < DN < 500
MATERIAIS_DN_PEQUENO = (("ferro_fundido", 0.25), ("cimento_amianto", 0.25), ("pvc", 0.35), ("pead", 0.15))  # ≤ 260
ANOS_POR_MATERIAL = MappingProxyType({
    "ferro_fundido": (1955, 1980), "cimento_amianto": (1965, 1990), "aco": (1965, 1995),
    "ferro_ductil": (1980, 2015), "pvc": (1985, 2020), "pead": (2000, 2022),
})
PASSO_PROFUNDIDADE_M = 0.05


@dataclass(frozen=True, kw_only=True)
class CadastroTrecho:
    """Cadastro complementar sintético de uma tubulação (cap. 3 §3.3.5; origens `cadastro`/`estimativa`/
    `desconhecido`). DN e extensão não estão aqui: são do modelo (`modelo`)."""

    trecho_id: str
    cod_gis: str
    material: str | None
    material_origem: str
    material_hipotese: str | None
    ano_instalacao: int | None
    ano_instalacao_origem: str
    profundidade_m: float | None
    profundidade_origem: str
    diametro_cadastral_mm: float | None = None    # só no conflito FX-16


@dataclass(frozen=True, kw_only=True)
class CadastroNo:
    """Cadastro complementar sintético de um nó: código GIS e a origem da cota (`modelo`, `estimativa` ou
    `desconhecido`)."""

    no_id: str
    cod_gis: str
    elevacao_origem: str
    elevacao_hipotese: str | None = None


@dataclass(frozen=True, kw_only=True)
class SensorCatalogo:
    """Sensor do catálogo (cap. 3 §3.8.6). `lacunas`: intervalos fechados de índices sem leitura (perfil de
    telemetria)."""

    id: str
    tipo: str                                 # pressao | vazao | nivel
    localizacao_no_id: str | None
    localizacao_trecho_id: str | None
    sentido_positivo: str | None
    status_cadastral: str
    tag_scada: str
    lacunas: tuple[tuple[int, int], ...]
    papel: str
    periodicidade_s: int = 3600

    def em_lacuna(self, indice: int) -> bool:
        return any(inicio <= indice <= fim for inicio, fim in self.lacunas)


@dataclass(frozen=True, kw_only=True)
class LeituraBordaCatalogo:
    """Leitura sintética anterior à janela (cap. 3 §3.8.3, `leituras_borda.json`): valor da amostra
    `indice_origem`, mesma hora do dia, `horas_antes` antes do início, com a orientação do sensor."""

    id: str
    sensor_id: str
    horas_antes: int
    indice_origem: int
    nota: str


@dataclass(frozen=True, kw_only=True)
class OcorrenciaCatalogo:
    """Ocorrência sintética (cap. 3 §3.8.7, resumo; hipóteses e evidências entram com a investigação, DF-04)."""

    id: str
    tipo: str
    status: str
    severidade: str
    origem_deteccao: str
    descricao: str
    timestamp_deteccao: datetime
    localizacao_ids: tuple[str, ...]
    trechos_candidatos: tuple[str, ...]


@dataclass(frozen=True, kw_only=True)
class CatalogoDemo:
    semente: int
    conjunto_id: str
    gerado_por: str
    data_referencia: datetime
    trechos: tuple[CadastroTrecho, ...]       # por ID canônico
    nos: tuple[CadastroNo, ...]
    sensores: tuple[SensorCatalogo, ...]
    leituras_borda: tuple[LeituraBordaCatalogo, ...]
    ocorrencias: tuple[OcorrenciaCatalogo, ...]

    @property
    def proveniencia(self) -> Proveniencia:
        return proveniencia_sintetica()


def proveniencia_sintetica() -> Proveniencia:
    """Proveniência de todo dado deste catálogo (cap. 3 §3.6.2: `sintetico`)."""
    return Proveniencia(classe="sintetico", conjunto_id=CONJUNTO_ID, gerado_por=GERADO_POR)


def _rng(dominio: str, chave: str = "") -> random.Random:
    return random.Random(f"{SEMENTE}/{dominio}/{chave}")


def _material_por_dn(diametro_mm: float, rng: random.Random) -> str:
    if diametro_mm >= 500:
        opcoes = MATERIAIS_DN_GRANDE
    elif diametro_mm > 260:
        opcoes = MATERIAIS_DN_MEDIO
    else:
        opcoes = MATERIAIS_DN_PEQUENO
    return rng.choices([material for material, _ in opcoes], weights=[peso for _, peso in opcoes])[0]


def _ano_por_material(material: str, rng: random.Random) -> int:
    inicio, fim = ANOS_POR_MATERIAL[material]
    return inicio + int(rng.random() * (fim - inicio + 1))


def _profundidade(diametro_mm: float, rng: random.Random) -> float:
    minimo, maximo = (0.9, 1.5) if diametro_mm <= 300 else (1.2, 2.5)
    return round(round(rng.uniform(minimo, maximo) / PASSO_PROFUNDIDADE_M) * PASSO_PROFUNDIDADE_M, 2)


def _codigos_gis(ids: Sequence[str], prefixo: str) -> dict[str, str]:
    """Códigos GIS por permutação com semente sobre os IDs ordenados (cap. 3 §3.4.4): não deriváveis do ID."""
    numeros = _rng("gis-codigos", prefixo).sample(range(10000, 100000), len(ids))
    return {id_: f"GIS-{prefixo}-{numero:05d}" for id_, numero in zip(sorted(ids), numeros)}


def _cadastro_trechos(tubulacoes: Sequence[tuple[str, float]]) -> tuple[CadastroTrecho, ...]:
    ordenados = sorted(tubulacoes)
    elegiveis = [trecho for trecho, _ in ordenados if trecho not in PAPEIS_DE_TRECHO]
    total = N_MATERIAL_DESCONHECIDO + N_MATERIAL_ESTIMADO + N_ANO_NULO + N_PROFUNDIDADE_NULA
    if len(elegiveis) < total:
        raise ValueError("rede pequena demais para as lacunas dispersas do catálogo (cap. 3 §3.8.4, lacuna 14)")
    sorteados = _rng("lacunas", "dispersas").sample(elegiveis, total)
    corte = (N_MATERIAL_DESCONHECIDO, N_MATERIAL_DESCONHECIDO + N_MATERIAL_ESTIMADO,
             N_MATERIAL_DESCONHECIDO + N_MATERIAL_ESTIMADO + N_ANO_NULO)
    material_desconhecido = frozenset(sorteados[:corte[0]])
    material_estimado = frozenset(sorteados[corte[0]:corte[1]])
    ano_nulo = frozenset(sorteados[corte[1]:corte[2]])
    profundidade_nula = frozenset(sorteados[corte[2]:])
    codigos = _codigos_gis([trecho for trecho, _ in ordenados], "P")

    cadastro = []
    for trecho, diametro in ordenados:
        rng = _rng("cadastro", trecho)
        if trecho == TRECHO_INCOMPLETO:
            cadastro.append(CadastroTrecho(
                trecho_id=trecho, cod_gis=codigos[trecho], material=None, material_origem="desconhecido",
                material_hipotese=None, ano_instalacao=None, ano_instalacao_origem="desconhecido", profundidade_m=None,
                profundidade_origem="desconhecido"))
            continue
        material, ano = ATRIBUICOES_FIXAS.get(trecho, (None, None))
        if material is None:
            material = _material_por_dn(diametro, rng)
            ano = _ano_por_material(material, rng)
        profundidade = _profundidade(diametro, rng)
        material_origem, hipotese = "cadastro", None
        if trecho in material_desconhecido:
            material, material_origem = None, "desconhecido"
        elif trecho in material_estimado:
            material_origem, hipotese = "estimativa", HIPOTESE_MATERIAL
        cadastro.append(CadastroTrecho(
            trecho_id=trecho, cod_gis=codigos[trecho], material=material, material_origem=material_origem,
            material_hipotese=hipotese,
            ano_instalacao=None if trecho in ano_nulo else ano,
            ano_instalacao_origem="desconhecido" if trecho in ano_nulo else "cadastro",
            profundidade_m=None if trecho in profundidade_nula else profundidade,
            profundidade_origem="desconhecido" if trecho in profundidade_nula else "cadastro",
            diametro_cadastral_mm=DIAMETRO_CADASTRAL_CONFLITO_MM if trecho == TRECHO_CONFLITO else None))
    return tuple(cadastro)


def _cadastro_nos(nos: Sequence[tuple[str, str]]) -> tuple[CadastroNo, ...]:
    ordenados = sorted(nos)
    codigos = _codigos_gis([no for no, _ in ordenados], "N")
    cadastro = []
    for no, tipo in ordenados:
        if no == NO_COTA_ESTIMADA:
            cadastro.append(CadastroNo(no_id=no, cod_gis=codigos[no], elevacao_origem="estimativa",
                                       elevacao_hipotese=HIPOTESE_COTA_N120))
        else:
            cadastro.append(CadastroNo(no_id=no, cod_gis=codigos[no],
                                       elevacao_origem="desconhecido" if tipo == "reservatório" else "modelo"))
    return tuple(cadastro)


def _sensores() -> tuple[SensorCatalogo, ...]:
    """Os 6 sensores do catálogo (cap. 3 §3.8.6), com tags SCADA sorteadas em 1000–9999 (cap. 3 §3.4.4)."""
    numeros = _rng("scada-tags").sample(range(1000, 10000), 6)
    base = (
        ("S-001", "pressao", "N-143", None, None, (), "FX-05 · zona investigada (CA-007)"),
        ("S-002", "vazao", None, "T-149", "jusante_para_montante", ((0, 168),), "FX-04 · sem comunicação (CA-004)"),
        ("S-003", "pressao", "N-127", None, None, ((1, 6), (49, 54), (97, 102), (145, 150)),
         "FX-06 · lacunas de comunicação (CA-003)"),
        ("S-004", "nivel", "TQ-1", None, None, (), "FX-19 · nível do tanque de controle"),
        ("S-005", "vazao", None, "T-60", "montante_para_jusante", (), "FX-18 · macromedidor de saída do River"),
        ("S-006", "pressao", "N-10", None, None, (), "FX-12 · pressão negativa → suspeita"),
    )
    prefixos = {"pressao": "PT", "vazao": "FT", "nivel": "LT"}
    return tuple(
        SensorCatalogo(id=sensor, tipo=tipo, localizacao_no_id=no, localizacao_trecho_id=trecho,
                       sentido_positivo=sentido, status_cadastral="ativo",
                       tag_scada=f"SCADA-{prefixos[tipo]}-{numero}", lacunas=lacunas, papel=papel)
        for (sensor, tipo, no, trecho, sentido, lacunas, papel), numero in zip(base, numeros))


LEITURAS_BORDA = (
    LeituraBordaCatalogo(
        id="L-S-002-M24", sensor_id="S-002", horas_antes=24, indice_origem=0,
        nota=("valor sintético estimado: valor da amostra 0, mesma hora do dia, 24 h antes da janela simulada; "
              "orientação 141→143")),
)
"""Leitura de borda do S-002 (cap. 3 §3.8.3): a única antes da lacuna 0–168 (base do CA-004)."""

OCORRENCIAS = (
    OcorrenciaCatalogo(
        id="OCO-2026-001", tipo="anomalia_pressao", status="em_investigacao", severidade="alerta",
        origem_deteccao="manual",
        descricao="Relato de baixa pressão de madrugada no consumidor industrial do N-15 (ramal N-141–N-143–N-15).",
        timestamp_deteccao=datetime(2026, 10, 30, 9, 0, tzinfo=timezone.utc),
        localizacao_ids=("N-15",), trechos_candidatos=("T-149", "T-151")),
)
"""`OCO-2026-001` (cap. 3 §3.8.7): aberta a partir do relato `EV-001`; candidatos sem pontuação, em ordem de ID."""


def gerar_catalogo(tubulacoes: Sequence[tuple[str, float]], nos: Sequence[tuple[str, str]], *,
                   bombas: Sequence[str] = ()) -> CatalogoDemo:
    """Gera o catálogo a partir da topologia: `tubulacoes` = (ID canônico `T-…`, DN em mm do modelo); `nos` = (ID
    canônico, tipo `junção`/`tanque`/`reservatório`); `bombas` = IDs `B-…`. Puro e determinístico (mesma entrada →
    mesmo catálogo). Um elemento do catálogo de fixtures ausente da rede → `ValueError`."""
    conhecidos = {trecho for trecho, _ in tubulacoes} | {no for no, _ in nos} | set(bombas)
    ancorados = {elemento for elemento in FIXTURES.values() if elemento.startswith(("T-", "N-", "TQ-", "RSV-", "B-"))}
    ancorados |= set(RAMAL_INVESTIGADO)
    ausentes = sorted(ancorados - conhecidos)
    if ausentes:
        raise ValueError(f"elementos do catálogo de fixtures ausentes da rede: {', '.join(ausentes)}")
    return CatalogoDemo(
        semente=SEMENTE, conjunto_id=CONJUNTO_ID, gerado_por=GERADO_POR, data_referencia=DATA_REFERENCIA,
        trechos=_cadastro_trechos(tubulacoes), nos=_cadastro_nos(nos), sensores=_sensores(),
        leituras_borda=LEITURAS_BORDA, ocorrencias=OCORRENCIAS)


def instante_borda(leitura: LeituraBordaCatalogo) -> datetime:
    """Instante sintético da leitura de borda: `horas_antes` antes da data de referência."""
    return DATA_REFERENCIA - timedelta(hours=leitura.horas_antes)
