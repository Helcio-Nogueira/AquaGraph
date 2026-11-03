"""T00-14 (RNF-005): matriz CA → testes → resultado e relatório de aceite por marco.

Cobre `tools/matriz_ca.py` nos dois modos (cap. 2 §2.8.3; `docs/testing.md` §7.2) e o espelho
`config/marcos.toml` ↔ tabela 5.5.1 de `docs/plano/05-marcos.md`. Os cenários de estado (aprovado,
pulado, falha, erro, sem teste, alvo inválido) usam testes **sintéticos** gravados numa pasta
temporária fora do repositório, com uma cópia de `tests/apoio.py`; o catálogo de alvos é o real.
"""

import ast
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from unittest import mock

from apoio import PADRAO_ALVO, PADRAO_TAREFA, rastreia


ROOT = Path(__file__).resolve().parents[1]
REPOSITORIO = ROOT.parent
PLANO_MARCOS = REPOSITORIO / "docs" / "plano" / "05-marcos.md"


def carregar_ferramenta(nome):
    """Carrega implement/tools/<nome>.py pelo caminho, sem depender de um pacote `tools`."""
    nome_modulo = f"aquagraph_{nome}"
    especificacao = importlib.util.spec_from_file_location(nome_modulo, ROOT / "tools" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(especificacao)
    sys.modules[nome_modulo] = modulo
    especificacao.loader.exec_module(modulo)
    return modulo


matriz_ca = carregar_ferramenta("matriz_ca")


# --------------------------------------------------------------------------------------------
# Testes sintéticos (gravados numa pasta temporária; nenhum deles é do produto)
# --------------------------------------------------------------------------------------------

SINTETICO_ESTADOS = '''
"""Testes SINTÉTICOS do test_matriz_ca (T00-14): cada um produz um estado conhecido."""
import unittest
from apoio import rastreia


class EstadosTests(unittest.TestCase):
    @rastreia("CA-001", "T02-07")
    def test_aprovado(self):
        print("saída capturada pelo buffer")

    @rastreia("CA-002", "T03-05")
    def test_pulado(self):
        self.skipTest("motivo sintético do pulo")

    @rastreia("CA-003", "T03-06")
    def test_falha(self):
        self.fail("falha sintética")

    @rastreia("CA-004", "T02-03")
    def test_erro(self):
        raise RuntimeError("erro sintético")

    @rastreia("CA-006", "T05-07")
    def test_subteste_falha(self):
        for indice in range(2):
            with self.subTest(indice=indice):
                self.assertEqual(indice, 0)

    def test_sem_rastreio(self):
        raise AssertionError("não anotado: a ferramenta não deve executá-lo")


class SetUpClassPuladoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raise unittest.SkipTest("PostgreSQL indisponível (sintético)")

    @rastreia("CA-007", "T04-06")
    def test_pula_na_classe(self):
        pass


class MixinRastreado:
    @rastreia("CA-008", "T06-05")
    def test_herdado(self):
        self.assertTrue(True)


class HerdeiroUmTests(MixinRastreado, unittest.TestCase):
    pass


class HerdeiroDoisTests(MixinRastreado, unittest.TestCase):
    pass


class AprovadoMaisPuladoTests(unittest.TestCase):
    @rastreia("CA-009", "T07-07")
    def test_aprovado(self):
        pass

    @rastreia("CA-009", "T07-07")
    @unittest.skip("pulado sintético por decorador")
    def test_pulado_por_decorador(self):
        pass


@rastreia("CA-005", "T01-10")
def test_fora_de_classe():
    pass
'''

SINTETICO_QUEBRADO = '''
"""Teste SINTÉTICO cujo módulo não importa."""
import unittest
from apoio import rastreia
import modulo_inexistente_do_teste_sintetico


class QuebradoTests(unittest.TestCase):
    @rastreia("CA-010", "T08-06")
    def test_nunca_roda(self):
        pass
'''

SINTETICO_INVALIDO = '''
"""Testes SINTÉTICOS com alvo inexistente no catálogo."""
import unittest
from apoio import rastreia


class InvalidoTests(unittest.TestCase):
    @rastreia("CA-999", "T00-14")
    def test_alvo_inexistente(self):
        pass

    @rastreia("CA-001", "T02-07")
    def test_valido(self):
        pass
'''

MARCOS_SINTETICOS = '''
[meta]
fonte = "sintético (test_matriz_ca)"

[marcos.M0]
objetivo = "linha de base"
passos = 1
texto_5_5_1 = "—"
cas_saida = []

[marcos.M1]
objetivo = "aprovado"
passos = 1
texto_5_5_1 = "CA-001"
cas_saida = ["CA-001"]

[marcos.M2]
objetivo = "pulado"
passos = 1
texto_5_5_1 = "CA-002"
cas_saida = ["CA-002"]

[marcos.M3]
objetivo = "falha"
passos = 1
texto_5_5_1 = "CA-003"
cas_saida = ["CA-003"]

[marcos.M4]
objetivo = "erro"
passos = 1
texto_5_5_1 = "CA-004"
cas_saida = ["CA-004"]

[marcos.M5]
objetivo = "sem teste"
passos = 1
texto_5_5_1 = "CA-011"
cas_saida = ["CA-011"]

[marcos.M6]
objetivo = "pulado no setUpClass"
passos = 1
texto_5_5_1 = "CA-007"
cas_saida = ["CA-007"]

[marcos.M7]
objetivo = "mixin herdado aprovado"
passos = 1
texto_5_5_1 = "CA-008"
cas_saida = ["CA-008"]

[marcos.M8]
objetivo = "um aprovado e um pulado"
passos = 1
texto_5_5_1 = "CA-009"
cas_saida = ["CA-009"]

[marcos.M9]
objetivo = "módulo que não importa"
passos = 1
texto_5_5_1 = "CA-010"
cas_saida = ["CA-010"]

[marcos.M10]
objetivo = "função fora de TestCase"
passos = 1
texto_5_5_1 = "CA-005"
cas_saida = ["CA-005"]

[marcos.M11]
objetivo = "subteste com falha"
passos = 1
texto_5_5_1 = "CA-006"
cas_saida = ["CA-006"]

[marcos.M12]
objetivo = "herda as saídas do M2"
passos = 1
texto_5_5_1 = "CA-001"
cas_saida = ["CA-001"]
inclui_saidas_de = ["M2"]
'''


def criar_espaco(raiz, arquivos):
    """Grava `tests/` (com cópia de apoio.py e os arquivos dados) e `config/marcos.toml` em `raiz`."""
    raiz = Path(raiz)
    testes = raiz / "tests"
    testes.mkdir(parents=True)
    shutil.copyfile(ROOT / "tests" / "apoio.py", testes / "apoio.py")
    for nome, conteudo in arquivos.items():
        (testes / nome).write_text(textwrap.dedent(conteudo).lstrip(), encoding="utf-8")
    (raiz / "config").mkdir()
    (raiz / "config" / "marcos.toml").write_text(MARCOS_SINTETICOS, encoding="utf-8")
    return testes, raiz / "config" / "marcos.toml"


def executar_principal(argumentos):
    """Roda `matriz_ca.principal` sem poluir a saída da suíte; devolve (código, texto impresso)."""
    saida, erros = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
        codigo = matriz_ca.principal(argumentos)
    return codigo, saida.getvalue() + erros.getvalue()


_ESPACO = {}


def espaco_estados():
    """Espaço sintético com os estados conhecidos, executado uma vez por processo."""
    if not _ESPACO:
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph_matriz_")
        testes, marcos = criar_espaco(temporaria.name, {
            "test_sintetico_estados.py": SINTETICO_ESTADOS,
            "test_sintetico_quebrado.py": SINTETICO_QUEBRADO,
        })
        catalogo = matriz_ca.ler_catalogo(REPOSITORIO)
        anotacoes = matriz_ca.coletar_anotacoes(testes)
        execucao = matriz_ca.executar_testes(testes, anotacoes)
        _ESPACO.update(
            temporaria=temporaria,
            testes=testes,
            marcos_toml=marcos,
            marcos=matriz_ca.ler_marcos(marcos, catalogo),
            catalogo=catalogo,
            execucao=execucao,
            matriz=matriz_ca.montar_matriz(catalogo, anotacoes, execucao),
        )
    return _ESPACO


def tearDownModule():
    if _ESPACO:
        _ESPACO["temporaria"].cleanup()
        _ESPACO.clear()


def celulas_da_tabela_5_5_1():
    """Linhas da tabela 5.5.1 do plano: {marco: (objetivo, passos, cas_de_saida)}."""
    linhas = PLANO_MARCOS.read_text(encoding="utf-8").splitlines()
    inicio = linhas.index("#### 5.5.1 Visão geral")
    tabela = {}
    for linha in linhas[inicio + 1:]:
        if linha.startswith("####"):
            break
        if re.match(r"^\| M\d+ \|", linha):
            celulas = [celula.strip() for celula in linha.strip().strip("|").split("|")]
            tabela[celulas[0]] = (celulas[1], int(celulas[2]), celulas[3])
    return tabela


def cas_citados(texto):
    """CAs citados numa célula, com intervalos `CA-047…CA-054` expandidos."""
    citados = set()
    for inicio, fim in re.findall(r"CA-(\d{3})(?:…|\.\.\.)CA-(\d{3})", texto):
        citados |= {f"CA-{numero:03d}" for numero in range(int(inicio), int(fim) + 1)}
    citados |= set(re.findall(r"CA-\d{3}", texto))
    return citados


# --------------------------------------------------------------------------------------------
# Catálogo de alvos e padrões
# --------------------------------------------------------------------------------------------

class CatalogoEPadroesTests(unittest.TestCase):
    def test_padroes_alvo_e_tarefa_iguais_aos_de_apoio(self):
        self.assertEqual(matriz_ca.PADRAO_ALVO.pattern, PADRAO_ALVO.pattern)
        self.assertEqual(matriz_ca.PADRAO_TAREFA.pattern, PADRAO_TAREFA.pattern)

    def test_catalogo_real_cas_rnfs_e_regras_agents_completos(self):
        catalogo = matriz_ca.ler_catalogo(REPOSITORIO)
        cas = {f"CA-{n:03d}" for n in [*range(1, 23), *range(37, 55)]}
        rnfs = {f"RNF-{n:03d}" for n in range(1, 15)}
        regras = {f"AGENTS-3.{n}" for n in range(1, 10)}
        self.assertEqual(set(catalogo), cas | rnfs | regras)
        self.assertNotIn("CA-999", catalogo)
        self.assertNotIn("CA-023", catalogo)
        self.assertEqual(catalogo["CA-001"], "Contexto único da Net3")
        self.assertEqual(catalogo["AGENTS-3.4"], "Isolamento do EPANET")
        self.assertEqual(list(catalogo)[:2], ["CA-001", "CA-002"])
        self.assertEqual(list(catalogo)[-1], "AGENTS-3.9")

    def test_catalogo_documento_ausente_rejeita(self):
        with tempfile.TemporaryDirectory() as vazia:
            with self.assertRaisesRegex(matriz_ca.ErroMatriz, "validacao.md"):
                matriz_ca.ler_catalogo(vazia)

    def test_destino_padrao_aceite_por_marco_e_matriz_informativa(self):
        self.assertEqual(matriz_ca.destino_padrao("M3"), ROOT / "reports" / "aceite" / "M3.md")
        self.assertEqual(matriz_ca.destino_padrao(None), ROOT / "reports" / "matriz-ca.md")

    def test_ferramenta_sem_dependencia_nova_so_biblioteca_padrao(self):
        arvore = ast.parse((ROOT / "tools" / "matriz_ca.py").read_text(encoding="utf-8"))
        nomes = {alias.name.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.Import) for alias in no.names}
        nomes |= {no.module.split(".")[0] for no in ast.walk(arvore) if isinstance(no, ast.ImportFrom) and no.module}
        self.assertEqual(nomes - set(sys.stdlib_module_names), set())


# --------------------------------------------------------------------------------------------
# config/marcos.toml ↔ tabela 5.5.1
# --------------------------------------------------------------------------------------------

class MarcosTomlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogo = matriz_ca.ler_catalogo(REPOSITORIO)
        cls.marcos = matriz_ca.ler_marcos(matriz_ca.MARCOS, cls.catalogo)
        cls.tabela = celulas_da_tabela_5_5_1()

    def test_marcos_toml_real_espelha_tabela_5_5_1(self):
        self.assertEqual(list(self.marcos), [f"M{n}" for n in range(17)])
        self.assertEqual(set(self.marcos), set(self.tabela))
        for marco_id, (objetivo, passos, texto) in self.tabela.items():
            with self.subTest(marco=marco_id):
                marco = self.marcos[marco_id]
                self.assertEqual(marco.objetivo, objetivo)
                self.assertEqual(marco.passos, passos)
                self.assertEqual(marco.texto_5_5_1, texto)
        self.assertEqual(sum(marco.passos for marco in self.marcos.values()), 189)

    def test_marcos_toml_real_cas_citados_na_celula_cobertos(self):
        for marco_id, marco in self.marcos.items():
            with self.subTest(marco=marco_id):
                self.assertEqual(set(marco.cas_saida) | set(marco.documentais), cas_citados(marco.texto_5_5_1))
                for ca in marco.qualificadores:
                    self.assertRegex(marco.texto_5_5_1, re.escape(ca) + r" \(")

    def test_marcos_toml_real_m0_sem_ca_de_saida(self):
        self.assertEqual(matriz_ca.cas_de_saida(self.marcos, "M0"), ())
        self.assertIn("RNF-001", self.marcos["M0"].texto_5_5_1)

    def test_marcos_toml_real_m14_herda_saidas_de_m1_a_m13(self):
        saidas = set(matriz_ca.cas_de_saida(self.marcos, "M14"))
        esperado = {"CA-038", "CA-044", "CA-053"}
        for numero in range(1, 14):
            esperado |= set(self.marcos[f"M{numero}"].cas_saida)
        self.assertEqual(saidas, esperado)
        self.assertNotIn("CA-011", saidas)  # F09 (M16) vem depois do M14
        self.assertEqual(matriz_ca.cas_de_saida(self.marcos, "M15"), ("CA-050",))

    def test_marcos_toml_invalido_rejeita(self):
        base = 'objetivo = "x"\npassos = 1\ntexto_5_5_1 = "x"\n'
        casos = {
            "CA inexistente": f'[marcos.M1]\n{base}cas_saida = ["CA-999"]\n',
            "não é CA": f'[marcos.M1]\n{base}cas_saida = ["RNF-001"]\n',
            "campo desconhecido": f'[marcos.M1]\n{base}cas_saida = []\nextra = 1\n',
            "falta cas_saida": f'[marcos.M1]\n{base}',
            "marco mal nomeado": f'[marcos.X1]\n{base}cas_saida = []\n',
            "inclui inexistente": f'[marcos.M1]\n{base}cas_saida = []\ninclui_saidas_de = ["M7"]\n',
            "qualificador fora": f'[marcos.M1]\n{base}cas_saida = ["CA-001"]\nqualificadores = {{ "CA-002" = "x" }}\n',
            "TOML quebrado": "[marcos.M1\n",
        }
        with tempfile.TemporaryDirectory() as pasta:
            for nome, conteudo in casos.items():
                with self.subTest(caso=nome):
                    arquivo = Path(pasta) / "marcos.toml"
                    arquivo.write_text(conteudo, encoding="utf-8")
                    with self.assertRaises(matriz_ca.ErroMatriz):
                        matriz_ca.ler_marcos(arquivo, self.catalogo)


# --------------------------------------------------------------------------------------------
# Coleta por ast
# --------------------------------------------------------------------------------------------

class ColetaAnotacoesTests(unittest.TestCase):
    def test_coleta_ast_classifica_alvos_tarefas_e_invalidos_sem_importar(self):
        fonte = '''
        import modulo_que_nao_existe   # a coleta não importa o arquivo
        import apoio
        from apoio import rastreia

        ALVOS = ("CA-001",)


        class ColetaTests:
            @rastreia("RNF-002", "TOP-06.d")
            @apoio.rastreia("AGENTS-3.1", "AGENTS-3.9", "T00-12", "AGENTS-3.1")
            def test_empilhado(self):
                pass

            @rastreia(*ALVOS)
            def test_nao_literal(self):
                pass

            @rastreia("CA-001", "XYZ-1")
            def test_identificador_desconhecido(self):
                pass

            class Interna:
                @rastreia("CA-002", "T03-05")
                def test_interno(self):
                    pass

            def test_sem_anotacao(self):
                pass
        '''
        with tempfile.TemporaryDirectory() as pasta:
            (Path(pasta) / "test_coleta.py").write_text(textwrap.dedent(fonte), encoding="utf-8")
            (Path(pasta) / "fora_do_padrao.py").write_text('@rastreia("CA-003")\ndef test_x(): pass\n', encoding="utf-8")
            anotacoes = {a.qualname: a for a in matriz_ca.coletar_anotacoes(pasta)}
        self.assertEqual(
            set(anotacoes),
            {"ColetaTests.test_empilhado", "ColetaTests.test_nao_literal",
             "ColetaTests.test_identificador_desconhecido", "ColetaTests.Interna.test_interno"},
        )
        empilhado = anotacoes["ColetaTests.test_empilhado"]
        self.assertEqual(empilhado.alvos, ("RNF-002", "AGENTS-3.1", "AGENTS-3.9"))
        self.assertEqual(empilhado.tarefas, ("TOP-06.d", "T00-12"))
        self.assertEqual(empilhado.invalidos, ())
        self.assertEqual(empilhado.modulo, "test_coleta")
        self.assertEqual(anotacoes["ColetaTests.test_nao_literal"].invalidos, (("*ALVOS", "argumento não literal"),))
        self.assertEqual(
            anotacoes["ColetaTests.test_identificador_desconhecido"].invalidos,
            (("XYZ-1", "identificador fora dos formatos aceitos"),),
        )
        self.assertEqual(anotacoes["ColetaTests.Interna.test_interno"].alvos, ("CA-002",))

    def test_coleta_testes_reais_inclui_guardas_de_arquitetura_e_contrato(self):
        anotacoes = matriz_ca.coletar_anotacoes(ROOT / "tests")
        alvos = {alvo for anotacao in anotacoes for alvo in anotacao.alvos}
        modulos = {anotacao.modulo for anotacao in anotacoes}
        self.assertTrue({"test_arquitetura", "test_contrato_modelos"} <= modulos, modulos)
        self.assertTrue({"AGENTS-3.4", "AGENTS-3.7", "RNF-002", "RNF-004"} <= alvos, alvos)
        self.assertEqual([a for a in anotacoes if a.invalidos], [])

    def test_execucao_recursiva_alem_do_limite_rejeita(self):
        anotacao = matriz_ca.Anotacao(ROOT / "tests" / "test_x.py", "X.test_y", 1, ("CA-001",), (), ())
        with mock.patch.dict(os.environ, {matriz_ca.VARIAVEL_PROFUNDIDADE: str(matriz_ca.PROFUNDIDADE_MAXIMA)}):
            with self.assertRaisesRegex(matriz_ca.ErroMatriz, "recursão"):
                matriz_ca.executar_testes(ROOT / "tests", [anotacao])


# --------------------------------------------------------------------------------------------
# Execução e modo informativo (sem --marco)
# --------------------------------------------------------------------------------------------

class ModoInformativoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.espaco = espaco_estados()
        cls.matriz = cls.espaco["matriz"]

    @rastreia("RNF-005", "T00-14")
    def test_execucao_sintetica_estado_de_cada_teste_anotado(self):
        estados = {t["id"]: t["estado"] for t in self.espaco["execucao"]["testes"]}
        self.assertEqual(estados, {
            "test_sintetico_estados.EstadosTests.test_aprovado": "passou",
            "test_sintetico_estados.EstadosTests.test_pulado": "pulado",
            "test_sintetico_estados.EstadosTests.test_falha": "falhou",
            "test_sintetico_estados.EstadosTests.test_erro": "erro",
            "test_sintetico_estados.EstadosTests.test_subteste_falha": "falhou",
            "test_sintetico_estados.SetUpClassPuladoTests.test_pula_na_classe": "pulado",
            "test_sintetico_estados.HerdeiroUmTests.test_herdado": "passou",
            "test_sintetico_estados.HerdeiroDoisTests.test_herdado": "passou",
            "test_sintetico_estados.AprovadoMaisPuladoTests.test_aprovado": "passou",
            "test_sintetico_estados.AprovadoMaisPuladoTests.test_pulado_por_decorador": "pulado",
        })
        self.assertIn("test_sintetico_quebrado", self.espaco["execucao"]["erros_importacao"])

    @rastreia("RNF-005", "T00-14")
    def test_matriz_estado_por_alvo_sem_teste_pulado_e_reprovado(self):
        esperado = {
            "CA-001": "passou", "CA-002": "pulado", "CA-003": "falhou", "CA-004": "falhou",
            "CA-005": "falhou", "CA-006": "falhou", "CA-007": "pulado", "CA-008": "passou",
            "CA-009": "pulado", "CA-010": "falhou", "CA-011": "sem teste", "RNF-005": "sem teste",
            "AGENTS-3.5": "sem teste",
        }
        for alvo, estado in esperado.items():
            with self.subTest(alvo=alvo):
                self.assertEqual(self.matriz.estado_do_alvo(alvo), estado)
        nao_executado = {t.id: (t.estado, t.motivo) for t in self.matriz.por_alvo["CA-005"]}
        self.assertEqual(nao_executado["test_sintetico_estados.test_fora_de_classe"][0], "não executado")
        quebrado = self.matriz.por_alvo["CA-010"][0]
        self.assertEqual(quebrado.estado, "erro")
        self.assertIn("modulo_inexistente_do_teste_sintetico", quebrado.motivo)
        self.assertEqual(self.matriz.invalidos, ())

    @rastreia("RNF-005", "T00-14")
    def test_relatorio_informativo_lista_sem_teste_e_pulados_com_motivo(self):
        relatorio = matriz_ca.gerar_relatorio(self.matriz, pasta_testes=self.espaco["testes"])
        self.assertIn("Modo informativo (sem `--marco`): saída 0.", relatorio)
        self.assertRegex(relatorio, r"\| CA-011 \| [^\n]*\| — \| — \| sem teste \|")
        secao_pulados = relatorio.split("## 3. Testes pulados", 1)[1].split("## 4.", 1)[0]
        self.assertIn("`test_sintetico_estados.EstadosTests.test_pulado` | CA-002 | motivo sintético do pulo", secao_pulados)
        self.assertIn("PostgreSQL indisponível (sintético)", secao_pulados)
        self.assertIn("pulado sintético por decorador", secao_pulados)
        self.assertIn("falha sintética", relatorio)
        self.assertNotIn("fora do marco", relatorio)

    @rastreia("RNF-005", "T00-14")
    def test_principal_sem_marco_com_falhas_grava_relatorio_e_sai_zero(self):
        with tempfile.TemporaryDirectory() as pasta:
            destino = Path(pasta) / "sub" / "matriz.md"
            codigo, impresso = executar_principal([
                "--testes", str(self.espaco["testes"]), "--marcos", str(self.espaco["marcos_toml"]),
                "--saida", str(destino),
            ])
            conteudo = destino.read_bytes()
        self.assertEqual(codigo, 0, impresso)
        self.assertIn("modo informativo (saída 0)", impresso)
        self.assertFalse(conteudo.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", conteudo)
        self.assertIn("# Matriz CA → testes → resultado (informativa)", conteudo.decode("utf-8"))


# --------------------------------------------------------------------------------------------
# Modo marco (--marco Mx)
# --------------------------------------------------------------------------------------------

class ModoMarcoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.espaco = espaco_estados()
        cls.matriz = cls.espaco["matriz"]
        cls.marcos = cls.espaco["marcos"]

    def motivos(self, marco_id):
        return matriz_ca.avaliar_marco(self.matriz, matriz_ca.cas_de_saida(self.marcos, marco_id))

    @rastreia("RNF-005", "T00-14")
    def test_marco_sem_ca_de_saida_com_falhas_fora_dele_aprovado(self):
        self.assertEqual(self.motivos("M0"), [])
        relatorio = matriz_ca.gerar_relatorio(self.matriz, self.marcos, "M0", self.espaco["testes"])
        self.assertIn("**Resultado: aprovado (saída 0).** CAs de saída: nenhum CA de saída.", relatorio)
        self.assertRegex(relatorio, r"\| CA-003 \| [^\n]*\| fora do marco \| [^\n]*\| falhou \|")

    @rastreia("RNF-005", "T00-14")
    def test_marco_ca_de_saida_aprovado_inclusive_por_mixin_aprovado(self):
        self.assertEqual(self.motivos("M1"), [])
        self.assertEqual(self.motivos("M7"), [])

    @rastreia("RNF-005", "T00-14")
    def test_marco_ca_de_saida_com_teste_pulado_reprovado(self):
        for marco_id, ca in (("M2", "CA-002"), ("M6", "CA-007"), ("M8", "CA-009"), ("M12", "CA-002")):
            with self.subTest(marco=marco_id):
                self.assertEqual(self.motivos(marco_id), [f"{ca}: CA de saída com teste pulado"])

    @rastreia("RNF-005", "T00-14")
    def test_marco_ca_de_saida_com_falha_erro_ou_nao_executado_reprovado(self):
        for marco_id, ca in (("M3", "CA-003"), ("M4", "CA-004"), ("M9", "CA-010"), ("M10", "CA-005"), ("M11", "CA-006")):
            with self.subTest(marco=marco_id):
                self.assertEqual(
                    self.motivos(marco_id),
                    [f"{ca}: CA de saída sem teste aprovado (falha, erro ou não executado)"],
                )

    @rastreia("RNF-005", "T00-14")
    def test_marco_ca_de_saida_sem_teste_reprovado(self):
        self.assertEqual(self.motivos("M5"), ["CA-011: CA de saída sem teste"])
        relatorio = matriz_ca.gerar_relatorio(self.matriz, self.marcos, "M5", self.espaco["testes"])
        self.assertIn("**Resultado: reprovado (saída 1).**", relatorio)
        self.assertRegex(relatorio, r"\| CA-011 \| [^\n]*\| — \| — \| \*\*sem teste\*\* \|")

    @rastreia("RNF-005", "T00-14")
    def test_principal_com_marco_codigos_de_saida_zero_um_e_dois(self):
        comum = ["--testes", str(self.espaco["testes"]), "--marcos", str(self.espaco["marcos_toml"])]
        with tempfile.TemporaryDirectory() as pasta:
            codigo_m1, impresso_m1 = executar_principal([*comum, "--marco", "M1", "--saida", str(Path(pasta) / "M1.md")])
            codigo_m2, impresso_m2 = executar_principal([*comum, "--marco", "M2", "--saida", str(Path(pasta) / "M2.md")])
            aceite_m2 = (Path(pasta) / "M2.md").read_text(encoding="utf-8")
        codigo_m99, impresso_m99 = executar_principal([*comum, "--marco", "M99", "--saida", "-"])
        self.assertEqual(codigo_m1, 0, impresso_m1)
        self.assertEqual(codigo_m2, 1, impresso_m2)
        self.assertIn("CA-002: CA de saída com teste pulado", impresso_m2)
        self.assertIn("# Relatório de aceite — M2", aceite_m2)
        self.assertEqual(codigo_m99, 2)
        self.assertIn("marco inexistente", impresso_m99)


# --------------------------------------------------------------------------------------------
# Alvo inválido (qualquer modo)
# --------------------------------------------------------------------------------------------

class AlvoInvalidoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporaria = tempfile.TemporaryDirectory(prefix="aquagraph_matriz_invalido_")
        cls.testes, cls.marcos_toml = criar_espaco(cls.temporaria.name, {"test_sintetico_invalido.py": SINTETICO_INVALIDO})

    @classmethod
    def tearDownClass(cls):
        cls.temporaria.cleanup()

    @rastreia("RNF-005", "T00-14")
    def test_alvo_inexistente_listado_como_alvo_invalido_nos_dois_modos(self):
        comum = ["--testes", str(self.testes), "--marcos", str(self.marcos_toml)]
        destino_informativo = Path(self.temporaria.name) / "matriz.md"
        destino_marco = Path(self.temporaria.name) / "M1.md"
        codigo_informativo, _ = executar_principal([*comum, "--saida", str(destino_informativo)])
        codigo_marco, impresso_marco = executar_principal([*comum, "--marco", "M1", "--saida", str(destino_marco)])
        for destino in (destino_informativo, destino_marco):
            with self.subTest(relatorio=destino.name):
                texto = destino.read_text(encoding="utf-8")
                self.assertRegex(texto, r"\| `CA-999` \| `test_sintetico_invalido\.InvalidoTests\.test_alvo_inexistente` \| "
                                        r"`test_sintetico_invalido\.py:\d+` \| alvo inválido: alvo inexistente no catálogo \|")
        self.assertEqual(codigo_informativo, 0)
        self.assertEqual(codigo_marco, 1, impresso_marco)  # CA-001 (saída do M1) passou; o alvo inválido reprova
        self.assertIn("alvo inválido CA-999", impresso_marco)


# --------------------------------------------------------------------------------------------
# Linha de base real do M0
# --------------------------------------------------------------------------------------------

class LinhaDeBaseM0Tests(unittest.TestCase):
    """Roda a ferramenta sobre implement/tests de verdade (inclui este arquivo).

    Este teste NÃO leva `@rastreia`: a ferramenta executa os testes anotados, e um teste anotado que
    chamasse a ferramenta sobre a própria pasta entraria em recursão (barrada por
    `PROFUNDIDADE_MAXIMA`). Os testes anotados acima usam pastas sintéticas.
    """

    def test_linha_de_base_m0_real_cas_de_produto_sem_teste_sai_zero(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph_aceite_m0_") as pasta:
            destino = Path(pasta) / "M0.md"
            ambiente = dict(os.environ, PYTHONIOENCODING="utf-8")
            ambiente.pop(matriz_ca.VARIAVEL_PROFUNDIDADE, None)
            processo = subprocess.run(
                [sys.executable, "-B", "tools/matriz_ca.py", "--marco", "M0", "--saida", str(destino)],
                cwd=ROOT, env=ambiente, capture_output=True, text=True, encoding="utf-8", timeout=600,
            )
            relatorio = destino.read_text(encoding="utf-8") if destino.is_file() else ""
        self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)
        self.assertIn("marco M0 aprovado (saída 0)", processo.stdout)
        self.assertIn("**Resultado: aprovado (saída 0).**", relatorio)
        for ca in ("CA-001", "CA-022", "CA-038", "CA-054"):   # CA-037 tem teste desde a TOP-01
            self.assertRegex(relatorio, rf"\| {ca} \| [^\n]*\| fora do marco \| — \| — \| sem teste \|")
        self.assertRegex(relatorio, r"\| AGENTS-3\.4 \| [^\n]*\| passou \|")
        self.assertRegex(relatorio, r"\| AGENTS-3\.7 \| [^\n]*\| passou \|")
        self.assertRegex(relatorio, r"\| RNF-005 \| [^\n]*test_matriz_ca\.[^\n]*\| passou \|")
        self.assertIn("| Testes pulados | 0 |", relatorio)
        self.assertIn("| Alvos inválidos | 0 |", relatorio)
        self.assertNotIn("test_linha_de_base_m0", relatorio)


if __name__ == "__main__":
    unittest.main()
