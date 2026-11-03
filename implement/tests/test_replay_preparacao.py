"""TNET3-08 (cap. 2 §2.5.1 e §2.5.3; DEC-041, itens 5 e 6; spec F11 §6.1 e §8): preparação validada e importação.

- `carregar_preparacao` aceita `reference-v1` (169 amostras, 97 nós, 119 ligações, 16.393 linhas de nó e
  20.111 de ligação) com `manifest_sha256` = SHA-256 dos bytes LF (`331762ce…`) em qualquer quebra de linha,
  sem regravar nada, e recusa status ≠ `passed`, hash divergente, contagem errada, índices não contíguos e
  as demais divergências do contrato do replay.
- `preparation.py` grava os JSON com LF (DEC-041, item 5): uma preparação nova, gerada aqui num diretório
  temporário, é aceita e tem o hash do manifesto igual ao dos bytes em disco.
- `ContratoPreparacoes` é o **mixin de contrato** da porta `PreparationRepository` (`src/persistence/ports.py`):
  roda aqui contra a memória e, no `test_pg_repositorios.py`, contra o PostgreSQL. Reimportação recusada
  sem efeito (CA-040) e rollback total.

As preparações "sintéticas" deste arquivo são **dados de teste**: recortes das primeiras amostras de
`reference-v1` (valores simulados reais do artefato) com um manifesto novo, gerados num diretório temporário;
não são mocks do produto nem medição real. Nada é escrito no repositório.
"""

import csv
import dataclasses
from datetime import datetime, timedelta, timezone
import fnmatch
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid

from apoio import IMPLEMENT, rastreia
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import PreparationRepository, Repositorios
from src.replay.preparacao import (
    ARQUIVO_MANIFESTO, PreparacaoInvalida, PreparacaoJaRegistrada, PreparacaoValidada, carregar_preparacao,
    sha256_manifesto,
)
from src.simulation.preparation import prepare_reference


REFERENCIA = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"
REFERENCIA_NET3 = IMPLEMENT / "data" / "reference" / "net3"
MANIFESTO_SHA256_LF = "331762ceaf04c7dc16dc19845b0b50bdcbead67f11fb9035e17117d03505c845"   # DEC-041, item 5
CONTAGENS_REFERENCIA = {"samples": 169, "nodes": 97, "links": 119, "node_rows": 16393, "link_rows": 20111}
MANIFESTOS_VERSIONADOS = ("data/prepared/net3/reference-v1/manifest.json",
                          "data/reference/net3/validation/manifest.json")
CSVS = ("samples.csv", "nodes.csv", "links.csv")


# --------------------------------------------------------------------------------------------------
# Preparações sintéticas de teste (recortes de reference-v1 com manifesto novo)


def _ler_csv(caminho: Path) -> list[list[str]]:
    with open(caminho, encoding="utf-8", newline="") as arquivo:
        return list(csv.reader(arquivo))


_RECORTES: dict[tuple[str, int], list[list[str]]] = {}


def _recorte_da_referencia(nome: str, amostras: int) -> list[list[str]]:
    """Cabeçalho e linhas das `amostras` primeiras amostras de um CSV de reference-v1 (lido uma vez; cópia)."""
    if (nome, amostras) not in _RECORTES:
        linhas = _ler_csv(REFERENCIA / nome)
        _RECORTES[(nome, amostras)] = [linhas[0]] + [linha for linha in linhas[1:] if int(linha[0]) < amostras]
    return [list(linha) for linha in _RECORTES[(nome, amostras)]]


def _gravar_csv(caminho: Path, linhas: list[list[str]]) -> None:
    with open(caminho, "w", encoding="utf-8", newline="") as arquivo:
        csv.writer(arquivo, lineterminator="\r\n").writerows(linhas)   # como o preparation.py (csv padrão)


def _sha(caminho: Path) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def gravar_manifesto(diretorio: Path, manifesto: dict, *, crlf: bool = False) -> None:
    texto = json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n"
    (diretorio / ARQUIVO_MANIFESTO).write_bytes(texto.replace("\n", "\r\n" if crlf else "\n").encode("utf-8"))


def preparacao_sintetica(destino: Path, *, amostras: int = 3, preparacao_id: str | None = None,
                         ajustar_linhas=None, ajustar_manifesto=None, crlf: bool = False) -> Path:
    """Diretório de preparação de teste com as `amostras` primeiras amostras de `reference-v1`.

    `ajustar_linhas(nome, linhas)` altera as linhas (com cabeçalho) de um CSV antes do hash; o manifesto
    lista os hashes e as contagens dos arquivos gravados, e `ajustar_manifesto(manifesto)` o altera por último.
    """
    destino = Path(destino)
    destino.mkdir(parents=True)
    for nome in CSVS:
        linhas = _recorte_da_referencia(nome, amostras)
        if ajustar_linhas is not None:
            linhas = ajustar_linhas(nome, linhas)
        _gravar_csv(destino / nome, linhas)
    shutil.copyfile(REFERENCIA / "scenario.json", destino / "scenario.json")
    manifesto = json.loads((REFERENCIA / ARQUIVO_MANIFESTO).read_text(encoding="utf-8"))
    manifesto["id"] = preparacao_id or f"net3-preparation-teste-{uuid.uuid4().hex}"
    nos = {linha[2] for linha in _recorte_da_referencia("nodes.csv", 1)[1:]}
    ligacoes = {linha[2] for linha in _recorte_da_referencia("links.csv", 1)[1:]}
    manifesto["counts"] = {"samples": amostras, "nodes": len(nos), "links": len(ligacoes),
                           "node_rows": amostras * len(nos), "link_rows": amostras * len(ligacoes)}
    manifesto["files"] = {nome: _sha(destino / nome) for nome in (*CSVS, "scenario.json")}
    if ajustar_manifesto is not None:
        ajustar_manifesto(manifesto)
    gravar_manifesto(destino, manifesto, crlf=crlf)
    return destino


def reescrever_manifesto(diretorio: Path, ajuste) -> None:
    manifesto = json.loads((diretorio / ARQUIVO_MANIFESTO).read_text(encoding="utf-8"))
    ajuste(manifesto)
    gravar_manifesto(diretorio, manifesto)


# --------------------------------------------------------------------------------------------------
# carregar_preparacao


class CarregarPreparacaoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.referencia = carregar_preparacao(REFERENCIA)

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph-tnet3-08-")
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)

    def sintetica(self, **ajustes) -> Path:
        return preparacao_sintetica(self.pasta / uuid.uuid4().hex, **ajustes)

    def assertRecusada(self, diretorio, trecho):
        with self.assertRaises(PreparacaoInvalida) as contexto:
            carregar_preparacao(diretorio)
        self.assertIn(trecho, str(contexto.exception))

    # -- aceitação ---------------------------------------------------------------------------

    @rastreia("CA-021", "TNET3-08")
    def test_preparacao_reference_v1_aceita_com_hashes_contagens_e_proveniencia(self):
        """CA-021: a preparação Net3 chega à importação com hash da rede, hash do manifesto, contagens e proveniência."""
        preparacao = self.referencia
        manifesto = json.loads((REFERENCIA / ARQUIVO_MANIFESTO).read_text(encoding="utf-8"))
        proveniencia = json.loads((REFERENCIA_NET3 / "provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(preparacao.id, manifesto["id"])
        self.assertEqual(preparacao.manifest_sha256, MANIFESTO_SHA256_LF)
        self.assertEqual(preparacao.network_sha256, proveniencia["model"]["sha256"])
        self.assertEqual(preparacao.network_sha256, _sha(REFERENCIA_NET3 / "Net3.inp"))
        self.assertEqual(preparacao.contagens, CONTAGENS_REFERENCIA)
        self.assertEqual(preparacao.manifest["counts"], CONTAGENS_REFERENCIA)
        self.assertEqual((preparacao.sample_count, preparacao.sample_step_s), (169, 3600))
        self.assertEqual((preparacao.source, preparacao.contract_version), ("simulado", 1))
        self.assertEqual(preparacao.manifest["temporal_origin"], "demonstracao_sintetica")
        self.assertIsNone(preparacao.manifest["seed"])
        self.assertEqual(preparacao.manifest["input_provenance"]["model"]["sha256"], preparacao.network_sha256)
        self.assertEqual(preparacao.manifest["motor"], "WNTR 1.5.0 / EPANET 2.2")
        self.assertEqual(preparacao.simulated_start, datetime(2026, 11, 1, tzinfo=timezone.utc))
        self.assertEqual(preparacao.amostras[-1].simulated_at, preparacao.simulated_start + timedelta(hours=168))
        self.assertEqual([a.indice for a in preparacao.amostras], list(range(169)))
        self.assertEqual(preparacao.diretorio, REFERENCIA)

    def test_preparacao_reference_v1_sem_coercao_bomba_sem_velocidade_e_negativas_preservadas(self):
        preparacao = self.referencia
        bombas = [linha for linha in preparacao.ligacoes if linha.ligacao_tipo == "Pump"]
        self.assertEqual(len(bombas), 2 * 169)
        self.assertTrue(all(linha.velocidade_ms is None for linha in bombas))
        negativas = sum(1 for linha in preparacao.nos if linha.pressao_mca < 0)
        self.assertEqual(negativas, preparacao.manifest["pressure_diagnostics"]["negative_samples"])
        self.assertGreater(negativas, 0)

    def test_preparacao_manifest_sha256_igual_em_lf_e_crlf_e_bytes_lf_versionados(self):
        """DEC-041, item 5: o hash do manifesto é o dos bytes LF, calculado em memória, em qualquer checkout."""
        bruto = (REFERENCIA / ARQUIVO_MANIFESTO).read_bytes()
        lf = bruto.replace(b"\r\n", b"\n")
        self.assertEqual(hashlib.sha256(lf).hexdigest(), MANIFESTO_SHA256_LF)
        resultados = {}
        for nome, conteudo in (("lf", lf), ("crlf", lf.replace(b"\n", b"\r\n"))):
            copia = self.pasta / nome
            shutil.copytree(REFERENCIA, copia)
            (copia / ARQUIVO_MANIFESTO).write_bytes(conteudo)
            resultados[nome] = carregar_preparacao(copia).manifest_sha256
        self.assertEqual(resultados, {"lf": MANIFESTO_SHA256_LF, "crlf": MANIFESTO_SHA256_LF})
        self.assertEqual(sha256_manifesto(lf.replace(b"\n", b"\r\n")), MANIFESTO_SHA256_LF)
        self.assertNotEqual(hashlib.sha256(lf.replace(b"\n", b"\r\n")).hexdigest(), MANIFESTO_SHA256_LF)

    def test_preparacao_carregar_nao_regrava_a_copia_de_trabalho(self):
        antes = {caminho.name: (caminho.read_bytes(), caminho.stat().st_mtime_ns) for caminho in REFERENCIA.iterdir()}
        carregar_preparacao(REFERENCIA)
        depois = {caminho.name: (caminho.read_bytes(), caminho.stat().st_mtime_ns) for caminho in REFERENCIA.iterdir()}
        self.assertEqual(depois, antes)

    def test_preparacao_manifestos_versionados_sem_regra_menos_text(self):
        """DEC-041, item 5: nenhum `.gitattributes` de implement/ põe `-text` nos manifestos já versionados."""
        regras = []
        for arquivo in IMPLEMENT.rglob(".gitattributes"):
            base = arquivo.parent.relative_to(IMPLEMENT).as_posix()
            for linha in arquivo.read_text(encoding="utf-8").splitlines():
                partes = linha.split()
                if partes and not partes[0].startswith("#") and "-text" in partes[1:]:
                    regras.append((base, partes[0]))
        self.assertTrue(regras, "esperadas as regras -text dos CSV")
        for manifesto in MANIFESTOS_VERSIONADOS:
            self.assertTrue((IMPLEMENT / manifesto).is_file(), manifesto)
            for base, padrao in regras:
                prefixo = "" if base == "." else base + "/"
                if not manifesto.startswith(prefixo):
                    continue                                          # .gitattributes de outra pasta
                relativo = manifesto[len(prefixo):]
                resto = padrao.removeprefix("**/").removeprefix("/")
                alvo = relativo if "/" in resto else relativo.rsplit("/", 1)[-1]   # sem "/": casa o nome
                with self.subTest(manifesto=manifesto, regra=f"{base}: {padrao}"):
                    self.assertFalse(fnmatch.fnmatchcase(alvo, resto))

    def test_preparacao_sintetica_de_teste_aceita(self):
        preparacao = carregar_preparacao(self.sintetica(amostras=3))
        self.assertEqual(preparacao.contagens, {"samples": 3, "nodes": 97, "links": 119,
                                                 "node_rows": 291, "link_rows": 357})
        self.assertEqual(preparacao.manifest_sha256, _sha(preparacao.diretorio / ARQUIVO_MANIFESTO))

    # -- recusas -----------------------------------------------------------------------------

    def test_preparacao_status_diferente_de_passed_recusada(self):
        for status in ("failed", "preparing", "PASSED", None):
            with self.subTest(status=status):
                self.assertRecusada(self.sintetica(ajustar_manifesto=lambda m: m.update(status=status)),
                                    "só preparações 'passed'")

    def test_preparacao_hash_divergente_recusada(self):
        diretorio = self.sintetica()
        conteudo = bytearray((diretorio / "nodes.csv").read_bytes())
        conteudo[-3] = ord("9") if conteudo[-3] != ord("9") else ord("8")   # um dígito do último valor
        (diretorio / "nodes.csv").write_bytes(bytes(conteudo))
        self.assertRecusada(diretorio, "hash divergente em nodes.csv")
        diretorio = self.sintetica()
        (diretorio / "scenario.json").write_bytes((diretorio / "scenario.json").read_bytes() + b" ")
        self.assertRecusada(diretorio, "hash divergente em scenario.json")
        diretorio = self.sintetica()
        reescrever_manifesto(diretorio, lambda m: m["files"].update({"samples.csv": "0" * 64}))
        self.assertRecusada(diretorio, "hash divergente em samples.csv")

    def test_preparacao_hash_da_rede_divergente_recusado(self):
        outro = "f" * 64
        casos = (
            (lambda m: m.update(network_sha256=outro), "input_provenance.model.sha256 diferente"),
            (lambda m: m.update(input_sha256_after=outro), "input_sha256_after diferente"),
            (lambda m: m.update(network_sha256="curto"), "network_sha256 deve ser SHA-256"),
        )
        for ajuste, trecho in casos:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_manifesto=ajuste), trecho)

    def test_preparacao_contagem_errada_recusada(self):
        casos = (
            (lambda m: m["counts"].update(samples=4, node_rows=4 * 97, link_rows=4 * 119),
             "contagem divergente em samples"),
            (lambda m: m["counts"].update(node_rows=290), "node_rows ≠ samples × nodes"),
            (lambda m: m["counts"].update(links=118, link_rows=3 * 118), "contagem divergente em links"),
            (lambda m: m["counts"].pop("link_rows"), "counts.link_rows deve ser inteiro"),
        )
        for ajuste, trecho in casos:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_manifesto=ajuste), trecho)

    def test_preparacao_linha_faltando_numa_amostra_recusada(self):
        def sem_um_no(nome, linhas):
            if nome != "nodes.csv":
                return linhas
            indice = next(i for i, linha in enumerate(linhas) if linha[0] == "1")
            return linhas[:indice] + linhas[indice + 1:]

        self.assertRecusada(self.sintetica(ajustar_linhas=sem_um_no), "não tem os mesmos elementos da amostra 0")

    def test_preparacao_indices_nao_contiguos_ou_instantes_errados_recusados(self):
        def sem_amostra_1(nome, linhas):
            return [linhas[0]] + [linha for linha in linhas[1:] if linha[0] != "1"]

        def instante_errado(nome, linhas):
            if nome == "samples.csv":
                linhas[2][1] = "3601"
            return linhas

        def data_errada(nome, linhas):
            if nome == "samples.csv":
                linhas[3][2] = "2026-11-01T03:00:00+00:00"
            return linhas

        def data_sem_fuso(nome, linhas):
            if nome == "samples.csv":
                linhas[1][2] = "2026-11-01T00:00:00"
            return linhas

        def instante_no_divergente(nome, linhas):
            if nome == "links.csv":
                linhas[1][1] = "3600"
            return linhas

        casos = ((sem_amostra_1, "índices 0..n-1 contíguos"), (instante_errado, "instante_relativo_s 3601"),
                 (data_errada, "≠ simulated_start + 7200 s"), (data_sem_fuso, "data sem timezone"),
                 (instante_no_divergente, "≠ o da amostra 0"))
        for ajuste, trecho in casos:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_linhas=ajuste), trecho)

    def test_preparacao_valores_e_tipos_fora_do_contrato_recusados(self):
        def ligacao(coluna, valor, tipo=None):
            def ajuste(nome, linhas):
                if nome == "links.csv":
                    alvo = next(linha for linha in linhas[1:] if tipo is None or linha[3] == tipo)
                    alvo[coluna] = valor
                return linhas
            return ajuste

        def no(coluna, valor):
            def ajuste(nome, linhas):
                if nome == "nodes.csv":
                    linhas[1][coluna] = valor
                return linhas
            return ajuste

        def cabecalho(nome_csv, valor):
            def ajuste(nome, linhas):
                if nome == nome_csv:
                    linhas[0][-1] = valor
                return linhas
            return ajuste

        def repetida(nome, linhas):
            return linhas + [linhas[1]] if nome == "nodes.csv" else linhas

        casos = (
            (ligacao(7, "0.0", "Pump"), "bomba com velocidade"),
            (ligacao(3, "Conduit"), "tipo 'Conduit' fora de"),
            (no(3, "Hydrant"), "tipo 'Hydrant' fora de"),
            (no(4, "nan"), "valor não finito"),
            (no(5, "inf"), "valor não finito"),
            (no(6, "x"), "número inválido"),
            (ligacao(9, "1.5"), "inteiro inválido"),
            (cabecalho("nodes.csv", "qualidade_mg_l"), "cabeçalho"),
            (cabecalho("samples.csv", "data"), "cabeçalho"),
            (repetida, "repetido na amostra 0"),
        )
        for ajuste, trecho in casos:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_linhas=ajuste), trecho)

    def test_preparacao_manifesto_fora_do_contrato_recusado(self):
        casos = (
            (lambda m: m.update(contract_version=2), "contract_version 2"),
            (lambda m: m.update(source="real"), "source 'real'"),
            (lambda m: m.update(seed=42), "seed deve ser null"),
            (lambda m: m.update(temporal_origin="historico"), "temporal_origin"),
            (lambda m: m["replay_configuration"].update(sample_step_s=60), "sample_step_s deve ser 3600"),
            (lambda m: m.update(simulated_start="2026-11-01T00:00:00"), "data sem timezone"),
            (lambda m: m.update(scenario_id="outro"), "≠ scenario_id"),
            (lambda m: m.pop("files"), "manifesto sem files"),
            (lambda m: m["files"].pop("links.csv"), "files sem links.csv"),
            (lambda m: m["files"].update({"../nodes.csv": m["files"]["nodes.csv"]}), "nome de arquivo inválido"),
            (lambda m: m["files"].update({"faltando.csv": "0" * 64}), "ausente: faltando.csv"),
            (lambda m: m.update(id=" "), "id deve ser texto não vazio"),
        )
        for ajuste, trecho in casos:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_manifesto=ajuste), trecho)

    def test_preparacao_valor_que_o_postgresql_recusa_recusado_na_validacao(self):
        """REV-M1: a validação recusa o que o banco recusaria (faixa do tipo, NaN/Infinity no jsonb, NUL)."""
        def ligacao(coluna, valor):
            def ajuste(nome, linhas):
                if nome == "links.csv":
                    linhas[1][coluna] = valor
                return linhas
            return ajuste

        def no_id_com_nul(nome, linhas):
            if nome == "nodes.csv":
                for linha in linhas[1:]:
                    if linha[2] == linhas[1][2]:
                        linha[2] = linha[2] + "\x00"
            return linhas

        casos_csv = (
            (ligacao(9, "99999"), "inteiro 99999 fora da faixa -32768..32767"),
            (ligacao(9, "-32769"), "inteiro -32769 fora da faixa -32768..32767"),
            (no_id_com_nul, "caractere NUL"),
        )
        for ajuste, trecho in casos_csv:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_linhas=ajuste), trecho)
        casos_manifesto = (
            (lambda m: m.update(extra=float("nan")), "valor não finito NaN"),
            (lambda m: m.update(extra={"x": float("inf")}), "valor não finito Infinity"),
            (lambda m: m.update(extra=[float("-inf")]), "valor não finito -Infinity"),
            (lambda m: m.update(extra="a\x00b"), "caractere NUL"),
        )
        for ajuste, trecho in casos_manifesto:
            with self.subTest(trecho=trecho):
                self.assertRecusada(self.sintetica(ajustar_manifesto=ajuste), trecho)
        diretorio = self.sintetica()
        texto = (diretorio / ARQUIVO_MANIFESTO).read_text(encoding="utf-8")
        (diretorio / ARQUIVO_MANIFESTO).write_text(texto.replace('"seed": null', '"seed": null, "extra": 1e999'),
                                                   encoding="utf-8")
        self.assertRecusada(diretorio, "fora da faixa de double precision")
        limite = self.sintetica(ajustar_linhas=ligacao(9, "32767"))       # o limite do smallint é aceito
        self.assertIn(32767, {ligacao.estado_codigo for ligacao in carregar_preparacao(limite).ligacoes})

    def test_preparacao_diretorio_ou_manifesto_ausente_ou_invalido_recusado(self):
        self.assertRecusada(self.pasta / "inexistente", "diretório de preparação inexistente")
        vazio = self.pasta / "vazio"
        vazio.mkdir()
        self.assertRecusada(vazio, "manifest.json ausente")
        (vazio / ARQUIVO_MANIFESTO).write_text("{nao json", encoding="utf-8")
        self.assertRecusada(vazio, "JSON inválido")
        (vazio / ARQUIVO_MANIFESTO).write_text("[]", encoding="utf-8")
        self.assertRecusada(vazio, "esperado um objeto JSON")


# --------------------------------------------------------------------------------------------------
# preparation.py grava JSON com LF (DEC-041, item 5)


class PreparacaoNovaComLfTests(unittest.TestCase):
    """Uma preparação real (`prepare_reference`, WNTR) num diretório temporário: JSON em LF e aceita."""

    @classmethod
    def setUpClass(cls):
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph-tnet3-08-preparo-")
        cls.addClassCleanup(temporaria.cleanup)
        cls.saida = Path(temporaria.name) / "preparada"
        prepare_reference(REFERENCIA_NET3 / "Net3.inp", REFERENCIA_NET3 / "provenance.json", cls.saida,
                          scenario_id="net3-teste-tnet3-08", simulated_start=datetime(2026, 11, 1, tzinfo=timezone.utc))

    def test_preparacao_nova_grava_json_com_lf_e_hash_do_manifesto_igual_ao_do_disco(self):
        for nome in (ARQUIVO_MANIFESTO, "scenario.json"):
            with self.subTest(arquivo=nome):
                self.assertNotIn(b"\r", (self.saida / nome).read_bytes())
        preparacao = carregar_preparacao(self.saida)
        self.assertEqual(preparacao.manifest_sha256, _sha(self.saida / ARQUIVO_MANIFESTO))
        self.assertEqual(preparacao.contagens, CONTAGENS_REFERENCIA)
        self.assertEqual(preparacao.scenario_id, "net3-teste-tnet3-08")


# --------------------------------------------------------------------------------------------------
# Mixin de contrato da porta PreparationRepository (memória aqui; PostgreSQL no test_pg_repositorios.py)


class ContratoPreparacoes:
    """Bateria única de `PreparationRepository`. A subclasse define `criar_preparacoes()`."""

    def criar_preparacoes(self):
        raise NotImplementedError

    def setUp(self):
        super().setUp()
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph-tnet3-08-repo-")
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.preparacoes = self.criar_preparacoes()

    def sintetica(self, **ajustes) -> PreparacaoValidada:
        return carregar_preparacao(preparacao_sintetica(self.pasta / uuid.uuid4().hex, **ajustes))

    def test_preparacoes_implementacao_satisfaz_a_porta(self):
        self.assertIsInstance(self.preparacoes, PreparationRepository)

    def test_preparacoes_importar_e_obter_devolve_igual_a_importada(self):
        preparacao = self.sintetica()
        self.assertEqual(self.preparacoes.importar(preparacao), preparacao.id)
        obtida = self.preparacoes.obter(preparacao.id)
        self.assertEqual(obtida, preparacao)
        self.assertIsNone(obtida.diretorio)
        self.assertEqual(obtida.contagens, preparacao.contagens)
        self.assertEqual(obtida.manifest_sha256, preparacao.manifest_sha256)
        obtida.manifest["counts"]["samples"] = 999            # a cópia devolvida não altera o registrado
        self.assertEqual(self.preparacoes.obter(preparacao.id).manifest["counts"]["samples"], 3)

    def test_preparacoes_obter_inexistente_devolve_none(self):
        self.assertIsNone(self.preparacoes.obter("net3-preparation-inexistente"))

    @rastreia("CA-040", "TNET3-08")
    def test_preparacoes_reimportacao_recusada_sem_nenhum_efeito(self):
        """CA-040: reimportar a mesma preparação não duplica nada: recusada (append-only), estado inalterado."""
        diretorio = preparacao_sintetica(self.pasta / "uma")
        preparacao = carregar_preparacao(diretorio)
        self.preparacoes.importar(preparacao)
        antes = self.preparacoes.obter(preparacao.id)
        for tentativa in (preparacao, carregar_preparacao(diretorio)):
            with self.subTest(objeto="mesmo" if tentativa is preparacao else "relido"):
                with self.assertRaisesRegex(PreparacaoJaRegistrada, r"preparação já registrada \(append-only\)"):
                    self.preparacoes.importar(tentativa)
                self.assertEqual(self.preparacoes.obter(preparacao.id), antes)

    @rastreia("CA-040", "TNET3-08")
    def test_preparacoes_mesmo_id_ou_mesmo_manifesto_com_outro_conteudo_recusado_sem_efeito(self):
        """CA-040: o ID e o hash do manifesto não aceitam substituição (append-only)."""
        primeira = self.sintetica(amostras=3, preparacao_id="net3-preparation-teste-fixo")
        self.preparacoes.importar(primeira)
        outra_versao = self.sintetica(amostras=2, preparacao_id="net3-preparation-teste-fixo")
        self.assertNotEqual(outra_versao.manifest_sha256, primeira.manifest_sha256)
        mesmo_manifesto = dataclasses.replace(primeira, id="net3-preparation-teste-outro-id")
        for tentativa in (outra_versao, mesmo_manifesto):
            with self.subTest(id=tentativa.id), self.assertRaises(PreparacaoJaRegistrada):
                self.preparacoes.importar(tentativa)
        self.assertEqual(self.preparacoes.obter(primeira.id), primeira)
        self.assertIsNone(self.preparacoes.obter("net3-preparation-teste-outro-id"))

    def test_preparacoes_restricao_violada_rollback_total_sem_registro(self):
        """Erro na última linha (bomba com velocidade): nada da preparação fica registrado."""
        preparacao = self.sintetica()
        ultima = preparacao.ligacoes[-1]
        invalida = dataclasses.replace(
            preparacao, ligacoes=preparacao.ligacoes[:-1] + (ultima._replace(ligacao_tipo="Pump", velocidade_ms=1.0),))
        with self.assertRaisesRegex(PreparacaoInvalida, "restrição"):
            self.preparacoes.importar(invalida)
        self.assertIsNone(self.preparacoes.obter(preparacao.id))
        self.assertEqual(self.preparacoes.importar(preparacao), preparacao.id)   # nenhum resíduo
        self.assertEqual(self.preparacoes.obter(preparacao.id), preparacao)

    def test_preparacoes_valor_que_o_tipo_da_coluna_recusa_invalida_sem_registro(self):
        """REV-M1: `estado_codigo` fora de `smallint` e `NaN` no manifesto (`jsonb`) — memória e banco recusam
        com `PreparacaoInvalida` (no PostgreSQL, SQLSTATE 22003 e 22P02), sem registrar nada."""
        preparacao = self.sintetica()
        ultima = preparacao.ligacoes[-1]
        casos = {
            "estado_codigo 99999": dataclasses.replace(
                preparacao, ligacoes=preparacao.ligacoes[:-1] + (ultima._replace(estado_codigo=99_999),)),
            "estado_codigo -32769": dataclasses.replace(
                preparacao, ligacoes=preparacao.ligacoes[:-1] + (ultima._replace(estado_codigo=-32_769),)),
            "manifesto com NaN": dataclasses.replace(preparacao, manifest={**preparacao.manifest, "extra": float("nan")}),
            "manifesto com Infinity": dataclasses.replace(
                preparacao, manifest={**preparacao.manifest, "extra": [1.0, float("-inf")]}),
        }
        for caso, invalida in casos.items():
            with self.subTest(caso=caso):
                with self.assertRaisesRegex(PreparacaoInvalida, "restrição"):
                    self.preparacoes.importar(invalida)
                self.assertIsNone(self.preparacoes.obter(preparacao.id))
        limite = dataclasses.replace(preparacao, ligacoes=preparacao.ligacoes[:-1] + (ultima._replace(estado_codigo=32_767),))
        self.assertEqual(self.preparacoes.importar(limite), preparacao.id)       # o limite do smallint é aceito
        self.assertEqual(self.preparacoes.obter(preparacao.id).ligacoes[-1].estado_codigo, 32_767)

    def test_preparacoes_importar_objeto_que_nao_e_preparacao_validada_recusado(self):
        for objeto in (None, {"id": "x"}, "net3-preparation-x"):
            with self.subTest(objeto=objeto), self.assertRaises(TypeError):
                self.preparacoes.importar(objeto)


class PreparacoesMemoriaTests(ContratoPreparacoes, unittest.TestCase):
    """Mixin de contrato contra `RepositoriosMemoria.preparacoes`, mais o que é específico da memória."""

    def criar_preparacoes(self):
        self.repos = RepositoriosMemoria(relogio=lambda: datetime(2026, 11, 2, tzinfo=timezone.utc))
        return self.repos.preparacoes

    def test_memoria_repositorios_expoe_preparacoes(self):
        self.assertIsInstance(self.repos, Repositorios)
        self.assertIs(self.repos.preparacoes, self.preparacoes)

    def test_memoria_transacao_desfaz_importacao(self):
        preparacao = self.sintetica()
        with self.assertRaises(RuntimeError):
            with self.repos.transacao() as repos:
                repos.preparacoes.importar(preparacao)
                raise RuntimeError("falha depois da importação")
        self.assertIsNone(self.preparacoes.obter(preparacao.id))

    @rastreia("CA-021", "TNET3-08")
    def test_memoria_reference_v1_registrada_com_hashes_contagens_e_proveniencia(self):
        """CA-021: `reference-v1` registrada com hash da rede, hash do manifesto, contagens e proveniência."""
        preparacao = carregar_preparacao(REFERENCIA)
        self.preparacoes.importar(preparacao)
        registrada = self.preparacoes.obter(preparacao.id)
        self.assertEqual(registrada, preparacao)
        self.assertEqual((registrada.network_sha256, registrada.manifest_sha256),
                         (preparacao.network_sha256, MANIFESTO_SHA256_LF))
        self.assertEqual(registrada.contagens, CONTAGENS_REFERENCIA)
        self.assertEqual(registrada.source, "simulado")
        self.assertEqual(registrada.manifest["input_provenance"]["model"]["sha256"], registrada.network_sha256)


if __name__ == "__main__":
    unittest.main()
