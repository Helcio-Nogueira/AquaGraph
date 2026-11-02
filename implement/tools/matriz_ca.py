"""Matriz CA → testes → resultado e relatório de aceite por marco (RNF-005; T00-14).

Lê por `ast` (sem importar) as anotações `@rastreia(...)` dos `test*.py` de `implement/tests/`
(cap. 2 §2.8.3; `docs/testing.md` §7), executa num processo filho só os testes anotados e monta a
matriz alvo → testes → resultado. Alvos aceitos: `CA-NNN`, `RNF-NNN` e `AGENTS-3.x`; o catálogo de
alvos existentes vem dos documentos canônicos: `docs/validacao.md` (CA), `docs/requirements.md`
(RNF) e `AGENTS.md` §3 (regras 1–9). Os CAs de saída de cada marco vêm de `config/marcos.toml`
(espelho da tabela 5.5.1 de `docs/plano/05-marcos.md`).

Saída:
- sem `--marco`: relatório informativo em `reports/matriz-ca.md` (ou `--saida`); sai com 0;
- com `--marco Mx`: relatório de aceite em `reports/aceite/Mx.md` (ou `--saida`); sai com 1 só
  quando um CA de saída do Mx não tem teste aprovado (sem teste, falha, erro ou não executado) ou
  tem teste pulado, ou quando há alvo de `@rastreia` inválido; os demais CAs aparecem como
  "sem teste" ou "fora do marco" sem afetar a saída;
- em qualquer modo: CA sem teste aparece como "sem teste", testes pulados são listados com o
  motivo e alvo inexistente (ex.: `CA-999`) aparece como "alvo inválido";
- erro de uso ou de leitura (marco inexistente, `marcos.toml` inválido, documento ausente): saída 2.

Teste pulado nunca conta como aprovado. Só os testes anotados são executados aqui; a suíte completa
continua sendo `-B -m unittest discover -s tests -v`.

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\matriz_ca.py
    <venv>\\Scripts\\python.exe -B tools\\matriz_ca.py --marco M0
    <venv>\\Scripts\\python.exe -B tools\\matriz_ca.py --marco Mx --saida reports\\aceite\\Mx.md
"""

import argparse
import ast
from dataclasses import dataclass
import datetime
import inspect
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tomllib
import traceback
import unittest


IMPLEMENT = Path(__file__).resolve().parents[1]
REPOSITORIO = IMPLEMENT.parent
TESTES = IMPLEMENT / "tests"
MARCOS = IMPLEMENT / "config" / "marcos.toml"
SAIDA_INFORMATIVA = IMPLEMENT / "reports" / "matriz-ca.md"
PASTA_ACEITE = IMPLEMENT / "reports" / "aceite"

# Mesmos padrões de tests/apoio.py (o test_matriz_ca confere que não divergem).
PADRAO_ALVO = re.compile(r"(?:CA-\d{3}|RNF-\d{3}|AGENTS-3\.[1-9])")
PADRAO_TAREFA = re.compile(r"(?:T\d{2}|TNET3|TOP|TCV|TMOCK|TUI|TVAL)-\d{2}(?:\.[a-z])?")
PADRAO_CA = re.compile(r"CA-\d{3}")
PADRAO_MARCO = re.compile(r"M\d{1,2}")

DOC_CA = Path("docs") / "validacao.md"
DOC_RNF = Path("docs") / "requirements.md"
DOC_AGENTS = Path("AGENTS.md")

# Proteção contra recursão: o processo filho executa testes que podem chamar esta ferramenta.
VARIAVEL_PROFUNDIDADE = "AQUAGRAPH_MATRIZ_CA_PROFUNDIDADE"
PROFUNDIDADE_MAXIMA = 3
TEMPO_LIMITE_S = 3600

# Estados de um teste executado, do mais leve ao mais grave (o mais grave prevalece).
GRAVIDADE = {
    "passou": 0,
    "pulado": 1,
    "falha esperada": 2,
    "não executado": 3,
    "sucesso inesperado": 4,
    "falhou": 5,
    "erro": 6,
}
APROVADO = "passou"
PULADO = "pulado"
SEM_TESTE = "sem teste"
REPROVADO = "falhou"
CAMPOS_MARCO = {
    "objetivo", "passos", "texto_5_5_1", "cas_saida", "qualificadores", "documentais",
    "inclui_saidas_de", "nota",
}


class ErroMatriz(Exception):
    """Erro de leitura ou de uso (saída 2)."""


# ---------------------------------------------------------------------------------------------
# Catálogo de alvos (documentos canônicos)
# ---------------------------------------------------------------------------------------------

def _ler_documento(raiz, relativo):
    caminho = Path(raiz) / relativo
    if not caminho.is_file():
        raise ErroMatriz(f"documento do catálogo de alvos ausente: {caminho}")
    return caminho.read_text(encoding="utf-8").splitlines()


def _encurtar(texto, limite=90):
    texto = " ".join(texto.replace("**", "").split())
    return texto if len(texto) <= limite else texto[: limite - 1].rstrip() + "…"


def ler_catalogo(raiz_repositorio=REPOSITORIO):
    """Alvos existentes → título curto, lidos de `docs/validacao.md`, `docs/requirements.md` e `AGENTS.md` §3."""
    catalogo = {}
    titulo_ca = re.compile(r"^#{2,4}\s+(CA-\d{3}):\s*(.+?)\s*$")
    item_ca = re.compile(r"^-\s+\*\*(CA-\d{3}):\*\*\s*(.+?)\s*$")
    for linha in _ler_documento(raiz_repositorio, DOC_CA):
        casamento = titulo_ca.match(linha) or item_ca.match(linha)
        if casamento:
            catalogo.setdefault(casamento.group(1), _encurtar(casamento.group(2)))
    linha_rnf = re.compile(r"^\|\s*\*\*(RNF-\d{3})\*\*\s*\|\s*([^|]+?)\s*\|")
    for linha in _ler_documento(raiz_repositorio, DOC_RNF):
        casamento = linha_rnf.match(linha)
        if casamento:
            catalogo.setdefault(casamento.group(1), _encurtar(casamento.group(2)))
    dentro_da_secao_3 = False
    regra = re.compile(r"^([1-9])\.\s+\*\*([^*]+?)\*\*")
    for linha in _ler_documento(raiz_repositorio, DOC_AGENTS):
        if linha.startswith("## "):
            dentro_da_secao_3 = linha.startswith("## 3.")
            continue
        casamento = regra.match(linha) if dentro_da_secao_3 else None
        if casamento:
            catalogo.setdefault(f"AGENTS-3.{casamento.group(1)}", _encurtar(casamento.group(2).rstrip(":")))
    for prefixo in ("CA-", "RNF-", "AGENTS-3."):
        if not any(alvo.startswith(prefixo) for alvo in catalogo):
            raise ErroMatriz(f"nenhum alvo {prefixo}… encontrado nos documentos do catálogo em {raiz_repositorio}")
    return dict(sorted(catalogo.items(), key=lambda item: chave_alvo(item[0])))


def chave_alvo(alvo):
    """Ordem do relatório: CA, depois RNF, depois AGENTS-3.x, cada grupo pelo número."""
    ordem = {"CA": 0, "RNF": 1, "AGENTS": 2}
    prefixo, _, numero = alvo.partition("-")
    return (ordem.get(prefixo, 3), float(numero) if re.fullmatch(r"\d+(?:\.\d+)?", numero) else 0.0, alvo)


# ---------------------------------------------------------------------------------------------
# Marcos (config/marcos.toml)
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Marco:
    id: str
    objetivo: str
    passos: int
    texto_5_5_1: str
    cas_saida: tuple
    qualificadores: dict
    documentais: tuple
    inclui_saidas_de: tuple
    nota: str


def _lista_de_cas(valor, campo, marco, catalogo):
    if not isinstance(valor, list) or not all(isinstance(item, str) for item in valor):
        raise ErroMatriz(f"[marcos.{marco}] {campo} deve ser uma lista de textos")
    for item in valor:
        if not PADRAO_CA.fullmatch(item):
            raise ErroMatriz(f"[marcos.{marco}] {campo}: {item!r} não é um CA-NNN")
        if catalogo is not None and item not in catalogo:
            raise ErroMatriz(f"[marcos.{marco}] {campo}: {item} não existe em {DOC_CA.as_posix()}")
    if len(set(valor)) != len(valor):
        raise ErroMatriz(f"[marcos.{marco}] {campo} tem CA repetido")
    return tuple(valor)


def ler_marcos(caminho=MARCOS, catalogo=None):
    """Lê e valida `marcos.toml`; com `catalogo`, todo CA citado precisa existir nele."""
    caminho = Path(caminho)
    if not caminho.is_file():
        raise ErroMatriz(f"arquivo de marcos ausente: {caminho}")
    try:
        dados = tomllib.loads(caminho.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as erro:
        raise ErroMatriz(f"{caminho}: TOML inválido ({erro})") from erro
    tabela = dados.get("marcos")
    if not isinstance(tabela, dict) or not tabela:
        raise ErroMatriz(f"{caminho}: falta a tabela [marcos.Mx]")
    marcos = {}
    for marco_id, campos in tabela.items():
        if not PADRAO_MARCO.fullmatch(marco_id) or not isinstance(campos, dict):
            raise ErroMatriz(f"{caminho}: marco inválido {marco_id!r} (esperado M0…M99)")
        desconhecidos = set(campos) - CAMPOS_MARCO
        if desconhecidos:
            raise ErroMatriz(f"[marcos.{marco_id}] campo desconhecido: {', '.join(sorted(desconhecidos))}")
        for obrigatorio in ("objetivo", "passos", "texto_5_5_1", "cas_saida"):
            if obrigatorio not in campos:
                raise ErroMatriz(f"[marcos.{marco_id}] falta o campo {obrigatorio}")
        if not isinstance(campos["passos"], int) or isinstance(campos["passos"], bool) or campos["passos"] < 1:
            raise ErroMatriz(f"[marcos.{marco_id}] passos deve ser inteiro positivo")
        for texto in ("objetivo", "texto_5_5_1", "nota"):
            if not isinstance(campos.get(texto, ""), str):
                raise ErroMatriz(f"[marcos.{marco_id}] {texto} deve ser texto")
        cas_saida = _lista_de_cas(campos["cas_saida"], "cas_saida", marco_id, catalogo)
        documentais = _lista_de_cas(campos.get("documentais", []), "documentais", marco_id, catalogo)
        if set(cas_saida) & set(documentais):
            raise ErroMatriz(f"[marcos.{marco_id}] CA ao mesmo tempo em cas_saida e documentais")
        qualificadores = campos.get("qualificadores", {})
        if not isinstance(qualificadores, dict) or not all(isinstance(v, str) for v in qualificadores.values()):
            raise ErroMatriz(f"[marcos.{marco_id}] qualificadores deve ser uma tabela CA → texto")
        sobrando = set(qualificadores) - set(cas_saida) - set(documentais)
        if sobrando:
            raise ErroMatriz(f"[marcos.{marco_id}] qualificador de CA fora do marco: {', '.join(sorted(sobrando))}")
        inclui = campos.get("inclui_saidas_de", [])
        if not isinstance(inclui, list) or not all(isinstance(item, str) for item in inclui):
            raise ErroMatriz(f"[marcos.{marco_id}] inclui_saidas_de deve ser uma lista de marcos")
        marcos[marco_id] = Marco(
            id=marco_id,
            objetivo=campos["objetivo"],
            passos=campos["passos"],
            texto_5_5_1=campos["texto_5_5_1"],
            cas_saida=cas_saida,
            qualificadores=dict(qualificadores),
            documentais=documentais,
            inclui_saidas_de=tuple(inclui),
            nota=campos.get("nota", ""),
        )
    for marco in marcos.values():
        for incluido in marco.inclui_saidas_de:
            if incluido == marco.id or incluido not in marcos:
                raise ErroMatriz(f"[marcos.{marco.id}] inclui_saidas_de cita marco inválido: {incluido}")
            if marcos[incluido].inclui_saidas_de:
                raise ErroMatriz(f"[marcos.{marco.id}] inclui {incluido}, que também inclui outros marcos")
    return dict(sorted(marcos.items(), key=lambda item: int(item[0][1:])))


def cas_de_saida(marcos, marco_id):
    """CAs de saída do marco: os próprios mais os de `inclui_saidas_de`, sem repetição, em ordem."""
    marco = marcos[marco_id]
    todos = list(marco.cas_saida)
    for incluido in marco.inclui_saidas_de:
        todos.extend(marcos[incluido].cas_saida)
    return tuple(sorted(dict.fromkeys(todos), key=chave_alvo))


# ---------------------------------------------------------------------------------------------
# Coleta das anotações por ast
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Anotacao:
    """Um `@rastreia` (ou vários empilhados) lido por ast numa função de teste."""

    arquivo: Path
    qualname: str
    linha: int
    alvos: tuple
    tarefas: tuple
    invalidos: tuple

    @property
    def modulo(self):
        return self.arquivo.stem


def _nome_do_decorador(no):
    if isinstance(no, ast.Call):
        funcao = no.func
        if isinstance(funcao, ast.Name):
            return funcao.id
        if isinstance(funcao, ast.Attribute):
            return funcao.attr
    return None


def _anotacao_da_funcao(arquivo, qualname, funcao):
    alvos, tarefas, invalidos = [], [], []
    encontrou = False
    for decorador in funcao.decorator_list:
        if _nome_do_decorador(decorador) != "rastreia":
            continue
        encontrou = True
        for argumento in decorador.args:
            if isinstance(argumento, ast.Constant) and isinstance(argumento.value, str):
                valor = argumento.value
                if PADRAO_ALVO.fullmatch(valor):
                    alvos.append(valor)
                elif PADRAO_TAREFA.fullmatch(valor):
                    tarefas.append(valor)
                else:
                    invalidos.append((valor, "identificador fora dos formatos aceitos"))
            else:
                invalidos.append((ast.unparse(argumento), "argumento não literal"))
        for argumento in decorador.keywords:
            invalidos.append((ast.unparse(argumento), "argumento nomeado não é aceito"))
    if not encontrou:
        return None
    if not alvos and not invalidos:
        invalidos.append(("(nenhum)", "@rastreia sem alvo"))
    return Anotacao(
        arquivo=arquivo,
        qualname=qualname,
        linha=funcao.lineno,
        alvos=tuple(dict.fromkeys(alvos)),
        tarefas=tuple(dict.fromkeys(tarefas)),
        invalidos=tuple(dict.fromkeys(invalidos)),
    )


def _percorrer(arquivo, corpo, prefixo, saida):
    for no in corpo:
        if isinstance(no, ast.ClassDef):
            _percorrer(arquivo, no.body, f"{prefixo}{no.name}.", saida)
        elif isinstance(no, (ast.FunctionDef, ast.AsyncFunctionDef)):
            anotacao = _anotacao_da_funcao(arquivo, f"{prefixo}{no.name}", no)
            if anotacao is not None:
                saida.append(anotacao)


def coletar_anotacoes(pasta_testes=TESTES):
    """Anotações `@rastreia` dos `test*.py` da pasta (o mesmo padrão do `discover`), sem importá-los."""
    pasta_testes = Path(pasta_testes).resolve()
    if not pasta_testes.is_dir():
        raise ErroMatriz(f"pasta de testes ausente: {pasta_testes}")
    anotacoes = []
    for arquivo in sorted(pasta_testes.glob("test*.py")):
        try:
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
        except SyntaxError as erro:
            raise ErroMatriz(f"{arquivo.name}: erro de sintaxe na linha {erro.lineno}") from erro
        _percorrer(arquivo, arvore.body, "", anotacoes)
    return anotacoes


# ---------------------------------------------------------------------------------------------
# Execução dos testes anotados (processo filho)
# ---------------------------------------------------------------------------------------------

def _normalizar(caminho):
    return os.path.normcase(os.path.realpath(caminho))


def executar_testes(pasta_testes, anotacoes):
    """Executa num processo filho os testes cujas funções têm `@rastreia`.

    Devolve `{"testes": [{id, arquivo, qualname, estado, motivo}], "erros_importacao": {modulo: msg}}`.
    O filho descobre a pasta inteira (como o `discover -s tests`), para achar também testes herdados
    de mixins, e executa só os que apontam para uma função anotada.
    """
    pasta_testes = Path(pasta_testes).resolve()
    if not anotacoes:
        return {"testes": [], "erros_importacao": {}}
    profundidade = int(os.environ.get(VARIAVEL_PROFUNDIDADE, "0") or "0")
    if profundidade >= PROFUNDIDADE_MAXIMA:
        raise ErroMatriz(
            f"recursão de matriz_ca (profundidade {profundidade}): um teste executado por esta "
            "ferramenta chama a ferramenta sobre uma pasta que o contém; não anote esse teste com @rastreia"
        )
    with tempfile.TemporaryDirectory(prefix="matriz_ca_") as temporaria:
        entrada = Path(temporaria) / "entrada.json"
        saida = Path(temporaria) / "saida.json"
        entrada.write_text(
            json.dumps({
                "pasta_testes": str(pasta_testes),
                "funcoes": sorted({(str(a.arquivo), a.qualname) for a in anotacoes}),
            }),
            encoding="utf-8",
        )
        ambiente = dict(os.environ)
        ambiente[VARIAVEL_PROFUNDIDADE] = str(profundidade + 1)
        ambiente["PYTHONDONTWRITEBYTECODE"] = "1"
        ambiente["PYTHONIOENCODING"] = "utf-8"
        processo = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--executar-anotados", str(entrada), str(saida)],
            cwd=str(pasta_testes.parent),
            env=ambiente,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TEMPO_LIMITE_S,
        )
        if processo.returncode != 0 or not saida.is_file():
            final = "\n".join((processo.stderr or processo.stdout or "").strip().splitlines()[-15:])
            raise ErroMatriz(f"o processo que executa os testes anotados falhou (saída {processo.returncode}):\n{final}")
        return json.loads(saida.read_text(encoding="utf-8"))


def _ultima_linha(texto):
    linhas = [linha.strip() for linha in texto.strip().splitlines() if linha.strip()]
    return linhas[-1] if linhas else ""


def _mensagem(erro):
    """Última linha da exceção (sem a saída capturada que o `buffer` anexaria ao traceback)."""
    return _ultima_linha("".join(traceback.format_exception_only(erro[0], erro[1])))


class _Coletor(unittest.TestResult):
    """Guarda o estado mais grave de cada teste; erros de setUpClass/setUpModule ficam à parte."""

    def __init__(self):
        super().__init__()
        self.estados = {}
        self.nivel_de_classe = []

    def _registrar(self, teste, estado, motivo=""):
        teste = getattr(teste, "test_case", teste)  # subTest → teste de origem
        if not isinstance(teste, unittest.TestCase):
            self.nivel_de_classe.append((getattr(teste, "description", str(teste)), estado, motivo))
            return
        anterior = self.estados.get(teste.id())
        if anterior is None or GRAVIDADE[estado] > GRAVIDADE[anterior[0]]:
            self.estados[teste.id()] = (estado, motivo)

    def addSuccess(self, teste):
        super().addSuccess(teste)
        self._registrar(teste, "passou")

    def addFailure(self, teste, erro):
        super().addFailure(teste, erro)
        self._registrar(teste, "falhou", _mensagem(erro))

    def addError(self, teste, erro):
        super().addError(teste, erro)
        self._registrar(teste, "erro", _mensagem(erro))

    def addSkip(self, teste, motivo):
        super().addSkip(teste, motivo)
        self._registrar(teste, "pulado", str(motivo))

    def addExpectedFailure(self, teste, erro):
        super().addExpectedFailure(teste, erro)
        self._registrar(teste, "falha esperada", "@expectedFailure")

    def addUnexpectedSuccess(self, teste):
        super().addUnexpectedSuccess(teste)
        self._registrar(teste, "sucesso inesperado", "@expectedFailure passou")

    def addSubTest(self, teste, subteste, erro):
        super().addSubTest(teste, subteste, erro)
        if erro is not None:
            estado = "falhou" if issubclass(erro[0], teste.failureException) else "erro"
            self._registrar(teste, estado, f"{subteste}: {_mensagem(erro)}")


def _achatar(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _achatar(item)
        else:
            yield item


def _executar_anotados(caminho_entrada, caminho_saida):
    """Modo do processo filho: descobre, filtra pelas funções anotadas, executa e grava o JSON."""
    dados = json.loads(Path(caminho_entrada).read_text(encoding="utf-8"))
    pasta_testes = Path(dados["pasta_testes"]).resolve()
    raiz = pasta_testes.parent
    pasta_ferramenta = _normalizar(Path(__file__).resolve().parent)
    sys.path[:] = [p for p in sys.path if not p or _normalizar(p) != pasta_ferramenta]
    sys.path.insert(0, str(raiz))  # `from src…`, como no discover a partir de implement/
    os.chdir(raiz)
    desejadas = {(_normalizar(arquivo), qualname) for arquivo, qualname in dados["funcoes"]}

    carregador = unittest.TestLoader()
    descoberta = carregador.discover(str(pasta_testes), pattern="test*.py", top_level_dir=str(pasta_testes))
    selecionados, chaves, erros_importacao = [], {}, {}
    for teste in _achatar(descoberta):
        nome_metodo = getattr(teste, "_testMethodName", "")
        if type(teste).__name__ == "_FailedTest":
            try:
                getattr(teste, nome_metodo)()
            except BaseException as erro:  # noqa: BLE001 — só registra a falha de importação
                erros_importacao[nome_metodo] = _ultima_linha(f"{type(erro).__name__}: {erro}")
            continue
        metodo = getattr(type(teste), nome_metodo, None)
        funcao = inspect.unwrap(metodo) if metodo is not None else None
        codigo = getattr(funcao, "__code__", None)
        if codigo is None:
            continue
        chave = (_normalizar(codigo.co_filename), funcao.__qualname__)
        if chave in desejadas:
            selecionados.append(teste)
            chaves[teste.id()] = chave

    coletor = _Coletor()
    coletor.buffer = True
    unittest.TestSuite(selecionados).run(coletor)

    resultado = []
    for teste in selecionados:
        identificador = teste.id()
        estado, motivo = coletor.estados.get(identificador, ("não executado", ""))
        classe = identificador.rpartition(".")[0]   # "modulo.Classe"
        modulo = classe.rpartition(".")[0]          # "modulo"
        # setUpClass/setUpModule (e os tearDown) registram o resultado num "_ErrorHolder"
        # descrito como "setUpClass (modulo.Classe)": vale para todos os testes da classe/módulo.
        for descricao, estado_classe, motivo_classe in coletor.nivel_de_classe:
            casamento = re.match(r"^\w+ \((.+)\)$", descricao)
            if casamento and casamento.group(1) in (classe, modulo):
                if estado == "não executado" or GRAVIDADE[estado_classe] > GRAVIDADE[estado]:
                    estado, motivo = estado_classe, f"{descricao}: {motivo_classe}"
        resultado.append({
            "id": identificador,
            "arquivo": chaves[identificador][0],
            "qualname": chaves[identificador][1],
            "estado": estado,
            "motivo": motivo,
        })
    Path(caminho_saida).write_text(
        json.dumps({"testes": resultado, "erros_importacao": erros_importacao}, ensure_ascii=False),
        encoding="utf-8",
    )
    return 0


# ---------------------------------------------------------------------------------------------
# Matriz e avaliação
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class TesteNaMatriz:
    id: str
    anotacao: Anotacao
    estado: str
    motivo: str


@dataclass(frozen=True)
class Matriz:
    catalogo: dict
    por_alvo: dict        # alvo do catálogo → [TesteNaMatriz]
    testes: tuple         # todos os TesteNaMatriz (um por execução de função anotada)
    invalidos: tuple      # (identificador, motivo, Anotacao)
    anotacoes: tuple

    def estado_do_alvo(self, alvo):
        testes = self.por_alvo.get(alvo, [])
        if not testes:
            return SEM_TESTE
        pior = max((teste.estado for teste in testes), key=GRAVIDADE.__getitem__)
        if pior == APROVADO:
            return APROVADO
        if pior == PULADO:
            return PULADO
        return REPROVADO


def montar_matriz(catalogo, anotacoes, execucao):
    """Cruza as anotações (ast) com o resultado da execução e com o catálogo de alvos."""
    por_funcao = {}
    for teste in execucao.get("testes", []):
        por_funcao.setdefault((_normalizar(teste["arquivo"]), teste["qualname"]), []).append(teste)
    erros_importacao = execucao.get("erros_importacao", {})
    testes, invalidos = [], []
    por_alvo = {alvo: [] for alvo in catalogo}
    for anotacao in anotacoes:
        executados = por_funcao.get((_normalizar(anotacao.arquivo), anotacao.qualname), [])
        if executados:
            itens = [TesteNaMatriz(t["id"], anotacao, t["estado"], t["motivo"]) for t in executados]
        elif anotacao.modulo in erros_importacao:
            itens = [TesteNaMatriz(f"{anotacao.modulo}.{anotacao.qualname}", anotacao, "erro",
                                   f"falha ao importar o módulo: {erros_importacao[anotacao.modulo]}")]
        else:
            itens = [TesteNaMatriz(f"{anotacao.modulo}.{anotacao.qualname}", anotacao, "não executado",
                                   "nenhum unittest.TestCase executa esta função")]
        itens.sort(key=lambda item: item.id)
        testes.extend(itens)
        for alvo in anotacao.alvos:
            if alvo in por_alvo:
                por_alvo[alvo].extend(itens)
            else:
                invalidos.append((alvo, "alvo inexistente no catálogo", anotacao))
        for identificador, motivo in anotacao.invalidos:
            invalidos.append((identificador, motivo, anotacao))
    for alvo in por_alvo:
        por_alvo[alvo].sort(key=lambda item: item.id)
    return Matriz(
        catalogo=dict(catalogo),
        por_alvo=por_alvo,
        testes=tuple(testes),
        invalidos=tuple(invalidos),
        anotacoes=tuple(anotacoes),
    )


def avaliar_marco(matriz, saidas):
    """Motivos de reprovação do marco (lista vazia = aprovado)."""
    motivos = []
    for ca in saidas:
        estado = matriz.estado_do_alvo(ca)
        if estado == SEM_TESTE:
            motivos.append(f"{ca}: CA de saída sem teste")
        elif estado == PULADO:
            motivos.append(f"{ca}: CA de saída com teste pulado")
        elif estado != APROVADO:
            motivos.append(f"{ca}: CA de saída sem teste aprovado (falha, erro ou não executado)")
    for identificador, motivo, anotacao in matriz.invalidos:
        motivos.append(f"alvo inválido {identificador} em {anotacao.modulo}.{anotacao.qualname} ({motivo})")
    return motivos


# ---------------------------------------------------------------------------------------------
# Relatório
# ---------------------------------------------------------------------------------------------

def _celula(texto):
    return " ".join(str(texto).replace("|", "\\|").split())


def _exibir(caminho):
    caminho = Path(caminho).resolve()
    for base in (REPOSITORIO, IMPLEMENT):
        try:
            return caminho.relative_to(base).as_posix()
        except ValueError:
            continue
    return caminho.as_posix()


def gerar_relatorio(matriz, marcos=None, marco_id=None, pasta_testes=TESTES, agora=None):
    """Texto Markdown da matriz; com `marco_id`, relatório de aceite do marco."""
    agora = agora or datetime.datetime.now(datetime.timezone.utc)
    marco = marcos[marco_id] if marco_id else None
    saidas = cas_de_saida(marcos, marco_id) if marco_id else ()
    motivos = avaliar_marco(matriz, saidas) if marco_id else []
    linhas = []
    if marco:
        linhas.append(f"# Relatório de aceite — {marco.id}")
    else:
        linhas.append("# Matriz CA → testes → resultado (informativa)")
    linhas += [
        "",
        f"Gerado por `tools/matriz_ca.py` (T00-14) em {agora.strftime('%Y-%m-%dT%H:%M:%SZ')}.",
        f"Testes: `{_exibir(pasta_testes)}` (anotações `@rastreia` lidas por `ast`; só os testes anotados são executados aqui).",
        f"Catálogo de alvos: `{DOC_CA.as_posix()}` (CA), `{DOC_RNF.as_posix()}` (RNF) e `{DOC_AGENTS.as_posix()}` §3 (AGENTS-3.x).",
        "Teste pulado nunca conta como aprovado. A matriz prevista está em `docs/plano/05-marcos.md` §5.7.2; esta é a verificada.",
        "",
    ]
    if marco:
        linhas += [
            f"Marco: **{marco.id}** — {_celula(marco.objetivo.replace('**', ''))} ({marco.passos} passos).",
            f"CAs de saída na tabela 5.5.1: \"{_celula(marco.texto_5_5_1)}\".",
        ]
        if marco.nota:
            linhas.append(f"Nota: {_celula(marco.nota)}")
        if motivos:
            linhas.append("")
            linhas.append("**Resultado: reprovado (saída 1).** Motivos:")
            linhas.append("")
            linhas += [f"- {_celula(motivo)}" for motivo in motivos]
        else:
            descricao = ", ".join(saidas) if saidas else "nenhum CA de saída"
            linhas.append("")
            linhas.append(f"**Resultado: aprovado (saída 0).** CAs de saída: {descricao}.")
    else:
        linhas.append("**Modo informativo (sem `--marco`): saída 0.**")
    linhas.append("")

    pulados = [t for t in matriz.testes if t.estado == PULADO]
    reprovados = [t for t in matriz.testes if t.estado not in (APROVADO, PULADO)]
    com_aprovacao = [alvo for alvo in matriz.catalogo if matriz.estado_do_alvo(alvo) == APROVADO]
    sem_teste = [alvo for alvo in matriz.catalogo if matriz.estado_do_alvo(alvo) == SEM_TESTE]
    cas = [alvo for alvo in matriz.catalogo if alvo.startswith("CA-")]
    linhas += [
        "## 1. Resumo",
        "",
        "| Item | Quantidade |",
        "|---|---|",
        f"| Alvos no catálogo (CA / RNF / AGENTS-3.x) | {len(matriz.catalogo)} ({len(cas)} / "
        f"{sum(a.startswith('RNF-') for a in matriz.catalogo)} / {sum(a.startswith('AGENTS-') for a in matriz.catalogo)}) |",
        f"| Alvos com teste aprovado | {len(com_aprovacao)} |",
        f"| CAs sem teste | {sum(a.startswith('CA-') for a in sem_teste)} de {len(cas)} |",
        f"| Funções anotadas com `@rastreia` | {len(matriz.anotacoes)} |",
        f"| Execuções de testes anotados | {len(matriz.testes)} |",
        f"| Testes aprovados | {sum(t.estado == APROVADO for t in matriz.testes)} |",
        f"| Testes pulados | {len(pulados)} |",
        f"| Testes com falha, erro ou não executados | {len(reprovados)} |",
        f"| Alvos inválidos | {len(matriz.invalidos)} |",
        "",
    ]

    def descrever_testes(testes):
        if not testes:
            return "—"
        return "<br>".join(f"`{t.id}` ({t.estado})" for t in testes)

    def tarefas(testes):
        return ", ".join(dict.fromkeys(tarefa for t in testes for tarefa in t.anotacao.tarefas)) or "—"

    secao = 2
    if marco:
        linhas += [f"## {secao}. CAs de saída do marco", ""]
        if saidas:
            linhas += ["| CA | Título | Qualificador (5.5.1) | Testes (`@rastreia`) | Resultado |", "|---|---|---|---|---|"]
            qualificadores = {}
            for incluido in marco.inclui_saidas_de:
                qualificadores.update({ca: f"{q} ({incluido})" for ca, q in marcos[incluido].qualificadores.items()})
            qualificadores.update(marco.qualificadores)
            for ca in saidas:
                testes = matriz.por_alvo.get(ca, [])
                linhas.append(
                    f"| {ca} | {_celula(matriz.catalogo.get(ca, ''))} | {_celula(qualificadores.get(ca, '—'))} | "
                    f"{descrever_testes(testes)} | **{matriz.estado_do_alvo(ca)}** |"
                )
        else:
            linhas.append("Nenhum CA de saída neste marco: a matriz abaixo é a linha de base e não afeta o código de saída.")
        if marco.documentais:
            linhas += ["", f"Registrados só como planejados (documentais, sem teste exigido): {', '.join(marco.documentais)}."]
        linhas.append("")
        secao += 1

    linhas += [f"## {secao}. Matriz alvo → testes → resultado", ""]
    if marco:
        linhas += ["| Alvo | Título | Marco | Testes (`@rastreia`) | Tarefas | Resultado |", "|---|---|---|---|---|---|"]
    else:
        linhas += ["| Alvo | Título | Testes (`@rastreia`) | Tarefas | Resultado |", "|---|---|---|---|---|"]
    for alvo, titulo in matriz.catalogo.items():
        testes = matriz.por_alvo.get(alvo, [])
        colunas = [alvo, _celula(titulo)]
        if marco:
            colunas.append("saída" if alvo in saidas else "fora do marco")
        colunas += [descrever_testes(testes), tarefas(testes), matriz.estado_do_alvo(alvo)]
        linhas.append("| " + " | ".join(colunas) + " |")
    linhas.append("")
    secao += 1

    linhas += [f"## {secao}. Testes pulados", ""]
    if pulados:
        linhas += ["| Teste | Alvos | Motivo |", "|---|---|---|"]
        linhas += [f"| `{t.id}` | {', '.join(t.anotacao.alvos) or '—'} | {_celula(t.motivo) or '—'} |" for t in pulados]
    else:
        linhas.append("Nenhum teste anotado foi pulado.")
    linhas.append("")
    secao += 1

    linhas += [f"## {secao}. Testes com falha, erro ou não executados", ""]
    if reprovados:
        linhas += ["| Teste | Alvos | Estado | Motivo |", "|---|---|---|---|"]
        linhas += [
            f"| `{t.id}` | {', '.join(t.anotacao.alvos) or '—'} | {t.estado} | {_celula(t.motivo) or '—'} |"
            for t in reprovados
        ]
    else:
        linhas.append("Nenhum.")
    linhas.append("")
    secao += 1

    linhas += [f"## {secao}. Alvos inválidos", ""]
    if matriz.invalidos:
        linhas += ["| Identificador | Teste | Arquivo:linha | Motivo |", "|---|---|---|---|"]
        linhas += [
            f"| `{_celula(identificador)}` | `{a.modulo}.{a.qualname}` | `{a.arquivo.name}:{a.linha}` | alvo inválido: {_celula(motivo)} |"
            for identificador, motivo, a in matriz.invalidos
        ]
    else:
        linhas.append("Nenhum.")
    linhas.append("")
    return "\n".join(linhas)


# ---------------------------------------------------------------------------------------------
# Linha de comando
# ---------------------------------------------------------------------------------------------

def _argumentos(argv):
    analisador = argparse.ArgumentParser(
        description="Matriz CA → testes → resultado (T00-14). Com --marco Mx, relatório de aceite do marco.",
    )
    analisador.add_argument("--marco", help="marco (ex.: M0); sai com 1 se um CA de saída não tiver teste aprovado")
    analisador.add_argument("--saida", help="arquivo Markdown de saída ('-' = só na tela); padrão: "
                            "reports/matriz-ca.md sem --marco e reports/aceite/<marco>.md com --marco")
    analisador.add_argument("--testes", default=str(TESTES), help="pasta dos testes (padrão: implement/tests)")
    analisador.add_argument("--marcos", default=str(MARCOS), help="arquivo de marcos (padrão: config/marcos.toml)")
    analisador.add_argument("--raiz-docs", default=str(REPOSITORIO),
                            help="raiz com docs/validacao.md, docs/requirements.md e AGENTS.md (padrão: o repositório)")
    analisador.add_argument("--executar-anotados", nargs=2, metavar=("ENTRADA", "SAIDA"), help=argparse.SUPPRESS)
    return analisador.parse_args(argv)


def destino_padrao(marco_id=None):
    """`reports/aceite/<marco>.md` com marco; `reports/matriz-ca.md` sem marco (cap. 2 §2.8.3)."""
    return PASTA_ACEITE / f"{marco_id}.md" if marco_id else SAIDA_INFORMATIVA


def principal(argv=None):
    """Executa a ferramenta e devolve o código de saída (0, 1 ou 2)."""
    argumentos = _argumentos(argv)
    if argumentos.executar_anotados:
        return _executar_anotados(*argumentos.executar_anotados)
    try:
        catalogo = ler_catalogo(argumentos.raiz_docs)
        marcos = ler_marcos(argumentos.marcos, catalogo)
        marco_id = argumentos.marco
        if marco_id is not None and marco_id not in marcos:
            raise ErroMatriz(f"marco inexistente em {argumentos.marcos}: {marco_id} (existem: {', '.join(marcos)})")
        anotacoes = coletar_anotacoes(argumentos.testes)
        execucao = executar_testes(argumentos.testes, anotacoes)
        matriz = montar_matriz(catalogo, anotacoes, execucao)
        relatorio = gerar_relatorio(matriz, marcos, marco_id, argumentos.testes)
    except ErroMatriz as erro:
        print(f"matriz_ca: erro: {erro}", file=sys.stderr)
        return 2
    motivos = avaliar_marco(matriz, cas_de_saida(marcos, marco_id)) if marco_id else []
    if argumentos.saida == "-":
        print(relatorio)
    else:
        destino = Path(argumentos.saida) if argumentos.saida else destino_padrao(marco_id)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(relatorio + "\n", encoding="utf-8", newline="\n")
        print(f"matriz_ca: relatório em {_exibir(destino)}")
    aprovados = sum(matriz.estado_do_alvo(alvo) == APROVADO for alvo in catalogo)
    pulados = sum(teste.estado == PULADO for teste in matriz.testes)
    resumo = (f"alvos com teste aprovado: {aprovados}/{len(catalogo)}; testes anotados executados: "
              f"{len(matriz.testes)}; pulados: {pulados}; alvos inválidos: {len(matriz.invalidos)}")
    if marco_id:
        estado = "reprovado" if motivos else "aprovado"
        print(f"matriz_ca: marco {marco_id} {estado} (saída {1 if motivos else 0}); {resumo}")
        for motivo in motivos:
            print(f"  - {motivo}")
        return 1 if motivos else 0
    print(f"matriz_ca: modo informativo (saída 0); {resumo}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
        sys.stderr.reconfigure(errors="backslashreplace")
    sys.exit(principal())
