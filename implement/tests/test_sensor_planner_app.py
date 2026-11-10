"""F06 T06-03/T06-04 pela interface: Tela 2 → “Sensores novos (virtuais)” com PostgreSQL real (opt-in).

Segue o padrão de test_scenario_from_monitoring.py: replay com ID único, origem
fixada pela Tela 1, execução sem alterar cursor/liberações e retorno preservado.
O clique no mapa usa o protocolo de seleção Plotly do AppTest (não é navegador).
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
import uuid

from test_scenario_from_monitoring import MANIFEST

ROOT = Path(__file__).resolve().parents[1]
KIND = "Sensores novos (virtuais)"


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class SensorPlannerAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.services.integration_service import import_complementary, prepare_complementary
        cls.dataset_id = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                                    ROOT / "data/reference/net3", MANIFEST["id"]))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        self.worker, self.reader = ReplayWorker(), ReplayReader()
        self.replay_id = "f06-sensores-" + uuid.uuid4().hex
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

    def metrics(self, app) -> dict:
        return {metric.label: metric.value for metric in app.metric}

    def assert_clean(self, app):
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def click_node(self, app, node_id: str):
        """Evento de seleção Plotly no traço de junções do mapa de sensores (customdata no:<id>)."""
        chart = next(item for item in app.get("plotly_chart")
                     if any(trace.get("name") == "Junções" for trace in json.loads(item.proto.spec)["data"]))
        traces = json.loads(chart.proto.spec)["data"]
        curve = next(i for i, trace in enumerate(traces) if trace.get("name") == "Junções")
        point = traces[curve]["text"].index(node_id)
        states = app._tree.get_widget_states()
        event = states.widgets.add()
        event.id = chart.proto.id
        event.string_value = json.dumps({"selection": {"points": [{
            "curve_number": curve, "point_index": point, "point_number": point, "x": traces[curve]["x"][point],
            "y": traces[curve]["y"][point], "customdata": "no:" + node_id}], "point_indices": [point], "box": [],
            "lasso": []}})
        app._run(states)
        self.assert_clean(app)

    def open_sensor_tab(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=90).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        app.selectbox(key="pipe_choice").select("101").run()
        self.assert_clean(app)
        snapshot = deepcopy(app.session_state["monitoring_snapshot"])
        app.button(key="open-scenario").click().run()
        self.assert_clean(app)
        self.assertIn(KIND, app.radio(key="scenario_kind").options)
        app.radio(key="scenario_kind").set_value(KIND).run()
        self.assert_clean(app)
        return app, snapshot

    def assert_pending(self, app):
        self.assertIsNone(app.session_state["sensor_hypotheses"])
        self.assertIn("Resultado Pendente de Execução", " ".join(item.value for item in app.markdown))
        self.assertNotIn("Sem ganho", self.metrics(app))
        self.assertFalse(app.dataframe)

    def run_sensors(self, app) -> dict:
        app.button(key="run-sensors").click().run()
        self.assert_clean(app)
        self.assertIn("Sem ganho", self.metrics(app))
        return app.session_state["sensor_hypotheses"]

    def test_sensores_virtuais_pendente_execucao_resultado_e_retorno(self):
        app, snapshot_before = self.open_sensor_tab()
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("Sensor virtual não altera a rede", text)
        self.assertIn("Resultado Pendente de Execução", text)
        self.assertNotIn("Sem ganho", self.metrics(app))  # CA-006: nenhum número antes de executar
        self.assertFalse(app.dataframe)
        self.assertEqual(app.multiselect(key="sensor_nodes").value, ["10", "101"])
        self.assertEqual(app.multiselect(key="sensor_pipes").value, ["101"])
        self.assertEqual(app.number_input(key="sensor_threshold_mca").value, 0.5)
        self.assertEqual(app.number_input(key="sensor_threshold_ls").value, 1.0)
        status, released = self.reader.status(self.replay_id), self.released()

        app.button(key="run-sensors").click().run()
        self.assert_clean(app)
        hypotheses = app.session_state["sensor_hypotheses"]
        self.assertEqual(hypotheses["origin"]["origin_id"], app.session_state["scenario_origin"]["origin_id"])
        self.assertEqual(hypotheses["hypotheses"][1]["label"], "H2 · vazamento de 10,0 L/s no trecho 101")
        metrics = self.metrics(app)
        self.assertEqual(metrics["Sensores avaliados"], "3")
        self.assertEqual(metrics["Sem ganho"], "2 de 3")  # pressões nas pontas < 0,5 mca com 10 L/s em 6 h
        self.assertEqual(metrics["Melhor ponto selecionado"], "Trecho 101 · 1,00")
        table = app.dataframe[0].value
        self.assertEqual(list(table["Sensor"]), ["Pressão · nó 10", "Pressão · nó 101", "Vazão · trecho 101"])
        self.assertEqual(list(table["Sem ganho"]), ["sim", "sim", "não"])
        text = " ".join(item.value for item in app.markdown)
        for expected in ("Justificativas, limitações e ausências", "não melhora a discriminação",
                         "Acústica não é simulada pelo EPANET", "sem otimização combinatória", "Sugestões"):
            self.assertIn(expected, text)
        recommendations = app.json[0].value if isinstance(app.json[0].value, list) else json.loads(app.json[0].value)
        self.assertEqual([item["sem_ganho"] for item in recommendations], [True, True, False])
        self.assertEqual(self.reader.status(self.replay_id), status)
        self.assertEqual(self.released(), released)

        # Clique no mapa e sugestão acrescentam sensores sem nova simulação (mesmas hipóteses).
        self.click_node(app, "60")
        self.assertEqual(app.multiselect(key="sensor_nodes").value, ["10", "101", "60"])
        self.assertEqual(app.session_state["sensor_hypotheses"]["hypotheses_id"], hypotheses["hypotheses_id"])
        self.assertEqual(self.metrics(app)["Sem ganho"], "3 de 4")
        app.button(key="add-suggestion-2").click().run()
        self.assert_clean(app)
        self.assertEqual(app.multiselect(key="sensor_pipes").value, ["101", "20"])
        self.assertEqual(self.metrics(app)["Sem ganho"], "3 de 5")
        app.number_input(key="sensor_threshold_mca").set_value(0.3).run()
        self.assert_clean(app)
        self.assertEqual(self.metrics(app)["Sem ganho"], "1 de 5")  # só o nó 60 continua abaixo do limiar
        self.assertEqual(app.session_state["sensor_hypotheses"]["hypotheses_id"], hypotheses["hypotheses_id"])

        # Mudar a hipótese devolve o estado pendente, sem números antigos.
        app.number_input(key="sensor_leak_ls").set_value(30.0).run()
        self.assert_clean(app)
        self.assertIsNone(app.session_state["sensor_hypotheses"])
        self.assertIn("Resultado Pendente de Execução", " ".join(item.value for item in app.markdown))
        self.assertNotIn("Sem ganho", self.metrics(app))
        self.assertEqual(self.reader.status(self.replay_id), status)

        app.button(key="back-monitoring").click().run()
        self.assert_clean(app)
        self.assertEqual(app.session_state["screen"], "monitoramento")
        self.assertEqual(app.session_state["monitoring_snapshot"], snapshot_before)
        self.assertEqual(app.selectbox(key="pipe_choice").value, "101")


    def test_discriminacao_e_volta_a_pendente_ao_mudar_hipoteses(self):
        app, _ = self.open_sensor_tab()
        status, released = self.reader.status(self.replay_id), self.released()
        app.radio(key="sensor_modality").set_value("vazamento_x_vazamento").run()
        self.assert_clean(app)
        other = app.selectbox(key="sensor_other_pipe")
        self.assertNotIn("101", other.options)  # trecho de origem não pode ser H2
        self.assertNotIn("330", other.options)  # trecho com controle automático não aceita vazamento
        other.select("177").run()
        self.assert_clean(app)
        self.assert_pending(app)
        review = " ".join(item.value for item in app.markdown)
        self.assertIn("2 execuções pareadas (4 simulações EPANET", review)
        hypotheses = self.run_sensors(app)
        self.assertEqual(hypotheses["event_pipes"], ["101", "177"])
        self.assertEqual((hypotheses["verification_summary"]["executions"],
                          hypotheses["verification_summary"]["simulations"]), (2, 4))
        self.assertEqual([item["label"] for item in hypotheses["hypotheses"]],
                         ["H1 · vazamento de 10,0 L/s no trecho 101", "H2 · vazamento de 10,0 L/s no trecho 177"])
        self.assertEqual(self.metrics(app)["Sensores avaliados"], "3")
        self.assertIn("objetivo discriminação", " ".join(item.value for item in app.markdown))
        # Cada mudança de hipótese ou horizonte descarta o resultado anterior (CA-006).
        app.selectbox(key="sensor_other_pipe").select("113").run()
        self.assert_clean(app)
        self.assert_pending(app)
        self.assertEqual(self.run_sensors(app)["event_pipes"], ["101", "113"])
        app.select_slider(key="scenario_horizon").set_value(3).run()
        self.assert_clean(app)
        self.assert_pending(app)
        hypotheses = self.run_sensors(app)
        self.assertEqual((hypotheses["horizon_h"], len(hypotheses["times_s"])), (3, 4))
        app.radio(key="sensor_modality").set_value("sem_evento_x_vazamento").run()
        self.assert_clean(app)
        self.assert_pending(app)
        self.assertFalse([box for box in app.selectbox if box.key == "sensor_other_pipe"])
        self.assertEqual(self.run_sensors(app)["event_pipes"], ["101"])
        self.assertEqual(self.reader.status(self.replay_id), status)
        self.assertEqual(self.released(), released)


if __name__ == "__main__":
    unittest.main()
