"""TUI-03 / DF-02 (cap. 4 §4.2.9; DEC-030, DEC-031, DEC-034, DEC-035, DEC-051): formatação pt-BR — funções puras,
sem Streamlit, testáveis isoladamente.

Só convertem valores prontos em texto: vírgula decimal, ponto de milhar, sinal de menos U+2212, unidade separada por
espaço, instante simulado `Dia N · HH:MM UTC`, durações em unidade natural e os textos de ausência. Não decidem
nada: limiares, atualidade, severidade, faixas e durações vêm dos serviços (AGENTS §3, regra 1; cap. 4 §4.4.2) — a
duração formatada aqui é sempre uma que o serviço calculou.

`NumberColumn(format="%.2f")` do Streamlit usa ponto decimal (verificado no planejamento), por isso as tabelas
recebem os números já como texto daqui (`TextColumn`).
"""

from datetime import date, datetime, timedelta, timezone
import math

from src.ui.components import textos


MENOS = "−"
"""Sinal de menos tipográfico (cap. 4 §4.2.9: `−0,42 mca`)."""

DIA_1 = date(2026, 11, 1)
"""DEC-035: Dia 1 da demonstração = 2026-11-01 (UTC)."""

CASAS = {"pressao": 1, "carga": 1, "vazao": 1, "velocidade": 2, "delta": 2, "pontuacao": 2, "traco": 0}
"""Precisão por grandeza (cap. 4 §4.2.9)."""

LIMITE_SEM_ATUALIZACAO_S = 90
"""Cap. 4 §4.2.9: "Sem atualização há N min" só depois de 90 s sem consulta bem-sucedida."""


def _finito(valor) -> float:
    if isinstance(valor, bool) or not isinstance(valor, (int, float)) or not math.isfinite(valor):
        raise ValueError(f"esperado número finito, obtido {valor!r}")
    return float(valor)


def numero(valor: float | int, casas: int = 1) -> str:
    """`16393` → `16.393`; `42.44` → `42,4`; `-0.7` → `−0,7` (vírgula decimal, ponto de milhar, U+2212)."""
    if type(casas) is not int or casas < 0:
        raise ValueError("casas deve ser inteiro não negativo")
    numero_ = round(_finito(valor), casas) + 0.0                        # + 0.0: nada de "-0,0"
    texto = f"{abs(numero_):,.{casas}f}".replace(",", "\x00").replace(".", ",").replace("\x00", ".")
    return f"{MENOS}{texto}" if numero_ < 0 else texto


def inteiro(valor: int) -> str:
    """Contagens: `16393` → `16.393`."""
    if isinstance(valor, bool) or not isinstance(valor, int):
        raise ValueError(f"esperado inteiro, obtido {valor!r}")
    return numero(valor, 0)


def com_unidade(valor: float | int, unidade: str, casas: int = 1) -> str:
    """`42,4 mca` (DEC-051: unidade separada por espaço)."""
    return f"{numero(valor, casas)} {unidade}"


def compacto(valor: float | int, unidade: str, casas: int = 1) -> str:
    """Dimensões do modelo sem zeros inúteis: `305 mm`, `203,2 mm`, `1.234 m`, `1.389,9 m` (cap. 4 §4.2.9)."""
    texto = numero(valor, casas)
    if "," in texto:
        texto = texto.rstrip("0").rstrip(",")
    return f"{texto} {unidade}"


def pressao(valor: float, *, nota_negativo: bool = True) -> str:
    """Pressão ou carga com 1 casa; abaixo de zero, o valor do modelo é preservado com a nota da DEC-034."""
    if nota_negativo and round(_finito(valor), CASAS["pressao"]) < 0:
        return textos.PRESSAO_NEGATIVA_VALOR.format(valor=numero(valor, CASAS["pressao"]))
    return com_unidade(valor, "mca", CASAS["pressao"])


def vazao(valor: float) -> str:
    """Vazão em L/s com 1 casa (o sentido vai em texto à parte, `sentido`)."""
    return com_unidade(valor, "L/s", CASAS["vazao"])


def velocidade(valor: float) -> str:
    """Velocidade em m/s com 2 casas."""
    return com_unidade(valor, "m/s", CASAS["velocidade"])


def sentido(sentido_: str) -> str:
    """`montante_para_jusante` → `sentido montante→jusante` (DEC-034)."""
    return textos.SENTIDOS[sentido_]


def delta(valor: float, unidade: str, casas: int = CASAS["delta"]) -> str:
    """Δ com sinal explícito: `+0,42 mca`, `−0,42 mca`; zero sem sinal (`0,00 mca`)."""
    texto = com_unidade(valor, unidade, casas)
    return f"+{texto}" if round(_finito(valor), casas) > 0 else texto


def pontuacao(valor: float) -> str:
    """Pontuação ou propensão: 2 casas, **sem %** (produto §6.4; CA-015): `0,82`."""
    return numero(valor, CASAS["pontuacao"])


def traco(valor_percentual: float, fonte: str) -> str:
    """TRACE (0 casas): `37 % de água do Lake`."""
    return textos.TRACO.format(valor=numero(valor_percentual, CASAS["traco"]), fonte=fonte)


def instante_simulado(instante: datetime) -> str:
    """`Dia N · HH:MM UTC` (DEC-035): N conta a partir de 2026-11-01; o ISO completo fica no popover.

    DF-03: instantes **anteriores** ao Dia 1 (histórico sintético: relato da ocorrência, leitura de borda) não têm
    "Dia N" (seria "Dia 0" ou "Dia −1"); aparecem com a data, `30/10 · 09:00 UTC` (cap. 4 §4.6.3)."""
    if not isinstance(instante, datetime) or instante.utcoffset() is None:
        raise ValueError("instante deve ser datetime com timezone")
    utc = instante.astimezone(timezone.utc)
    dia = (utc.date() - DIA_1).days + 1
    if dia < 1:
        return textos.INSTANTE_ANTERIOR.format(data=utc.strftime("%d/%m"), hora=utc.strftime("%H:%M"))
    return textos.INSTANTE.format(dia=dia, hora=utc.strftime("%H:%M"))


def instante_iso(instante: datetime) -> str:
    """ISO 8601 em UTC, só para o popover de proveniência."""
    if not isinstance(instante, datetime) or instante.utcoffset() is None:
        raise ValueError("instante deve ser datetime com timezone")
    return instante.astimezone(timezone.utc).isoformat()


def duracao(intervalo: timedelta) -> str:
    """Duração em tempo simulado, na unidade natural (cap. 4 §4.2.9): `45 min`, `3 h`, `26 h`, `2 d 3 h`.

    Abaixo de 1 h, minutos; abaixo de 48 h, horas inteiras; a partir de 48 h, dias e horas. Arredonda para baixo
    (nunca exagera a idade). A duração vem calculada pelo serviço (cap. 4 §4.2.4).
    """
    if not isinstance(intervalo, timedelta) or intervalo < timedelta(0):
        raise ValueError("duração deve ser timedelta não negativo")
    minutos = int(intervalo.total_seconds() // 60)
    if minutos < 60:
        return f"{minutos} min"
    horas = minutos // 60
    if horas < 48:
        return f"{horas} h"
    dias, resto = divmod(horas, 24)
    return f"{dias} d {resto} h" if resto else f"{dias} d"


def sem_atualizacao(segundos: float | None) -> str:
    """`Sem atualização há N min` só depois de 90 s sem consulta bem-sucedida; antes disso, nada (um contador que
    muda a cada segundo é informação desnecessária, cap. 4 §4.9)."""
    if segundos is None or _finito(segundos) <= LIMITE_SEM_ATUALIZACAO_S:
        return ""
    return textos.SEM_ATUALIZACAO.format(minutos=max(1, int(segundos // 60)))


def ausente(natureza: str) -> str:
    """Texto da ausência (DEC-051; CA-002): `desconhecido` → `Desconhecido`; `nao_aplicavel` → `Não se aplica`;
    os demais nulos cadastrais → `Não informado`. Nunca "0" nem vazio."""
    if natureza == "desconhecido":
        return textos.DESCONHECIDO
    if natureza == "nao_aplicavel":
        return textos.NAO_SE_APLICA
    return textos.NAO_INFORMADO


def identificador(tipo: str, id_canonico: str, id_nativo: str | None = None) -> str:
    """`Tubulação T-101 · EPANET 101`, `Bomba B-335`, `Reservatório RSV-Lake` (DEC-030)."""
    nome = textos.ELEMENTOS.get(tipo, tipo)
    if id_nativo and id_nativo != id_canonico:
        return f"{nome} {id_canonico}{textos.SEPARADOR}{textos.EPANET.format(id=id_nativo)}"
    return f"{nome} {id_canonico}"
