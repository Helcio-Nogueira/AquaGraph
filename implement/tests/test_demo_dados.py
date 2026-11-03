"""DF-01 (DEC-029, DEC-030, DEC-054; cap. 3 §3.4; cap. 4 §4.5.1): topologia Net3 do perfil `demo` — leitor do `.inp`
sem WNTR (`src/simulation/topologia_inp.py`), IDs canônicos, coordenadas de desenho e a conferência modelo ×
preparação que impede a demo de subir com dado incoerente (`src/demo/dados.py`).
"""

import dataclasses
import shutil
import tempfile
import unittest
from pathlib import Path

from apoio import IMPLEMENT
from src.demo.dados import (
    PREFIXOS_ID_CANONICO, DadosDemoInvalidos, caminho_modelo, carregar_dados_demo, montar_dados,
)
from src.persistence.memory import PREFIXOS_ID_CANONICO as PREFIXOS_MEMORIA
from src.simulation.topologia_inp import TopologiaInvalida, ler_topologia_inp


PREPARACAO = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"
NET3_INP = IMPLEMENT / "data" / "reference" / "net3" / "Net3.inp"

INP_MINIMO = """[JUNCTIONS]
 A  10  0  ;
 B  20  0  ;
[RESERVOIRS]
 R  100  ;
[PIPES]
 P1  R  A  1000  12  130  0  {estado}  ;
 P2  A  B  500  8  130  0  Open  ;
[OPTIONS]
 Units  {unidades}
[COORDINATES]
 A  1.0  2.0
 {coord_b}
 R  0.0  0.0
[END]
"""


class TopologiaInpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inp = ler_topologia_inp(NET3_INP)
        cls.nos = {no.id: no for no in cls.inp.nos}
        cls.ligacoes = {lig.id: lig for lig in cls.inp.ligacoes}

    def escrever(self, texto: str) -> Path:
        pasta = Path(tempfile.mkdtemp(prefix="aquagraph-inp-"))
        self.addCleanup(shutil.rmtree, pasta, True)
        caminho = pasta / "rede.inp"
        caminho.write_text(texto, encoding="utf-8")
        return caminho

    def test_topologia_inp_net3_97_nos_119_ligacoes_convertidos_para_si(self):
        """Net3 (cap. 3 §3.4.2 e §3.5.2): 92 junções, 3 tanques, 2 reservatórios, 117 tubulações, 2 bombas, 0
        válvulas; unidades GPM convertidas como no WNTR (ft → m, in → mm)."""
        tipos = [no.tipo for no in self.inp.nos]
        self.assertEqual((tipos.count("Junction"), tipos.count("Tank"), tipos.count("Reservoir")), (92, 3, 2))
        tipos = [lig.tipo for lig in self.inp.ligacoes]
        self.assertEqual((tipos.count("Pipe"), tipos.count("Pump"), tipos.count("Valve")), (117, 2, 0))
        self.assertEqual(self.inp.unidades_vazao, "GPM")
        self.assertAlmostEqual(self.ligacoes["151"].extensao_m, 502.92, places=6)
        self.assertAlmostEqual(self.ligacoes["151"].diametro_mm, 203.2, places=6)
        self.assertAlmostEqual(self.ligacoes["169"].extensao_m, 1389.888, places=3)
        self.assertAlmostEqual(self.ligacoes["101"].diametro_mm, 457.2, places=6)
        self.assertAlmostEqual(self.nos["10"].elevacao_m, 44.8056, places=6)
        self.assertEqual(self.nos["120"].elevacao_m, 0.0)
        self.assertAlmostEqual(self.nos["River"].carga_m, 67.056, places=6)
        self.assertIsNone(self.nos["River"].elevacao_m)
        self.assertEqual((self.ligacoes["330"].estado_inicial, self.ligacoes["10"].estado_inicial,
                          self.ligacoes["335"].estado_inicial), ("fechado", "desligada", "ligada"))
        self.assertEqual((self.ligacoes["151"].no_inicial, self.ligacoes["151"].no_final), ("15", "143"))

    def test_topologia_inp_coordenadas_de_desenho_sem_conversao(self):
        """DEC-029: coordenadas de desenho passam como estão (X 8–44,86; Y 0–31,06); ligação = nós extremos."""
        self.assertEqual(self.inp.extensao, (8.0, 0.0, 44.86, 31.06))
        self.assertEqual((self.nos["10"].x, self.nos["10"].y), (9.0, 27.85))
        ligacao = self.ligacoes["151"]
        self.assertEqual(ligacao.pontos, ((self.nos["15"].x, self.nos["15"].y), (self.nos["143"].x, self.nos["143"].y)))

    def test_topologia_inp_sha256_e_o_modelo_da_preparacao(self):
        preparacao = carregar_dados_demo(PREPARACAO).preparacao
        self.assertEqual(self.inp.sha256, preparacao.network_sha256)
        self.assertEqual(caminho_modelo(preparacao), NET3_INP.resolve())

    def test_topologia_inp_forma_invalida_recusada(self):
        """CV (sem campo no contrato), nó sem coordenada e unidade desconhecida falham explicitamente."""
        valido = INP_MINIMO.format(estado="Open", unidades="LPS", coord_b="B  3.0  4.0")
        topologia = ler_topologia_inp(self.escrever(valido))
        self.assertEqual(topologia.unidades_vazao, "LPS")
        self.assertEqual({lig.id: lig.extensao_m for lig in topologia.ligacoes}, {"P1": 1000.0, "P2": 500.0})
        casos = {
            "CV": INP_MINIMO.format(estado="CV", unidades="GPM", coord_b="B  3.0  4.0"),
            "sem coordenada": INP_MINIMO.format(estado="Open", unidades="GPM", coord_b=""),
            "Units desconhecida": INP_MINIMO.format(estado="Open", unidades="XYZ", coord_b="B  3.0  4.0"),
            "número inválido": valido.replace("1000", "mil"),
        }
        for motivo, texto in casos.items():
            with self.subTest(motivo=motivo), self.assertRaises(TopologiaInvalida):
                ler_topologia_inp(self.escrever(texto))


class DadosDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados = carregar_dados_demo(PREPARACAO)
        cls.inp = ler_topologia_inp(NET3_INP)

    def test_dados_topologia_216_ids_canonicos_unicos_em_esquema_net3(self):
        """DEC-030: 216 IDs canônicos distintos (as 72 colisões nativas resolvidas pelo prefixo); sistema de
        coordenadas de desenho `ESQUEMA:net3`; extremidades das ligações com os pontos dos nós."""
        topologia = self.dados.topologia
        ids = [elemento.id for elemento in (*topologia.nos, *topologia.ligacoes)]
        self.assertEqual((len(ids), len(set(ids))), (216, 216))
        self.assertIn("N-10", ids)
        self.assertIn("B-10", ids)
        self.assertEqual(topologia.sistema_coordenadas, "ESQUEMA:net3")
        self.assertEqual((topologia.fonte, topologia.proveniencia.classe), ("net3_inp", "sintetico"))
        pontos = {no.id: no.pontos[0] for no in topologia.nos}
        for ligacao in topologia.ligacoes:
            self.assertEqual((ligacao.pontos[0], ligacao.pontos[-1]),
                             (pontos[ligacao.no_montante_id], pontos[ligacao.no_jusante_id]), ligacao.id)
        self.assertEqual(dict(PREFIXOS_ID_CANONICO), PREFIXOS_MEMORIA)    # espelho de id_canonico (DEC-030)

    def test_dados_indices_cobrem_as_169_amostras(self):
        self.assertEqual(len(self.dados.nos_por_amostra), 169)
        self.assertEqual({len(indice) for indice in self.dados.nos_por_amostra}, {97})
        self.assertEqual({len(indice) for indice in self.dados.ligacoes_por_amostra}, {119})
        self.assertAlmostEqual(self.dados.ligacoes_por_amostra[0]["T-149"].vazao_ls, -39.64007645845413)

    def test_dados_modelo_diferente_da_preparacao_recusado(self):
        """Fail-safe: outro `.inp` (hash), ligação com extremidades trocadas ou nó a menos → `DadosDemoInvalidos`."""
        preparacao = self.dados.preparacao
        trocada = tuple(dataclasses.replace(lig, no_inicial=lig.no_final, no_final=lig.no_inicial)
                        if lig.id == "151" else lig for lig in self.inp.ligacoes)
        casos = {
            "hash": dataclasses.replace(self.inp, sha256="0" * 64),
            "extremidades": dataclasses.replace(self.inp, ligacoes=trocada),
            "nó a menos": dataclasses.replace(self.inp, nos=self.inp.nos[1:]),
        }
        for motivo, inp in casos.items():
            with self.subTest(motivo=motivo), self.assertRaises(DadosDemoInvalidos):
                montar_dados(preparacao, inp)


if __name__ == "__main__":
    unittest.main()
