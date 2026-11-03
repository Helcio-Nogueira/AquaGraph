"""TUI-02 (cap. 4 §4.4.3): view-models de apresentação — dataclasses congeladas só com strings formatadas, tokens por
nome e números de controle (ex.: cursor). Nunca entidades de domínio.

Versão mínima, com os três view-models que a casca usa: `ReproducaoVM` (faixa), `SeloVM` (selo de proveniência) e
`EstadoVM` (vazio, falha, indisponível). A TUI-03 completa o módulo com os demais do cap. 4 §4.4.3.
"""

from dataclasses import dataclass
from typing import Literal


TipoSelo = Literal["simulado", "modelo", "sintetico", "ilustrativo", "experimental", "estimado"]
TipoEstado = Literal["vazio", "carregando", "executando", "pendente", "falha", "indisponivel", "ilustrativo",
                     "concluido"]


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
    acoes: tuple[str, ...] = ()                   # chaves de ação; o rótulo vem de textos.py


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
    marcas: tuple[str, ...]                       # D1…Dn ao longo da trilha
    selo: SeloVM | None                           # None sem amostra liberada (nada a qualificar)
    estado_bloco: EstadoVM | None                 # vazio ou indisponível, abaixo da faixa
