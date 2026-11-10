"""TAV-05: Tela 1 ao vivo — auxiliares de apresentação e AppTest com PostgreSQL real (opt-in).

AppTest executa a página sem navegador: cada `run()` é uma execução completa do script,
como a que o fragmento de acompanhamento dispara a cada ~2 s. IDs exclusivos
`tav-ui-<uuid>`; o relógio injetado do worker (API de teste) avança as amostras, e a
reprodução começa num instante futuro sintético para ser a "execução mais recente".
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
import uuid

from src.ui.live_monitor import default_replay, is_stale, live_pill

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT.parent / "mocks/net3-complementar/v1"
NET = ROOT / "data/reference/net3"


class LiveHelpersTests(unittest.TestCase):
    def test_reproducao_padrao(self):
        runs = [{"replay_id": "net3-integracao-mocks-v1", "state": "pausada", "started_at": "2026-11-08T00:00:00+00:00"},
                {"replay_id": "a", "state": "executando", "started_at": "2026-11-10T10:00:00+00:00"},
                {"replay_id": "b", "state": "executando", "started_at": "2026-11-10T11:00:00+00:00"},
                {"replay_id": "c", "state": "pausada", "started_at": "2026-11-10T12:00:00+00:00"}]
        self.assertEqual(default_replay(runs), "b")
        self.assertEqual(default_replay([r for r in runs if r["state"] != "executando"]), "net3-integracao-mocks-v1")
        self.assertIsNone(default_replay([runs[3]]))
        self.assertIsNone(default_replay([]))

    def test_amostra_nova_ou_mudanca_de_estado(self):
        snapshot = {"status": {"state": "executando"}, "sample": {"sample_index": 3}}
        self.assertFalse(is_stale({"state": "executando", "cursor": 3}, snapshot))
        self.assertTrue(is_stale({"state": "executando", "cursor": 4}, snapshot))
        self.assertTrue(is_stale({"state": "pausada", "cursor": 3}, snapshot))
        self.assertTrue(is_stale({"state": "executando", "cursor": 0}, {"status": {"state": "executando"}, "sample": None}))
        self.assertFalse(is_stale(None, snapshot))

    def test_selo_ao_vivo(self):
        running = {"state": "executando", "seconds_per_hour": 30}
        self.assertEqual(live_pill(running, True), ("live", "Ao vivo · 1 h simulada a cada 30 s"))
        self.assertIsNone(live_pill(running, False))
        self.assertIsNone(live_pill({"state": "pausada", "seconds_per_hour": 30}, True))


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class LiveScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.replay.importer import import_preparation
        from src.services.integration_service import import_complementary, prepare_complementary
        prepared = ROOT / "data/prepared/net3/reference-v1"
        cls.preparation_id = json.loads((prepared / "manifest.json").read_text(encoding="utf-8"))["id"]
        import_preparation(prepared)
        cls.dataset_id = import_complementary(prepare_complementary(DATASET, NET, cls.preparation_id))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        from src.services.network_query import NetworkQueryService
        self.worker, self.reader, self.query = ReplayWorker(), ReplayReader(), NetworkQueryService()
        self.replay_id = "tav-ui-" + uuid.uuid4().hex
        self.worker.create(self.replay_id, self.preparation_id, 30)
        # Instante futuro sintético: esta reprodução é a "executando" iniciada mais recentemente.
        self.t = datetime.now(timezone.utc).replace(microsecond=0) + timedelta(days=1)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else self.t
            self.worker.transition(self.replay_id, "fail", at=at)

    def tick(self, seconds, action="tick"):
        return self.worker.transition(self.replay_id, action, at=self.t + timedelta(seconds=seconds))

    def app(self, select=True):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=90).run()
        if select:
            app.selectbox(key="replay_choice").select(self.replay_id).run()
            app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        return app

    def text(self, app):
        return " ".join(item.value for item in app.markdown)

    def shown(self, app):
        return app.session_state["monitoring_snapshot"]["sample"]["sample_index"]

    def card(self, app):
        table = app.dataframe[0].value
        return dict(zip(table["Grandeza"], table["Valor"]))

    def test_reproducao_executando_vira_padrao_com_ao_vivo_ligado(self):
        self.tick(0, "start")
        app = self.app(select=False)
        self.assertEqual(app.selectbox(key="replay_choice").value, self.replay_id)
        self.assertTrue(app.toggle(key="live_follow").value)
        self.assertIn("Ao vivo · 1 h simulada a cada 30 s", self.text(app))
        self.assertTrue(any("Última amostra liberada há" in c.value for c in app.caption))

    def test_nova_amostra_aparece_sem_clicar_so_com_ao_vivo_ligado(self):
        self.tick(0, "start")
        app = self.app()
        self.assertTrue(app.toggle(key="live_follow").value)
        selected = app.selectbox(key="pipe_choice").options[3]
        app.selectbox(key="pipe_choice").select(selected).run()
        self.assertEqual(self.shown(app), 0)
        before_values = self.card(app)
        self.tick(30)
        released = self.reader.status(self.replay_id)
        app.run()  # execução seguinte, como a disparada pelo fragmento; sem clicar em "Atualizar consulta"
        self.assertFalse(app.exception)
        self.assertEqual(self.shown(app), 1)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        values = self.card(app)
        self.assertEqual(values["Identificador"], selected)
        link = next(l for l in self.reader.sample(self.replay_id, 1)["links"] if l["link_id"] == selected)
        self.assertEqual(values["Vazão (L/s)"], str(link["flow_ls"]) + " L/s")
        self.assertNotEqual(values, before_values)
        self.assertEqual(self.reader.status(self.replay_id), released)  # a tela não avança nem escreve
        app.toggle(key="live_follow").set_value(False).run()
        self.tick(60)
        app.run()
        self.assertEqual(self.shown(app), 1)
        self.assertTrue(any("Acompanhamento ao vivo desligado" in c.value for c in app.caption))
        self.assertNotIn("Ao vivo · 1 h simulada", self.text(app))
        app.button(key="refresh_snapshot").click().run()
        self.assertEqual(self.shown(app), 2)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)

    def test_pausa_interrompe_o_acompanhamento(self):
        self.tick(0, "start")
        app = self.app()
        self.tick(31, "pause")
        app.run()
        self.assertEqual(app.session_state["monitoring_snapshot"]["status"]["state"], "pausada")
        self.assertEqual(self.shown(app), 1)
        self.assertTrue(any("acompanhamento ao vivo parado" in c.value for c in app.caption))
        self.assertIn("Monitoramento Operacional · reprodução pausada", self.text(app))

    def test_painel_mostra_nivel_gravado_e_ver_no_mapa_seleciona_trecho(self):
        from src.services.risk_monitor import MODEL_ID, RiskMonitor
        self.tick(0, "start")
        self.tick(150)  # amostras 0..5 a 30 s/h
        summary = RiskMonitor(self.replay_id, self.dataset_id, batch_size=6).run_once()
        self.assertEqual(summary["recorded"], 6)
        self.tick(151, "pause")
        app = self.app()
        current = self.query.risk_overview(self.replay_id, MODEL_ID, 5)["current"]
        self.assertEqual((current["sample_index"], current["level"]), (5, "acionar_equipe"))
        text = self.text(app)
        self.assertIn("Situações mais críticas · avaliação agendada", text)
        self.assertIn("Acionar equipe técnica", text)
        self.assertIn(current["payload"]["reason"], text)
        self.assertIn("Prioridade preventiva · 12 meses (lista separada, não soma ao nível)", text)
        self.assertIn(current["payload"]["priorities_f07"]["items"][0]["pipe_id"], text)
        self.assertEqual(text.count('class="aq-strip"'), 1)
        self.assertEqual(text.count("title=\"Amostra "), 6)
        self.assertTrue(any("não modelo treinado" in c.value for c in app.caption))
        self.assertTrue(any("sintéticos" in c.value for c in app.caption))
        self.assertTrue(any("Limitações e método" in e.label for e in app.expander))
        before = self.reader.status(self.replay_id)
        target = current["payload"]["pressure_point"]["candidate_pipes"][-1]
        app.button(key="risk-pipe-" + target).click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assertEqual(self.card(app)["Identificador"], target)
        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
        self.assertEqual([t["name"] for t in traces if t["line"]["color"] == "#f5b83d"], [target])
        self.assertTrue(any("Ponto de atenção investigativo · nó" in m.value for m in app.markdown))
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_sem_avaliacao_gravada_explica_como_iniciar(self):
        self.tick(0, "start")
        app = self.app()
        self.assertIn("Sem avaliação agendada gravada para esta reprodução", self.text(app))
        self.assertIn("tools/demo_ao_vivo.py", self.text(app))

    def test_falha_nas_consultas_ao_vivo_degrada_so_o_painel(self):
        from unittest.mock import patch
        from src.services.network_query import NetworkQueryService
        self.tick(0, "start")
        app = self.app()
        self.tick(30)
        failure = RuntimeError("falha sintética de consulta")
        with patch.object(NetworkQueryService, "risk_overview", side_effect=failure), \
                patch.object(NetworkQueryService, "run_status", side_effect=failure):
            app.run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(self.shown(app), 0)  # sem status, mantém o instante exibido
        self.assertTrue(any("Avaliações agendadas indisponíveis" in item.value for item in app.info))
        self.assertTrue(any("banco temporariamente indisponível" in c.value for c in app.caption))
        self.assertTrue(app.get("plotly_chart"))
        app.run()
        self.assertEqual(self.shown(app), 1)

    def test_ida_e_volta_da_tela2_mantem_origem_fixa(self):
        self.tick(0, "start")
        app = self.app()
        selected = app.selectbox(key="pipe_choice").options[5]
        app.selectbox(key="pipe_choice").select(selected).run()
        app.toggle(key="priority_layer").set_value(True).run()
        app.button(key="open-scenario").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["screen"], "simulacao")
        origin = app.session_state["scenario_origin"]
        self.assertEqual((origin["sample_index"], origin["pipe_id"]), (0, selected))
        self.tick(30)
        app.run()
        self.assertEqual(app.session_state["screen"], "simulacao")
        self.assertEqual(app.session_state["scenario_origin"], origin)
        app.button(key="back-monitoring").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.shown(app), 1)
        self.assertEqual(app.session_state["scenario_origin"], origin)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        self.assertTrue(app.toggle(key="priority_layer").value)
        self.assertTrue(app.toggle(key="live_follow").value)

    def test_evolucao_do_trecho_sem_amostra_futura(self):
        self.tick(0, "start")
        self.tick(90)  # cursor 3
        pipe, nodes = "329", ["61", "123"]
        through_two = self.query.pipe_history(self.replay_id, pipe, nodes, 2)
        self.assertEqual([p["sample_index"] for p in through_two["points"]], [0, 1, 2])
        future = self.query.pipe_history(self.replay_id, pipe, nodes, 10)
        self.assertEqual([p["sample_index"] for p in future["points"]], [0, 1, 2, 3])
        for point in future["points"]:
            released = self.reader.sample(self.replay_id, point["sample_index"])
            link = next(l for l in released["links"] if l["link_id"] == pipe)
            self.assertEqual(point["flow_ls"], link["flow_ls"])
            for node in nodes:
                self.assertEqual(point["pressures"][node], next(n for n in released["nodes"] if n["node_id"] == node)["pressure_mca"])
        app = self.app()
        app.selectbox(key="pipe_choice").select(pipe).run()
        chart = next(c for c in app.get("plotly_chart")
                     if any(t.get("name") == "Vazão (L/s)" for t in json.loads(c.proto.spec)["data"]))
        traces = json.loads(chart.proto.spec)["data"]
        flow = next(t for t in traces if t["name"] == "Vazão (L/s)")
        self.assertEqual(flow["y"], [p["flow_ls"] for p in future["points"]])
        self.assertEqual(sorted(t["name"] for t in traces), ["Pressão nó 123 (mca)", "Pressão nó 61 (mca)", "Vazão (L/s)"])


if __name__ == "__main__":
    unittest.main()
