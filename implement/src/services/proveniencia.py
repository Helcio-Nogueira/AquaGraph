"""DF-01 (DEC-033, DEC-054; cap. 3 §3.3.2 e §3.6): `Proveniencia` das interfaces de serviço da UI — a classe do conjunto
de origem de um bloco de dados.

DTO das interfaces de `src/services/` (só biblioteca padrão), com os campos e invariantes do envelope do cap. 3
§3.3.2, para que cada bloco que as telas recebem diga de onde vem. Fica aqui, e não em `src/domain/`, porque o envelope
do contrato v2 é da TCV-02 (M3; `src/domain/proveniencia.py`, cap. 2 §2.2.3), que o liga às entidades e acrescenta os
testes de contrato; nessa tarefa, as interfaces passam a usar o tipo do domínio (mudança síncrona na UI, nos testes e
na demo; AGENTS §3, regra 7).

Três eixos (cap. 3 §3.6): a **origem do valor** (eixo A: `simulada`, `modelo`, `cadastro`, `estimativa`…) fica no
próprio valor ou atributo; a **classe do conjunto** (eixo B) fica aqui; o **selo** da UI (eixo C: "Simulado —
Net3/WNTR", "Sintético — dado demonstrativo", "Modelo Net3 — exemplo EPANET", `ILUSTRATIVO`) é escolhido pela UI a
partir dos dois primeiros, com o texto canônico de `src/ui/components/textos.py` (DEC-051). Nenhum texto de selo aqui.
"""

from dataclasses import dataclass
from datetime import datetime


CLASSES = ("real", "simulado", "sintetico", "ilustrativo")
"""Eixo B (cap. 3 §3.6.2). `real` é proibida no MVP (Etapa C fora do escopo)."""

ORDEM_RESTRICAO = ("real", "simulado", "sintetico", "ilustrativo")
"""Da menos para a mais restritiva: a saída de um cálculo herda a mais restritiva das entradas (cap. 3 §3.6.2)."""

FONTES = (
    "net3_inp", "replay_net3", "wntr_tela2", "mock_gis", "mock_scada", "mock_manutencao", "mock_hidraulica",
    "operador_ui", "motor_diagnostico", "motor_observabilidade", "motor_risco", "motor_deteccao",
)
"""Vocabulário controlado de `fonte` (cap. 3 §3.6.3). A fonte é campo do dado, não do envelope."""


def _texto_opcional(valor: object, nome: str) -> None:
    if valor is not None and (not isinstance(valor, str) or not valor.strip()):
        raise ValueError(f"{nome} deve ser None ou texto não vazio")


@dataclass(frozen=True, kw_only=True)
class Proveniencia:
    """Classe e conjunto de origem de um dado (cap. 3 §3.3.2).

    `conjunto_id`: ID versionado do conjunto (`net3-wntr-1.5.0-reference`, o ID da preparação, `mocks-…`,
    `demo-net3@…`). `lote_id` e `importado_em` só existem juntos (entrada por adaptador F01). `gerado_por`:
    `componente@versão`.
    """

    classe: str
    conjunto_id: str
    lote_id: str | None = None
    importado_em: datetime | None = None
    gerado_por: str | None = None

    def __post_init__(self) -> None:
        if self.classe not in CLASSES:
            raise ValueError(f"classe de proveniência fora de {CLASSES}: {self.classe!r}")
        if not isinstance(self.conjunto_id, str) or not self.conjunto_id.strip():
            raise ValueError("conjunto_id deve ser texto não vazio")
        _texto_opcional(self.lote_id, "lote_id")
        _texto_opcional(self.gerado_por, "gerado_por")
        if (self.lote_id is None) != (self.importado_em is None):
            raise ValueError("lote_id e importado_em existem juntos ou faltam juntos (cap. 3 §3.3.2)")
        if self.importado_em is not None and (not isinstance(self.importado_em, datetime)
                                              or self.importado_em.utcoffset() is None):
            raise ValueError("importado_em deve ser datetime com timezone")


def classe_mais_restritiva(*classes: str) -> str:
    """A classe herdada por uma saída: a mais restritiva entre as das entradas (`ilustrativo` > `sintetico` >
    `simulado` > `real`; cap. 3 §3.6.2)."""
    if not classes:
        raise ValueError("informe ao menos uma classe")
    for classe in classes:
        if classe not in CLASSES:
            raise ValueError(f"classe de proveniência fora de {CLASSES}: {classe!r}")
    return max(classes, key=ORDEM_RESTRICAO.index)
