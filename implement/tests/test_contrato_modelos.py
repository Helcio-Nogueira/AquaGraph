"""T00-13 (AGENTS.md §3, regra 7; DEC-032, itens 1 e 3): conformidade entre o contrato e os modelos.

Fontes: `docs/plano/05-marcos.md` §5.4.1 (linha T00-13); `docs/plano/03-contrato-dados.md` §3.2, item 7,
e §3.10 (T00-13: conformidade **sobre o contrato v1**, sem refatorar `models.py` em pacote);
`docs/decisoes.md` DEC-032; `docs/testing.md` §8 (guarda permanente).

O teste lê `contracts/README.md` §2 como texto (só biblioteca padrão) e, para cada seção 2.1 … 2.13,
compara a tabela "Campos" e as tabelas das subestruturas com as dataclasses de
`src/domain/models.py`:

- **nome:** o conjunto de campos da tabela é igual ao da dataclass;
- **obrigatoriedade:** ✅ = sem default; ❌ = com default. "Condicional" não tem forma própria numa
  dataclass (a condição é invariante, testada na T01-11); vale a coluna Nulável: Nulável ❌ = sem
  default (o campo sempre tem valor) e Nulável ✅ = com default;
- **nulabilidade:** Nulável ✅ = a anotação admite `None` (`X | None` ou `Any`); Nulável ❌ = não admite.
  As tabelas de subestrutura não têm a coluna Nulável: ali só se compara quando o tipo declara `null`
  (ex.: `float/string/null`);
- **enums:** o conjunto de valores (tabela "Enumerações" ou `enum (…)` no tipo) é igual ao do
  `Literal` da anotação; campo `Literal` sem enum no contrato, ou o contrário, é divergência.

Status de versão por seção (DEC-032, item 1; cap. 3 §3.2, item 1): no contrato v2, cada seção traz
"v2 aplicada (TCV-xx)" ou "v1 vigente; v2 proposta (DEC-032), aplicação na TCV-xx". O leitor procura
essa linha no texto da seção antes do primeiro "####"; sem ela, a seção é do contrato v1 atual. Cada
seção é comparada com as dataclasses da sua versão vigente (`MAPA_POR_VERSAO`). Uma seção marcada
"v2 aplicada" sem mapeamento v2 neste teste é divergência: o passo TCV que aplica a v2 atualiza, no
mesmo commit, o contrato, `models.py` e o mapa deste teste (AGENTS.md §3, regra 7).

Seções de serviço com tabela de campos (TOP-01; DEC-032, grupos m e n): a §5.4 (`AnalyticalTask`) e a §5.5
(`AnalysisArtifact`) passaram à v2 antes do M3 — a única mudança de contrato fora de um passo TCV — e são
comparadas, com as mesmas regras, às dataclasses de `src/domain/tarefas.py` (`MAPA_SERVICOS`). Elas não têm
"####": a linha de status e a tabela de campos ficam no corpo da seção; os enums vêm na própria coluna Tipo
(`enum (…)`) e a nulabilidade, do `null` no tipo. Uma seção mapeada sem "v2 aplicada" é divergência (o domínio
já implementa a v2 dela).
"""

from dataclasses import MISSING, dataclass, fields, is_dataclass
from datetime import datetime
from pathlib import Path
import re
from types import UnionType
from typing import Any, Literal, Union, get_args, get_origin, get_type_hints
import unittest

from apoio import rastreia
from src.domain import models, tarefas


ROOT = Path(__file__).resolve().parents[1]
CONTRATO = ROOT.parent / "contracts" / "README.md"

# Mapa seção → (título no contrato, dataclass da entidade, {subestrutura no contrato: dataclass}).
# Os nomes de classe são textos para que um nome ausente em models.py vire divergência, não erro de import.
MAPA_V1 = {
    "2.1": ("Setor", "Setor", {}),
    "2.2": ("Nó", "No", {}),
    "2.3": ("Trecho", "Trecho", {}),
    "2.4": ("Sensor", "Sensor", {}),
    "2.5": ("Leitura", "Leitura", {}),
    "2.6": ("EventoOperacional", "EventoOperacional", {}),
    "2.7": ("Ocorrência", "Ocorrencia", {
        "Evidencia": "Evidencia", "Hipotese": "Hipotese", "TrechoCandidato": "TrechoCandidato",
    }),
    "2.8": ("Inspeção", "Inspecao", {}),
    "2.9": ("Intervenção", "Intervencao", {}),
    "2.10": ("Cenário", "Cenario", {"Alteração": "Alteracao"}),
    "2.11": ("ResultadoSimulação", "ResultadoSimulacao", {
        "ResultadoNo": "ResultadoNo", "ResultadoTrecho": "ResultadoTrecho",
    }),
    "2.12": ("RecomendaçãoSensor", "RecomendacaoSensor", {}),
    "2.13": ("AvaliaçãoPrioridade", "AvaliacaoPrioridade", {"FatorPrioridade": "FatorPrioridade"}),
}
# O mapa v2 é preenchido seção a seção pelos passos TCV que aplicam a v2 (cap. 5 §5.4.4).
MAPA_POR_VERSAO = {"v1": MAPA_V1, "v2": {}}

# Seções de serviço (§5) com tabela de campos: só v2 (TOP-01). (título no contrato, dataclass em src.domain.tarefas)
MAPA_SERVICOS = {
    "5.4": ("Tarefa persistente (`AnalyticalTask`)", "AnalyticalTask"),
    "5.5": ("Metadados de artefato (`AnalysisArtifact`)", "AnalysisArtifact"),
}

PASSO = r"(?:TCV|TOP)-\d{2}(?:\.[a-z])?"
STATUS_V2 = re.compile(rf"v2 aplicada \(({PASSO})\)")
STATUS_V1 = re.compile(rf"v1 vigente; v2 proposta \(DEC-032\), aplicação na ({PASSO})")

SECAO = re.compile(r"^### (2\.\d+) (.+?)\s*$", re.MULTILINE)
SECAO_SERVICO = re.compile(r"^### (5\.\d+) (.+?)\s*$", re.MULTILINE)
SUBSECAO = re.compile(r"^#### (.+?)\s*$", re.MULTILINE)
ROTULO_SUBESTRUTURA = re.compile(r"^\*\*(\w+):\*\*$")
NOME_CAMPO = re.compile(r"^`(\w+)`$")
VALOR_ENUM = re.compile(r"`([^`]+)`")
ENUM_EM_LINHA = re.compile(r"^enum \((.+)\)$")
NULL_NO_TIPO = re.compile(r"\bnull\b")


@dataclass(frozen=True)
class CampoContrato:
    nome: str
    tipo: str
    obrigatorio: str  # "sim" (✅), "nao" (❌) ou "condicional"
    nulavel: bool | None  # None: a tabela não declara (subestrutura sem `null` no tipo)
    enum: frozenset[str] | None  # None: o campo não é enum


@dataclass(frozen=True)
class TabelaContrato:
    secao: str
    nome: str
    campos: tuple[CampoContrato, ...]


@dataclass(frozen=True)
class SecaoContrato:
    numero: str
    titulo: str
    versao: str  # "v1" ou "v2"
    passo: str | None  # passo TCV/TOP citado na linha de status, se houver
    entidade: TabelaContrato
    subestruturas: dict[str, TabelaContrato]


# --------------------------------------------------------------------------------------------------
# Leitura do contrato (texto Markdown)


def _blocos_de_tabela(texto):
    """Devolve (rótulo, linhas) de cada tabela; o rótulo é o `**Nome:**` mais recente antes dela."""
    blocos, rotulo, atual = [], None, []
    for linha in texto.splitlines():
        if linha.startswith("|"):
            atual.append(linha)
            continue
        if atual:
            blocos.append((rotulo, atual))
            atual = []
        marcador = ROTULO_SUBESTRUTURA.match(linha.strip())
        if marcador:
            rotulo = marcador.group(1)
    if atual:
        blocos.append((rotulo, atual))
    return blocos


def _linhas_da_tabela(linhas):
    celulas = [[celula.strip() for celula in linha.strip().strip("|").split("|")] for linha in linhas]
    cabecalho, separador, *corpo = celulas
    if not all(set(celula) <= set("-: ") for celula in separador):
        raise ValueError(f"tabela sem linha separadora: {linhas[0]}")
    for linha in corpo:
        if len(linha) != len(cabecalho):
            raise ValueError(f"linha com {len(linha)} colunas, cabeçalho com {len(cabecalho)}: {linha}")
    return cabecalho, [dict(zip(cabecalho, linha)) for linha in corpo]


def _nome_do_campo(celula):
    nome = NOME_CAMPO.match(celula)
    if not nome:
        raise ValueError(f"campo fora do formato `nome`: {celula!r}")
    return nome.group(1)


def _obrigatoriedade(celula):
    if celula == "✅":
        return "sim"
    if celula == "❌":
        return "nao"
    if celula.startswith("Condicional"):
        return "condicional"
    raise ValueError(f"obrigatoriedade desconhecida: {celula!r}")


def _nulabilidade(celula):
    if celula not in ("✅", "❌"):
        raise ValueError(f"nulabilidade desconhecida: {celula!r}")
    return celula == "✅"


def _tabela_de_campos(secao, nome, linhas, enumeracoes):
    cabecalho, corpo = _linhas_da_tabela(linhas)
    if cabecalho[:3] != ["Campo", "Tipo", "Obrigatório"]:
        raise ValueError(f"{secao} {nome}: cabeçalho inesperado {cabecalho}")
    campos = []
    for linha in corpo:
        campo, tipo = _nome_do_campo(linha["Campo"]), linha["Tipo"]
        if "Nulável" in linha:
            nulavel = _nulabilidade(linha["Nulável"])
        else:
            nulavel = True if NULL_NO_TIPO.search(tipo) else None
        em_linha = ENUM_EM_LINHA.match(tipo)
        if em_linha:
            enum = frozenset(VALOR_ENUM.findall(em_linha.group(1)))
        elif tipo == "enum":
            enum = enumeracoes.get(campo, frozenset())
        else:
            enum = None
        campos.append(CampoContrato(campo, tipo, _obrigatoriedade(linha["Obrigatório"]), nulavel, enum))
    nomes = [campo.nome for campo in campos]
    if len(set(nomes)) != len(nomes):
        raise ValueError(f"{secao} {nome}: campo repetido")
    return TabelaContrato(secao, nome, tuple(campos))


def _status_de_versao(numero, preambulo):
    v2, v1 = STATUS_V2.findall(preambulo), STATUS_V1.findall(preambulo)
    if len(v2) + len(v1) > 1:
        raise ValueError(f"seção {numero}: mais de uma linha de status de versão")
    if v2:
        return "v2", v2[0]
    if v1:
        return "v1", v1[0]
    return "v1", None  # contrato v1 atual: ainda sem linha de status


def _ler_secao(numero, titulo, corpo):
    marcas = list(SUBSECAO.finditer(corpo))
    preambulo = corpo[: marcas[0].start()] if marcas else corpo
    subsecoes = {}
    for indice, marca in enumerate(marcas):
        fim = marcas[indice + 1].start() if indice + 1 < len(marcas) else len(corpo)
        subsecoes.setdefault(marca.group(1), corpo[marca.end():fim])

    enumeracoes = {}
    for _, linhas in _blocos_de_tabela(subsecoes.get("Enumerações", "")):
        cabecalho, corpo_enum = _linhas_da_tabela(linhas)
        if cabecalho != ["Campo", "Valores Permitidos"]:
            continue  # ex.: tabela "Significado de incerteza cadastral" da 2.13
        for linha in corpo_enum:
            enumeracoes[_nome_do_campo(linha["Campo"])] = frozenset(VALOR_ENUM.findall(linha["Valores Permitidos"]))

    if "Campos" not in subsecoes:
        raise ValueError(f"seção {numero}: sem tabela Campos")
    tabelas = _blocos_de_tabela(subsecoes["Campos"])
    if len(tabelas) != 1:
        raise ValueError(f"seção {numero}: esperada uma tabela em Campos, há {len(tabelas)}")
    entidade = _tabela_de_campos(numero, titulo, tabelas[0][1], enumeracoes)
    nomes = {campo.nome for campo in entidade.campos}
    for campo in enumeracoes:
        if campo not in nomes:
            raise ValueError(f"seção {numero}: enumeração de campo inexistente: {campo}")

    subestruturas = {}
    for nome_subsecao, texto in subsecoes.items():
        if nome_subsecao == "Subestruturas":
            blocos = _blocos_de_tabela(texto)
        elif nome_subsecao.startswith("Subestrutura: "):
            blocos = [(nome_subsecao.removeprefix("Subestrutura: "), linhas) for _, linhas in _blocos_de_tabela(texto)]
        else:
            continue
        for rotulo, linhas in blocos:
            if rotulo is None or rotulo in subestruturas:
                raise ValueError(f"seção {numero}: subestrutura sem nome ou repetida ({rotulo})")
            subestruturas[rotulo] = _tabela_de_campos(numero, rotulo, linhas, {})

    versao, passo = _status_de_versao(numero, preambulo)
    return SecaoContrato(numero, titulo, versao, passo, entidade, subestruturas)


def ler_contrato(texto):
    """Lê `contracts/README.md` §2 e devolve {número da seção: SecaoContrato}."""
    inicio = texto.index("\n## 2. Entidades")
    fim = texto.index("\n## ", inicio + 1)
    entidades = texto[inicio:fim]
    marcas = list(SECAO.finditer(entidades))
    secoes = {}
    for indice, marca in enumerate(marcas):
        fim_secao = marcas[indice + 1].start() if indice + 1 < len(marcas) else len(entidades)
        numero = marca.group(1)
        if numero in secoes:
            raise ValueError(f"seção {numero} repetida")
        secoes[numero] = _ler_secao(numero, marca.group(2), entidades[marca.end():fim_secao])
    return secoes


@dataclass(frozen=True)
class SecaoServico:
    numero: str
    titulo: str
    versao: str
    passo: str | None
    tabela: TabelaContrato | None  # None: a seção não tem tabela de campos (ex.: 5.1, 5.2)


def ler_secoes_de_servico(texto):
    """Lê `contracts/README.md` §5 e devolve {número: SecaoServico}; só a tabela "Campo | Tipo | Obrigatório"."""
    inicio = texto.index("\n## 5. ")
    fim = texto.find("\n## ", inicio + 1)
    servicos = texto[inicio:fim if fim >= 0 else len(texto)]
    marcas = list(SECAO_SERVICO.finditer(servicos))
    secoes = {}
    for indice, marca in enumerate(marcas):
        fim_secao = marcas[indice + 1].start() if indice + 1 < len(marcas) else len(servicos)
        numero, corpo = marca.group(1), servicos[marca.end():fim_secao]
        if numero in secoes:
            raise ValueError(f"seção {numero} repetida")
        tabelas = [linhas for _, linhas in _blocos_de_tabela(corpo)
                   if _linhas_da_tabela(linhas)[0][:3] == ["Campo", "Tipo", "Obrigatório"]]
        if len(tabelas) > 1:
            raise ValueError(f"seção {numero}: mais de uma tabela de campos")
        tabela = _tabela_de_campos(numero, marca.group(2), tabelas[0], {}) if tabelas else None
        versao, passo = _status_de_versao(numero, corpo)
        secoes[numero] = SecaoServico(numero, marca.group(2), versao, passo, tabela)
    return secoes


def divergencias_dos_servicos(secoes, mapa=MAPA_SERVICOS, modulo=tarefas):
    """Compara as seções de serviço mapeadas (v2) com as dataclasses de `src.domain.tarefas`."""
    erros = []
    for numero, (titulo, nome_classe) in mapa.items():
        secao = secoes.get(numero)
        if secao is None:
            erros.append(f"{numero}: seção mapeada ausente no contrato")
            continue
        if secao.titulo != titulo:
            erros.append(f"{numero}: título '{secao.titulo}' diferente do mapeado '{titulo}'")
        if secao.versao != "v2":
            erros.append(f"{numero}: sem 'v2 aplicada' no contrato, mas o domínio implementa a v2 ({nome_classe})")
        if secao.tabela is None:
            erros.append(f"{numero}: sem tabela de campos")
            continue
        classe = _classe(nome_classe, modulo)
        if classe is None:
            erros.append(f"{numero} {secao.titulo}: dataclass `{nome_classe}` ausente em {modulo.__name__}")
        else:
            erros.extend(divergencias_da_tabela(secao.tabela, classe))
    return erros


# --------------------------------------------------------------------------------------------------
# Leitura das dataclasses


@dataclass(frozen=True)
class CampoModelo:
    nome: str
    tem_default: bool
    admite_none: bool
    enum: frozenset | None


def _admite_none(anotacao):
    if anotacao is Any or anotacao is type(None):
        return True
    if get_origin(anotacao) in (UnionType, Union):
        return any(_admite_none(alternativa) for alternativa in get_args(anotacao))
    return False


def _valores_literal(anotacao):
    if get_origin(anotacao) is Literal:
        return frozenset(get_args(anotacao))
    if get_origin(anotacao) in (UnionType, Union):
        literais = [_valores_literal(alternativa) for alternativa in get_args(anotacao)
                    if alternativa is not type(None)]
        literais = [valores for valores in literais if valores is not None]
        if literais:
            return frozenset().union(*literais)
    return None


def descrever_modelo(classe):
    anotacoes = get_type_hints(classe)
    return {
        campo.name: CampoModelo(
            nome=campo.name,
            tem_default=campo.default is not MISSING or campo.default_factory is not MISSING,
            admite_none=_admite_none(anotacoes[campo.name]),
            enum=_valores_literal(anotacoes[campo.name]),
        )
        for campo in fields(classe)
    }


# --------------------------------------------------------------------------------------------------
# Comparação


def divergencias_da_tabela(tabela, classe):
    """Lista as divergências entre uma tabela do contrato e uma dataclass (vazia = conforme)."""
    prefixo = f"{tabela.secao} {tabela.nome} × {classe.__name__}"
    modelo = descrever_modelo(classe)
    contrato = {campo.nome: campo for campo in tabela.campos}
    erros = [f"{prefixo}: campo `{nome}` do contrato ausente na dataclass" for nome in contrato if nome not in modelo]
    erros += [f"{prefixo}: campo `{nome}` da dataclass ausente no contrato" for nome in modelo if nome not in contrato]
    for nome, esperado in contrato.items():
        if nome not in modelo:
            continue
        real = modelo[nome]
        if esperado.obrigatorio == "condicional":
            sem_default = esperado.nulavel is False
            regra = f"Condicional e Nulável {'✅' if esperado.nulavel else '❌'}"
        else:
            sem_default = esperado.obrigatorio == "sim"
            regra = "Obrigatório ✅" if sem_default else "Obrigatório ❌"
        if real.tem_default == sem_default:
            exigido = "sem default" if sem_default else "com default"
            erros.append(f"{prefixo}: campo `{nome}`: {regra} exige {exigido}")
        if esperado.nulavel is not None and real.admite_none != esperado.nulavel:
            exigido = "admitir None" if esperado.nulavel else "não admitir None"
            erros.append(f"{prefixo}: campo `{nome}`: Nulável {'✅' if esperado.nulavel else '❌'} exige {exigido}")
        if esperado.enum is None and real.enum is not None:
            erros.append(f"{prefixo}: campo `{nome}`: Literal na dataclass, mas não é enum no contrato")
        elif esperado.enum is not None and real.enum is None:
            erros.append(f"{prefixo}: campo `{nome}`: enum no contrato, mas a dataclass não usa Literal")
        elif esperado.enum is not None and esperado.enum != real.enum:
            faltam = sorted(esperado.enum - real.enum)
            sobram = sorted(real.enum - esperado.enum, key=repr)
            erros.append(
                f"{prefixo}: campo `{nome}`: valores do enum divergem "
                f"(só no contrato: {faltam}; só na dataclass: {sobram})"
            )
    return erros


def _classe(nome_classe, modulo):
    classe = getattr(modulo, nome_classe, None)
    return classe if isinstance(classe, type) and is_dataclass(classe) else None


def divergencias_do_contrato(secoes, mapa_por_versao=MAPA_POR_VERSAO, modulo=models):
    """Compara cada seção com as dataclasses da sua versão vigente."""
    erros = []
    esperadas = set(mapa_por_versao["v1"]) | set(mapa_por_versao["v2"])
    for numero in sorted(esperadas - set(secoes), key=lambda n: int(n.split(".")[1])):
        erros.append(f"{numero}: seção mapeada ausente no contrato")
    for numero, secao in secoes.items():
        mapa = mapa_por_versao[secao.versao]
        if numero not in mapa:
            if secao.versao == "v2":
                erros.append(
                    f"{numero} {secao.titulo}: marcada 'v2 aplicada ({secao.passo})', sem mapeamento v2 neste teste "
                    "(atualizar contrato, models.py e MAPA_POR_VERSAO no mesmo commit — AGENTS.md §3, regra 7)"
                )
            else:
                erros.append(f"{numero} {secao.titulo}: seção sem dataclass mapeada")
            continue
        titulo, nome_entidade, nomes_sub = mapa[numero]
        if secao.titulo != titulo:
            erros.append(f"{numero}: título '{secao.titulo}' diferente do mapeado '{titulo}'")
        pares = [(secao.entidade, nome_entidade)]
        for nome_sub in sorted(set(nomes_sub) | set(secao.subestruturas)):
            if nome_sub not in secao.subestruturas:
                erros.append(f"{numero}: subestrutura mapeada `{nome_sub}` ausente no contrato")
            elif nome_sub not in nomes_sub:
                erros.append(f"{numero}: subestrutura `{nome_sub}` do contrato sem dataclass mapeada")
            else:
                pares.append((secao.subestruturas[nome_sub], nomes_sub[nome_sub]))
        for tabela, nome_classe in pares:
            classe = _classe(nome_classe, modulo)
            if classe is None:
                erros.append(f"{numero} {tabela.nome}: dataclass `{nome_classe}` ausente em {modulo.__name__}")
            else:
                erros.extend(divergencias_da_tabela(tabela, classe))
    return erros


def classes_mapeadas(secoes, mapa_por_versao=MAPA_POR_VERSAO):
    nomes = set()
    for numero, secao in secoes.items():
        _, entidade, subestruturas = mapa_por_versao[secao.versao].get(numero, (None, None, {}))
        nomes |= {entidade, *subestruturas.values()} - {None}
    return nomes


def dataclasses_do_modulo(modulo=models):
    return {
        nome for nome, objeto in vars(modulo).items()
        if isinstance(objeto, type) and is_dataclass(objeto) and objeto.__module__ == modulo.__name__
    }


# --------------------------------------------------------------------------------------------------
# Testes


def _contrato_real():
    return CONTRATO.read_text(encoding="utf-8")


def _trocar(texto, antigo, novo):
    """Planta uma divergência no texto do contrato (em memória); o trecho precisa existir uma única vez."""
    if texto.count(antigo) != 1:
        raise AssertionError(f"trecho a substituir deve ocorrer uma vez: {antigo!r}")
    return texto.replace(antigo, novo)


class ContratoModelosConformidadeTests(unittest.TestCase):
    """Contrato v1 atual (`contracts/README.md` §2) × `src/domain/models.py`."""

    @classmethod
    def setUpClass(cls):
        cls.secoes = ler_contrato(_contrato_real())

    @rastreia("AGENTS-3.7", "T00-13")
    def test_contrato_v1_campos_obrigatoriedade_nulabilidade_e_enums_iguais_as_dataclasses(self):
        self.assertEqual(divergencias_do_contrato(self.secoes), [])

    @rastreia("AGENTS-3.7", "T00-13")
    def test_contrato_toda_dataclass_do_modelo_tem_tabela_no_contrato(self):
        """As 13 entidades e 7 subestruturas de models.py estão todas mapeadas a uma tabela de §2."""
        self.assertEqual(dataclasses_do_modulo() - classes_mapeadas(self.secoes), set())
        self.assertEqual(classes_mapeadas(self.secoes) - dataclasses_do_modulo(), set())

    def test_contrato_leitor_encontra_secoes_subestruturas_campos_e_enums_da_v1(self):
        """Linha de base do contrato v1: o leitor não passa em branco (os passos TCV atualizam estes números)."""
        self.assertEqual(list(self.secoes), [f"2.{n}" for n in range(1, 14)])
        subestruturas = [nome for secao in self.secoes.values() for nome in secao.subestruturas]
        self.assertEqual(subestruturas, [
            "Evidencia", "Hipotese", "TrechoCandidato", "Alteração", "ResultadoNo", "ResultadoTrecho",
            "FatorPrioridade",
        ])
        tabelas = [secao.entidade for secao in self.secoes.values()]
        tabelas += [sub for secao in self.secoes.values() for sub in secao.subestruturas.values()]
        campos = [campo for tabela in tabelas for campo in tabela.campos]
        self.assertEqual(len(campos), 177)
        self.assertEqual(sum(campo.enum is not None for campo in campos), 27)
        self.assertTrue(all(campo.enum for campo in campos if campo.enum is not None))
        self.assertEqual(sum(campo.obrigatorio == "condicional" for campo in campos), 3)

    def test_contrato_v1_atual_sem_linha_de_status_todas_as_secoes_v1(self):
        self.assertEqual({secao.versao for secao in self.secoes.values()}, {"v1"})
        self.assertEqual({secao.passo for secao in self.secoes.values()}, {None})

    def test_contrato_enum_da_tabela_enumeracoes_e_enum_em_linha_lidos(self):
        sensor = {campo.nome: campo for campo in self.secoes["2.4"].entidade.campos}
        self.assertEqual(sensor["status_comunicacao"].enum,
                         {"ativo", "intermitente", "sem_comunicacao", "desativado"})
        self.assertIsNone(sensor["tipo"].enum)  # `string` no contrato, `str` na dataclass
        evidencia = {campo.nome: campo for campo in self.secoes["2.7"].subestruturas["Evidencia"].campos}
        self.assertEqual(evidencia["tipo"].enum, {"leitura", "evento", "relato", "simulacao"})
        no = {campo.nome: campo for campo in self.secoes["2.2"].entidade.campos}
        self.assertEqual(no["tipo"].enum, {"junção", "reservatório", "tanque", "bomba_conexão"})
        fator = {campo.nome: campo for campo in self.secoes["2.13"].subestruturas["FatorPrioridade"].campos}
        self.assertTrue(fator["valor"].nulavel)  # tipo `float/string/null`
        self.assertIsNone(fator["peso"].nulavel)  # subestrutura sem coluna Nulável


class ContratoServicosTarefasTests(unittest.TestCase):
    """TOP-01: §5.4 e §5.5 em v2 × `src/domain/tarefas.py` (DEC-032, grupos m e n; AGENTS.md §3, regra 7)."""

    @classmethod
    def setUpClass(cls):
        cls.secoes = ler_secoes_de_servico(_contrato_real())

    @rastreia("AGENTS-3.7", "TOP-01")
    def test_contrato_secoes_5_4_e_5_5_v2_aplicada_iguais_as_dataclasses_de_tarefas(self):
        self.assertEqual({numero: (secao.versao, secao.passo) for numero, secao in self.secoes.items()
                          if numero in MAPA_SERVICOS}, {"5.4": ("v2", "TOP-01"), "5.5": ("v2", "TOP-01")})
        self.assertEqual(divergencias_dos_servicos(self.secoes), [])

    def test_contrato_secoes_de_servico_sem_tabela_e_sem_status_seguem_v1(self):
        self.assertEqual(list(self.secoes), ["5.1", "5.2", "5.3", "5.4", "5.5"])
        for numero in ("5.1", "5.2", "5.3"):
            with self.subTest(secao=numero):
                self.assertEqual((self.secoes[numero].versao, self.secoes[numero].tabela), ("v1", None))

    @rastreia("AGENTS-3.7", "TOP-01")
    def test_contrato_enums_v2_de_tarefa_e_de_artefato(self):
        tarefa = {campo.nome: campo for campo in self.secoes["5.4"].tabela.campos}
        self.assertEqual(len(tarefa), 22)
        self.assertEqual(tarefa["tipo"].enum, {
            "ingestao", "deteccao", "localizacao", "priorizacao", "simulacao", "treinamento", "backup",
            "liberacao_replay", "controle_replay", "avaliacao_hipoteses"})
        self.assertEqual(tarefa["estado"].enum, {"pendente", "executando", "concluida", "falhou",
                                                 "aguardando_nova_tentativa", "cancelada"})
        self.assertTrue(tarefa["heartbeat_em"].nulavel)
        artefato = {campo.nome: campo for campo in self.secoes["5.5"].tabela.campos}
        self.assertEqual(artefato["proveniencia"].enum, {"real", "simulado", "sintetico", "ilustrativo"})
        self.assertEqual(set(tarefas.TIPOS_TAREFA), tarefa["tipo"].enum)

    @rastreia("AGENTS-3.7", "TOP-01")
    def test_divergencia_tipo_de_tarefa_removido_do_contrato_acusada(self):
        texto = _trocar(_contrato_real(), "`controle_replay`, `avaliacao_hipoteses`) |", "`controle_replay`) |")
        self.assertEqual(divergencias_dos_servicos(ler_secoes_de_servico(texto)), [
            "5.4 Tarefa persistente (`AnalyticalTask`) × AnalyticalTask: campo `tipo`: valores do enum divergem "
            "(só no contrato: []; só na dataclass: ['avaliacao_hipoteses'])",
        ])

    def test_divergencia_proveniencia_v1_estimado_acusada(self):
        texto = _trocar(_contrato_real(), "| `proveniencia` | enum (`real`, `simulado`, `sintetico`, `ilustrativo`) |",
                        "| `proveniencia` | enum (`real`, `simulado`, `sintetico`, `estimado`) |")
        self.assertEqual(divergencias_dos_servicos(ler_secoes_de_servico(texto)), [
            "5.5 Metadados de artefato (`AnalysisArtifact`) × AnalysisArtifact: campo `proveniencia`: valores do "
            "enum divergem (só no contrato: ['estimado']; só na dataclass: ['ilustrativo'])",
        ])

    def test_divergencia_campo_opcional_virou_obrigatorio_acusada(self):
        texto = _trocar(_contrato_real(), "| `heartbeat_em` | datetime/null | ❌ |", "| `heartbeat_em` | datetime | ✅ |")
        self.assertEqual(divergencias_dos_servicos(ler_secoes_de_servico(texto)), [
            "5.4 Tarefa persistente (`AnalyticalTask`) × AnalyticalTask: campo `heartbeat_em`: "
            "Obrigatório ✅ exige sem default",
        ])

    @rastreia("AGENTS-3.7", "TOP-01")
    def test_divergencia_secao_de_servico_sem_status_v2_acusada(self):
        texto = _trocar(_contrato_real(), "> **Status de versão:** v2 aplicada (TOP-01). Provisória (DEC-032, grupo m;",
                        "> Provisória (DEC-032, grupo m;")
        self.assertEqual(divergencias_dos_servicos(ler_secoes_de_servico(texto)), [
            "5.4: sem 'v2 aplicada' no contrato, mas o domínio implementa a v2 (AnalyticalTask)",
        ])


class ContratoModelosDivergenciaPlantadaTests(unittest.TestCase):
    """Cada divergência plantada no texto do contrato (em memória) ou numa dataclass sintética é acusada."""

    def divergencias(self, texto):
        return divergencias_do_contrato(ler_contrato(texto))

    def assertAcusa(self, texto, esperadas):
        self.assertEqual(self.divergencias(texto), esperadas)

    @rastreia("AGENTS-3.7", "T00-13")
    def test_divergencia_valor_de_enum_removido_acusada(self):
        texto = _trocar(_contrato_real(), "`ativo`, `intermitente`, `sem_comunicacao`, `desativado`",
                        "`ativo`, `intermitente`, `sem_comunicacao`")
        self.assertAcusa(texto, [
            "2.4 Sensor × Sensor: campo `status_comunicacao`: valores do enum divergem "
            "(só no contrato: []; só na dataclass: ['desativado'])",
        ])

    def test_divergencia_valor_de_enum_em_linha_acrescentado_acusada(self):
        texto = _trocar(_contrato_real(), "enum (`leitura`, `evento`, `relato`, `simulacao`)",
                        "enum (`leitura`, `evento`, `relato`, `simulacao`, `inspecao`)")
        self.assertAcusa(texto, [
            "2.7 Evidencia × Evidencia: campo `tipo`: valores do enum divergem "
            "(só no contrato: ['inspecao']; só na dataclass: [])",
        ])

    @rastreia("AGENTS-3.7", "T00-13")
    def test_divergencia_obrigatoriedade_trocada_acusada(self):
        texto = _trocar(_contrato_real(), "| `nome` | string | ✅ | ❌ | — | Nome descritivo do setor |",
                        "| `nome` | string | ❌ | ❌ | — | Nome descritivo do setor |")
        self.assertAcusa(texto, ["2.1 Setor × Setor: campo `nome`: Obrigatório ❌ exige com default"])

    def test_divergencia_nulabilidade_trocada_acusada(self):
        texto = _trocar(_contrato_real(), "| `material` | string | ❌ | ✅ |", "| `material` | string | ❌ | ❌ |")
        self.assertAcusa(texto, ["2.3 Trecho × Trecho: campo `material`: Nulável ❌ exige não admitir None"])

    def test_divergencia_condicional_segue_a_nulabilidade(self):
        texto = _trocar(_contrato_real(), "| `elevacao_origem` | enum | Condicional¹ | ❌ |",
                        "| `elevacao_origem` | enum | Condicional¹ | ✅ |")
        self.assertAcusa(texto, [
            "2.2 Nó × No: campo `elevacao_origem`: Condicional e Nulável ✅ exige com default",
            "2.2 Nó × No: campo `elevacao_origem`: Nulável ✅ exige admitir None",
        ])

    @rastreia("AGENTS-3.7", "T00-13")
    def test_divergencia_campo_renomeado_e_campo_novo_acusados(self):
        texto = _trocar(_contrato_real(), "| `grandeza` | string |", "| `grandeza_medida` | string |")
        texto = _trocar(texto, "| `fonte` | string | ✅ | ❌ | — | Fonte de dados de origem |\n\n#### Enumerações\n\n"
                               "| Campo | Valores Permitidos |\n|---|---|\n| `origem` |",
                        "| `fonte` | string | ✅ | ❌ | — | Fonte de dados de origem |\n"
                        "| `serie_id` | string | ❌ | ✅ | — | Série de origem |\n\n#### Enumerações\n\n"
                        "| Campo | Valores Permitidos |\n|---|---|\n| `origem` |")
        self.assertAcusa(texto, [
            "2.5 Leitura × Leitura: campo `serie_id` do contrato ausente na dataclass",
            "2.12 RecomendaçãoSensor × RecomendacaoSensor: campo `grandeza_medida` do contrato ausente na dataclass",
            "2.12 RecomendaçãoSensor × RecomendacaoSensor: campo `grandeza` da dataclass ausente no contrato",
        ])

    def test_divergencia_enum_virou_string_acusada(self):
        texto = _trocar(_contrato_real(), "| `severidade` | enum | ✅ | ❌ | — | Nível de severidade |",
                        "| `severidade` | string | ✅ | ❌ | — | Nível de severidade |")
        texto = _trocar(texto, "| `severidade` | `informativo`, `atencao`, `alerta`, `critico` |\n", "")
        self.assertAcusa(texto, [
            "2.6 EventoOperacional × EventoOperacional: campo `severidade`: Literal na dataclass, "
            "mas não é enum no contrato",
        ])

    def test_divergencia_subestrutura_nova_sem_dataclass_acusada(self):
        texto = _trocar(_contrato_real(), "**TrechoCandidato:**",
                        "**TransicaoStatus:**\n\n| Campo | Tipo | Obrigatório | Descrição |\n|---|---|---|---|\n"
                        "| `status` | string | ✅ | Status |\n\n**TrechoCandidato:**")
        self.assertAcusa(texto, ["2.7: subestrutura `TransicaoStatus` do contrato sem dataclass mapeada"])

    @rastreia("AGENTS-3.7", "T00-13")
    def test_status_v2_aplicada_sem_mapeamento_v2_acusado(self):
        texto = _trocar(_contrato_real(), "### 2.1 Setor\n",
                        "### 2.1 Setor\n\n> **Status de versão:** v2 aplicada (TCV-02.a).\n")
        secoes = ler_contrato(texto)
        self.assertEqual((secoes["2.1"].versao, secoes["2.1"].passo), ("v2", "TCV-02.a"))
        erros = divergencias_do_contrato(secoes)
        self.assertEqual(len(erros), 1)
        self.assertTrue(erros[0].startswith("2.1 Setor: marcada 'v2 aplicada (TCV-02.a)', sem mapeamento v2"))

    def test_status_v2_aplicada_compara_com_o_mapa_v2(self):
        texto = _trocar(_contrato_real(), "### 2.1 Setor\n",
                        "### 2.1 Setor\n\n> **Status de versão:** v2 aplicada (TCV-02.a).\n")
        mapa = {"v1": MAPA_V1, "v2": {"2.1": ("Setor", "SetorV2", {})}}

        @dataclass(kw_only=True)
        class SetorV2:
            id: str
            nome: str
            fonte: str
            atualizado_em: datetime
            geometria_contorno: dict | None = None
            sistema_origem_id: str | None = None

        class ModuloV2:
            __name__ = "modulo_v2_sintetico"

        modulo = ModuloV2()
        for nome in dataclasses_do_modulo(models):
            setattr(modulo, nome, getattr(models, nome))
        modulo.SetorV2 = SetorV2
        self.assertEqual(divergencias_do_contrato(ler_contrato(texto), mapa, modulo), [])
        self.assertEqual(divergencias_do_contrato(ler_contrato(_contrato_real()), mapa, modulo), [])

    def test_status_v1_vigente_com_v2_proposta_compara_com_v1(self):
        texto = _trocar(_contrato_real(), "### 2.13 AvaliaçãoPrioridade\n",
                        "### 2.13 AvaliaçãoPrioridade\n\n> **Status de versão:** v1 vigente; v2 proposta (DEC-032), "
                        "aplicação na TCV-08.\n")
        secoes = ler_contrato(texto)
        self.assertEqual((secoes["2.13"].versao, secoes["2.13"].passo), ("v1", "TCV-08"))
        self.assertEqual(divergencias_do_contrato(secoes), [])

    def test_status_duplicado_rejeitado(self):
        texto = _trocar(_contrato_real(), "### 2.1 Setor\n",
                        "### 2.1 Setor\n\nv2 aplicada (TCV-02.a)\n\nv1 vigente; v2 proposta (DEC-032), aplicação na TCV-02.a\n")
        with self.assertRaises(ValueError):
            ler_contrato(texto)

    @rastreia("AGENTS-3.7", "T00-13")
    def test_divergencia_em_dataclass_sintetica_acusada(self):
        """Lado do modelo: uma dataclass divergente da tabela real da 2.1 é acusada campo a campo."""
        @dataclass(kw_only=True)
        class SetorDivergente:
            id: str
            fonte: str
            atualizado_em: datetime
            nome: str = "sem nome"
            geometria_contorno: dict = None
            sistema_origem_id: Literal["SAP", "GIS"] | None = None
            versao_topologia: str | None = None

        secao = ler_contrato(_contrato_real())["2.1"]
        self.assertEqual(divergencias_da_tabela(secao.entidade, SetorDivergente), [
            "2.1 Setor × SetorDivergente: campo `versao_topologia` da dataclass ausente no contrato",
            "2.1 Setor × SetorDivergente: campo `nome`: Obrigatório ✅ exige sem default",
            "2.1 Setor × SetorDivergente: campo `geometria_contorno`: Nulável ✅ exige admitir None",
            "2.1 Setor × SetorDivergente: campo `sistema_origem_id`: Literal na dataclass, mas não é enum no contrato",
        ])

    def test_divergencia_dataclass_ausente_no_modulo_acusada(self):
        mapa = {"v1": dict(MAPA_V1, **{"2.4": ("Sensor", "SensorRenomeado", {})}), "v2": {}}
        erros = divergencias_do_contrato(ler_contrato(_contrato_real()), mapa)
        self.assertEqual(erros, ["2.4 Sensor: dataclass `SensorRenomeado` ausente em src.domain.models"])

    def test_divergencia_secao_removida_acusada(self):
        texto = _contrato_real()
        inicio = texto.index("### 2.12 RecomendaçãoSensor")
        fim = texto.index("### 2.13 AvaliaçãoPrioridade")
        self.assertEqual(self.divergencias(texto[:inicio] + texto[fim:]),
                         ["2.12: seção mapeada ausente no contrato"])

    def test_guarda_sem_dependencia_nova_so_biblioteca_padrao(self):
        """O próprio teste só usa a biblioteca padrão, o tests/apoio.py e o src.domain.models."""
        import ast
        import sys

        arvore = ast.parse(Path(__file__).read_text(encoding="utf-8"))
        nomes = {alias.name.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.Import) for alias in no.names}
        nomes |= {no.module.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.ImportFrom) and no.module}
        self.assertEqual(nomes - frozenset(sys.stdlib_module_names), {"apoio", "src"})


if __name__ == "__main__":
    unittest.main()
