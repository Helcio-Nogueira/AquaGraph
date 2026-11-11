"""DEC-031: navegação por seções no menu lateral — AppTest com PostgreSQL real (opt-in).

Percorre Centro Operacional → Onde instalar sensores (com "Calcular") → Envio de equipes → "Ver no Centro
Operacional", conferindo que o contexto (reprodução, dataset, amostra) é o mesmo e que a escolha da seção 1
sobrevive à troca de seção. Reprodução própria `secoes-<uuid>`, pausada na amostra 5 e avaliada pelo serviço.
"""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "src/ui/app.py")


class SidebarStatusTests(unittest.TestCase):
    """Rodapé do menu: selo curto coerente com o estado e com a chave ao vivo (sem banco)."""

    def snapshot(self, state):
        return {"sample": {"sample_index": 7}, "status": {"state": state}}

    def test_selos(self):
        from src.ui.live_monitor import sidebar_status
        self.assertEqual(sidebar_status(self.snapshot("executando"), True), ("live", "Ao vivo · amostra 7"))
        self.assertEqual(sidebar_status(self.snapshot("executando"), False), ("paused", "Ao vivo desligado · amostra 7"))
        self.assertEqual(sidebar_status(self.snapshot("pausada"), True), ("paused", "Pausada · amostra 7"))
        self.assertEqual(sidebar_status(self.snapshot("concluida"), False), ("paused", "Concluída · amostra 7"))
        self.assertEqual(sidebar_status(None, True), ("paused", "Sem amostra exibida"))


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class SectionsAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.services.integration_service import import_complementary, prepare_complementary
        from test_scenario_from_monitoring import MANIFEST
        cls.preparation_id = MANIFEST["id"]
        cls.dataset_id = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                                    ROOT / "data/reference/net3", cls.preparation_id))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        from src.services.risk_monitor import RiskMonitor
        self.worker, self.reader = ReplayWorker(), ReplayReader()
        folder = tempfile.TemporaryDirectory()  # chamados do celular em arquivo próprio do teste
        self.addCleanup(folder.cleanup)
        env = patch.dict(os.environ, {"AQUAGRAPH_FIELD_STORE": str(Path(folder.name) / "chamados.json")})
        env.start()
        self.addCleanup(env.stop)
        self.replay_id = "secoes-" + uuid.uuid4().hex
        at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        self.worker.create(self.replay_id, self.preparation_id)
        self.worker.transition(self.replay_id, "start", at=at)
        self.worker.transition(self.replay_id, "tick", at=at + timedelta(seconds=301))
        self.worker.transition(self.replay_id, "pause", at=at + timedelta(seconds=302))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 5)
        self.assertEqual(RiskMonitor(self.replay_id, self.dataset_id, batch_size=6).run_once()["recorded"], 6)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            self.worker.transition(self.replay_id, "fail",
                                   at=datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1))

    def assert_clean(self, app):
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def texts(self, app):
        return " ".join(item.value for item in app.markdown)

    def test_tres_secoes_com_o_mesmo_contexto(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(APP, default_timeout=120).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        self.assert_clean(app)
        self.assertIn("AquaGraph · Centro Operacional", self.texts(app))
        sidebar = " ".join(item.value for item in app.sidebar.markdown)
        self.assertIn("Pausada · amostra 5", sidebar)
        before = self.reader.status(self.replay_id)

        # Seção 2: mesma reprodução e amostra; cálculo sob demanda guardado na sessão.
        app.switch_page("secoes/sensores.py").run()
        self.assert_clean(app)
        self.assertIn("AquaGraph · Onde instalar sensores", self.texts(app))
        self.assertNotIn("AquaGraph · Centro Operacional", self.texts(app))
        self.assertEqual(app.session_state["monitoring_context"], (self.replay_id, self.dataset_id))
        self.assertTrue(any("Clique em Calcular" in item.value for item in app.info))
        app.button(key="siting-calculate").click().run()
        self.assert_clean(app)
        stored = app.session_state["_aq_siting"]
        self.assertEqual(stored["key"][:3], (self.replay_id, self.dataset_id, 5))
        result = stored["result"]
        self.assertLessEqual(len(result["hypotheses"]), 8)
        self.assertEqual(result["sample_index"], 5)
        self.assertIn("Hipóteses avaliadas", [metric.label for metric in app.metric])
        table = app.table[0].value
        self.assertLessEqual(len(table), 10)
        self.assertEqual(list(table.columns), ["Nº", "Ponto", "Grandeza", "Detecta", "Maior |Δ|"])
        print(f"\n[secoes] seção 2: {len(result['hypotheses'])} hipóteses em {result['timings']['total_s']:.2f} s "
              f"({', '.join(f'{t:.2f}' for t in result['timings']['per_hypothesis_s'])} s)")
        app.run()  # nova execução sem clicar: o resultado da sessão é reaproveitado, sem recalcular
        self.assertIs(app.session_state["_aq_siting"]["result"]["timings"], result["timings"])

        # Seção 3: Agora (avaliação gravada da amostra 5) e Planejado (F07) separados; sem equipes inventadas.
        app.switch_page("secoes/equipes.py").run()
        self.assert_clean(app)
        text = self.texts(app)
        self.assertIn("AquaGraph · Envio de equipes", text)
        self.assertIn("Agora · ocorrência", text)
        self.assertIn("Planejado · preventiva", text)
        self.assertIn('class="aq-order f07-', text)
        self.assertNotIn("Equipe A", text)
        # Enviar equipe: grava o chamado para o celular e a faixa do cartão passa a mostrar a etapa.
        from src.services import field_dispatch
        sends = [button for button in app.button if button.key.startswith("field-send-")]
        self.assertTrue(sends)
        sends[0].click().run()
        self.assert_clean(app)
        calls = field_dispatch.calls()
        self.assertEqual([(call["id"], call["status"]) for call in calls], [("CH-0001", "enviado")])
        self.assertIn("Aguardando confirmação da equipe", self.texts(app))
        self.assertTrue(any(button.key.startswith("field-cancel-") for button in app.button))
        target = app.selectbox(key="dispatch_target").options[-1].rsplit("trecho ", 1)[-1]  # rótulo → trecho
        app.selectbox(key="dispatch_target").select(target).run()
        app.button(key="dispatch-open").click().run()
        self.assert_clean(app)

        # De volta à seção 1: trecho escolhido selecionado e escolhas da seção 1 preservadas.
        self.assertIn("AquaGraph · Centro Operacional", self.texts(app))
        self.assertEqual(app.session_state["selected_pipe"], target)
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assertEqual(app.selectbox(key="replay_choice").value, self.replay_id)
        self.assertEqual(app.selectbox(key="dataset_choice").value, self.dataset_id)
        self.assertEqual(app.session_state["monitoring_snapshot"]["sample"]["sample_index"], 5)
        self.assertEqual(self.reader.status(self.replay_id), before)  # nenhuma seção avança ou grava

    def test_secao_aberta_direto_usa_o_padrao_sem_excecao(self):
        from streamlit.testing.v1 import AppTest
        for page in ("secoes/equipes.py", "secoes/sensores.py"):
            fresh = AppTest.from_file(APP, default_timeout=90).run()  # registra as páginas do menu
            for key in ("monitoring_snapshot", "monitoring_context"):
                del fresh.session_state[key]  # sem snapshot na sessão: a seção lê o padrão por conta própria
            fresh.switch_page(page).run()
            self.assert_clean(fresh)
            context = fresh.session_state["monitoring_context"] if "monitoring_context" in fresh.session_state else None
            if context is not None:  # reprodução padrão encontrada: mesmo dataset padrão da seção 1
                self.assertEqual(context[1], self.reader_datasets(context[0])[0])
            else:
                self.assertTrue(fresh.info)

    def reader_datasets(self, replay_id):
        from src.services.network_query import NetworkQueryService
        return NetworkQueryService().datasets(replay_id)


if __name__ == "__main__":
    unittest.main()
