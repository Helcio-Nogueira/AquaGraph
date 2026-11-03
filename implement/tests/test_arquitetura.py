"""T00-12 (AGENTS.md §3; RNF-002; RNF-004): regras de dependência entre camadas, verificadas por ast.

Fontes: `docs/plano/05-marcos.md` §5.4.9 (regras 1–6) e `docs/plano/02-arquitetura.md` §2.3.1 (matriz
de dependências e regras complementares), §2.3.2 (verificações por regra do AGENTS.md §3) e §2.3.3
(protótipo). Percorre `implement/src/**/*.py` lendo o texto e analisando-o com `ast`: nenhum módulo
de `src` é importado e nenhuma dependência nova é usada (só biblioteca padrão). As ferramentas em
`implement/tools/` ficam fora da varredura.

Camada `demo` (DF-01, DEC-054): `src/demo/` é um **adaptador das interfaces** de serviço da UI — implementa os
Protocolos de `src/services/` sobre a `reference-v1` em memória e o catálogo sintético. Pode importar `domain`,
`services` (interfaces, DTOs e regras puras), `replay` (núcleo puro e validação da preparação), `config`,
`observabilidade` e, de `simulation`, só o leitor sem WNTR `topologia_inp`; nenhum terceiro (só biblioteca padrão).
Só `src/bootstrap.py` importa `src.demo` (a UI consome as interfaces, nunca a demo).

Cada verificador devolve a lista de violações no formato `<caminho relativo a src>:<linha>: <motivo>`.
Os testes exigem a lista vazia no `implement/src` real e, numa amostra negativa sintética criada em
diretório temporário, exigem que cada regra acuse as violações plantadas e nada nos arquivos corretos.
"""

import ast
from dataclasses import dataclass
from pathlib import Path
import shutil
import sys
import tempfile
import textwrap
import unittest

from apoio import PADRAO_ALVO, PADRAO_TAREFA, Rastreio, rastreia


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
BIBLIOTECA_PADRAO = frozenset(sys.stdlib_module_names)

# Camadas do cap. 2 §2.3.1. Pacotes simples: a camada é a primeira pasta (ou o arquivo) abaixo de src/.
CAMADAS_SIMPLES = frozenset({
    "domain", "adapters", "analysis", "simulation", "replay", "services", "tasks", "assistant", "ui", "demo",
})
CAMADAS_DE_ARQUIVO = {"config.py": "config", "observabilidade.py": "observabilidade", "bootstrap.py": "bootstrap"}
PERSISTENCIA_PORTAS = frozenset({"ports", "data_store"})  # "Persistência (portas)": ports.py e data_store.py

# Matriz do cap. 2 §2.3.1, coluna "Pode importar (interno)". A própria camada é sempre permitida.
DEPENDENCIAS_PERMITIDAS = {
    "domain": frozenset(),
    "config": frozenset(),
    "observabilidade": frozenset(),
    "adapters": frozenset({"domain"}),
    "analysis": frozenset({"domain"}),
    "simulation": frozenset({"domain"}),
    "replay": frozenset({"domain"}),
    "persistence.portas": frozenset({"domain", "replay"}),
    "persistence.impl": frozenset({"domain", "replay", "persistence.portas", "config", "observabilidade"}),
    "services": frozenset({
        "domain", "analysis", "replay", "config", "observabilidade", "persistence.portas", "simulation", "adapters",
    }),
    "tasks": frozenset({"domain", "services", "replay", "persistence.portas", "config", "observabilidade", "bootstrap"}),
    "assistant": frozenset({"domain", "services", "config", "observabilidade"}),
    "ui": frozenset({"domain", "services", "config", "bootstrap"}),
    "demo": frozenset({"domain", "services", "replay", "config", "observabilidade", "simulation"}),  # DF-01
    "bootstrap": None,  # raiz de composição: importa tudo
}
# Restrições da matriz: "persistence.ports (só portas)", "simulation.adapter_interface (só a interface)".
SUBMODULOS_PERMITIDOS = {
    ("services", "persistence.portas"): frozenset({"ports"}),
    ("tasks", "persistence.portas"): frozenset({"ports"}),
    ("services", "simulation"): frozenset({"adapter_interface"}),
    ("demo", "simulation"): frozenset({"topologia_inp"}),          # DF-01: leitor do .inp sem WNTR
}
# "adapters (só em integration_service.py)"; regras complementares de `src.bootstrap` e `src.assistant`.
IMPORTADORES_PERMITIDOS = {
    ("services", "adapters"): frozenset({"services/integration_service.py"}),
}
BOOTSTRAP_PERMITIDO = frozenset({"ui/state.py", "tasks/worker.py", "tasks/scheduler.py", "tasks/executor.py"})
MAIN_PERMITIDO = frozenset({"tasks/worker.py", "tasks/scheduler.py"})

# Matriz do cap. 2 §2.3.1, coluna "Terceiros permitidos" (além da biblioteca padrão).
# None = sem lista fechada (raiz de composição); as regras 1 e 2 de §5.4.9 continuam valendo para ela.
TERCEIROS_PERMITIDOS = {
    "domain": frozenset(),
    "config": frozenset(),
    "observabilidade": frozenset(),
    "adapters": frozenset(),
    "analysis": frozenset({"numpy", "scipy", "networkx", "pandas", "sklearn"}),  # sklearn a partir da F07 (DEC-027)
    "simulation": frozenset({"wntr", "numpy", "pandas"}),
    "replay": frozenset(),
    "persistence.portas": frozenset(),
    "persistence.impl": frozenset({"sqlalchemy", "psycopg"}),
    "services": frozenset({"numpy", "pandas"}),
    "tasks": frozenset({"apscheduler"}),
    "assistant": frozenset(),
    "ui": frozenset({"streamlit", "pydeck", "altair", "pandas"}),
    "demo": frozenset(),                                           # DF-01: só biblioteca padrão
    "bootstrap": None,
}
# Protótipo do cap. 2 §2.3.3 (lista de proibidas, mantida para mensagens explícitas).
EXTERNAS_PROIBIDAS = {
    "domain": frozenset({"wntr", "numpy", "pandas", "scipy", "networkx", "streamlit", "sqlalchemy", "psycopg", "apscheduler"}),
    "adapters": frozenset({"wntr", "streamlit", "pydeck", "altair", "sqlalchemy", "psycopg"}),
    "analysis": frozenset({"wntr", "streamlit", "sqlalchemy", "psycopg"}),
    "services": frozenset({"wntr", "streamlit", "sqlalchemy", "psycopg"}),
    "replay": frozenset({"wntr", "streamlit", "sqlalchemy", "psycopg"}),
    "assistant": frozenset({"wntr", "streamlit", "sqlalchemy", "psycopg"}),
    "ui": frozenset({"wntr", "scipy", "networkx", "sklearn", "sqlalchemy", "psycopg", "apscheduler"}),
    "demo": frozenset({"wntr", "streamlit", "pydeck", "altair", "sqlalchemy", "psycopg", "apscheduler"}),
}
# Terceiros restritos a arquivos: wntr (lista fechada, import tardio) e apscheduler (só scheduler.py).
WNTR_PERMITIDO = frozenset({"simulation/wntr_adapter.py", "simulation/preparation.py"})
TERCEIRO_RESTRITO_A_ARQUIVO = {"wntr": WNTR_PERMITIDO, "apscheduler": frozenset({"tasks/scheduler.py"})}

BIBLIOTECAS_DE_INTERFACE = frozenset({"streamlit", "pydeck", "altair"})
UI_INTERNOS_PROIBIDOS = frozenset({"persistence", "simulation", "analysis", "replay", "adapters", "assistant", "demo"})
DRIVERS_DE_BANCO = frozenset({"sqlalchemy", "psycopg", "psycopg2"})
MODOS_DE_ESCRITA = frozenset("wax+")
CHAMADAS_DE_ESCRITA = frozenset({"write_text", "write_bytes"})
CHAMADAS_DE_LEITURA = frozenset({
    "open", "read_text", "read_bytes", "read_csv", "read_json", "read_excel", "read_parquet", "loadtxt", "genfromtxt",
})
ARTEFATOS_DE_AGENTES = ("agents.md", "claude.md", "agents/", "agents\\", ".github")


# --------------------------------------------------------------------------------------------------
# Leitura dos módulos


@dataclass(frozen=True)
class Modulo:
    rel: str
    camada: str | None
    arvore: ast.Module
    pais: dict


@dataclass(frozen=True)
class Importacao:
    linha: int
    nome: str  # nome qualificado; em `from src.x import y`, "src.x.y"
    nivel: int  # > 0 em import relativo
    no: ast.AST

    @property
    def topo(self) -> str:
        return self.nome.split(".")[0]

    @property
    def interna(self) -> bool:
        return self.nivel == 0 and self.topo == "src"

    @property
    def terceira(self) -> bool:
        return self.nivel == 0 and self.topo != "src" and self.topo not in BIBLIOTECA_PADRAO


def camada(rel: str) -> str | None:
    """Camada lógica (cap. 2 §2.3.1) de um arquivo, pelo caminho relativo a src/; None se fora da matriz."""
    partes = rel.removesuffix(".py").split("/")
    if len(partes) == 1:
        return CAMADAS_DE_ARQUIVO.get(rel)
    if partes[0] in CAMADAS_SIMPLES:
        return partes[0]
    if partes[0] == "persistence":
        if len(partes) == 2 and partes[1] in PERSISTENCIA_PORTAS:
            return "persistence.portas"
        if partes[1:] == ["memory"] or (len(partes) > 2 and partes[1] == "postgres"):
            return "persistence.impl"
    return None


def destino(nome: str) -> tuple[str | None, str]:
    """Camada e submódulo de um nome interno `src.…` importado; camada None se fora da matriz."""
    partes = nome.split(".")[1:]
    if not partes:
        return None, ""
    topo = partes[0]
    submodulo = partes[1] if len(partes) > 1 else ""
    if topo == "persistence":
        return ("persistence.portas" if submodulo in PERSISTENCIA_PORTAS else "persistence.impl"), submodulo
    if topo in CAMADAS_SIMPLES:
        return topo, submodulo
    if f"{topo}.py" in CAMADAS_DE_ARQUIVO:
        return CAMADAS_DE_ARQUIVO[f"{topo}.py"], submodulo
    return None, submodulo


def carregar_modulos(raiz: Path) -> list[Modulo]:
    modulos = []
    for caminho in sorted(raiz.rglob("*.py")):
        rel = caminho.relative_to(raiz).as_posix()
        arvore = ast.parse(caminho.read_text(encoding="utf-8"), filename=str(caminho))
        pais = {filho: no for no in ast.walk(arvore) for filho in ast.iter_child_nodes(no)}
        modulos.append(Modulo(rel, camada(rel), arvore, pais))
    return modulos


def importacoes(modulo: Modulo):
    """Todas as importações, inclusive tardias (dentro de funções) e dinâmicas com nome literal."""
    for no in ast.walk(modulo.arvore):
        if isinstance(no, ast.Import):
            for alias in no.names:
                yield Importacao(no.lineno, alias.name, 0, no)
        elif isinstance(no, ast.ImportFrom):
            base = no.module or ""
            if no.level == 0 and base.split(".")[0] == "src":
                for alias in no.names:
                    yield Importacao(no.lineno, base if alias.name == "*" else f"{base}.{alias.name}", 0, no)
            else:
                yield Importacao(no.lineno, base, no.level, no)
        elif isinstance(no, ast.Call) and _nome_chamado(no) in ("import_module", "__import__"):
            if no.args and isinstance(no.args[0], ast.Constant) and isinstance(no.args[0].value, str):
                nome = no.args[0].value
                nivel = len(nome) - len(nome.lstrip("."))
                yield Importacao(no.lineno, nome.lstrip(".") if nivel else nome, nivel, no)


def _nome_chamado(chamada: ast.Call) -> str | None:
    if isinstance(chamada.func, ast.Name):
        return chamada.func.id
    if isinstance(chamada.func, ast.Attribute):
        return chamada.func.attr
    return None


def _chamadas(modulo: Modulo):
    return (no for no in ast.walk(modulo.arvore) if isinstance(no, ast.Call))


def _dentro_de_funcao(modulo: Modulo, no: ast.AST) -> bool:
    atual = modulo.pais.get(no)
    while atual is not None:
        if isinstance(atual, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            return True
        atual = modulo.pais.get(atual)
    return False


# --------------------------------------------------------------------------------------------------
# Regras de docs/plano/05-marcos.md §5.4.9


def violacoes_wntr(modulos: list[Modulo]) -> list[str]:
    """Regra 1 (AGENTS.md §3, regra 4): wntr só em src/simulation/, na lista fechada do cap. 2 e com import tardio."""
    violacoes = []
    for modulo in modulos:
        for imp in importacoes(modulo):
            if imp.nivel or imp.topo != "wntr":
                continue
            if not modulo.rel.startswith("simulation/"):
                violacoes.append(f"{modulo.rel}:{imp.linha}: importa wntr fora de src/simulation/")
            elif modulo.rel not in WNTR_PERMITIDO:
                violacoes.append(
                    f"{modulo.rel}:{imp.linha}: importa wntr fora de {', '.join(sorted(WNTR_PERMITIDO))} (cap. 2 §2.3.1)"
                )
            elif not _dentro_de_funcao(modulo, imp.no):
                violacoes.append(f"{modulo.rel}:{imp.linha}: import de wntr no nível do módulo (exigido import tardio)")
    return violacoes


def violacoes_bibliotecas_de_interface(modulos: list[Modulo]) -> list[str]:
    """Regra 2 (AGENTS.md §3, regras 1 e 2): streamlit, pydeck e altair só em src/ui/."""
    return [
        f"{modulo.rel}:{imp.linha}: importa {imp.topo} fora de src/ui/"
        for modulo in modulos if modulo.camada != "ui"
        for imp in importacoes(modulo) if not imp.nivel and imp.topo in BIBLIOTECAS_DE_INTERFACE
    ]


def violacoes_domain(modulos: list[Modulo]) -> list[str]:
    """Regra 3: src/domain/ só importa a biblioteca padrão (e o próprio domain)."""
    violacoes = []
    for modulo in modulos:
        if modulo.camada != "domain":
            continue
        for imp in importacoes(modulo):
            if imp.terceira:
                violacoes.append(f"{modulo.rel}:{imp.linha}: domain importa {imp.topo}, que não é da biblioteca padrão")
            elif imp.interna and destino(imp.nome)[0] != "domain":
                violacoes.append(f"{modulo.rel}:{imp.linha}: domain importa {imp.nome}")
    return violacoes


def violacoes_ui(modulos: list[Modulo]) -> list[str]:
    """Regra 4: src/ui/ sem persistence, simulation, analysis, replay, adapters, assistant e driver de banco;
    só ui/state.py importa src.bootstrap."""
    violacoes = []
    for modulo in modulos:
        if modulo.camada != "ui":
            continue
        for imp in importacoes(modulo):
            if imp.nivel:
                continue
            if imp.topo in DRIVERS_DE_BANCO:
                violacoes.append(f"{modulo.rel}:{imp.linha}: a UI importa o driver de banco {imp.topo}")
            elif imp.interna:
                partes = imp.nome.split(".")
                topo = partes[1] if len(partes) > 1 else ""
                if topo in UI_INTERNOS_PROIBIDOS:
                    violacoes.append(f"{modulo.rel}:{imp.linha}: a UI importa {imp.nome}")
                elif topo == "bootstrap" and modulo.rel != "ui/state.py":
                    violacoes.append(f"{modulo.rel}:{imp.linha}: só ui/state.py importa src.bootstrap")
    return violacoes


def violacoes_assistente(modulos: list[Modulo]) -> list[str]:
    """Regra 5 (AGENTS.md §3, regra 6; DEC-011): src.assistant só é importado por src/bootstrap.py.

    Os módulos do próprio pacote src/assistant/ podem importar uns aos outros (mesma camada).
    """
    return [
        f"{modulo.rel}:{imp.linha}: importa {imp.nome} fora de src/bootstrap.py"
        for modulo in modulos if modulo.camada not in ("bootstrap", "assistant")
        for imp in importacoes(modulo) if imp.interna and destino(imp.nome)[0] == "assistant"
    ]


def violacoes_demo(modulos: list[Modulo]) -> list[str]:
    """DF-01 (DEC-054): src.demo só é importado por src/bootstrap.py — a UI e os demais consomem as interfaces de
    src/services/, nunca a implementação demo. Os módulos do próprio src/demo/ podem importar uns aos outros."""
    return [
        f"{modulo.rel}:{imp.linha}: importa {imp.nome} fora de src/bootstrap.py"
        for modulo in modulos if modulo.camada not in ("bootstrap", "demo")
        for imp in importacoes(modulo) if imp.interna and destino(imp.nome)[0] == "demo"
    ]


def _abre_para_escrita(chamada: ast.Call) -> str | None:
    nome = _nome_chamado(chamada)
    if nome in CHAMADAS_DE_ESCRITA:
        return f"chama {nome}()"
    if nome != "open":
        return None
    funcao = chamada.func
    # open(arquivo, modo), io.open/codecs.open/os.open(arquivo, modo); Path(...).open(modo)
    modulo_livre = isinstance(funcao, ast.Attribute) and isinstance(funcao.value, ast.Name) and funcao.value.id in (
        "io", "codecs", "os", "builtins",
    )
    indice = 1 if isinstance(funcao, ast.Name) or modulo_livre else 0
    modo = next((kw.value for kw in chamada.keywords if kw.arg in ("mode", "flags")), None)
    if modo is None and len(chamada.args) > indice:
        modo = chamada.args[indice]
    if modo is None:
        return None  # modo padrão "r"
    if isinstance(modo, ast.Constant) and isinstance(modo.value, str):
        return f"abre arquivo no modo {modo.value!r}" if MODOS_DE_ESCRITA & set(modo.value) else None
    return "abre arquivo com modo não literal (não é possível provar que é só leitura)"


def violacoes_escrita_em_adapters(modulos: list[Modulo]) -> list[str]:
    """Regra 6 (RNF-002): src/adapters/ não abre arquivo em modo de escrita."""
    violacoes = []
    for modulo in modulos:
        if modulo.camada != "adapters":
            continue
        for chamada in _chamadas(modulo):
            motivo = _abre_para_escrita(chamada)
            if motivo:
                violacoes.append(f"{modulo.rel}:{chamada.lineno}: adapter {motivo}")
    return violacoes


# --------------------------------------------------------------------------------------------------
# Matriz e regras complementares do cap. 2 §2.3.1 e verificações do §2.3.2


def violacoes_dependencias_internas(modulos: list[Modulo]) -> list[str]:
    """Matriz "Pode importar (interno)", restrições por submódulo e regras complementares de src.bootstrap."""
    violacoes = []
    for modulo in modulos:
        if modulo.camada is None:
            violacoes.append(f"{modulo.rel}:1: módulo fora das camadas da matriz do cap. 2 §2.3.1")
            continue
        permitidas = DEPENDENCIAS_PERMITIDAS[modulo.camada]
        for imp in importacoes(modulo):
            if not imp.interna:
                continue
            camada_destino, submodulo = destino(imp.nome)
            if camada_destino is None:
                violacoes.append(f"{modulo.rel}:{imp.linha}: importa {imp.nome}, fora das camadas da matriz")
                continue
            if camada_destino == "bootstrap" and modulo.rel not in BOOTSTRAP_PERMITIDO and modulo.camada != "bootstrap":
                violacoes.append(f"{modulo.rel}:{imp.linha}: src.bootstrap só é importado por {', '.join(sorted(BOOTSTRAP_PERMITIDO))}")
                continue
            if camada_destino == modulo.camada or permitidas is None:
                continue
            if camada_destino not in permitidas:
                violacoes.append(f"{modulo.rel}:{imp.linha}: {modulo.camada} não pode importar {imp.nome} ({camada_destino})")
                continue
            sub_permitidos = SUBMODULOS_PERMITIDOS.get((modulo.camada, camada_destino))
            if sub_permitidos is not None and submodulo not in sub_permitidos:
                violacoes.append(
                    f"{modulo.rel}:{imp.linha}: {modulo.camada} só importa {camada_destino} por "
                    f"{', '.join(sorted(sub_permitidos))}; importou {imp.nome}"
                )
                continue
            importadores = IMPORTADORES_PERMITIDOS.get((modulo.camada, camada_destino))
            if importadores is not None and modulo.rel not in importadores:
                violacoes.append(f"{modulo.rel}:{imp.linha}: só {', '.join(sorted(importadores))} importa {camada_destino}")
    return violacoes


def violacoes_terceiros(modulos: list[Modulo]) -> list[str]:
    """Matriz "Terceiros permitidos" (lista fechada) e "Proibido" (protótipo), mais terceiros restritos a arquivos."""
    violacoes = []
    for modulo in modulos:
        if modulo.camada is None:
            continue  # acusado em violacoes_dependencias_internas
        permitidos = TERCEIROS_PERMITIDOS[modulo.camada]
        proibidos = EXTERNAS_PROIBIDAS.get(modulo.camada, frozenset())
        for imp in importacoes(modulo):
            if not imp.terceira:
                continue
            if imp.topo in proibidos:
                violacoes.append(f"{modulo.rel}:{imp.linha}: {modulo.camada} importa {imp.topo} (proibido)")
            elif permitidos is not None and imp.topo not in permitidos:
                violacoes.append(f"{modulo.rel}:{imp.linha}: {modulo.camada} importa {imp.topo}, fora dos terceiros permitidos")
            elif imp.topo in TERCEIRO_RESTRITO_A_ARQUIVO and modulo.rel not in TERCEIRO_RESTRITO_A_ARQUIVO[imp.topo]:
                arquivos = ", ".join(sorted(TERCEIRO_RESTRITO_A_ARQUIVO[imp.topo]))
                violacoes.append(f"{modulo.rel}:{imp.linha}: {imp.topo} só pode ser importado em {arquivos}")
    return violacoes


def violacoes_imports_relativos(modulos: list[Modulo]) -> list[str]:
    """Regra complementar: não há imports relativos."""
    return [
        f"{modulo.rel}:{imp.linha}: import relativo ({'.' * imp.nivel}{imp.nome})"
        for modulo in modulos for imp in importacoes(modulo) if imp.nivel
    ]


def violacoes_init_py(raiz: Path) -> list[str]:
    """Pacote namespace (PEP 420): nenhum __init__.py em src/ (DEC-024)."""
    return [f"{caminho.relative_to(raiz).as_posix()}:1: __init__.py proibido" for caminho in sorted(raiz.rglob("__init__.py"))]


def violacoes_pontos_de_entrada(modulos: list[Modulo]) -> list[str]:
    """AGENTS.md §3, regra 8: só tasks/worker.py e tasks/scheduler.py têm `if __name__ == "__main__"`."""
    violacoes = []
    for modulo in modulos:
        if modulo.rel in MAIN_PERMITIDO:
            continue
        for no in ast.walk(modulo.arvore):
            if not isinstance(no, ast.Compare):
                continue
            operandos = [no.left, *no.comparators]
            tem_nome = any(isinstance(op, ast.Name) and op.id == "__name__" for op in operandos)
            tem_main = any(isinstance(op, ast.Constant) and op.value == "__main__" for op in operandos)
            if tem_nome and tem_main:
                violacoes.append(f"{modulo.rel}:{no.lineno}: ponto de entrada fora de {', '.join(sorted(MAIN_PERMITIDO))}")
    return violacoes


def violacoes_leitura_em_analysis(modulos: list[Modulo]) -> list[str]:
    """AGENTS.md §3, regra 3 (cap. 2 §2.3.2): src/analysis/ sem leitura de arquivos."""
    return [
        f"{modulo.rel}:{chamada.lineno}: analysis chama {_nome_chamado(chamada)}() (leitura de arquivo)"
        for modulo in modulos if modulo.camada == "analysis"
        for chamada in _chamadas(modulo) if _nome_chamado(chamada) in CHAMADAS_DE_LEITURA
    ]


def violacoes_artefatos_de_agentes(modulos: list[Modulo]) -> list[str]:
    """AGENTS.md §3, regra 9: nenhum literal em src/ referencia AGENTS.md, CLAUDE.md, agents/ ou .github/."""
    violacoes = []
    for modulo in modulos:
        for no in ast.walk(modulo.arvore):
            if isinstance(no, ast.Constant) and isinstance(no.value, str):
                texto = no.value.lower()
                achados = [artefato for artefato in ARTEFATOS_DE_AGENTES if artefato in texto]
                if achados:
                    violacoes.append(f"{modulo.rel}:{no.lineno}: literal referencia {', '.join(achados)}")
    return violacoes


VERIFICADORES = {
    "regra1_wntr": violacoes_wntr,
    "regra2_interface": violacoes_bibliotecas_de_interface,
    "regra3_domain": violacoes_domain,
    "regra4_ui": violacoes_ui,
    "regra5_assistente": violacoes_assistente,
    "regra_demo": violacoes_demo,
    "regra6_escrita_adapters": violacoes_escrita_em_adapters,
    "matriz_dependencias_internas": violacoes_dependencias_internas,
    "matriz_terceiros": violacoes_terceiros,
    "imports_relativos": violacoes_imports_relativos,
    "pontos_de_entrada": violacoes_pontos_de_entrada,
    "leitura_em_analysis": violacoes_leitura_em_analysis,
    "artefatos_de_agentes": violacoes_artefatos_de_agentes,
}


def todas_as_violacoes(raiz: Path) -> dict[str, list[str]]:
    modulos = carregar_modulos(raiz)
    resultado = {nome: verificador(modulos) for nome, verificador in VERIFICADORES.items()}
    resultado["init_py"] = violacoes_init_py(raiz)
    return resultado


# --------------------------------------------------------------------------------------------------
# Testes no implement/src real


class ArquiteturaSrcRealTests(unittest.TestCase):
    """As regras valem para o código real de implement/src (verde)."""

    @classmethod
    def setUpClass(cls):
        cls.modulos = carregar_modulos(SRC)

    def assertSemViolacoes(self, violacoes):
        self.assertEqual(violacoes, [], "violações de arquitetura:\n" + "\n".join(violacoes))

    def test_varredura_src_real_encontra_os_modulos_existentes(self):
        rels = {modulo.rel for modulo in self.modulos}
        self.assertTrue(
            {"config.py", "domain/models.py", "persistence/data_store.py", "replay/clock.py", "simulation/preparation.py"}
            <= rels, rels,
        )
        self.assertEqual({modulo.rel for modulo in self.modulos if modulo.camada is None}, set())

    @rastreia("AGENTS-3.4", "T00-12")
    def test_wntr_src_real_so_em_simulation_com_import_tardio(self):
        self.assertSemViolacoes(violacoes_wntr(self.modulos))

    @rastreia("AGENTS-3.1", "AGENTS-3.2", "T00-12")
    def test_bibliotecas_de_interface_src_real_so_em_ui(self):
        self.assertSemViolacoes(violacoes_bibliotecas_de_interface(self.modulos))

    @rastreia("AGENTS-3.3", "T00-12")
    def test_domain_src_real_so_biblioteca_padrao(self):
        self.assertSemViolacoes(violacoes_domain(self.modulos))

    @rastreia("AGENTS-3.1", "T00-12")
    def test_ui_src_real_sem_camadas_proibidas_nem_driver(self):
        self.assertSemViolacoes(violacoes_ui(self.modulos))

    @rastreia("AGENTS-3.6", "RNF-004", "T00-12")
    def test_assistente_src_real_so_importado_pelo_bootstrap(self):
        self.assertSemViolacoes(violacoes_assistente(self.modulos))

    @rastreia("AGENTS-3.1", "AGENTS-3.8", "T00-12")
    def test_demo_src_real_so_importado_pelo_bootstrap(self):
        """DF-01: o perfil demo é escolhido só na raiz de composição; a UI depende das interfaces, não da demo."""
        self.assertSemViolacoes(violacoes_demo(self.modulos))

    def test_demo_src_real_adaptador_so_das_interfaces(self):
        """DF-01: src/demo importa só domain, services, replay, config, observabilidade e simulation.topologia_inp,
        sem terceiros (a matriz completa é conferida em test_dependencias_internas_src_real_conforme_matriz)."""
        demo = [modulo for modulo in self.modulos if modulo.camada == "demo"]
        self.assertTrue({"demo/catalogo.py", "demo/dados.py", "demo/relogio.py", "demo/servicos.py", "demo/perfil.py"}
                        <= {modulo.rel for modulo in demo})
        destinos = {destino(imp.nome)[0] for modulo in demo for imp in importacoes(modulo) if imp.interna}
        self.assertLessEqual(destinos, {"demo", *DEPENDENCIAS_PERMITIDAS["demo"]})
        self.assertEqual([imp.nome for modulo in demo for imp in importacoes(modulo) if imp.terceira], [])

    @rastreia("RNF-002", "T00-12")
    def test_adapters_src_real_sem_escrita_em_arquivo(self):
        self.assertSemViolacoes(violacoes_escrita_em_adapters(self.modulos))

    @rastreia("AGENTS-3.1", "AGENTS-3.2", "AGENTS-3.3", "AGENTS-3.6", "T00-12")
    def test_dependencias_internas_src_real_conforme_matriz(self):
        self.assertSemViolacoes(violacoes_dependencias_internas(self.modulos))

    @rastreia("AGENTS-3.4", "T00-12")
    def test_bibliotecas_externas_src_real_conforme_matriz(self):
        self.assertSemViolacoes(violacoes_terceiros(self.modulos))

    def test_imports_src_real_sem_import_relativo(self):
        self.assertSemViolacoes(violacoes_imports_relativos(self.modulos))

    def test_pacote_src_real_namespace_sem_init_py(self):
        self.assertSemViolacoes(violacoes_init_py(SRC))

    @rastreia("AGENTS-3.8", "T00-12")
    def test_pontos_de_entrada_src_real_unicos(self):
        self.assertSemViolacoes(violacoes_pontos_de_entrada(self.modulos))

    @rastreia("AGENTS-3.3", "T00-12")
    def test_analysis_src_real_sem_leitura_de_arquivos(self):
        self.assertSemViolacoes(violacoes_leitura_em_analysis(self.modulos))

    @rastreia("AGENTS-3.9", "T00-12")
    def test_src_real_nao_referencia_artefatos_de_agentes(self):
        self.assertSemViolacoes(violacoes_artefatos_de_agentes(self.modulos))

    def test_config_src_real_so_biblioteca_padrao(self):
        """src/config.py: só biblioteca padrão e nenhum import interno (cap. 2 §2.3.1; T00-17)."""
        config = next(modulo for modulo in self.modulos if modulo.rel == "config.py")
        externos = [imp.nome for imp in importacoes(config) if imp.nivel or imp.topo not in BIBLIOTECA_PADRAO]
        self.assertEqual(externos, [])

    def test_guarda_sem_dependencia_nova_so_biblioteca_padrao(self):
        """O próprio teste de arquitetura só usa a biblioteca padrão e o tests/apoio.py."""
        arvore = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        nomes = {alias.name.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.Import) for alias in no.names}
        nomes |= {no.module.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.ImportFrom) and no.module}
        self.assertEqual(nomes - BIBLIOTECA_PADRAO, {"apoio"})


# --------------------------------------------------------------------------------------------------
# Amostra negativa sintética: cada regra precisa acusar o que foi plantado


AMOSTRA_NEGATIVA = {
    # regra 1: wntr fora de simulation/ (import tardio na UI), fora da lista fechada e no nível do módulo
    "ui/mapa.py": "import streamlit as st\n\ndef desenhar():\n    import wntr\n",
    "simulation/outro.py": "def rodar():\n    import wntr\n",
    "simulation/wntr_adapter.py": "import wntr\n",
    # regra 2: streamlit fora de ui/
    "services/painel.py": "import streamlit\n",
    # regra 3: domain com terceiro e com outra camada
    "domain/modelo_ruim.py": "import numpy as np\nfrom src.services.consulta import Dto\n",
    # regra 4: UI com persistence, driver de banco, replay e bootstrap fora de state.py
    "ui/painel.py": (
        "from src.persistence.postgres.engine import criar_engine\nimport psycopg\n"
        "from src.replay.clock import ReplayClock\nfrom src.bootstrap import montar_contexto\n"
    ),
    # regra 5: assistente importado fora do bootstrap
    "services/assistente_uso.py": "from src.assistant.service import AssistantService\n",
    # regra 6: adapter abrindo arquivo para escrita
    "adapters/gravador.py": (
        "from pathlib import Path\n\ndef salvar(caminho, modo):\n"
        "    with open(caminho, 'w', encoding='utf-8') as arquivo:\n        arquivo.write('x')\n"
        "    Path(caminho).write_text('x')\n"
        "    with Path(caminho).open(mode='a'):\n        pass\n"
        "    with open(caminho, modo):\n        pass\n"
    ),
    # matriz: serviços fora das portas, da interface de simulação e da integração; tarefas; camada desconhecida
    "services/consulta.py": (
        "from src.persistence.memory import RepositoriosMemoria\n"
        "from src.simulation.wntr_adapter import WNTRSimulationAdapter\n"
        "from src.adapters.gis_adapter import GISAdapter\nfrom src.ui.components import cards\n"
    ),
    "tasks/fila.py": "import apscheduler\nfrom src.bootstrap import montar_contexto\nfrom src.ui import state\n",
    "extra/solto.py": "import json\n",
    "config.py": "import numpy\nfrom src.domain.models import Trecho\n",
    # analysis lendo arquivo
    "analysis/leitor.py": "import pandas as pd\n\ndef ler(caminho):\n    return pd.read_csv(caminho)\n",
    # import relativo, ponto de entrada indevido, literal de artefato de agentes, __init__.py
    "services/relativo.py": "from . import consulta\nfrom .painel import algo\n",
    "replay/principal.py": "if __name__ == '__main__':\n    pass\n",
    "assistant/leitor.py": "CAMINHO = 'AGENTS.md'\nPASTA = 'agents/README.md'\n",
    "domain/__init__.py": "",
    # DF-01: demo fora do papel de adaptador das interfaces; demo importada fora do bootstrap
    "demo/ruim.py": (
        "from src.persistence.memory import RepositoriosMemoria\nfrom src.ui import state\nimport streamlit\n"
        "from src.simulation.wntr_adapter import WNTRSimulationAdapter\n"
    ),
    "services/usa_demo.py": "from src.demo.perfil import criar_perfil_demo\n",
    "ui/usa_demo.py": "from src.demo.servicos import ConsultaRedeDemo\n",
}
AMOSTRA_CORRETA = {
    "simulation/preparation.py": "import json\n\ndef preparar():\n    import numpy as np\n    import wntr\n",
    "services/integration_service.py": (
        "from src.adapters.base_adapter import BaseAdapter\nfrom src.persistence.ports import Repositorios\n"
        "from src.simulation.adapter_interface import SimulationAdapter\nfrom src.domain.models import Trecho\n"
        "import pandas as pd\n"
    ),
    "ui/state.py": (
        "import streamlit as st\nfrom src.bootstrap import montar_contexto\nfrom src.services.consulta import Dto\n"
        "from src.domain.models import Trecho\nfrom src.config import carregar_configuracao\nfrom src.ui.components import cards\n"
    ),
    "bootstrap.py": (
        "from src.assistant.service import AssistantService\nfrom src.persistence.memory import RepositoriosMemoria\n"
        "def montar_contexto():\n    from src.simulation.wntr_adapter import WNTRSimulationAdapter\n"
        "    from src.demo.perfil import criar_perfil_demo\n"
    ),
    "tasks/worker.py": "from src.bootstrap import montar_contexto\nfrom src.persistence.ports import Repositorios\n"
                       "if __name__ == '__main__':\n    pass\n",
    "tasks/scheduler.py": "from apscheduler.schedulers.blocking import BlockingScheduler\n",
    "adapters/gis_adapter.py": (
        "import json\nfrom pathlib import Path\nfrom src.domain.models import Trecho\n\ndef carregar(caminho):\n"
        "    with open(caminho, encoding='utf-8') as arquivo:\n        dados = json.load(arquivo)\n"
        "    with open(caminho, 'rb'):\n        pass\n"
        "    return Path(caminho).read_text(encoding='utf-8'), dados\n"
    ),
    "persistence/postgres/engine.py": (
        "import sqlalchemy\nfrom src.config import carregar_configuracao\nfrom src.persistence.ports import Repositorios\n"
        "from src.persistence.data_store import DataStore\n"
    ),
    "persistence/data_store.py": "from copy import deepcopy\nfrom src.domain.models import Trecho\n",
    "assistant/service.py": "from src.assistant.llm_client import OllamaClient\nfrom src.services.consulta import Dto\n",
    "domain/ids.py": "import re\n",
    "domain/models.py": "from dataclasses import dataclass\nfrom src.domain.ids import IdCanonico\n",
    "analysis/grafo.py": "import networkx as nx\nfrom src.domain.models import Trecho\n",
    "demo/servicos.py": (
        "import random\nfrom src.services.network_query import NetworkQueryService\n"
        "from src.services.proveniencia import Proveniencia\nfrom src.replay.preparacao import carregar_preparacao\n"
        "from src.simulation.topologia_inp import ler_topologia_inp\nfrom src.config import Regras\n"
        "from src.demo.dados import DadosDemo\nfrom src.observabilidade import configurar_logs\n"
    ),
}
VIOLACOES_ESPERADAS = {
    "regra1_wntr": {"ui/mapa.py:4", "simulation/outro.py:2", "simulation/wntr_adapter.py:1"},
    "regra2_interface": {"services/painel.py:1", "demo/ruim.py:3"},
    "regra3_domain": {"domain/modelo_ruim.py:1", "domain/modelo_ruim.py:2"},
    "regra4_ui": {"ui/painel.py:1", "ui/painel.py:2", "ui/painel.py:3", "ui/painel.py:4", "ui/usa_demo.py:1"},
    "regra5_assistente": {"services/assistente_uso.py:1"},
    "regra_demo": {"services/usa_demo.py:1", "ui/usa_demo.py:1"},
    "regra6_escrita_adapters": {"adapters/gravador.py:4", "adapters/gravador.py:6", "adapters/gravador.py:7",
                                "adapters/gravador.py:9"},
    "matriz_dependencias_internas": {
        "services/consulta.py:1", "services/consulta.py:2", "services/consulta.py:3", "services/consulta.py:4",
        "tasks/fila.py:2", "tasks/fila.py:3", "extra/solto.py:1", "config.py:2", "domain/modelo_ruim.py:2",
        "ui/painel.py:1", "ui/painel.py:3", "ui/painel.py:4", "services/assistente_uso.py:1",
        "demo/ruim.py:1", "demo/ruim.py:2", "demo/ruim.py:4", "services/usa_demo.py:1", "ui/usa_demo.py:1",
    },
    "matriz_terceiros": {
        "ui/mapa.py:4", "simulation/outro.py:2", "services/painel.py:1", "domain/modelo_ruim.py:1",
        "ui/painel.py:2", "tasks/fila.py:1", "config.py:1", "demo/ruim.py:3",
    },
    "imports_relativos": {"services/relativo.py:1", "services/relativo.py:2"},
    "pontos_de_entrada": {"replay/principal.py:1"},
    "leitura_em_analysis": {"analysis/leitor.py:4"},
    "artefatos_de_agentes": {"assistant/leitor.py:1", "assistant/leitor.py:2"},
    "init_py": {"domain/__init__.py:1"},
}


class ArquiteturaAmostraNegativaTests(unittest.TestCase):
    """Cada regra falha na amostra negativa (diretório temporário) e não acusa os arquivos corretos."""

    @classmethod
    def setUpClass(cls):
        cls.raiz = Path(tempfile.mkdtemp(prefix="aquagraph-arquitetura-")) / "src"
        for rel, texto in {**AMOSTRA_NEGATIVA, **AMOSTRA_CORRETA}.items():
            caminho = cls.raiz / rel
            caminho.parent.mkdir(parents=True, exist_ok=True)
            caminho.write_text(textwrap.dedent(texto), encoding="utf-8")
        cls.violacoes = todas_as_violacoes(cls.raiz)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.raiz.parent, ignore_errors=True)

    def test_amostra_negativa_cada_regra_acusa_exatamente_as_violacoes_plantadas(self):
        self.assertEqual(set(self.violacoes), set(VIOLACOES_ESPERADAS))
        for regra, esperadas in VIOLACOES_ESPERADAS.items():
            with self.subTest(regra=regra):
                encontradas = {":".join(violacao.split(":")[:2]) for violacao in self.violacoes[regra]}
                self.assertEqual(encontradas, esperadas, "\n".join(self.violacoes[regra]))

    def test_amostra_negativa_toda_regra_falha(self):
        for regra, violacoes in self.violacoes.items():
            with self.subTest(regra=regra):
                self.assertGreater(len(violacoes), 0)

    def test_amostra_correta_nenhuma_regra_acusa(self):
        corretos = set(AMOSTRA_CORRETA)
        for regra, violacoes in self.violacoes.items():
            with self.subTest(regra=regra):
                acusados = {violacao.split(":")[0] for violacao in violacoes} & corretos
                self.assertEqual(acusados, set(), "\n".join(violacoes))

    def test_amostra_negativa_mensagens_explicam_o_motivo(self):
        self.assertIn("simulation/wntr_adapter.py:1: import de wntr no nível do módulo (exigido import tardio)",
                      self.violacoes["regra1_wntr"])
        self.assertIn("ui/painel.py:2: a UI importa o driver de banco psycopg", self.violacoes["regra4_ui"])
        self.assertIn("adapters/gravador.py:4: adapter abre arquivo no modo 'w'", self.violacoes["regra6_escrita_adapters"])
        self.assertTrue(any(v.startswith("extra/solto.py:1: módulo fora das camadas")
                            for v in self.violacoes["matriz_dependencias_internas"]))


# --------------------------------------------------------------------------------------------------
# Decorador de rastreio (tests/apoio.py)


class RastreiaTests(unittest.TestCase):
    def test_rastreia_alvo_e_tarefa_validos_anota_a_mesma_funcao(self):
        def teste():
            return "executado"

        decorado = rastreia("CA-007", "T04-06")(teste)
        self.assertIs(decorado, teste)
        self.assertEqual(decorado(), "executado")
        self.assertEqual(decorado.rastreio, Rastreio(alvos=("CA-007",), tarefas=("T04-06",)))

    def test_rastreia_varios_alvos_e_empilhado_acumula_sem_repetir(self):
        @rastreia("RNF-002", "TOP-06.d")
        @rastreia("AGENTS-3.1", "AGENTS-3.9", "T00-12", "AGENTS-3.1")
        def teste():
            pass

        self.assertEqual(teste.rastreio.alvos, ("AGENTS-3.1", "AGENTS-3.9", "RNF-002"))
        self.assertEqual(teste.rastreio.tarefas, ("T00-12", "TOP-06.d"))

    def test_rastreia_identificador_invalido_rejeita(self):
        for invalido in ("CA-7", "ca-007", "AGENTS-4.1", "AGENTS-3.10", "RF-001", "TASK-012", "T00-12x", ""):
            with self.subTest(invalido=invalido), self.assertRaises(ValueError):
                rastreia("CA-001", invalido)
        with self.assertRaises(TypeError):
            rastreia("CA-001", 7)

    def test_rastreia_sem_alvo_rejeita(self):
        with self.assertRaises(ValueError):
            rastreia("T00-12")
        with self.assertRaises(ValueError):
            rastreia()

    def test_rastreia_formatos_aceitos_pelo_plano(self):
        for alvo in ("CA-001", "CA-054", "RNF-014", "AGENTS-3.1", "AGENTS-3.9"):
            self.assertRegex(alvo, PADRAO_ALVO)
        for tarefa in ("T00-12", "T10-07", "TNET3-08", "TOP-06.d", "TCV-02.b", "TMOCK-02", "TUI-08", "TVAL-03"):
            self.assertIsNotNone(PADRAO_TAREFA.fullmatch(tarefa), tarefa)

    def test_testes_de_arquitetura_rastreados_tem_alvos_agents_ou_rnf(self):
        anotados = {
            nome: metodo.rastreio for nome, metodo in vars(ArquiteturaSrcRealTests).items()
            if nome.startswith("test_") and hasattr(metodo, "rastreio")
        }
        self.assertGreaterEqual(len(anotados), 10)
        for nome, rastreio in anotados.items():
            with self.subTest(teste=nome):
                self.assertIn("T00-12", rastreio.tarefas)
                self.assertTrue(all(alvo.startswith(("AGENTS-3.", "RNF-")) for alvo in rastreio.alvos))


if __name__ == "__main__":
    unittest.main()
