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
from src.services.network_query import NetworkQueryService, pipe_detail
from src.persistence.postgres import Postgres, literal
from src.replay.postgres import ReplayReader, ReplayWorker
from src.mock_data.generator import build_dataset, write_dataset, REFERENCE
from src.adapters.net3_inventory import pipe_inventory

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
        self.assertEqual(app.metric[0].value, "117")
        self.assertIn("Desconhecido", app.dataframe[0].value["Valor"].tolist())
        self.assertTrue(any("simulado" in c.value for c in app.caption))
        snapshot = self.query.snapshot(self.replay_id, self.dataset_id)
        event_pipe = next(r["trecho_id"] for r in snapshot["records"] if r["kind"] == "eventos")
        app.selectbox[2].select(event_pipe).run()
        self.assertTrue(any("eventos" in e.label for e in app.expander))
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.reader.status(self.replay_id), before)
