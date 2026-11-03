"""DF-01 (cap. 2 §2.5.5; cap. 3 §3.3.5, §3.3.16-G e §3.9.2; cap. 4 §4.6.2; DEC-034, DEC-054): dados hidráulicos da
reprodução até o cursor — Protocolo `HydraulicDataService` e DTOs (`ValorComOrigem`, `DadosHidraulicos`,
`DadosHidraulicosNo`, `SerieElemento`).

A UI consome estes dados no painel de detalhes (hidráulica no instante e série até o cursor; cap. 4 §4.6.2). Nesta
fase, o perfil `demo` (`src/demo/`) o implementa sobre a `reference-v1` em memória; a implementação real (T03-02)
entra neste módulo, lê pelas views liberadas (`ReplayReadRepository`) e substitui a demo sem reescrever telas
(DEC-054, item 4).

Regras (cap. 2 §2.5.5; cap. 3 §3.9.2; RNF-014):
- pressão é de **nó** (a pressão do trecho é a dos nós extremos, nunca interpolada); vazão e velocidade são da
  **ligação**; vazão positiva = escoamento do nó inicial para o final do modelo;
- bomba não tem velocidade: `velocidade` None, nunca 0;
- só amostras liberadas: índice além do cursor → `AmostraNaoLiberada` (o dado futuro não existe para a consulta);
- pressão simulada negativa: valor preservado com `validade` `suspeita` e nota (DEC-034).

Acréscimos ao cap. 2 §2.5.5, exigidos pela Tela 1 (cap. 4 §4.6.2: "nó: pressão, carga e demanda" e "série até o
cursor"): `for_node` e `series`. DF-03 (painel de detalhes: "hidráulica no instante com a quádrupla"): a `atualidade`
da amostra no "agora" simulado e a `validade` do bloco (`validade_do_bloco`), para que a UI só formate a quádrupla
`Simulada · Disponível · Válida · Atual` (AGENTS §3, regra 1).
"""

from dataclasses import dataclass
from datetime import datetime
import math
from typing import Protocol, runtime_checkable

from src.services.proveniencia import FONTES, Proveniencia


GRANDEZAS = {"pressao": "mca", "nivel": "m", "carga": "m", "demanda": "L/s", "vazao": "L/s", "velocidade": "m/s"}
"""Grandeza → unidade (contrato v2, cap. 3 §3.3.1). Pressão, nível, carga e demanda são de nó; vazão e velocidade,
de ligação."""

GRANDEZAS_NO = ("pressao", "nivel", "carga", "demanda")
GRANDEZAS_LIGACAO = ("vazao", "velocidade")
VALIDADES_VALOR = ("valida", "suspeita", "invalida")
"""Da menos para a mais restritiva: a validade de um bloco é a mais restritiva dos seus valores (DF-03)."""
ATUALIDADES_AMOSTRA = ("atual", "desatualizada")
"""DF-03: atualidade da amostra no "agora" simulado (`leitura_max_2h`, DEC-036), avaliada pelo serviço."""


class AmostraNaoLiberada(ValueError):
    """Índice negativo ou além do cursor da reprodução: a consulta não alcança dado futuro (RNF-014)."""


@dataclass(frozen=True, kw_only=True)
class ValorComOrigem:
    """Um valor do instante, com unidade, origem (eixo A: `simulada`) e validade (cap. 3 §3.6.1)."""

    valor: float
    unidade: str
    origem: str = "simulada"
    validade: str = "valida"
    nota: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.valor, bool) or not isinstance(self.valor, (int, float)) or not math.isfinite(self.valor):
            raise ValueError("valor deve ser número finito (ausência é None no campo, não aqui)")
        if self.unidade not in GRANDEZAS.values():
            raise ValueError(f"unidade fora do contrato: {self.unidade!r}")
        if self.validade not in VALIDADES_VALOR:
            raise ValueError(f"validade fora de {VALIDADES_VALOR}: {self.validade!r}")
        if self.validade != "valida" and not self.nota:
            raise ValueError("valor suspeito ou inválido exige nota")


def validade_do_bloco(valores) -> str:
    """DF-03: a validade mais restritiva entre os valores presentes de um bloco (`valida` < `suspeita` <
    `invalida`) — a "Validade" da quádrupla do bloco hidráulico (cap. 4 §4.2.4); decidida aqui, não na UI."""
    presentes = [valor.validade for valor in valores if valor is not None]
    return max(presentes, key=VALIDADES_VALOR.index) if presentes else "valida"


@dataclass(frozen=True, kw_only=True)
class DadosHidraulicos:
    """Hidráulica de uma ligação (tubulação ou bomba) numa amostra liberada (cap. 2 §2.5.5, F03).

    DF-03: `atualidade` da amostra no "agora" simulado (`leitura_max_2h`, DEC-036), avaliada pelo serviço, e a
    propriedade `validade` (a mais restritiva dos valores) completam a quádrupla do bloco (cap. 4 §4.6.2)."""

    trecho_id: str                           # canônico: T-… ou B-…
    replay_id: str
    indice_amostra: int
    instante_simulado: datetime
    no_montante_id: str                      # nó inicial do modelo (canônico)
    no_jusante_id: str                       # nó final do modelo (canônico)
    pressao_montante: ValorComOrigem | None  # pressão do nó; None em tanque e reservatório (não se aplica)
    pressao_jusante: ValorComOrigem | None
    vazao: ValorComOrigem                    # L/s; + = nó inicial → nó final
    velocidade: ValorComOrigem | None        # m/s; bomba: None, nunca 0
    atualidade: str                          # DF-03: atual | desatualizada, no "agora" simulado
    fonte: str                               # replay_net3
    proveniencia: Proveniencia               # simulado (conjunto = preparação)

    def __post_init__(self) -> None:
        _conferir_comum(self.instante_simulado, self.indice_amostra, self.fonte, self.proveniencia)
        _conferir_atualidade(self.atualidade)

    @property
    def validade(self) -> str:
        return validade_do_bloco((self.pressao_montante, self.pressao_jusante, self.vazao, self.velocidade))


@dataclass(frozen=True, kw_only=True)
class DadosHidraulicosNo:
    """Hidráulica de um nó numa amostra liberada (cap. 4 §4.6.2: pressão, carga e demanda), com a `atualidade` e a
    `validade` do bloco como em `DadosHidraulicos` (DF-03)."""

    no_id: str                               # canônico: N-…, TQ-… ou RSV-…
    replay_id: str
    indice_amostra: int
    instante_simulado: datetime
    pressao: ValorComOrigem | None           # junção; None em tanque e reservatório
    nivel: ValorComOrigem | None             # tanque (m); None nos demais
    carga: ValorComOrigem
    demanda: ValorComOrigem
    atualidade: str                          # DF-03: atual | desatualizada, no "agora" simulado
    fonte: str
    proveniencia: Proveniencia

    def __post_init__(self) -> None:
        _conferir_comum(self.instante_simulado, self.indice_amostra, self.fonte, self.proveniencia)
        _conferir_atualidade(self.atualidade)

    @property
    def validade(self) -> str:
        return validade_do_bloco((self.pressao, self.nivel, self.carga, self.demanda))


@dataclass(frozen=True, kw_only=True)
class PontoSerie:
    indice_amostra: int
    instante_simulado: datetime
    valor: float | None                      # None = não se aplica no elemento (ex.: velocidade de bomba)
    validade: str | None = None
    nota: str | None = None


@dataclass(frozen=True, kw_only=True)
class SerieElemento:
    """Série de uma grandeza de um elemento, da amostra 0 até `ate_indice` (≤ cursor; RNF-014)."""

    elemento_id: str
    grandeza: str
    unidade: str
    replay_id: str
    ate_indice: int
    pontos: tuple[PontoSerie, ...]
    fonte: str
    proveniencia: Proveniencia

    def __post_init__(self) -> None:
        if self.grandeza not in GRANDEZAS or GRANDEZAS[self.grandeza] != self.unidade:
            raise ValueError(f"grandeza/unidade fora do contrato: {self.grandeza!r} {self.unidade!r}")
        if any(ponto.indice_amostra > self.ate_indice for ponto in self.pontos):
            raise ValueError("série com ponto além de ate_indice (RNF-014)")
        if self.fonte not in FONTES:
            raise ValueError(f"fonte fora do vocabulário: {self.fonte!r}")


def _conferir_atualidade(atualidade: str) -> None:
    if atualidade not in ATUALIDADES_AMOSTRA:
        raise ValueError(f"atualidade fora de {ATUALIDADES_AMOSTRA}: {atualidade!r}")


def _conferir_comum(instante: datetime, indice: int, fonte: str, proveniencia: Proveniencia) -> None:
    if not isinstance(instante, datetime) or instante.utcoffset() is None:
        raise ValueError("instante_simulado deve ser datetime com timezone")
    if type(indice) is not int or indice < 0:
        raise ValueError("indice_amostra deve ser inteiro não negativo")
    if fonte not in FONTES:
        raise ValueError(f"fonte fora do vocabulário: {fonte!r}")
    if not isinstance(proveniencia, Proveniencia):
        raise TypeError("proveniencia deve ser Proveniencia")


@runtime_checkable
class HydraulicDataService(Protocol):
    """Hidráulica da reprodução, só em amostras liberadas (cap. 2 §2.5.5; F03)."""

    def for_pipe(self, trecho_id: str, replay_id: str, indice: int) -> DadosHidraulicos:
        """Pressão dos nós extremos, vazão e velocidade da ligação na amostra `indice` (≤ cursor). Ligação
        desconhecida → `LookupError`; reprodução desconhecida → `ReproducaoInexistente`; índice além do cursor →
        `AmostraNaoLiberada`."""
        ...

    def for_node(self, no_id: str, replay_id: str, indice: int) -> DadosHidraulicosNo:
        """Pressão (ou nível do tanque), carga e demanda do nó na amostra `indice` (≤ cursor); mesmos erros."""
        ...

    def series(self, elemento_id: str, replay_id: str, grandeza: str, *,
               ate_indice: int | None = None) -> SerieElemento:
        """Série da `grandeza` do elemento da amostra 0 até `min(ate_indice, cursor)` (None = até o cursor). Grandeza
        incompatível com o elemento → `ValueError`; antes da primeira amostra → `AmostraNaoLiberada`."""
        ...
