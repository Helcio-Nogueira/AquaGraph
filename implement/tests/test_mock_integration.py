"""Integração F01 complementar: arquivos reais e PostgreSQL/AppTest opt-in."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
import uuid

from src.adapters.complementary_adapter import ComplementaryAdapter
from src.services.integration_service import prepare_complementary, import_complementary
from src.services.attention_service import pressure_attention
from src.services.network_query import NetworkQueryService, pipe_detail, versioned_dataset_id
from src.persistence.postgres import Postgres, literal
from src.replay.postgres import ReplayReader, ReplayWorker
from src.mock_data.generator import build_dataset, write_dataset, REFERENCE
from src.adapters.net3_inventory import pipe_inventory
from src.ui import theme

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT.parent / "mocks/net3-complementar/v1"
NET = ROOT / "data/reference/net3"
PREP = json.loads((ROOT / "data/prepared/net3/reference-v1/manifest.json").read_text(encoding="utf-8"))["id"]


def fixture_edit(directory, kind, change):
    path = directory / (kind + ".json")
    rows = json.loads(path.read_text(encoding="utf-8"))
    change(rows)
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["files"][path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest["counts"][path.name] = len(rows)
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")


class ComplementaryAdapterTests(unittest.TestCase):
    def load(self, directory=DATASET):
        return ComplementaryAdapter().load(directory, NET / "Net3.inp", NET / "provenance.json")

    def test_carga_completa_unidades_proveniencia_e_idempotencia_do_payload(self):
        first = prepare_complementary(DATASET, NET, PREP)
        second = prepare_complementary(DATASET, NET, PREP)
        self.assertEqual(first["payload_sha256"], second["payload_sha256"])
        self.assertEqual(first["id"], second["id"])
        self.assertEqual(first["report"]["contagens"], {"atributos":117,"eventos":15,"inspecoes":15,"intervencoes":15,"sensores_acusticos":6})
        self.assertFalse(first["report"]["rejeitados"])
        self.assertFalse(first["report"]["conflitos"])
        self.assertFalse(first["report"]["sem_vinculo"])
        asset = next(r["data"] for r in first["records"] if r["kind"] == "atributos")
        self.assertIsNone(asset["material"])
        self.assertGreater(asset["modelo_hidraulico"]["diametro_mm"], 10)
        self.assertGreater(asset["modelo_hidraulico"]["extensao_m"], 0)
        self.assertEqual(asset["modelo_hidraulico"]["origem"], "modelo_net3")
        self.assertTrue(all(r["known_at"].endswith("+00:00") for r in first["records"]))

    def test_hash_invalido_recusado(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "mock"
            shutil.copytree(DATASET, copy)
            (copy / "atributos.json").write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                self.load(copy)

    def test_invalidos_conflitos_e_orfaos_preservados(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "mock"
            shutil.copytree(DATASET, copy)
            fixture_edit(copy, "atributos", lambda rows: rows.append(deepcopy(rows[0])))
            fixture_edit(copy, "eventos", lambda rows: rows[0].update(trecho_id="PIPE-XYZ"))
            fixture_edit(copy, "inspecoes", lambda rows: rows[0].pop("responsavel"))
            result = self.load(copy)
            self.assertEqual(len(result["report"]["conflitos"]), 2)
            self.assertEqual(len(result["report"]["rejeitados"]), 1)
            self.assertIn("payload", result["report"]["rejeitados"][0])
            orphan = next(r for r in result["records"] if r["trecho_id"] == "PIPE-XYZ")
            self.assertTrue(orphan["sem_vinculo"])
            self.assertTrue(result["report"]["sem_vinculo"])

    def test_cronologia_invalida_retida_e_timezone_normalizado(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "mock"
            shutil.copytree(DATASET, copy)
            fixture_edit(copy, "atributos", lambda rows: rows[0].update(atualizado_em="2026-10-31T21:00:00-03:00"))
            fixture_edit(copy, "eventos", lambda rows: rows[0].update(ocorrido_em="1800-01-01T00:00:00+00:00"))
            result = self.load(copy)
            self.assertEqual(len(result["report"]["rejeitados"]), 1)
            self.assertEqual(result["report"]["rejeitados"][0]["motivo"], "Evento anterior à instalação")
            first = next(r for r in result["records"] if r["kind"] == "atributos")
            self.assertEqual(first["known_at"], REFERENCE.isoformat())


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class ComplementaryPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = prepare_complementary(DATASET, NET, PREP)
        cls.result = import_complementary(cls.payload)
        cls.dataset_id = cls.result["id"]

    def setUp(self):
        self.worker = ReplayWorker()
        self.reader = ReplayReader()
        self.query = NetworkQueryService()
        self.admin = Postgres("aquagraph_admin")
        self.replay_id = "integration-" + uuid.uuid4().hex
        self.at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        self.worker.create(self.replay_id, PREP)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else self.at
            self.worker.transition(self.replay_id, "fail", at=at)

    def paused(self):
        self.worker.transition(self.replay_id, "start", at=self.at)
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=1))

    def test_importacao_idempotente_e_snapshot_sem_mutacao(self):
        again = import_complementary(prepare_complementary(DATASET, NET, PREP))
        self.assertTrue(again["already_present"])
        self.assertEqual(again["report"], self.result["report"])
        self.assertEqual(self.query.snapshot(self.replay_id, self.dataset_id)["records"], [])
        self.paused()
        before = self.reader.status(self.replay_id)
        snapshot = self.query.snapshot(self.replay_id, self.dataset_id)
        self.assertEqual(snapshot["status"]["state"], "pausada")
        self.assertEqual(len(snapshot["records"]), 168)
        self.assertEqual(len(snapshot["nodes"]), 97)
        self.assertEqual(len(snapshot["links"]), 119)
        asset = next(r["trecho_id"] for r in snapshot["records"] if r["kind"] == "atributos")
        detail = pipe_detail(snapshot, asset)
        self.assertIsNotNone(detail["link"])
        self.assertEqual(len(detail["endpoints"]), 2)
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_dataset_versionado_e_o_padrao_do_seletor(self):
        self.assertEqual(versioned_dataset_id(PREP), self.dataset_id)
        ids, digest = pipe_inventory(NET / "Net3.inp", NET / "provenance.json")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "outro"
            write_dataset(build_dataset(ids, digest, reference=REFERENCE - timedelta(days=1)), output)
            other = import_complementary(prepare_complementary(output, NET, PREP))["id"]
        self.paused()
        listed = self.query.datasets(self.replay_id)
        self.assertIn(other, listed)
        self.assertEqual(listed[0], self.dataset_id)
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=30).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        self.assertEqual(app.selectbox(key="dataset_choice").value, self.dataset_id)

    def test_fatos_futuros_ocultos_ate_amostra_liberada(self):
        ids, digest = pipe_inventory(NET / "Net3.inp", NET / "provenance.json")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "future"
            write_dataset(build_dataset(ids, digest, reference=REFERENCE + timedelta(hours=1)), output)
            future = import_complementary(prepare_complementary(output, NET, PREP))["id"]
        self.paused()
        self.assertFalse(any(r["kind"] == "atributos" for r in self.query.snapshot(self.replay_id, future)["records"]))
        self.worker.transition(self.replay_id, "resume", at=self.at + timedelta(seconds=2))
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=61))
        snapshot = self.query.snapshot(self.replay_id, future)
        self.assertEqual(snapshot["sample"]["sample_index"], 1)
        self.assertEqual(len([r for r in snapshot["records"] if r["kind"] == "atributos"]), 117)
        self.assertIsNone(self.reader.sample(self.replay_id, 2)["sample"])

    def test_rollback_real_e_rede_divergente_recusada(self):
        broken = deepcopy(self.payload)
        broken["id"] = "invalid-mock-" + uuid.uuid4().hex
        broken["manifest_sha256"] = uuid.uuid4().hex * 2
        broken["records"][1]["kind"] = "invalid-kind"
        with self.assertRaises(RuntimeError):
            import_complementary(broken)
        self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.complementary_datasets WHERE id={literal(broken['id'])})"), 0)
        self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.complementary_records WHERE dataset_id={literal(broken['id'])})"), 0)
        broken["manifest"]["network_sha256"] = "0" * 64
        with self.assertRaisesRegex(RuntimeError, "divergente"):
            import_complementary(broken)

    def test_papeis_restritos_e_referencia_imutavel(self):
        for role in ("aquagraph_preparer", "aquagraph_reader", "aquagraph_scheduler", "aquagraph_worker"):
            for table in ("complementary_datasets", "complementary_records"):
                with self.subTest(role=role, table=table), self.assertRaises(RuntimeError):
                    Postgres(role).execute("SELECT * FROM aq_private." + table)
        with self.assertRaises(RuntimeError):
            import_complementary(self.payload, Postgres("aquagraph_reader"))
        with self.assertRaisesRegex(RuntimeError, "imutavel"):
            self.admin.execute("BEGIN; SET LOCAL ROLE aquagraph_replay_owner; UPDATE aq_private.complementary_records SET conflito=false; COMMIT;")
        broken = deepcopy(self.payload)
        broken["payload_sha256"] = "0" * 64
        with self.assertRaisesRegex(RuntimeError, "divergente"):
            import_complementary(broken)

    def test_streamlit_real_desconhecidos_historico_e_rerun_sem_avancar(self):
        from streamlit.testing.v1 import AppTest
        self.paused()
        before = self.reader.status(self.replay_id)
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=20).run()
        self.assertFalse(app.exception)
        app.selectbox[0].select(self.replay_id).run()
        app.selectbox[1].select(self.dataset_id).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        # Números do modelo no subtítulo do cabeçalho (TUI-02 parte B; antes, a 1ª métrica do topo).
        header = next(m.value for m in app.markdown if 'class="aq-header"' in m.value)
        self.assertIn("117 tubulações · 65,7 km (modelo Net3, não cadastro real)", header)
        self.assertIn("Desconhecido", app.dataframe[0].value["Valor"].tolist())
        self.assertTrue(any("simulado" in c.value for c in app.caption))
        snapshot = self.query.snapshot(self.replay_id, self.dataset_id)
        event_pipe = next(r["trecho_id"] for r in snapshot["records"] if r["kind"] == "eventos")
        app.selectbox[2].select(event_pipe).run()
        next(button for button in app.button if button.label == "Ver mais opções").click().run()
        self.assertTrue(any("eventos" in e.label for e in app.expander))
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.reader.status(self.replay_id), before)

    def monitoring_app(self):
        from streamlit.testing.v1 import AppTest
        self.paused()
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=30).run()
        app.selectbox(key="replay_choice").select(self.replay_id).run()
        app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        return app

    def map_click(self, app, pipe_id):
        """Evento de seleção Plotly no AppTest; não é clique de navegador.

        AppTest 1.67 trata Plotly como UnknownElement. Usa o protocolo nativo
        string_value/PlotlyChartSelectionSerde para exercitar o callback real.
        """
        chart = app.get("plotly_chart")[0]
        traces = json.loads(chart.proto.spec)["data"]
        curve = next(i for i, trace in enumerate(traces) if trace["name"] == pipe_id)
        trace = traces[curve]
        point = len(trace["x"]) // 2  # interior da linha, não só extremidades
        states = app._tree.get_widget_states()
        event = states.widgets.add()
        event.id = chart.proto.id
        event.string_value = json.dumps({"selection": {"points": [{"curve_number":curve,
            "point_index":point,"point_number":point,"x":trace["x"][point],"y":trace["y"][point],
            "customdata":pipe_id}],"point_indices":[point],"box":[],"lasso":[]}})
        app._run(states)
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def card_values(self, app):
        table = app.dataframe[0].value
        return dict(zip(table["Grandeza"], table["Valor"]))

    def assert_highlight(self, app, selected):
        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
        self.assertEqual([trace["name"] for trace in traces if trace["line"]["color"] == "#f5b83d"], [selected])

    def test_mapa_lista_ficha_detalhe_e_retorno_usam_mesmo_trecho(self):
        app = self.monitoring_app()
        before = self.reader.status(self.replay_id)
        ids = app.selectbox(key="pipe_choice").options
        first, second = ids[0], ids[4]
        snapshot = self.query.snapshot(self.replay_id, self.dataset_id)
        expected_link = next(link for link in snapshot["links"] if link["link_id"] == second)
        app.selectbox(key="pipe_choice").select(first).run()
        self.assertEqual(self.card_values(app)["Identificador"], first)
        app.selectbox(key="pipe_choice").select(second).run()
        from_list = self.card_values(app)
        self.assertEqual(from_list["Identificador"], second)
        self.assertEqual(from_list["Vazão (L/s)"], str(expected_link["flow_ls"]) + " L/s")
        self.assert_highlight(app, second)
        self.map_click(app, first)
        self.assertEqual(self.card_values(app)["Identificador"], first)
        self.assert_highlight(app, first)
        self.map_click(app, second)
        self.assertEqual(self.card_values(app), from_list)
        self.assertEqual(app.selectbox(key="pipe_choice").value, second)
        self.assert_highlight(app, second)
        app.button(key="open-detail").click().run()
        self.assertTrue(any(s.value == "Consulta detalhada — " + second for s in app.subheader))
        # Uma só manchete; as partes da consulta são seções do tema (TUI-02).
        self.assertEqual([s.value for s in app.subheader], ["Consulta detalhada — " + second])
        self.assertTrue(any("Cadastro complementar — origem mock" in m.value for m in app.markdown))
        hydraulics = next(frame.value for frame in app.dataframe if "Grandeza" in frame.value.columns)
        self.assertEqual(hydraulics.loc[hydraulics["Grandeza"] == "Vazão (L/s)", "Valor"].iloc[0],
                         theme.number(expected_link["flow_ls"], 2))  # mesmo valor do instante, em pt-BR
        app.button(key="back-map").click().run()
        self.assertEqual(app.selectbox(key="pipe_choice").value, second)
        self.assertEqual(self.card_values(app), from_list)
        self.assert_highlight(app, second)
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_instante_fica_fixo_na_navegacao_e_so_atualiza_por_acao(self):
        app = self.monitoring_app()
        selected = app.selectbox(key="pipe_choice").options[3]
        app.selectbox(key="pipe_choice").select(selected).run()
        initial = deepcopy(app.session_state["monitoring_snapshot"])
        self.worker.transition(self.replay_id,"resume",at=self.at+timedelta(seconds=2))
        self.worker.transition(self.replay_id,"tick",at=self.at+timedelta(seconds=61))
        self.worker.transition(self.replay_id,"pause",at=self.at+timedelta(seconds=62))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 1)
        app.button(key="open-detail").click().run()
        self.assertEqual(app.session_state["monitoring_snapshot"], initial)
        app.button(key="back-map").click().run()
        self.assertEqual(app.session_state["monitoring_snapshot"], initial)
        app.button(key="refresh_snapshot").click().run()
        self.assertEqual(app.session_state["monitoring_snapshot"]["sample"]["sample_index"], 1)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 1)

    def test_ui_sem_leitura_fixture_incompleto_preserva_selecao_e_geometria(self):
        app = self.monitoring_app()
        before = self.reader.status(self.replay_id)
        selected = app.selectbox(key="pipe_choice").options[2]
        # Fixture de apresentação explicitamente incompleto; não altera banco
        # nem os resultados hidráulicos observados/preparados reais.
        fixture = deepcopy(app.session_state["monitoring_snapshot"])
        missing = next(link for link in fixture["links"] if link["link_id"] == selected)
        fixture["links"] = [link for link in fixture["links"] if link["link_id"] != selected]
        fixture["nodes"] = [node for node in fixture["nodes"] if node["node_id"] != missing["start_node_id"]]
        app.session_state["monitoring_snapshot"] = fixture
        app.run()
        self.map_click(app, selected)
        values = self.card_values(app)
        self.assertEqual(values["Identificador"], selected)
        self.assertEqual(values["Vazão (L/s)"], "Leitura ausente neste instante")
        self.assertEqual(values["Velocidade (m/s)"], "Leitura ausente neste instante")
        self.assertEqual(values["Pressão no nó " + missing["start_node_id"] + " (mca)"], "Leitura ausente neste instante")
        self.assert_highlight(app, selected)
        app.button(key="open-detail").click().run()
        self.assertTrue(any("Dados hidráulicos não disponíveis" in item.value for item in app.info))
        app.button(key="back-map").click().run()
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        self.assertEqual(self.reader.status(self.replay_id), before)

    def advance(self, samples):
        """Libera amostras com o relógio injetado do worker (API de teste), e pausa."""
        self.worker.transition(self.replay_id, "resume", at=self.at + timedelta(seconds=2))
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=2 + 60 * samples))
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=3 + 60 * samples))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], samples)

    def test_cabecalho_kpis_e_ponto_de_atencao_nivel_b_sem_avancar(self):
        app = self.monitoring_app()
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("AquaGraph · Centro Operacional", text)
        self.assertIn("Monitoramento Operacional · reprodução pausada", text)
        self.assertIn("Snapshot exibido · amostra 0", text)
        # Antes 4 métricas no topo; agora os números estáticos vão no subtítulo e instante/amostra numa linha curta.
        header = next(m.value for m in app.markdown if 'class="aq-header"' in m.value)
        self.assertIn("117 tubulações · 65,7 km (modelo Net3, não cadastro real)", header)
        self.assertTrue(any(c.value.startswith("Instante exibido 01/11/2026 00:00 UTC · amostra 0 ·") for c in app.caption))
        self.assertFalse([m for m in app.metric if m.label in ("Total de tubulações", "Amostra liberada")])
        self.assertIn("Ponto de atenção investigativo indisponível", text)
        self.advance(2)
        app.button(key="refresh_snapshot").click().run()
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("Sem ponto de atenção no instante exibido", text)
        # Amostra 5: a bomba 335 desliga pelo controle de nível do tanque 1 e o nó 61
        # cai cerca de 22 mca; o banner aponta a anomalia sem chamá-la de vazamento.
        self.worker.transition(self.replay_id, "resume", at=self.at + timedelta(seconds=200))
        self.worker.transition(self.replay_id, "tick", at=self.at + timedelta(seconds=380))
        self.worker.transition(self.replay_id, "pause", at=self.at + timedelta(seconds=381))
        self.assertEqual(self.reader.status(self.replay_id)["cursor"], 5)
        before = self.reader.status(self.replay_id)
        app.button(key="refresh_snapshot").click().run()
        self.assertFalse(app.exception)
        snapshot = app.session_state["monitoring_snapshot"]
        self.assertEqual(snapshot["sample"]["sample_index"], 5)
        # pressure_stats cobre exatamente as amostras 0..5 liberadas (média conferida pelo leitor).
        released = [self.reader.sample(self.replay_id, index)["nodes"] for index in range(6)]
        self.assertIsNone(self.reader.sample(self.replay_id, 6)["sample"])
        self.assertEqual({item["samples"] for item in snapshot["pressure_stats"]}, {6})
        for item in snapshot["pressure_stats"]:
            values = [n["pressure_mca"] for nodes in released for n in nodes if n["node_id"] == item["node_id"]]
            self.assertAlmostEqual(item["mean_pressure_mca"], sum(values) / len(values), places=9)
        layout = self.query.schematic_layout(snapshot["sample"]["network_sha256"])
        summary = self.query.network_summary(snapshot["sample"]["network_sha256"])
        expected = pressure_attention(snapshot, layout, summary["lengths_m"])
        self.assertEqual(expected["status"], "atencao")
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("Ponto de atenção investigativo · nó " + expected["node_id"], text)
        self.assertIn("Nível B — por trecho: área de busca delimitada", text)
        self.assertIn("Nível C — ponto exato", text)
        self.assertIn("Fora do escopo", text)
        self.assertIn("não é vazamento confirmado", text)
        candidate = expected["candidate_pipes"][-1]
        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
        self.assertEqual({t["name"] for t in traces if t["line"]["color"] == "#ff7a59"},
                         set(expected["candidate_pipes"]) - {app.selectbox(key="pipe_choice").value})
        app.button(key="candidate-" + candidate).click().run()
        self.assertEqual(app.selectbox(key="pipe_choice").value, candidate)
        self.assertEqual(self.card_values(app)["Identificador"], candidate)
        self.assert_highlight(app, candidate)
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_ranking_f07_v2_preserva_prioridade_ao_omitir_material_na_interface(self):
        app = self.monitoring_app()
        before = self.reader.status(self.replay_id)
        original = deepcopy(app.session_state["monitoring_snapshot"])
        table = next(frame.value for frame in app.dataframe if "Índice heurístico" in frame.value.columns)
        fixture = deepcopy(original)
        record = next(r for r in fixture["records"] if r["kind"] == "atributos" and r["data"].get("material") == "ferro fundido")
        target = record["trecho_id"]
        previous = table.loc[table["Trecho"] == target, "Índice heurístico"].iloc[0]
        # Fixture explicitamente sintético de apresentação; banco/mocks intactos.
        record["data"].update(material=None, material_origem="desconhecido", qualidade_cadastro="parcial")
        app.session_state["monitoring_snapshot"] = fixture
        app.run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        table = next(frame.value for frame in app.dataframe if "Índice heurístico" in frame.value.columns)
        row = table.loc[table["Trecho"] == target].iloc[0]
        self.assertGreaterEqual(row["Índice heurístico"], previous)
        self.assertIn("Material", row["Fatores ausentes"])
        app.selectbox(key="priority_choice").select(target).run()
        self.assertTrue(any("f07-heuristica-transparente-v2" in c.value for c in app.caption))
        factors = next(frame.value for frame in app.dataframe if "Valor normalizado" in frame.value.columns)
        description = factors.loc[factors["Fator"] == "Material", "Descrição"].iloc[0]
        self.assertIn("limite superior normalizado", description)
        self.assertEqual(self.reader.status(self.replay_id), before)
        self.assertEqual(self.query.snapshot(self.replay_id, self.dataset_id), original)

    def test_painel_modelo_treinado_sintetico_consulta_sem_alterar_replay(self):
        from src.services.priority_experiment_service import DEFAULT_EXPERIMENT, inspect_experiment
        self.assertTrue((DEFAULT_EXPERIMENT / "manifest.json").exists(), "Preparar experimento sintético antes do teste integrado")
        app = self.monitoring_app()
        before = self.reader.status(self.replay_id)
        snapshot = deepcopy(app.session_state["monitoring_snapshot"])
        selected = app.selectbox(key="pipe_choice").value
        result = inspect_experiment(snapshot, selected, self.query.schematic_layout(snapshot["sample"]["network_sha256"]))
        self.assertFalse(result["prediction"]["operational_validation"])
        self.assertTrue(any("Não validado operacionalmente" in w.value for w in app.warning))
        self.assertTrue(any("f07-random-forest-sintetico-v1" in c.value for c in app.caption))
        self.assertTrue(any(m.label == "Escore RF experimental (0–1)" for m in app.metric))
        self.assertEqual(self.reader.status(self.replay_id), before)
        self.assertEqual(self.query.snapshot(self.replay_id, self.dataset_id), snapshot)

        # Artefato inválido/ausente degrada só o painel, sem bloquear monitoramento.
        from unittest.mock import patch
        with patch("src.ui.priority_experiment_panel.inspect_experiment", side_effect=ValueError("fixture inválido")):
            app.run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertTrue(any("Experimento indisponível" in item.value for item in app.info))
        self.assertTrue(app.get("plotly_chart"))
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_fila_rf_selecao_mapa_ficha_detalhe_no_mesmo_instante(self):
        from src.services.priority_experiment_service import inspect_experiment, rank_experiment
        app = self.monitoring_app()
        self.advance(5)
        app.button(key="refresh_snapshot").click().run()
        snapshot = deepcopy(app.session_state["monitoring_snapshot"])
        before = self.reader.status(self.replay_id)
        self.assertEqual(snapshot["sample"]["sample_index"], 5)
        layout = self.query.schematic_layout(snapshot["sample"]["network_sha256"])
        queue = rank_experiment(snapshot, layout)
        first = queue["rows"][0]
        target = first["pipe_id"]
        table = next(frame.value for frame in app.dataframe if "Escore RF" in frame.value.columns and "Posição" in frame.value.columns)
        self.assertEqual(table.iloc[0]["Trecho"], target)
        self.assertAlmostEqual(table.iloc[0]["Escore RF"], first["raw_score"])
        app.selectbox(key="rf_pipe_choice").select(target).run()
        app.button(key="rf-select").click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assert_highlight(app, target)
        detail = pipe_detail(snapshot, target, layout)
        card = self.card_values(app)
        self.assertEqual(card["Identificador"], target)
        self.assertEqual(card["Vazão (L/s)"], str(detail["link"]["flow_ls"]) + " L/s")
        self.assertEqual(card["Velocidade (m/s)"], str(detail["link"]["velocity_ms"]) + " m/s")
        for node in detail["node_ids"]:
            self.assertEqual(card["Pressão no nó " + node + " (mca)"], str(detail["endpoints"][node]["pressure_mca"]) + " mca")
        expected = inspect_experiment(snapshot, target, layout)
        pressure_stats = {r["node_id"]: r["mean_pressure_mca"] for r in snapshot["pressure_stats"]}
        self.assertAlmostEqual(expected["features"]["pressao_media_mca"], sum(pressure_stats[n] for n in detail["node_ids"]) / 2)
        self.assertEqual(set(expected["pressure_evidence"]["samples_by_node"].values()), {6})
        metric = next(m for m in app.metric if m.label == "Escore RF experimental (0–1)")
        self.assertEqual(metric.value, theme.number(expected["prediction"]["raw_score"], 3))  # pt-BR, 3 casas
        self.assertEqual(expected["prediction"]["candidate_at_threshold"], first["candidate"])
        self.assertTrue(any(f"Trecho {target} · corte experimental 0,25" in item.value for item in app.info))
        app.button(key="open-detail").click().run()
        self.assertTrue(any(s.value == "Consulta detalhada — " + target for s in app.subheader))
        app.button(key="back-map").click().run()
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assertEqual(app.session_state["monitoring_snapshot"], snapshot)
        self.assertEqual(self.reader.status(self.replay_id), before)
        evidence = dict(pipe_id=target, sample_index=5, simulated_at=snapshot["sample"]["simulated_at"],
              score=first["raw_score"], attention=first["priority_score"], candidate=first["candidate"],
              threshold=queue["threshold"], card=card, model_id=queue["model_id"], features=expected["features"],
              pressure_evidence=expected["pressure_evidence"])
        if os.environ.get("AQUAGRAPH_RF_E2E_EVIDENCE"):
            output = Path(os.environ["AQUAGRAPH_RF_E2E_EVIDENCE"]).resolve()
            if not output.is_relative_to(ROOT):
                raise ValueError("Evidência deve ficar em implement")
            with output.open("x", encoding="utf-8", newline="\n") as stream:
                json.dump(evidence, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
        print("RF_REVIEW_E2E " + json.dumps(evidence, ensure_ascii=False))

    def test_ranking_preventivo_f07_na_tela1_sem_rebaixar_incompletos(self):
        app = self.monitoring_app()
        before = self.reader.status(self.replay_id)
        text = " ".join(item.value for item in app.markdown)
        self.assertIn("Priorização preventiva · F07", text)
        self.assertIn("heurística transparente, não modelo treinado", text)
        table = next(frame.value for frame in app.dataframe if "Índice heurístico" in frame.value.columns)
        self.assertEqual(len(table), 117)
        self.assertEqual(table["Índice heurístico"].tolist(), sorted(table["Índice heurístico"], reverse=True))
        incomplete = table[table["Fatores ausentes"].str.contains("Material") & table["Fatores ausentes"].str.contains("Ano de Instalação")]
        self.assertFalse(incomplete.empty)
        self.assertFalse(incomplete["Categoria"].isin(["Baixa", "Insignificante"]).any())
        self.assertTrue(incomplete["Incerteza cadastral"].str.contains("Incerteza Elevada — Cadastro Incompleto").all())
        target = incomplete["Trecho"].iloc[0]
        app.selectbox(key="priority_choice").select(target).run()
        self.assertTrue(any("Incerteza Alta — Dados Insuficientes" in item.value for item in app.markdown))
        app.button(key="priority-select").click().run()
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assert_highlight(app, target)
        app.toggle(key="priority_layer").set_value(True).run()
        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
        dotted = {t["name"] for t in traces if t.get("line", {}).get("dash") == "dot"}
        self.assertTrue(set(incomplete["Trecho"]) - {target} <= dotted)
        self.assert_highlight(app, target)
        self.assertEqual(self.reader.status(self.replay_id), before)
