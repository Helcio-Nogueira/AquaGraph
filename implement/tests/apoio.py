"""Auxiliares comuns dos testes (T00-12; ampliado em T00-18, TOP-04/05 e TUI-02).

Importado como `from apoio import …`, o que exige rodar por `discover -s tests` (cap. 2 §2.8.2);
um arquivo único roda com `-p`. Este arquivo não é um teste (o `discover` só carrega `test*.py`).

Hoje contém só o decorador de rastreio `rastreia` (cap. 2 §2.8.3; `docs/testing.md` §7.1).
"""

from dataclasses import dataclass
import re


PADRAO_ALVO = re.compile(r"(?:CA-\d{3}|RNF-\d{3}|AGENTS-3\.[1-9])")
"""Alvos aceitos: `CA-NNN`, `RNF-NNN` e `AGENTS-3.x` (regras 1–9 do AGENTS.md §3).

Só o formato é conferido aqui. Se o alvo existe (ex.: `CA-999` não existe) é verificado pelo
`tools/matriz_ca.py` (T00-14), que o lista como "alvo inválido".
"""

PADRAO_TAREFA = re.compile(
    r"(?:T\d{2}|TNET3|TOP|TCV|TMOCK|TUI|TVAL)-\d{2}(?:\.[a-z])?"
)
"""IDs de tarefa do esquema de `docs/plano/05-marcos.md` §5.2 (ex.: `T04-06`, `TNET3-08`, `TOP-06.d`)."""


@dataclass(frozen=True)
class Rastreio:
    """Anotação gravada no teste por `@rastreia`: alvos verificados e tarefas que os entregam."""

    alvos: tuple[str, ...]
    tarefas: tuple[str, ...]


def _sem_repeticao(valores):
    return tuple(dict.fromkeys(valores))


def rastreia(*identificadores):
    """Anota um teste com os alvos que ele verifica e as tarefas que o criam.

    Forma canônica: `@rastreia("CA-007", "T04-06")` (primeiro o alvo, depois a tarefa). Também aceita
    vários alvos e várias tarefas, em qualquer ordem, como no protótipo do cap. 2 §2.3.3:
    `@rastreia("AGENTS-3.1", "AGENTS-3.2", "T00-12")`. Cada identificador é classificado pelo formato;
    um identificador que não é alvo nem tarefa, ou a ausência de alvo, é erro (ValueError) já na
    definição do teste. Decoradores empilhados acumulam a anotação.

    O teste não é embrulhado: a função devolvida é a mesma, com o atributo `rastreio` (`Rastreio`).
    O `tools/matriz_ca.py` (T00-14) lê os argumentos por `ast`, por isso eles devem ser literais.
    """
    alvos, tarefas, invalidos = [], [], []
    for identificador in identificadores:
        if not isinstance(identificador, str):
            raise TypeError(f"identificador de rastreio deve ser str, recebido {identificador!r}")
        if PADRAO_ALVO.fullmatch(identificador):
            alvos.append(identificador)
        elif PADRAO_TAREFA.fullmatch(identificador):
            tarefas.append(identificador)
        else:
            invalidos.append(identificador)
    if invalidos:
        raise ValueError(
            f"identificador de rastreio inválido: {', '.join(invalidos)} "
            "(alvos: CA-NNN, RNF-NNN, AGENTS-3.x; tarefas: Txx-yy, TNET3-xx, TOP-xx, TCV-xx, TMOCK-xx, TUI-xx, TVAL-xx)"
        )
    if not alvos:
        raise ValueError("@rastreia exige ao menos um alvo (CA-NNN, RNF-NNN ou AGENTS-3.x)")

    def decorar(teste):
        if not callable(teste):
            raise TypeError("@rastreia decora uma função de teste")
        anterior = getattr(teste, "rastreio", None) or Rastreio((), ())
        teste.rastreio = Rastreio(
            alvos=_sem_repeticao((*anterior.alvos, *alvos)),
            tarefas=_sem_repeticao((*anterior.tarefas, *tarefas)),
        )
        return teste

    return decorar
