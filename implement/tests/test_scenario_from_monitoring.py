"""F05 T05-08 a T05-12 / CA-020: Tela 2 a partir do snapshot da Tela 1, com isolamento.

Testes de serviço usam um snapshot montado a partir das séries preparadas Net3
(mesmos campos das views aq_operational), sem banco. A classe AppTest exige
PostgreSQL real (opt-in) e exercita entrada, execução e retorno pela interface.
"""
from copy import deepcopy
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import unittest
import uuid

from src.services.scenario_diff import rows_at, scenario_deltas, summary_at
from src.services.scenario_service import (PRE_ORIGIN_FLOW_LS, LeakIntervention, PumpIntervention, ScenarioBlocked,
                                           TOLERANCE_FLOW_LS, TOLERANCE_PRESSURE_MCA, capture_origin, max_horizon_h,
                                           pumps, run_scenario)

ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "data/prepared/net3/reference-v1"
INP = ROOT / "data/reference/net3/Net3.inp"
MANIFEST = json.loads((PREPARED / "manifest.json").read_text(encoding="utf-8"))


def read(name):
    with (PREPARED / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


SAMPLES, NODES, LINKS = read("samples.csv"), read("nodes.csv"), read("links.csv")


def prepared_snapshot(index: int) -> dict:
    """Mesmo formato do snapshot liberado (views aq_operational); fixture de leitura, sem banco."""
    sample = next(row for row in SAMPLES if int(row["indice_amostra"]) == index)
    return {
        "status": {"state": "pausada", "cursor": index},
        "sample": {"sample_index": index, "elapsed_s": int(sample["instante_relativo_s"]),
                   "simulated_at": sample["data_hora_simulada"], "network_sha256": MANIFEST["network_sha256"],
                   "preparation_id": MANIFEST["id"], "source": "simulado"},
        "nodes": [{"node_id": row["no_id"], "node_type": row["no_tipo"], "pressure_mca": float(row["pressao_mca"])}
                  for row in NODES if int(row["indice_amostra"]) == index],
        "links": [{"link_id": row["ligacao_id"], "link_type": row["ligacao_tipo"], "start_node_id": row["no_montante_id"],
                   "end_node_id": row["no_jusante_id"], "flow_ls": float(row["vazao_ls"]),
                   "status_code": int(row["estado_codigo"])} for row in LINKS if int(row["indice_amostra"]) == index],
        "records": [],
    }


def prepared_series(index: int, kind: str) -> dict:
    rows, key, value = (NODES, "no_id", "pressao_mca") if kind == "pressure" else (LINKS, "ligacao_id", "vazao_ls")
    return {row[key]: float(row[value]) for row in rows if int(row["indice_amostra"]) == index}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ScenarioServiceTests(unittest.TestCase):
    def origin(self, index=5, pipe="101"):
        return capture_origin(prepared_snapshot(index), "replay-teste", "dataset-teste", pipe)

    def test_origem_e_copia_imutavel_do_snapshot_liberado(self):
        snapshot = prepared_snapshot(5)
        origin = capture_origin(snapshot, "replay-teste", "dataset-teste", "101")
        self.assertEqual((origin["sample_index"], origin["elapsed_s"], origin["pipe_id"]), (5, 18000, "101"))
        self.assertEqual(origin["network_sha256"], MANIFEST["network_sha256"])
        frozen = deepcopy(origin)
        snapshot["nodes"][0]["pressure_mca"] = -999.0
        snapshot["sample"]["sample_index"] = 99
        self.assertEqual(origin, frozen)

    def test_snapshot_incompleto_fica_pendente_com_motivo(self):
        missing_nodes = prepared_snapshot(5)
        missing_nodes["nodes"] = []
        missing_time = prepared_snapshot(5)
        del missing_time["sample"]["elapsed_s"]
        missing_reading = prepared_snapshot(5)
        missing_reading["links"] = [k for k in missing_reading["links"] if k["link_id"] != "101"]
        for snapshot, reason in ((missing_nodes, "pressões"), (missing_time, "elapsed_s"), (missing_reading, "Trecho 101"),
                                 ({"sample": None}, "sem amostra")):
            with self.subTest(reason=reason), self.assertRaisesRegex(ScenarioBlocked, reason):
                capture_origin(snapshot, "r", "d", "101")

    def test_bomba_10_desligada_reconstitui_amostra_e_calcula_deltas(self):
        origin = self.origin(5)
        snapshot_before, inp_before = deepcopy(origin), sha(INP)
        catalog = {item["pump_id"]: item for item in pumps(origin)}
        self.assertEqual(catalog["10"]["status_at_origin"], "ligada")
        self.assertTrue(catalog["10"]["supported"])
        result = run_scenario(origin, PumpIntervention("10", "desligada"), 6)
        self.assertEqual(origin, snapshot_before)
        self.assertEqual(sha(INP), inp_before)
        verification = result["verification"]
        self.assertLessEqual(verification["reproduction"]["max_pressure_mca"], TOLERANCE_PRESSURE_MCA)
        self.assertLessEqual(verification["reproduction"]["max_flow_ls"], TOLERANCE_FLOW_LS)
        self.assertEqual(verification["pre_origin"]["steps"], 5)
        self.assertLessEqual(verification["pre_origin"]["pressure_mca"], TOLERANCE_PRESSURE_MCA)
        deltas = result["deltas"]
        self.assertEqual(deltas["times_s"], list(range(18000, 18000 + 7 * 3600, 3600)))
        self.assertEqual(len(deltas["pressure"]), 97)
        self.assertEqual(len(deltas["flow"]), 119)
        pump = deltas["flow"]["10"]
        self.assertGreater(pump["ref"][0], 100)
        self.assertAlmostEqual(pump["alt"][0], 0.0, places=3)
        for node, item in deltas["pressure"].items():
            self.assertEqual(item["delta"], [a - r for r, a in zip(item["ref"], item["alt"])])
        self.assertLess(summary_at(deltas, 0)["largest_drop"]["delta"], -10)
        self.assertEqual(len(result["intervention"]["removed_controls"]), 13)
        self.assertNotEqual(result["execution_id"], run_scenario(origin, PumpIntervention("10", "desligada"), 0)["execution_id"])

    def test_horizonte_da_referencia_coincide_com_serie_preparada(self):
        # Evidência de validação offline: a referência projetada reproduz a série
        # preparada; em execução, a Tela 2 nunca lê essas amostras futuras.
        result = run_scenario(self.origin(20, "177"), PumpIntervention("10", "ligada"), 6)
        for step, time_s in enumerate(result["deltas"]["times_s"]):
            expected_p, expected_q = prepared_series(time_s // 3600, "pressure"), prepared_series(time_s // 3600, "flow")
            self.assertLessEqual(max(abs(item["ref"][step] - expected_p[n]) for n, item in result["deltas"]["pressure"].items()),
                                 TOLERANCE_PRESSURE_MCA)
            self.assertLessEqual(max(abs(item["ref"][step] - expected_q[k]) for k, item in result["deltas"]["flow"].items()),
                                 TOLERANCE_FLOW_LS)

    def test_intervencoes_invalidas_ou_nao_demonstraveis_bloqueiam_sem_resultado(self):
        origin = self.origin(5)
        cases = [
            (PumpIntervention("10", "ligada"), "já está ligada"),
            (PumpIntervention("335", "desligada" if origin["status_code"]["335"] == 1 else "ligada"), "condicional"),
            (PumpIntervention("BOMBA-X", "ligada"), "não existe"),
            (PumpIntervention("10", "velocidade 80%"), "não suportado"),
            (LeakIntervention("101", 0.0), "inválido"),
            (LeakIntervention("101", 150.0), "inválido"),
            (LeakIntervention("NAO-EXISTE", 5.0), "não existe"),
        ]
        for intervention, reason in cases:
            with self.subTest(intervention=intervention), self.assertRaisesRegex(ScenarioBlocked, reason):
                run_scenario(origin, intervention, 6)
        with self.assertRaisesRegex(ScenarioBlocked, "Horizonte"):
            run_scenario(origin, PumpIntervention("10", "desligada"), 25)
        catalog = {item["pump_id"]: item for item in pumps(origin)}
        self.assertFalse(catalog["335"]["supported"])
        self.assertIn("nível de tanque", catalog["335"]["reason"])

    def test_amostra_divergente_bloqueia_reconstituicao(self):
        origin = self.origin(5)
        origin["pressure_mca"]["101"] += 5.0
        with self.assertRaisesRegex(ScenarioBlocked, "não reproduz a amostra liberada"):
            run_scenario(origin, PumpIntervention("10", "desligada"), 1)

    def test_vazamento_no_ponto_medio_do_trecho(self):
        origin = self.origin(12, "177")
        result = run_scenario(origin, LeakIntervention("177", 20.0), 3)
        deltas = result["deltas"]
        self.assertEqual(deltas["only_alternative"], {"nodes": ["177-VZ"], "links": ["177-VZ-B"]})
        self.assertLessEqual(result["verification"]["pre_origin"]["flow_ls"], TOLERANCE_FLOW_LS)
        upstream = deltas["flow"]["177"]
        # O ID original é a metade de montante; a jusante é exclusiva da alternativa.
        self.assertTrue(all(abs(row["delta"]) > 0 for row in rows_at(deltas, "flow", 0) if row["id"] == "177"))
        self.assertTrue(any("demand-driven" in item for item in result["limitations"]))
        self.assertLess(summary_at(deltas, 0)["largest_drop"]["delta"], 0)
        self.assertGreater(abs(upstream["delta"][0]), 1)

    def test_vazamento_recusado_em_trecho_operado_por_controle(self):
        # Trecho 330 abre/fecha por nível do tanque 1; dividi-lo deixaria a metade nova fora do controle.
        with self.assertRaisesRegex(ScenarioBlocked, "controle automático"):
            run_scenario(self.origin(5, "330"), LeakIntervention("330", 0.001), 3)

    def test_vazamento_tardio_aceita_ruido_de_convergencia_pre_origem(self):
        result = run_scenario(self.origin(100, "113"), LeakIntervention("113", 5.0), 1)
        self.assertLessEqual(result["verification"]["pre_origin"]["flow_ls"], PRE_ORIGIN_FLOW_LS)
        self.assertLessEqual(result["verification"]["reproduction"]["max_flow_ls"], TOLERANCE_FLOW_LS)

    def test_manter_bomba_desligada_suspende_reabertura_programada(self):
        origin = self.origin(15)  # bomba 10 fecha às 15 h e reabriria às 25 h
        self.assertEqual(origin["status_code"]["10"], 0)
        with self.assertRaisesRegex(ScenarioBlocked, "nenhum controle automático"):
            run_scenario(origin, PumpIntervention("10", "desligada"), 6)
        result = run_scenario(origin, PumpIntervention("10", "desligada"), 12)
        pump = result["deltas"]["flow"]["10"]
        self.assertEqual(pump["ref"][0], pump["alt"][0])
        self.assertGreater(pump["ref"][10], 100)  # 25 h na referência: reaberta pelo controle
        self.assertAlmostEqual(pump["alt"][10], 0.0, places=3)  # alternativa mantém desligada

    def test_horizonte_limitado_a_duracao_do_modelo_e_estado_registrado(self):
        origin = self.origin(160, "101")
        self.assertEqual(max_horizon_h(origin), 8)
        with self.assertRaisesRegex(ScenarioBlocked, "ultrapassa a duração do modelo"):
            run_scenario(origin, PumpIntervention("10", "ligada"), 12)
        state = run_scenario(origin, PumpIntervention("10", "ligada"), 8)["state_at_origin"]
        self.assertEqual(set(state["tank_levels_m"]), {"1", "2", "3"})
        self.assertEqual(set(state["pump_status"]), {"10", "335"})
        self.assertEqual(state["time"]["origin_s"], 160 * 3600)
        self.assertEqual(state["hydraulic"]["accuracy"], 0.001)

    def test_deltas_exigem_mesmo_horizonte(self):
        base = {"times_s": [0, 3600], "pressure_mca": {"N": [1.0, 2.0]}, "flow_ls": {"L": [3.0, 4.0]}}
        other = {"times_s": [0], "pressure_mca": {"N": [1.0]}, "flow_ls": {"L": [3.0]}}
        with self.assertRaises(ValueError):
            scenario_deltas(base, other)
        same = scenario_deltas(base, {"times_s": [0, 3600], "pressure_mca": {"N": [0.5, 2.5]}, "flow_ls": {"L": [3.0, 1.0]}})
        self.assertEqual(same["pressure"]["N"]["delta"], [-0.5, 0.5])
        self.assertEqual(same["flow"]["L"]["delta"], [0.0, -3.0])


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class ScenarioFromMonitoringAppTests(unittest.TestCase):
    """CA-020 pela interface: entrada, execução e retorno sem alterar a Tela 1."""

    @classmethod
    def setUpClass(cls):
        from src.services.integration_service import import_complementary, prepare_complementary
        cls.dataset_id = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                                    ROOT / "data/reference/net3", MANIFEST["id"]))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        self.worker, self.reader = ReplayWorker(), ReplayReader()
        self.replay_id = "scenario-" + uuid.uuid4().hex
        self.at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        self.worker.create(self.replay_id, MANIFEST["id"])
        self.worker.transition(self.replay_id, "start", at=self.at)
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=301))
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=302))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 5)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            self.worker.transition(self.replay_id, "fail", at=datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1))

    def released(self):
        return self.reader.database.query(
            f"(SELECT count(*) FROM aq_operational.samples WHERE replay_id='{self.replay_id}')")

    def test_entrada_execucao_e_retorno_preservam_monitoramento(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=60).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        selected = "101"
        app.selectbox(key="pipe_choice").select(selected).run()
        self.assertFalse(app.exception)
        snapshot_before = deepcopy(app.session_state["monitoring_snapshot"])
        app.button(key="open-scenario").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["screen"], "simulacao")
        origin = deepcopy(app.session_state["scenario_origin"])
        self.assertEqual((origin["sample_index"], origin["pipe_id"], origin["replay_id"]), (5, selected, self.replay_id))
        text = " ".join(item.value for item in app.markdown)
        # TUI-02: o título identifica a Tela 2; a pílula repetida (e o âmbar de "pausada") saiu.
        header = next(item.value for item in app.markdown if 'class="aq-header"' in item.value)
        self.assertIn("AquaGraph · Simulação e Testes de Rede", header)
        self.assertIn("Origem fixada · amostra 5", header)
        self.assertNotIn("aq-pill paused", header)
        self.assertIn("Resultado Pendente de Execução", text)
        self.assertFalse([m for m in app.metric if m.label.startswith("ΔQ")])
        # Monitoramento avança enquanto a Tela 2 está aberta: a origem não muda.
        self.worker.transition(self.replay_id, "resume", at=self.at + timedelta(seconds=400))
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=520))
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=521))
        app.run()
        self.assertEqual(app.session_state["scenario_origin"], origin)
        status, released = self.reader.status(self.replay_id), self.released()
        self.assertEqual((status["cursor"], released), (7, 8))
        app.button(key="run-scenario").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        result = app.session_state["scenario_result"]
        self.assertEqual(result["base_id"], origin["origin_id"])
        self.assertEqual(result["intervention"]["pump_id"], "10")
        self.assertEqual(result["intervention"]["status"], "desligada")
        self.assertTrue([m for m in app.metric if m.label == "ΔQ no trecho (L/s)"])
        self.assertEqual(self.reader.status(self.replay_id), status)
        self.assertEqual(self.released(), released)
        app.button(key="back-monitoring").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["screen"], "monitoramento")
        self.assertEqual(app.session_state["monitoring_snapshot"], snapshot_before)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        self.assertEqual(app.selectbox(key="replay_choice").value, self.replay_id)
        self.assertIn("Snapshot exibido · amostra 5", " ".join(item.value for item in app.markdown))
        app.button(key="refresh_snapshot").click().run()
        self.assertEqual(app.session_state["monitoring_snapshot"]["sample"]["sample_index"], 7)
        self.assertEqual(self.reader.status(self.replay_id), status)


if __name__ == "__main__":
    unittest.main()
