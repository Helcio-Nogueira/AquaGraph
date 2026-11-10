"""TUI-01: explicações na própria tela (Telas 1 e 2), glossário e ajudas no ponto de uso.

Os testes sem banco conferem o conteúdo de `src/ui/help_texts.py` (termos pedidos,
limiares lidos das constantes dos serviços) e desenham o topo das telas com AppTest.
A classe com PostgreSQL real (opt-in) percorre a aplicação: Tela 1, Tela 2 com uma
simulação executada e o modo de sensores virtuais. IDs exclusivos `tui01-<uuid>`.
"""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

from src.services import attention_service, risk_monitor, sensor_evaluation
from src.simulation import scenario_runner
from src.ui import help_texts

ROOT = Path(__file__).resolve().parents[1]

# Termos citados pela equipe no vídeo de 10/11/2026 (P8) e os pedidos no glossário da TUI-01.
GLOSSARY_TERMS = ("mca", "L/s", "m/s", "ΔP", "ΔQ", "Net3", "EPANET", "WNTR", "replay", "amostra liberada",
                  "Snapshot", "Mock", "Junção", "nó", "Trecho", "ligação", "Horizonte", "Heurística",
                  "Incerteza cadastral", "Demand-driven", "Sensor virtual", "Limiar do instrumento")


def _screen_help(screen):
    from src.ui import help_texts
    help_texts.render_screen_help(screen)


def _texts(elements) -> str:
    return " ".join(item.value for item in elements)


class HelpTextsTests(unittest.TestCase):
    def test_glossario_cobre_os_termos_pedidos(self):
        terms = " ".join(term for term, _ in help_texts.glossary())
        for term in GLOSSARY_TERMS:
            self.assertIn(term, terms)
        mca = next(text for term, text in help_texts.glossary() if term.startswith("mca"))
        self.assertIn("10 mca ≈ 1 bar", mca)
        self.assertTrue(all(text.strip() for _, text in help_texts.glossary()))

    def test_como_ler_diz_para_que_serve_o_fluxo_e_o_que_nao_e(self):
        monitoring, simulation = help_texts.monitoring_guide(), help_texts.simulation_guide()
        for guide in (monitoring, simulation):
            for part in ("**Para que serve.**", "**Como ler, passo a passo**", "1. ", "5. ", "**O que não é**"):
                self.assertIn(part, guide)
        self.assertIn("Nenhum deles confirma vazamento", monitoring)
        self.assertIn("Não é probabilidade de falha", monitoring)
        self.assertIn("cadastro mock", monitoring)
        self.assertIn("O cenário não altera a Tela 1", simulation)
        self.assertIn("Um sensor virtual não muda a rede", simulation)
        self.assertIn("horizonte comparado", simulation)

    def test_limiares_citados_vem_das_constantes_dos_servicos(self):
        self.assertIn("limiares de 10 e 20 mca", help_texts.monitoring_guide())
        with patch.object(risk_monitor, "ATTENTION_MCA", 12.0), patch.object(risk_monitor, "TEAM_MCA", 25.0):
            self.assertIn("limiares de 12 e 25 mca", help_texts.monitoring_guide())
            self.assertIn("de 12 a menos de 25 mca", help_texts.risk_panel())
            self.assertIn("25 mca ou mais", help_texts.risk_panel())
        with patch.object(attention_service, "DISPLAY_THRESHOLD_MCA", 1.5):
            self.assertIn("chega a 1,5 mca", help_texts.attention())
        # 0,3 (acima do piso de 0,2 mca da F06): o texto do piso não pode satisfazer a verificação do padrão.
        with patch.object(sensor_evaluation, "DEFAULT_PRESSURE_THRESHOLD_MCA", 0.3):
            self.assertIn("Padrão 0,3 mca", help_texts.threshold("pressure"))
            self.assertIn("0,3 mca para pressão", help_texts.glossary_markdown())
        self.assertIn("Piso 0,2 mca", help_texts.threshold("pressure"))
        self.assertIn("Piso 0,1 L/s", help_texts.threshold("flow"))
        with patch.object(sensor_evaluation, "MIN_PRESSURE_THRESHOLD_MCA", 0.25), \
                patch.object(sensor_evaluation, "MIN_FLOW_THRESHOLD_LS", 0.5):
            self.assertIn("Piso 0,25 mca", help_texts.threshold("pressure"))
            self.assertIn("Piso 0,5 L/s", help_texts.threshold("flow"))
            self.assertIn("piso de 0,25 mca / 0,5 L/s", help_texts.glossary_markdown())
        with patch.object(scenario_runner, "MAX_HORIZON_H", 12):
            self.assertIn("Vai até 12 h", help_texts.horizon(12))
        self.assertIn("(168 h)", help_texts.horizon(24))
        self.assertIn("crítica ≥ 0,75", help_texts.priority_explainer())
        self.assertIn("soma 0,05", help_texts.priority_explainer())

    def test_topo_das_duas_telas_tem_como_ler_e_glossario_fechados(self):
        from streamlit.testing.v1 import AppTest
        for screen, guide in (("monitoramento", help_texts.monitoring_guide()),
                              ("simulacao", help_texts.simulation_guide())):
            app = AppTest.from_function(_screen_help, args=(screen,), default_timeout=30).run()
            self.assertFalse(app.exception)
            # Popovers (abrem por cima do conteúdo): não são expanders e nada fica aberto empurrando a página.
            self.assertFalse(app.expander)
            texts = [item.value for item in app.markdown]
            self.assertIn(guide, texts)
            glossary = help_texts.glossary_markdown()
            self.assertIn(glossary, texts)
            for term in ("**mca (metro de coluna d'água)**", "**ΔP**", "**ΔQ**", "**Horizonte**"):
                self.assertIn(term, glossary)


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class ScreenExplanationAppTests(unittest.TestCase):
    """As explicações aparecem junto dos elementos reais das duas telas, sem alterar a reprodução."""

    @classmethod
    def setUpClass(cls):
        from src.services.integration_service import import_complementary, prepare_complementary
        from test_scenario_from_monitoring import MANIFEST
        cls.preparation_id = MANIFEST["id"]
        cls.dataset_id = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                                    ROOT / "data/reference/net3", cls.preparation_id))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        self.worker, self.reader = ReplayWorker(), ReplayReader()
        self.replay_id = "tui01-" + uuid.uuid4().hex
        self.at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        self.worker.create(self.replay_id, self.preparation_id)
        self.worker.transition(self.replay_id, "start", at=self.at)
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=301))
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=302))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 5)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            self.worker.transition(self.replay_id, "fail", at=datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1))

    def assert_clean(self, app):
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def assert_top_help(self, app, guide: str):
        # "Como ler" e "Glossário" são popovers no topo: o conteúdo existe na página sem empurrá-la.
        texts = [item.value for item in app.markdown]
        self.assertIn(guide, texts)
        self.assertTrue(any("**mca (metro de coluna d'água)**" in text for text in texts))
        self.assertFalse(any(item.label in (help_texts.GUIDE_LABEL, help_texts.GLOSSARY_LABEL) for item in app.expander))

    def test_explicacoes_visiveis_na_tela1_na_tela2_e_nos_sensores(self):
        from streamlit.testing.v1 import AppTest
        from src.services.scenario_service import max_horizon_h
        app =AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=90).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        app.selectbox(key="pipe_choice").select("101").run()
        self.assert_clean(app)
        before = self.reader.status(self.replay_id)

        # Tela 1: topo, painel agendado, ponto de atenção, mapa/camada F07, ficha, evolução e ranking F07.
        self.assert_top_help(app, help_texts.monitoring_guide())
        captions = [item.value for item in app.caption]
        for text in (help_texts.risk_panel(), help_texts.attention(), help_texts.MAP_HINT, help_texts.QUICK_CARD,
                     help_texts.HISTORY, help_texts.PRIORITY_SUMMARY, help_texts.RF_QUEUE):
            self.assertIn(text, captions)
        self.assertIn("mca", help_texts.QUICK_CARD)
        self.assertEqual(app.toggle(key="priority_layer").help, help_texts.PRIORITY_LAYER)
        self.assertIn("30 ou 60 s reais", app.toggle(key="live_follow").help)
        self.assertTrue(any(item.label == help_texts.EXPLAINER_PREFIX + help_texts.PRIORITY_EXPLAINER_TOPIC
                            for item in app.expander))
        # As ajudas das antigas métricas do topo seguem junto dos mesmos números (TUI-02 parte B):
        # instante e amostra na linha curta (help=), tubulações e extensão no subtítulo (title=).
        line = next(item for item in app.caption if item.value.startswith("Instante exibido "))
        self.assertEqual(line.proto.help, help_texts.instant_line(before))
        self.assertIn(help_texts.kpi_sample(before), line.proto.help)
        header = next(item.value for item in app.markdown if 'class="aq-header"' in item.value)
        self.assertIn(f'title="{help_texts.KPI_PIPES} {help_texts.KPI_LENGTH}"', header)
        # Legenda do mapa em chips só do modo ativo: sem F07 nenhuma categoria; ligada, as cinco e sem o azul base.
        legend = next(item.value for item in app.markdown if 'class="aq-legend"' in item.value)
        self.assertIn("Demais tubulações", legend)
        self.assertNotIn("F07 crítica", legend)
        app.toggle(key="priority_layer").set_value(True).run()
        self.assert_clean(app)
        legend = next(item.value for item in app.markdown if 'class="aq-legend"' in item.value)
        for label in ("F07 crítica", "F07 alta", "F07 média", "F07 baixa", "F07 insignificante", "Tracejado"):
            self.assertIn(label, legend)
        self.assertNotIn("Demais tubulações", legend)
        app.toggle(key="priority_layer").set_value(False).run()

        # Tela 2: origem congelada, horizonte comparado e revisão antes de executar.
        app.button(key="open-scenario").click().run()
        self.assert_clean(app)
        self.assert_top_help(app, help_texts.simulation_guide())
        captions = [item.value for item in app.caption]
        for text in (help_texts.ORIGIN, help_texts.HORIZON_CAPTION, help_texts.REVIEW):
            self.assertIn(text, captions)
        self.assertIn("Horizonte comparado", help_texts.HORIZON_CAPTION)
        self.assertEqual(app.select_slider(key="scenario_horizon").help,
                         help_texts.horizon(max_horizon_h(app.session_state["scenario_origin"])))
        self.assertEqual(app.radio(key="scenario_kind").help, help_texts.KIND)

        # Resultado: verificações, ΔP/ΔQ, mapa de ΔP, maiores variações e curvas no horizonte.
        app.button(key="run-scenario").click().run()
        self.assert_clean(app)
        self.assertIsNotNone(app.session_state["scenario_result"])
        captions = [item.value for item in app.caption]
        for text in (help_texts.verification(), help_texts.REFERENCE_ALTERNATIVE, help_texts.DELTAS,
                     help_texts.DELTA_MAP, help_texts.PRESSURE_TABLE, help_texts.FLOW_TABLE, help_texts.CURVES):
            self.assertIn(text, captions)
        self.assertIn("ΔP", help_texts.DELTAS)
        metrics = {item.label: item.help for item in app.metric}
        self.assertEqual(metrics["ΔQ no trecho (L/s)"], help_texts.delta_metric("flow"))
        self.assertEqual(metrics["Maior queda ΔP (mca)"], help_texts.delta_metric("drop"))
        self.assertEqual(app.select_slider(key="scenario_step").help, help_texts.STEP)

        # Sensores virtuais: hipóteses H1 × H2 e limiar do instrumento explicados antes de executar.
        app.radio(key="scenario_kind").set_value("Sensores novos (virtuais)").run()
        self.assert_clean(app)
        self.assertEqual(app.radio(key="sensor_modality").help, help_texts.MODALITY)
        self.assertEqual(app.number_input(key="sensor_threshold_mca").help, help_texts.threshold("pressure"))
        self.assertEqual(app.number_input(key="sensor_threshold_ls").help, help_texts.threshold("flow"))
        self.assertIn(help_texts.SENSOR_REVIEW, [item.value for item in app.caption])
        self.assertEqual(self.reader.status(self.replay_id), before)  # ajuda não consulta nem avança o relógio


if __name__ == "__main__":
    unittest.main()
