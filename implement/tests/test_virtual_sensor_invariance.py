"""F06 T06-06: sensor virtual altera a observação, não a física (spec F06 §5, plan.md §3).

A mesma avaliação com listas de sensores diferentes deve produzir resultados
hidráulicos idênticos e não alterar o INP, a origem fixada nem os parâmetros do
modelo. Fixture de leitura sem banco (amostra 5 da série preparada Net3).
"""
from copy import deepcopy
import hashlib
from pathlib import Path
import unittest

from src.services.scenario_service import LeakIntervention, capture_origin, run_scenario
from src.services.sensor_evaluation import (DETECTION, DISCRIMINATION, FLOW, PRESSURE, HypothesisPair, VirtualSensor,
                                            candidates, evaluate_sensors, evaluate_virtual_sensors, simulate_hypotheses)
from test_scenario_from_monitoring import prepared_snapshot

ROOT = Path(__file__).resolve().parents[1]
INP = ROOT / "data/reference/net3/Net3.inp"
HYDRAULIC_KEYS = ("times_s", "pressure_mca", "flow_ls", "control_divergence", "verification_summary", "event_pipes",
                  "excluded", "horizon_h", "leak_ls", "modality", "network_sha256")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def model_parameters() -> dict:
    """Parâmetros físicos lidos do INP pelo WNTR (comprimento, diâmetro, rugosidade, cotas, demandas, opções)."""
    import wntr

    network = wntr.network.WaterNetworkModel(str(INP))
    return {
        "pipes": {name: (pipe.length, pipe.diameter, pipe.roughness, pipe.minor_loss, str(pipe.initial_status))
                  for name, pipe in network.pipes()},
        "junctions": {name: (node.elevation, node.base_demand) for name, node in network.junctions()},
        "nodes": sorted(network.node_name_list), "links": sorted(network.link_name_list),
        "options": (network.options.hydraulic.headloss, network.options.hydraulic.accuracy,
                    network.options.hydraulic.demand_multiplier, network.options.time.duration),
    }


def hydraulics(result: dict) -> dict:
    hypotheses = result["hypotheses"]
    return {"series": {key: hypotheses[key] for key in HYDRAULIC_KEYS},
            "executions": [{key: item[key] for key in ("intervention", "verification", "state_at_origin", "warnings")}
                           for item in hypotheses["executions"]]}


class VirtualSensorInvarianceTests(unittest.TestCase):
    def setUp(self):
        self.origin = capture_origin(prepared_snapshot(5), "replay-teste-f06", "dataset-teste-f06", "101")
        self.catalog = candidates(self.origin)

    def test_listas_de_sensores_diferentes_produzem_hidraulica_identica(self):
        origin_before, inp_before, parameters_before = deepcopy(self.origin), sha(INP), model_parameters()
        everything = ([VirtualSensor(PRESSURE, ident) for ident in self.catalog["junctions"]]
                      + [VirtualSensor(FLOW, ident) for ident in self.catalog["pipes"]])
        lists = {"um": [VirtualSensor(PRESSURE, "60")], "todos": everything, "nenhum": [],
                 "outro": [VirtualSensor(FLOW, "233"), VirtualSensor(PRESSURE, "60"), VirtualSensor(PRESSURE, "60")]}
        for pair in (HypothesisPair(DETECTION, 10.0), HypothesisPair(DISCRIMINATION, 10.0, "177")):
            with self.subTest(modality=pair.modalidade):
                results = {name: evaluate_virtual_sensors(self.origin, pair, 6, sensors) for name, sensors in lists.items()}
                reference = hydraulics(results["um"])
                for name, result in results.items():
                    self.assertEqual(hydraulics(result), reference, name)
                # Mesmo ponto em listas diferentes: mesma leitura e mesma classificação.
                rows = [next(row for row in results[name]["evaluation"]["rows"] if row["elemento_id"] == "60"
                             and row["grandeza"] == PRESSURE) for name in ("um", "todos", "outro")]
                fields = ("pico_abs", "instante_s", "h1_no_pico", "h2_no_pico", "ganho", "sem_ganho", "prioridade")
                self.assertEqual({tuple(row[f] for f in fields) for row in rows}.__len__(), 1)
                self.assertEqual(len(results["outro"]["evaluation"]["rows"]), 2)  # duplicata ignorada
                self.assertEqual(len(results["todos"]["evaluation"]["rows"]), 92 + 117)
                # Execuções distintas (IDs novos), física idêntica: nenhum cache esconde a comparação.
                self.assertEqual(len({r["hypotheses"]["hypotheses_id"] for r in results.values()}), len(lists))
        self.assertEqual(self.origin, origin_before)
        self.assertEqual(sha(INP), inp_before)
        self.assertEqual(model_parameters(), parameters_before)

    def test_series_sao_as_de_run_scenario_sem_sensores(self):
        """As séries avaliadas são exatamente as da execução F05 direta, que não conhece sensores."""
        sensors = [VirtualSensor(PRESSURE, ident) for ident in self.catalog["junctions"]]
        detection = evaluate_virtual_sensors(self.origin, HypothesisPair(DETECTION, 10.0), 6, sensors)["hypotheses"]
        discrimination = evaluate_virtual_sensors(self.origin, HypothesisPair(DISCRIMINATION, 10.0, "177"), 6,
                                                  sensors)["hypotheses"]
        leak_101 = run_scenario(self.origin, LeakIntervention("101", 10.0), 6)["deltas"]
        leak_177 = run_scenario(self.origin, LeakIntervention("177", 10.0), 6)["deltas"]
        cases = ((detection, (leak_101, "ref"), (leak_101, "alt")),
                 (discrimination, (leak_101, "alt"), (leak_177, "alt")))
        for hypotheses, (first, first_key), (second, second_key) in cases:
            with self.subTest(modality=hypotheses["modality"]):
                self.assertEqual(hypotheses["times_s"], first["times_s"])
                for table, kind in (("pressure_mca", "pressure"), ("flow_ls", "flow")):
                    self.assertTrue(hypotheses[table])
                    for ident, (h1, h2) in hypotheses[table].items():
                        self.assertEqual(h1, first[kind][ident][first_key], (table, ident))
                        self.assertEqual(h2, second[kind][ident][second_key], (table, ident))

    def test_avaliacao_e_funcao_pura_sobre_as_hipoteses(self):
        hypotheses = simulate_hypotheses(self.origin, HypothesisPair(DETECTION, 10.0), 6)
        frozen = deepcopy(hypotheses)
        evaluations = [evaluate_sensors(hypotheses, sensors) for sensors in
                       ([], [VirtualSensor(PRESSURE, "60")], [VirtualSensor(FLOW, ident) for ident in self.catalog["pipes"]])]
        self.assertEqual(hypotheses, frozen)
        strip = [[{k: v for k, v in item.items() if k != "ja_selecionado"} for item in e["suggestions"]] for e in evaluations]
        self.assertEqual(strip[0], strip[1])
        self.assertEqual(strip[0], strip[2])
        self.assertEqual({e["summary"]["network_points_with_gain"] for e in evaluations}.__len__(), 1)

    def test_sensor_virtual_nao_entra_no_modelo(self):
        result = evaluate_virtual_sensors(self.origin, HypothesisPair(DETECTION, 10.0), 3,
                                          [VirtualSensor(PRESSURE, "60"), VirtualSensor(FLOW, "101")])
        hypotheses = result["hypotheses"]
        # Únicas alterações do modelo na cópia: o ponto do vazamento e a metade ligada ao nó final do INP.
        self.assertEqual(hypotheses["excluded"]["exclusive_to_one_hypothesis"], ["101-VZ", "101-VZ-B"])
        intervention = hypotheses["executions"][0]["intervention"]
        self.assertEqual((intervention["kind"], intervention["pipe_id"], intervention["flow_ls"]), ("vazamento", "101", 10.0))
        self.assertEqual(set(hypotheses["pressure_mca"]), set(self.catalog["junctions"]))
        self.assertEqual(set(hypotheses["flow_ls"]), set(self.catalog["pipes"]))
        self.assertTrue(all(sensor.virtual for sensor in (VirtualSensor(PRESSURE, "60"), VirtualSensor(FLOW, "101"))))
        for kwargs in ({"grandeza": PRESSURE, "elemento_id": "60", "virtual": False},
                       {"grandeza": "acústica", "elemento_id": "101"}, {"grandeza": FLOW, "elemento_id": ""}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                VirtualSensor(**kwargs)

    def test_elemento_inexistente_ou_nao_candidato_recusado(self):
        hypotheses = simulate_hypotheses(self.origin, HypothesisPair(DETECTION, 10.0), 0)
        for sensor in (VirtualSensor(PRESSURE, "NAO-EXISTE"), VirtualSensor(PRESSURE, "1"),  # tanque 1
                       VirtualSensor(FLOW, "10"), VirtualSensor(PRESSURE, "101-VZ")):  # bomba 10; nó só da hipótese
            with self.subTest(sensor=sensor), self.assertRaisesRegex(ValueError, "não é"):
                evaluate_sensors(hypotheses, [sensor])
        with self.assertRaises(TypeError):
            evaluate_sensors(hypotheses, [("pressão", "60")])


if __name__ == "__main__":
    unittest.main()
