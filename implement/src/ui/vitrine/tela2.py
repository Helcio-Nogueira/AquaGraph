"""Conteúdo ilustrativo da demonstração visual (DEC-054); será trocado pelos serviços reais nos marcos de back-end,
cap. 6 §6.4.

Tela 2 — Simulação e Testes (cap. 4 §4.6.5) e respostas pré-definidas do assistente F09 (cap. 4 §4.6.8). Só dados
estáticos e funções puras e determinísticas (biblioteca padrão; nada de Streamlit, serviço ou persistência): a página
formata e desenha, este módulo só fornece números e textos de exemplo. Tudo o que sai daqui é `ILUSTRATIVO`: não há
motor hidráulico por trás (o cálculo oficial entra no M8, motor WNTR; o assistente real no M16).

Ancoragem no catálogo (cap. 3 §3.5; `src/demo/catalogo.py`): ramal industrial `N-141 → T-149 → N-143 → T-151 → N-15`,
ocorrência `OCO-2026-001` com as hipóteses H1 (vazamento no `T-151`, cenário `C-ALT-01`) e H2 (consumo adicional no
`N-15`, cenário `C-ALT-02`), bombas `B-10` e `B-335` da Net3 (`C-ALT-03`: `B-335` desligada, pendente), sensores
instalados `S-001` (pressão no `N-143`), `S-004` (nível do `TQ-1`) e `S-002` (vazão no `T-149`, sem comunicação, não
conta). Nenhuma probabilidade nem porcentagem: a avaliação F06 fala em pares discriminados (DEC-046).
"""

from dataclasses import dataclass, replace
from itertools import combinations
import math


TOTAL_AMOSTRAS = 169
"""Amostras horárias da `reference-v1` (Dia 1 · 00:00 a Dia 8 · 00:00 UTC)."""

RAMAL = ("N-141", "T-149", "N-143", "T-151", "N-15")
NOS_RAMAL = ("N-141", "N-143", "N-15")
TRECHOS_RAMAL = ("T-149", "T-151")
BOMBAS = ("B-10", "B-335")
OCORRENCIA = "OCO-2026-001"
CANDIDATOS = ("T-149", "T-151")                       # sem ordem nem pontuação (DEC-044)
CENARIOS_DA_OCORRENCIA = (("C-ALT-01", "H1"), ("C-ALT-02", "H2"))

LIMIAR_DISCRIMINACAO = 0.1
"""Diferença mínima (mca, L/s ou m) entre dois cenários num ponto medido para que o par seja discriminado."""

INSTRUMENTACAO_ATUAL = (("S-001", "N-143"), ("S-004", "TQ-1"))
"""Sensores instalados que enxergam o ramal e o tanque; o `S-002` (vazão no `T-149`) está sem comunicação."""

GRANDEZAS = {"pressao": "Pressão", "vazao": "Vazão", "nivel": "Nível"}

# -- Referência ilustrativa por elemento: (grandeza, unidade, base, amplitude diária) ----------------------------

REFERENCIA = {
    "N-141": ("pressao", "mca", 54.2, -3.1),
    "N-143": ("pressao", "mca", 49.6, -3.8),
    "N-15": ("pressao", "mca", 46.3, -4.4),
    "T-149": ("vazao", "L/s", 21.4, 7.2),
    "T-151": ("vazao", "L/s", 12.8, 4.6),
    "B-10": ("vazao", "L/s", 118.0, 9.0),
    "B-335": ("vazao", "L/s", 96.0, 22.0),
    "TQ-1": ("nivel", "m", 6.1, 0.9),
}


def onda(k: int) -> float:
    """Padrão diário de consumo (−1 a 1, pico às 12:00): o mesmo para todos os elementos."""
    return 0.82 * math.sin(2 * math.pi * (k - 6) / 24) + 0.18 * math.sin(4 * math.pi * (k - 3) / 24)


def referencia(elemento: str, k: int) -> float:
    _, _, base, amplitude = REFERENCIA[elemento]
    return base + amplitude * onda(k)


# -- Cenários ------------------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Efeito:
    """Δ de um elemento: `constante` (o mesmo a cada hora), `consumo` (segue o padrão diário, `delta` no pico) ou
    `anula` (o elemento vai a zero: Δ = −referência)."""

    elemento: str
    delta: float
    forma: str = "constante"


@dataclass(frozen=True)
class Cenario:
    id: str
    titulo: str
    alteracao: str
    efeitos: tuple[Efeito, ...]
    hipotese: str | None = None
    executado: bool = False


CENARIOS_INICIAIS = (
    Cenario("C-ALT-01", "Vazamento de 10 L/s no T-151",
            "Trecho T-151: vazamento 0 → 10 L/s (divisão no ponto médio)",
            (Efeito("N-141", -0.62), Efeito("N-143", -2.14), Efeito("N-15", -2.41),
             Efeito("T-149", 10.0), Efeito("T-151", 10.0)),
            hipotese="H1", executado=True),
    Cenario("C-ALT-02", "Consumo adicional de 10 L/s no N-15",
            "Nó N-15: demanda adicional 0 → 10 L/s",
            (Efeito("N-141", -0.62), Efeito("N-143", -2.14), Efeito("N-15", -2.93),
             Efeito("T-149", 10.0), Efeito("T-151", 10.0)),
            hipotese="H2", executado=True),
    Cenario("C-ALT-03", "Bomba B-335 desligada",
            "Bomba B-335: regra de controle → desligada",
            (Efeito("B-335", 0.0, "anula"), Efeito("N-141", -3.6, "consumo"), Efeito("N-143", -3.5, "consumo"),
             Efeito("N-15", -3.5, "consumo"), Efeito("TQ-1", -1.4, "consumo"))),
)

TIPOS_ALTERACAO = {
    "demanda": "Demanda no nó",
    "emissor": "Vazamento no nó (emissor)",
    "fechar": "Fechar tubulação (equivale a fechar registro)",
    "bomba": "Bomba: ligar, desligar ou velocidade",
}
MODOS_DEMANDA = {"multiplicador": "× multiplicador", "acrescimo": "+ L/s"}
ACOES_BOMBA = {"ligar": "Ligar", "desligar": "Desligar", "velocidade": "Velocidade"}
VELOCIDADE_MIN, VELOCIDADE_MAX = 0.5, 1.2

_COEF_PRESSAO = {"N-141": 0.062, "N-143": 0.214, "N-15": 0.29}            # mca por L/s retirado no ramal
_DEMANDA_REF = {"N-141": 4.0, "N-143": 6.0, "N-15": 8.6}                    # L/s, base do multiplicador
_TRECHOS_A_MONTANTE = {"N-141": (), "N-143": ("T-149",), "N-15": ("T-149", "T-151")}
_NOS_A_JUSANTE = {"T-149": ("N-143", "N-15"), "T-151": ("N-15",)}
_PESO_BOMBA = {"B-10": 0.3, "B-335": 1.0}                                    # quanto a bomba pesa no ramal


def _num(valor: float) -> str:
    return f"{valor:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _retirada_no_no(no: str, vazao: float, forma: str) -> tuple[Efeito, ...]:
    indice = NOS_RAMAL.index(no)
    efeitos = [Efeito(atual, -vazao * _COEF_PRESSAO[NOS_RAMAL[min(i, indice)]], forma)
               for i, atual in enumerate(NOS_RAMAL)]
    efeitos += [Efeito(trecho, vazao, forma) for trecho in _TRECHOS_A_MONTANTE[no]]
    return tuple(efeitos)


def novo_cenario(numero: int, tipo: str, alvo: str, *, valor: float = 1.0, modo: str = "acrescimo",
                 acao: str = "desligar") -> Cenario:
    """Cenário criado pelo formulário (pendente de execução) com efeitos ilustrativos coerentes com o ramal."""
    id_ = f"C-ALT-{numero:02d}"
    if tipo == "demanda":
        if modo == "multiplicador":
            vazao, forma = (valor - 1.0) * _DEMANDA_REF[alvo], "consumo"
            titulo, alteracao = f"Demanda × {_num(valor)} no {alvo}", f"Nó {alvo}: demanda × {_num(valor)}"
        else:
            vazao, forma = valor, "constante"
            titulo, alteracao = f"Demanda + {_num(valor)} L/s no {alvo}", f"Nó {alvo}: demanda adicional {_num(valor)} L/s"
        return Cenario(id_, titulo, alteracao, _retirada_no_no(alvo, vazao, forma))
    if tipo == "emissor":
        vazao = valor * math.sqrt(REFERENCIA[alvo][2])
        return Cenario(id_, f"Vazamento no {alvo} (emissor {_num(valor)})",
                       f"Nó {alvo}: coeficiente de emissor 0 → {_num(valor)}",
                       _retirada_no_no(alvo, vazao, "constante"))
    if tipo == "fechar":
        jusante = _NOS_A_JUSANTE[alvo]
        efeitos = [Efeito(alvo, 0.0, "anula")] + [Efeito(no, 0.0, "anula") for no in jusante]
        efeitos += [Efeito(trecho, 0.0, "anula") for trecho in TRECHOS_RAMAL
                    if trecho != alvo and _NOS_A_JUSANTE[trecho][0] in jusante]
        efeitos += [Efeito(no, REFERENCIA[alvo][2] * _COEF_PRESSAO[no] * 0.5, "consumo")
                    for no in NOS_RAMAL if no not in jusante]
        return Cenario(id_, f"{alvo} fechado", f"Trecho {alvo}: aberto → fechado (equivale a fechar registro)",
                       tuple(efeitos))
    if tipo == "bomba":
        peso = _PESO_BOMBA[alvo]
        if acao == "desligar":
            fator, titulo = -1.0, f"Bomba {alvo} desligada"
            efeitos = [Efeito(alvo, 0.0, "anula")]
        elif acao == "ligar":
            fator, titulo = 0.25, f"Bomba {alvo} sempre ligada"
            efeitos = [Efeito(alvo, 0.2 * REFERENCIA[alvo][2], "consumo")]
        else:
            fator, titulo = valor - 1.0, f"Bomba {alvo} com velocidade {_num(valor)}"
            efeitos = [Efeito(alvo, (valor - 1.0) * REFERENCIA[alvo][2], "consumo")]
        efeitos += [Efeito(no, 3.6 * peso * fator, "consumo") for no in NOS_RAMAL]
        efeitos.append(Efeito("TQ-1", 1.4 * peso * fator, "consumo"))
        alteracao = {"desligar": "regra de controle → desligada", "ligar": "regra de controle → ligada",
                     "velocidade": f"velocidade relativa 1 → {_num(valor)}"}[acao]
        return Cenario(id_, titulo, f"Bomba {alvo}: {alteracao}", tuple(efeitos))
    raise ValueError(f"tipo de alteração desconhecido: {tipo!r}")


def executar(cenario: Cenario) -> Cenario:
    """Na demonstração, "executar" e "carregar o ilustrativo" dão o mesmo resultado ilustrativo."""
    return replace(cenario, executado=True)


# -- Séries, Δ e maiores diferenças até o cursor ------------------------------------------------------------------


def delta(cenario: Cenario, elemento: str, k: int) -> float:
    for efeito in cenario.efeitos:
        if efeito.elemento == elemento:
            if efeito.forma == "anula":
                return -referencia(elemento, k)
            if efeito.forma == "consumo":
                return efeito.delta * (0.65 + 0.35 * onda(k))
            return efeito.delta
    return 0.0


def serie(cenario: Cenario, elemento: str, cursor: int) -> tuple[tuple[float, ...], tuple[float, ...]]:
    """(referência, cenário) da amostra 0 até o cursor, inclusive; nada além dele (DEC-043)."""
    ate = min(cursor, TOTAL_AMOSTRAS - 1) + 1
    ref = tuple(referencia(elemento, k) for k in range(ate))
    return ref, tuple(valor + delta(cenario, elemento, k) for k, valor in enumerate(ref))


@dataclass(frozen=True)
class MaiorDelta:
    elemento: str
    grandeza: str
    unidade: str
    indice: int
    referencia: float
    cenario: float
    delta: float


def maiores_deltas(cenario: Cenario, grandeza: str, cursor: int) -> tuple[MaiorDelta, ...]:
    """Por elemento afetado da grandeza: o Δ de maior módulo até o cursor, em ordem decrescente de |Δ|."""
    linhas = []
    for efeito in cenario.efeitos:
        g, unidade, _, _ = REFERENCIA[efeito.elemento]
        if g != grandeza or cursor < 0:
            continue
        k = max(range(min(cursor, TOTAL_AMOSTRAS - 1) + 1), key=lambda i: (round(abs(delta(cenario, efeito.elemento, i)), 6), i))
        d = delta(cenario, efeito.elemento, k)
        ref = referencia(efeito.elemento, k)
        linhas.append(MaiorDelta(efeito.elemento, g, unidade, k, ref, ref + d, d))
    return tuple(sorted(linhas, key=lambda linha: (-abs(linha.delta), linha.elemento)))


# -- Planejamento de sensores (F06) -------------------------------------------------------------------------------

LOCAIS_SENSOR = ("N-141", "N-143", "N-15", "T-149", "T-151")
"""Nó → sensor de pressão; trecho → sensor de vazão (cap. 4 §4.6.5, modo 2)."""
SENSOR_PADRAO = "N-15"


def _distingue(a: Cenario, b: Cenario, elemento: str, cursor: int) -> bool:
    ate = min(cursor, TOTAL_AMOSTRAS - 1) + 1
    return any(abs(delta(a, elemento, k) - delta(b, elemento, k)) >= LIMIAR_DISCRIMINACAO for k in range(ate))


@dataclass(frozen=True)
class ParAvaliado:
    a: str
    b: str
    situacao: str                    # "ja_discriminado" | "passa_a_discriminar" | "segue_indistinguivel"


def avaliar_sensor(local: str, cenarios: tuple[Cenario, ...], cursor: int) -> tuple[ParAvaliado, ...]:
    """Cada par de cenários: já discriminado pela instrumentação atual, discriminado pelo sensor virtual em `local`
    ou ainda indistinguível. O sensor virtual altera a observação, não a física."""
    pares = []
    for a, b in combinations(cenarios, 2):
        if any(_distingue(a, b, elemento, cursor) for _, elemento in INSTRUMENTACAO_ATUAL):
            situacao = "ja_discriminado"
        elif _distingue(a, b, local, cursor):
            situacao = "passa_a_discriminar"
        else:
            situacao = "segue_indistinguivel"
        pares.append(ParAvaliado(a.id, b.id, situacao))
    return tuple(pares)


# -- Assistente F09: respostas pré-definidas (perfil demo; cap. 4 §4.6.8) -----------------------------------------

PERGUNTAS_ASSISTENTE = (
    ("O que está acontecendo na OCO-2026-001?",
     "Relato de baixa pressão de madrugada no consumidor industrial do N-15. A ocorrência está em investigação, "
     "com dois trechos candidatos, sem ordem: T-149 e T-151 (ramal N-141 → T-149 → N-143 → T-151 → N-15)."),
    ("Por que H1 e H2 são indistinguíveis?",
     "Um vazamento de 10 L/s no T-151 (H1) e um consumo adicional de 10 L/s no N-15 (H2) fazem passar a mesma "
     "vazão pelo T-149 e dão a mesma pressão no N-143, onde está o S-001. O S-002, que mede a vazão no T-149, "
     "está sem comunicação."),
    ("Onde um sensor ajudaria a separar as hipóteses?",
     "Na Tela 2, modo Planejamento de sensores, um sensor virtual de pressão no N-15 discrimina o par C-ALT-01 × "
     "C-ALT-02. No N-143 não há ganho: o S-001 já mede ali."),
    ("O que muda se a bomba B-335 desligar?",
     "O cenário C-ALT-03 (B-335 desligada) está pendente de execução. Na Tela 2, modo Cenários operacionais, "
     "use Executar Simulação ou Carregar Resultado Ilustrativo para ver ΔP e ΔQ no ramal."),
)
RESPOSTA_FORA_DO_ROTEIRO = ("Na demonstração, o assistente responde só às perguntas sugeridas acima.")
