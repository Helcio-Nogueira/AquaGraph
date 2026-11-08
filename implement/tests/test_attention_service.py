"""F04 descritivo da Tela 1: fixtures sintéticos de snapshot, sem banco nem WNTR."""
from copy import deepcopy
import json
import unittest

from src.services.attention_service import DISPLAY_THRESHOLD_MCA, pressure_attention
from src.ui.schematic_map import map_figure
from src.ui.theme import CANDIDATE, SELECTED


LAYOUT = {
    "P1": {"start_node_id": "J1", "end_node_id": "J2", "coordinates": [[0, 0], [10, 0]]},
    "P2": {"start_node_id": "J2", "end_node_id": "J3", "coordinates": [[10, 0], [20, 0]]},
    "P3": {"start_node_id": "J3", "end_node_id": "T1", "coordinates": [[20, 0], [20, 10]]},
}
LENGTHS = {"P1": 1000.0, "P2": 500.0, "P3": 250.0}


def snapshot(current: dict, means: dict, samples: int = 3) -> dict:
    types = {"T1": "Tank"}
    return {
        "sample": {"sample_index": samples - 1},
        "nodes": [{"node_id": n, "node_type": types.get(n, "Junction"), "pressure_mca": p} for n, p in current.items()],
        "pressure_stats": [{"node_id": n, "node_type": types.get(n, "Junction"), "mean_pressure_mca": m, "samples": samples}
                           for n, m in means.items()],
    }


class PressureAttentionTests(unittest.TestCase):
    def test_uma_amostra_liberada_nao_aponta_no(self):
        result = pressure_attention(snapshot({"J1": 10.0}, {"J1": 10.0}, samples=1), LAYOUT, LENGTHS)
        self.assertEqual(result["status"], "indisponivel")
        self.assertNotIn("node_id", result)
        self.assertIn("2 amostras", result["reason"])

    def test_maior_queda_em_juncao_define_trechos_candidatos_nivel_b(self):
        data = snapshot({"J1": 40.0, "J2": 31.0, "J3": 39.5, "T1": 1.0}, {"J1": 40.5, "J2": 35.0, "J3": 40.0, "T1": 9.0})
        before = deepcopy(data)
        result = pressure_attention(data, LAYOUT, LENGTHS)
        self.assertEqual(data, before)
        # Tanque com maior variação não é junção; o ponto é J2 (−4 mca).
        self.assertEqual(result["status"], "atencao")
        self.assertEqual(result["node_id"], "J2")
        self.assertAlmostEqual(result["deviation_mca"], -4.0)
        self.assertEqual(result["candidate_pipes"], ["P1", "P2"])
        self.assertAlmostEqual(result["search_km"], 1.5)
        self.assertAlmostEqual(result["total_km"], 1.75)
        self.assertEqual(result["levels"], {"A": "alcancado", "B": "alcancado", "C": "fora_do_escopo"})
        self.assertEqual(result["classification"], "anomalia_descritiva")

    def test_queda_abaixo_do_limiar_nao_gera_ponto_de_atencao(self):
        small = DISPLAY_THRESHOLD_MCA / 2
        result = pressure_attention(snapshot({"J1": 40.0 - small, "J2": 35.0}, {"J1": 40.0, "J2": 35.0}), LAYOUT, LENGTHS)
        self.assertEqual(result["status"], "sem_desvio_relevante")
        self.assertNotIn("candidate_pipes", result)

    def test_extensao_ausente_nao_vira_zero(self):
        result = pressure_attention(snapshot({"J2": 30.0}, {"J2": 35.0}), LAYOUT, {"P1": 1000.0})
        self.assertEqual(result["candidate_pipes"], ["P1", "P2"])
        self.assertIsNone(result["search_km"])


class MapLayersTests(unittest.TestCase):
    def test_candidatos_nos_e_selecao_dourada_unica(self):
        nodes = {"J1": {"node_type": "Junction", "coordinates": [0, 0]}, "T1": {"node_type": "Tank", "coordinates": [20, 10]}}
        figure = map_figure(LAYOUT, "P1", nodes=nodes, candidates=["P1", "P2"], attention_node="J1")
        traces = json.loads(figure.to_json())["data"]
        self.assertEqual([t["name"] for t in traces if t["line"]["color"] == SELECTED], ["P1"])
        self.assertEqual([t["name"] for t in traces if t["line"]["color"] == CANDIDATE], ["P2"])
        names = [t["name"] for t in traces]
        self.assertEqual(names[:3], ["P1", "P2", "P3"])
        self.assertIn("Tanques", names)
        self.assertIn("Ponto de atenção", names)
        # Nós não carregam customdata: clique em nó não seleciona tubulação.
        self.assertTrue(all("customdata" not in t for t in traces if t["name"] not in LAYOUT))


if __name__ == "__main__":
    unittest.main()
