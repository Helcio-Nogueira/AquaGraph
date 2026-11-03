"""Auxiliares comuns dos testes (T00-12; ampliado em T00-18, TOP-04/05 e TUI-02).

Importado como `from apoio import …`, o que exige rodar por `discover -s tests` (cap. 2 §2.8.2);
um arquivo único roda com `-p`. Este arquivo não é um teste (o `discover` só carrega `test*.py`).

Conteúdo:
- `rastreia` — decorador de rastreio (cap. 2 §2.8.3; `docs/testing.md` §7.1) [T00-12];
- `contexto_memoria()` — `ContextoAplicacao` do perfil `memoria`, isolado do ambiente [T00-18];
- `fixture()` — resolve uma fixture do catálogo pelo papel `FX-nn` (DEC-037) [T00-18].

`contexto_memoria` e `fixture` importam `src` só quando chamados: o `tools/matriz_ca.py` e o
`test_matriz_ca` copiam este arquivo para pastas sem `src/`.
"""

from dataclasses import dataclass
import json
from pathlib import Path
import re
import tempfile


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


# --------------------------------------------------------------------------------------------------
# Contexto em memória e fixtures (T00-18; cap. 2 §2.2.5 e §2.6.7)

REPOSITORIO = Path(__file__).resolve().parents[2]
CATALOGO_FIXTURES = REPOSITORIO / "mocks" / "catalogo_fixtures.json"   # criado na TMOCK-01 (DEC-037)
PADRAO_FIXTURE = re.compile(r"FX-\d{2}")


def contexto_memoria(*, relogio=None, ambiente=None):
    """`ContextoAplicacao` do perfil `memoria` (cap. 2 §2.6.7), sem banco e sem depender da máquina.

    A configuração vem só de `ambiente` (sobre os padrões abaixo), nunca de `os.environ` nem do
    `implement/.env`: `AQUAGRAPH_PERFIL=teste`, `AQUAGRAPH_PERSISTENCIA=memoria` e
    `AQUAGRAPH_DIR_DADOS` num diretório temporário (não é criado). `relogio` (padrão: UTC atual)
    é injetado nos repositórios. Os repositórios nascem vazios; cada fatia que precisar de estado
    inicial (ex.: `cursor=` do replay, TNET3-09/TUI-02) amplia esta função.
    """
    from src.bootstrap import agora_utc, criar_contexto
    from src.config import carregar_configuracao

    variaveis = {
        "AQUAGRAPH_PERFIL": "teste",
        "AQUAGRAPH_PERSISTENCIA": "memoria",
        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
        **(ambiente or {}),
    }
    sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"   # nunca existe
    config = carregar_configuracao(variaveis, sem_env)
    return criar_contexto(config, relogio=relogio or agora_utc)


def fixture(papel, *, catalogo=None):
    """Entrada do catálogo de fixtures com o papel `FX-nn` (DEC-037, item 6; cap. 3 §3.5.2).

    Os testes resolvem fixtures pelo papel, nunca por ID escrito à mão. O catálogo
    `mocks/catalogo_fixtures.json` é criado na TMOCK-01; até lá, chamar esta função é erro
    (FileNotFoundError), e não pulo: um teste que dependa de fixture não pode passar sem ela.
    Formato mínimo aceito (a TMOCK-01 o fixa e ajusta esta função, se preciso): uma lista de
    objetos com a chave `"id"` (`"FX-07"`), na raiz do JSON ou sob a chave `"fixtures"`.
    Devolve uma cópia do objeto da fixture; papel ausente do catálogo é KeyError.
    """
    if not isinstance(papel, str) or not PADRAO_FIXTURE.fullmatch(papel):
        raise ValueError(f"papel de fixture inválido: {papel!r} (esperado FX-nn; DEC-037)")
    caminho = Path(catalogo) if catalogo is not None else CATALOGO_FIXTURES
    if not caminho.is_file():
        raise FileNotFoundError(f"catálogo de fixtures ausente: {caminho} (criado na TMOCK-01; DEC-037)")
    dados = json.loads(caminho.read_text(encoding="utf-8"))
    entradas = dados.get("fixtures") if isinstance(dados, dict) else dados
    if not isinstance(entradas, list):
        raise ValueError(f"{caminho}: esperado uma lista de fixtures (raiz ou chave 'fixtures')")
    achadas = [entrada for entrada in entradas if isinstance(entrada, dict) and entrada.get("id") == papel]
    if not achadas:
        raise KeyError(f"fixture {papel} ausente de {caminho}")
    if len(achadas) > 1:
        raise ValueError(f"fixture {papel} repetida em {caminho}")
    return json.loads(json.dumps(achadas[0]))
