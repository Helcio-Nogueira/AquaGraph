"""DF-01 (DEC-037, DEC-038, DEC-054; cap. 3 §3.5 e §3.8): catálogo sintético do perfil `demo` — determinismo,
ancoragem no catálogo único de fixtures, contagens coerentes com o catálogo e rótulo de proveniência sintético.

Sem PostgreSQL e sem WNTR: a topologia vem do `.inp` (leitor sem WNTR) e da `reference-v1` versionada.
"""

import dataclasses
import hashlib
import json
import os
import subprocess
import sys
import unittest
from collections import Counter

from apoio import IMPLEMENT, rastreia
from src.config import carregar_configuracao
from src.demo import catalogo as cat
from src.demo.dados import carregar_dados_demo


PREPARACAO = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"
SHA256_CATALOGO_V1 = "2170bd3de3e103413f5518045a9a8915e21486b355e128274c3f31f3234d0761"
"""JSON canônico do catálogo `demo-net3@1.0.0+s20261101`: mudar a saída para a mesma semente exige nova versão do
gerador (`VERSAO_GERADOR`, SemVer MAJOR) e atualizar este valor no mesmo commit."""


def json_canonico(catalogo) -> str:
    return json.dumps(dataclasses.asdict(catalogo), default=str, sort_keys=True, ensure_ascii=False)


class CatalogoDemoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dados = carregar_dados_demo(PREPARACAO)
        cls.catalogo = cls.dados.catalogo
        cls.trechos = {item.trecho_id: item for item in cls.catalogo.trechos}
        topologia = cls.dados.topologia
        cls.entrada = ([(e.id, e.diametro_mm) for e in topologia.ligacoes if e.tipo == "tubulacao"],
                       [(e.id, e.tipo) for e in topologia.nos],
                       [e.id for e in topologia.ligacoes if e.tipo == "bomba"])

    @rastreia("RNF-013")
    def test_catalogo_mesma_semente_gera_catalogo_identico_byte_a_byte(self):
        """Determinismo: duas gerações (inclusive com a entrada em outra ordem) dão o mesmo catálogo, e o JSON
        canônico tem o SHA-256 registrado para `demo-net3@1.0.0+s20261101`."""
        tubulacoes, nos, bombas = self.entrada
        outro = cat.gerar_catalogo(list(reversed(tubulacoes)), list(reversed(nos)), bombas=bombas)
        self.assertEqual(outro, self.catalogo)
        self.assertEqual(json_canonico(outro), json_canonico(self.catalogo))
        self.assertEqual(hashlib.sha256(json_canonico(self.catalogo).encode("utf-8")).hexdigest(), SHA256_CATALOGO_V1)
        self.assertEqual((self.catalogo.semente, self.catalogo.conjunto_id, self.catalogo.gerado_por),
                         (20261101, "demo-net3@1.0.0+s20261101", "aquagraph-demo@1.0.0"))

    @rastreia("RNF-013")
    def test_catalogo_outro_processo_gera_o_mesmo_hash(self):
        """Determinismo entre processos: sem dependência de `PYTHONHASHSEED` nem de relógio de parede."""
        codigo = ("import dataclasses, hashlib, json; from pathlib import Path; "
                  "from src.demo.dados import carregar_dados_demo; "
                  "c = carregar_dados_demo(Path('data/prepared/net3/reference-v1')).catalogo; "
                  "print(hashlib.sha256(json.dumps(dataclasses.asdict(c), default=str, sort_keys=True, "
                  "ensure_ascii=False).encode('utf-8')).hexdigest())")
        saida = subprocess.run([sys.executable, "-B", "-c", codigo], cwd=IMPLEMENT, capture_output=True, text=True,
                               env={**os.environ, "PYTHONHASHSEED": "12345"},
                               timeout=120)
        self.assertEqual(saida.returncode, 0, saida.stderr)
        self.assertEqual(saida.stdout.strip(), SHA256_CATALOGO_V1)

    def test_catalogo_fixtures_ancoradas_em_elementos_reais_da_net3(self):
        """Todos os elementos do catálogo de fixtures (cap. 3 §3.5.2) e o ramal investigado existem na rede."""
        ids = set(self.dados.elementos)
        ancorados = [e for e in cat.FIXTURES.values() if e.startswith(("N-", "T-", "TQ-", "RSV-", "B-"))]
        self.assertEqual(len(ancorados), 17)                      # 16 elementos distintos (N-15 tem 2 papéis)
        self.assertLessEqual(set(ancorados) | set(cat.RAMAL_INVESTIGADO), ids)
        self.assertEqual(cat.FIXTURES["FX-20"], "OCO-2026-001")
        ramal = cat.RAMAL_INVESTIGADO
        self.assertEqual((self.dados.elementos["T-149"].no_montante_id, self.dados.elementos["T-149"].no_jusante_id),
                         ("N-143", "N-141"))
        self.assertEqual((self.dados.elementos["T-151"].no_montante_id, self.dados.elementos["T-151"].no_jusante_id),
                         ("N-15", "N-143"))
        self.assertEqual(ramal, ("N-141", "T-149", "N-143", "T-151", "N-15"))
        with self.assertRaisesRegex(ValueError, "T-151"):
            tubulacoes, nos, bombas = self.entrada
            cat.gerar_catalogo([t for t in tubulacoes if t[0] != "T-151"], nos, bombas=bombas)

    def test_catalogo_contagens_coerentes_com_o_catalogo_de_fixtures(self):
        """Contagens do cap. 3 §3.8.4–§3.8.6: 117 tubulações e 97 nós com cadastro; lacuna 1 (T-169 com material, ano
        e profundidade nulos); lacuna 14 (+2 material desconhecido, 3 estimado com hipótese, +4 ano nulo, +12
        profundidade nula, fora dos papéis do catálogo); 6 sensores; 1 leitura de borda; 1 ocorrência."""
        self.assertEqual((len(self.catalogo.trechos), len(self.catalogo.nos)), (117, 97))
        t169 = self.trechos["T-169"]
        self.assertEqual((t169.material, t169.ano_instalacao, t169.profundidade_m), (None, None, None))
        material = Counter(item.material_origem for item in self.catalogo.trechos)
        ano = Counter(item.ano_instalacao_origem for item in self.catalogo.trechos)
        profundidade = Counter(item.profundidade_origem for item in self.catalogo.trechos)
        self.assertEqual(material, Counter({"cadastro": 111, "desconhecido": 1 + 2, "estimativa": 3}))
        self.assertEqual(ano["desconhecido"], 1 + 4)
        self.assertEqual(profundidade["desconhecido"], 1 + 12)
        dispersos = [item.trecho_id for item in self.catalogo.trechos if item.trecho_id != "T-169" and (
            "desconhecido" in (item.material_origem, item.ano_instalacao_origem, item.profundidade_origem)
            or item.material_origem == "estimativa")]
        self.assertEqual(len(dispersos), 21)                       # conjuntos disjuntos
        self.assertFalse(set(dispersos) & cat.PAPEIS_DE_TRECHO)
        for item in self.catalogo.trechos:
            if item.material_origem == "estimativa":
                self.assertTrue(item.material and item.material_hipotese)
        self.assertEqual(len(self.catalogo.sensores), 6)
        self.assertEqual(len(self.catalogo.leituras_borda), 1)
        self.assertEqual([o.id for o in self.catalogo.ocorrencias], ["OCO-2026-001"])

    def test_catalogo_atribuicoes_fixas_e_lacunas_ancoradas(self):
        """Cap. 3 §3.8.5 e §3.8.4: materiais e anos fixos, conflito de DN no T-101, cota estimada no N-120,
        reservatórios sem cota."""
        for trecho, (material, ano) in cat.ATRIBUICOES_FIXAS.items():
            with self.subTest(trecho=trecho):
                self.assertEqual((self.trechos[trecho].material, self.trechos[trecho].ano_instalacao), (material, ano))
                self.assertEqual(self.trechos[trecho].material_origem, "cadastro")
        self.assertEqual(self.trechos["T-101"].diametro_cadastral_mm, 400.0)
        self.assertEqual([t.trecho_id for t in self.catalogo.trechos if t.diametro_cadastral_mm is not None], ["T-101"])
        nos = {item.no_id: item for item in self.catalogo.nos}
        self.assertEqual((nos["N-120"].elevacao_origem, bool(nos["N-120"].elevacao_hipotese)), ("estimativa", True))
        self.assertEqual({no for no, item in nos.items() if item.elevacao_origem == "desconhecido"},
                         {"RSV-River", "RSV-Lake"})
        for item in self.catalogo.trechos:
            if item.material is not None:
                self.assertIn(item.material, cat.ANOS_POR_MATERIAL)
            if item.ano_instalacao is not None and item.trecho_id not in cat.ATRIBUICOES_FIXAS:
                inicio, fim = cat.ANOS_POR_MATERIAL[item.material] if item.material else (1955, 2022)
                self.assertTrue(inicio <= item.ano_instalacao <= fim, item)

    def test_catalogo_sensores_e_perfil_de_telemetria_do_cap3(self):
        """Cap. 3 §3.8.6: locais, tipos, sentido positivo e lacunas (S-002: 0–168; S-003: 1–6, 49–54, 97–102,
        145–150); tags SCADA no formato do cap. 3 §3.4.4."""
        sensores = {sensor.id: sensor for sensor in self.catalogo.sensores}
        esperado = {"S-001": ("pressao", "N-143", None), "S-002": ("vazao", None, "T-149"),
                    "S-003": ("pressao", "N-127", None), "S-004": ("nivel", "TQ-1", None),
                    "S-005": ("vazao", None, "T-60"), "S-006": ("pressao", "N-10", None)}
        self.assertEqual({s: (x.tipo, x.localizacao_no_id, x.localizacao_trecho_id) for s, x in sensores.items()},
                         esperado)
        self.assertEqual(sensores["S-002"].sentido_positivo, "jusante_para_montante")
        self.assertEqual(sensores["S-005"].sentido_positivo, "montante_para_jusante")
        lacunas = {s: sum(x.em_lacuna(i) for i in range(169)) for s, x in sensores.items()}
        self.assertEqual(lacunas, {"S-001": 0, "S-002": 169, "S-003": 24, "S-004": 0, "S-005": 0, "S-006": 0})
        self.assertEqual(sum(169 - n for n in lacunas.values()), 821)       # leituras disponíveis na semana
        for sensor in sensores.values():
            self.assertRegex(sensor.tag_scada, r"^SCADA-(PT|FT|LT)-[1-9]\d{3}$")
            self.assertEqual((sensor.status_cadastral, sensor.periodicidade_s), ("ativo", 3600))

    @rastreia("RNF-013")
    def test_catalogo_rotulado_como_sintetico_com_conjunto_e_gerador(self):
        """Tudo do catálogo é `sintetico` (cap. 3 §3.6.2), com o conjunto e o gerador identificados; nunca `real`."""
        proveniencia = self.catalogo.proveniencia
        self.assertEqual((proveniencia.classe, proveniencia.conjunto_id, proveniencia.gerado_por),
                         ("sintetico", "demo-net3@1.0.0+s20261101", "aquagraph-demo@1.0.0"))
        self.assertEqual(self.dados.proveniencia_modelo.classe, "sintetico")
        self.assertEqual(self.dados.proveniencia_modelo.conjunto_id, "net3-wntr-1.5.0-reference")
        self.assertEqual(self.dados.proveniencia_hidraulica.classe, "simulado")
        self.assertEqual(self.dados.proveniencia_hidraulica.conjunto_id, self.dados.preparacao.id)

    def test_catalogo_data_de_referencia_igual_ao_inicio_da_preparacao(self):
        """O catálogo não tem registro posterior à data de referência (cap. 3 §3.7.2) e ela é o `simulated_start`."""
        self.assertEqual(cat.DATA_REFERENCIA, self.dados.preparacao.simulated_start)
        self.assertTrue(all(o.timestamp_deteccao <= cat.DATA_REFERENCIA for o in self.catalogo.ocorrencias))
        self.assertTrue(all(cat.instante_borda(b) < cat.DATA_REFERENCIA for b in self.catalogo.leituras_borda))
        config = carregar_configuracao({"AQUAGRAPH_PERSISTENCIA": "demo", "AQUAGRAPH_PERFIL": "teste",
                                        "AQUAGRAPH_DIR_DADOS": str(IMPLEMENT)}, IMPLEMENT / "nao-existe.env")
        self.assertEqual(config.preparacao.resolve(), PREPARACAO.resolve())


if __name__ == "__main__":
    unittest.main()
