"""TAV-02/TAV-03 (DEC-029): avaliações agendadas de risco no PostgreSQL real.

Opt-in (AQUAGRAPH_POSTGRES_TESTS=1), migrações 004/005 aplicadas. IDs exclusivos
`tav-test-<uuid>`; reproduções são preservadas para auditoria e encerradas no tearDown.
Instantes injetados existem só na API do worker, para testes determinísticos.
"""

from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import threading
import unittest
import uuid

from src.persistence.postgres import Postgres, literal
from src.replay.importer import import_preparation
from src.replay.postgres import ReplayReader, ReplayWorker
from src.replay.service import serve
from src.services.integration_service import import_complementary, prepare_complementary
from src.services.network_query import NetworkQueryService
from src.services.risk_monitor import MODEL_ID, RiskMonitor, assess, check_dataset

ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "data/prepared/net3/reference-v1"
DATASET = ROOT.parent / "mocks/net3-complementar/v1"
NET = ROOT / "data/reference/net3"


class FailingWriter:
    def record_assessment(self, *args):
        raise RuntimeError("falha sintética de gravação da avaliação")


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "Integração PostgreSQL real requer opt-in")
class LiveReplayPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((PREPARED / "manifest.json").read_text(encoding="utf-8"))
        cls.preparation_id = cls.manifest["id"]
        import_preparation(PREPARED)
        cls.dataset_id = import_complementary(prepare_complementary(DATASET, NET, cls.preparation_id))["id"]

    def setUp(self):
        self.worker, self.reader, self.query = ReplayWorker(), ReplayReader(), NetworkQueryService()
        self.admin = Postgres("aquagraph_admin")
        self.replays = []
        self.t = datetime(2000, 1, 1, tzinfo=timezone.utc)  # relógio de teste explicitamente sintético

    def tearDown(self):
        for ident in self.replays:
            status = self.reader.status(ident)
            if status and status["state"] not in ("concluida", "falhou"):
                at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else datetime.now(timezone.utc)
                self.worker.transition(ident, "fail", at=at)

    def new(self, seconds_per_hour=None):
        ident = "tav-test-" + uuid.uuid4().hex
        self.replays.append(ident)
        self.worker.create(ident, self.preparation_id, seconds_per_hour)
        return ident

    def released(self, ident, seconds):
        """Inicia no relógio injetado e libera o devido após `seconds` reais."""
        self.worker.transition(ident, "start", at=self.t)
        return self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=seconds))

    def payload_for(self, ident, index):
        snapshot = self.query.snapshot(ident, self.dataset_id, sample_index=index)
        network = snapshot["sample"]["network_sha256"]
        return assess(snapshot, self.query.schematic_layout(network), self.query.network_summary(network)["lengths_m"],
                      self.dataset_id)

    def count(self, ident, table="risk_assessments"):
        return self.admin.query(f"(SELECT count(*) FROM aq_private.{table} WHERE replay_id={literal(ident)})")

    def test_gravacao_idempotente_marca_analyzed_at_e_recusa_amostra_futura(self):
        ident = self.new(30)
        self.assertEqual(self.released(ident, 60)["cursor"], 2)
        payload = self.payload_for(ident, 1)
        first = self.worker.record_assessment(ident, 1, MODEL_ID, payload["level"], payload)
        again = self.worker.record_assessment(ident, 1, MODEL_ID, payload["level"], payload)
        self.assertEqual((first["already_present"], again["already_present"], again["divergent"]), (False, True, False))
        self.assertEqual(first["assessed_at"], again["assessed_at"])
        self.assertEqual(self.count(ident), 1)
        sample = self.reader.sample(ident, 1)["sample"]
        self.assertEqual(sample["analyzed_at"], first["assessed_at"])
        self.assertIsNone(self.reader.sample(ident, 2)["sample"]["analyzed_at"])
        self.assertIsNotNone(self.reader.sample(ident, 2)["sample"]["ingested_at"])
        # Recálculo divergente não sobrescreve: a primeira avaliação prevalece.
        changed = {**payload, "reason": "texto alterado por teste"}
        divergent = self.worker.record_assessment(ident, 1, MODEL_ID, payload["level"], changed)
        self.assertEqual((divergent["already_present"], divergent["divergent"]), (True, True))
        stored = self.query.risk_assessments(ident)
        self.assertEqual([(row["sample_index"], row["payload"]["reason"]) for row in stored], [(1, payload["reason"])])
        future = {**payload, "sample_index": 3}
        with self.assertRaisesRegex(RuntimeError, "Amostra nao liberada"):
            self.worker.record_assessment(ident, 3, MODEL_ID, payload["level"], future)
        with self.assertRaisesRegex(RuntimeError, "Avaliacao invalida"):
            self.worker.record_assessment(ident, 2, MODEL_ID, payload["level"], payload)  # payload da amostra 1
        self.assertEqual(self.count(ident), 1)
        self.assertEqual(self.query.risk_pending(ident, 10), [0, 2])
        with self.assertRaisesRegex(RuntimeError, "imutavel"):
            self.admin.execute("BEGIN; SET LOCAL ROLE aquagraph_replay_owner; UPDATE aq_private.risk_assessments "
                               f"SET level='monitorar' WHERE replay_id={literal(ident)}; COMMIT;")

    def test_view_do_leitor_nao_mostra_amostra_nao_liberada_e_papeis_restritos(self):
        ident = self.new(30)
        self.assertEqual(self.released(ident, 30)["cursor"], 1)
        replay, prep = literal(ident), literal(self.preparation_id)
        body = literal(json.dumps({"model_id": MODEL_ID, "level": "monitorar", "sample_index": 5}))
        # Estado inconsistente fabricado só dentro de transação revertida: liberação além do cursor.
        visible = self.admin.execute(
            "BEGIN; SET LOCAL ROLE aquagraph_replay_owner;"
            f"INSERT INTO aq_private.replay_releases(replay_id,sample_index,preparation_id,available_at) VALUES({replay},5,{prep},now());"
            f"INSERT INTO aq_private.risk_assessments(replay_id,sample_index,model_id,level,payload) VALUES({replay},5,{literal(MODEL_ID)},'monitorar',{body}::jsonb);"
            "SET LOCAL ROLE aquagraph_reader;"
            f"SELECT count(*) FROM aq_operational.risk_assessments WHERE replay_id={replay} AND sample_index=5;"
            f"SELECT count(*) FROM aq_operational.risk_pending WHERE replay_id={replay} AND sample_index=5;"
            f"SELECT count(*) FROM aq_operational.risk_pending WHERE replay_id={replay};"
            "ROLLBACK;")
        self.assertEqual(visible.split(), ["0", "0", "2"])
        self.assertEqual(self.count(ident, "replay_releases"), 2)
        self.assertEqual(self.count(ident), 0)
        for role in ("aquagraph_preparer", "aquagraph_worker", "aquagraph_scheduler", "aquagraph_reader"):
            with self.subTest(role=role), self.assertRaises(RuntimeError):
                Postgres(role).execute("SELECT * FROM aq_private.risk_assessments LIMIT 1;")
        for role in ("aquagraph_preparer", "aquagraph_scheduler", "aquagraph_reader"):
            with self.subTest(role=role), self.assertRaises(RuntimeError):
                Postgres(role).execute(f"SELECT aq_api.record_risk_assessment({replay},0,{literal(MODEL_ID)},'monitorar',{body}::jsonb);")
        self.assertEqual(self.count(ident), 0)

    def test_snapshot_de_amostra_liberada_especifica_nunca_futura(self):
        ident = self.new(30)
        self.released(ident, 60)
        before = self.reader.status(ident)
        one = self.query.snapshot(ident, self.dataset_id, sample_index=1)
        self.assertEqual(one["sample"]["sample_index"], 1)
        self.assertEqual({item["samples"] for item in one["pressure_stats"]}, {2})
        self.assertEqual((len(one["nodes"]), len(one["links"]), len(one["records"])), (97, 119, 168))
        self.assertEqual(self.query.snapshot(ident, self.dataset_id, sample_index=2), self.query.snapshot(ident, self.dataset_id))
        future = self.query.snapshot(ident, self.dataset_id, sample_index=3)
        self.assertIsNone(future["sample"])
        self.assertEqual((future["nodes"], future["links"], future["records"], future["pressure_stats"]), ([], [], [], []))
        self.assertEqual(future["status"], before)
        self.assertEqual(self.reader.status(ident), before)
        for invalid in (-1, True, "1"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.query.snapshot(ident, self.dataset_id, sample_index=invalid)

    def test_serve_com_avaliacao_grava_uma_avaliacao_por_amostra_liberada(self):
        ident = self.new(30)
        # Início 61 s no passado (relógio do servidor) para tornar a fila devida sem esperar.
        self.worker.transition(ident, "start", at=datetime.now(timezone.utc) - timedelta(seconds=61))
        monitor = RiskMonitor(ident, self.dataset_id, batch_size=3)
        stats = serve(stop=threading.Event(), iterations=2, replay_id=ident, risk_monitor=monitor)
        self.assertGreaterEqual(stats["processed"], 1)
        self.assertEqual((stats["assessed"], stats["assessment_errors"], stats["transient_errors"]), (3, 0, 0))
        status = self.reader.status(ident)
        self.assertEqual(status["cursor"], 2)
        rows = self.query.risk_assessments(ident)
        self.assertEqual([(row["sample_index"], row["model_id"]) for row in rows], [(0, MODEL_ID), (1, MODEL_ID), (2, MODEL_ID)])
        self.assertEqual(rows[0]["level"], "indisponivel")
        self.assertTrue(all(row["payload"]["priorities_f07"]["status"] == "disponivel" for row in rows))
        self.assertEqual(len(rows[1]["payload"]["priorities_f07"]["items"]), 5)
        self.assertEqual(self.query.risk_pending(ident, 10), [])
        self.assertTrue(all(self.reader.sample(ident, i)["sample"]["analyzed_at"] for i in range(3)))
        self.assertEqual(self.count(ident), 3)
        # Repetir o serviço não duplica avaliações (uma por amostra liberada, mesmo que o relógio avance).
        serve(stop=threading.Event(), iterations=1, replay_id=ident, risk_monitor=RiskMonitor(ident, self.dataset_id))
        self.assertEqual(self.count(ident), self.reader.status(ident)["cursor"] + 1)
        self.assertEqual(self.admin.query(f"(SELECT count(*)-count(DISTINCT sample_index) FROM aq_private.risk_assessments "
                                          f"WHERE replay_id={literal(ident)})"), 0)

    def test_falha_na_avaliacao_nao_impede_liberacao(self):
        ident = self.new(30)
        self.worker.transition(ident, "start", at=datetime.now(timezone.utc) - timedelta(seconds=61))
        monitor = RiskMonitor(ident, self.dataset_id, writer=FailingWriter(), batch_size=3)
        with self.assertLogs(level="WARNING"):
            stats = serve(stop=threading.Event(), iterations=1, replay_id=ident, risk_monitor=monitor)
        self.assertEqual((stats["assessed"], stats["assessment_errors"]), (0, 3))
        self.assertEqual(self.reader.status(ident)["cursor"], 2)
        self.assertEqual(self.count(ident), 0)
        self.assertEqual(self.query.risk_pending(ident, 10), [0, 1, 2])

    def test_dataset_inexistente_recusado_no_cli_e_sem_listas_preventivas_na_avaliacao(self):
        import subprocess
        import sys
        ident = self.new(30)
        self.released(ident, 30)
        self.assertEqual(check_dataset(self.query, ident, self.dataset_id), self.dataset_id)
        wrong = "mock-" + "0" * 64
        process = subprocess.run([sys.executable, "-B", "tools/replay_db.py", "serve", "--replay-id", ident,
                                  "--avaliar-riscos", "--dataset-id", wrong, "--iterations", "1"], cwd=ROOT,
                                 capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
        self.assertEqual(process.returncode, 2, process.stderr)
        self.assertIn("não está visível na reprodução " + ident, process.stderr)
        self.assertEqual(self.count(ident), 0)  # recusado antes do serviço
        # Pela API, o mesmo ID errado não grava listas preventivas sem cadastro.
        summary = RiskMonitor(ident, wrong, batch_size=2).run_once()
        self.assertEqual(summary["recorded"], 2)
        for row in self.query.risk_assessments(ident):
            for section in ("priorities_f07", "experiment_rf"):
                self.assertEqual(row["payload"][section]["status"], "indisponivel")
                self.assertIn("Sem registros cadastrais visíveis", row["payload"][section]["reason"])

    def test_serie_net3_completa_avaliada_sem_falhas_e_distribuicao_dos_niveis(self):
        ident = self.new(60)
        self.assertEqual(self.released(ident, 169 * 60)["state"], "concluida")
        summary = RiskMonitor(ident, self.dataset_id, batch_size=169).run_once()
        self.assertEqual(summary, {"pending": 169, "recorded": 169, "already_present": 0, "failed": 0})
        rows = self.query.risk_assessments(ident)
        levels = Counter(row["level"] for row in rows)
        drops = [row["payload"]["pressure_point"]["drop_mca"] for row in rows if row["level"] != "indisponivel"]
        print("TAV03_NET3_LEVELS " + json.dumps({"levels": dict(levels), "evaluated": len(drops),
              "max_drop_mca": max(drops), "top_samples": sorted(((r["payload"]["pressure_point"]["drop_mca"], r["sample_index"],
              r["payload"]["pressure_point"]["node_id"]) for r in rows if r["level"] == "acionar_equipe"), reverse=True)}))
        self.assertEqual(len(rows), 169)
        # Referência Net3 imutável (hash conferido): > 10 mca em 78 das 168 amostras comparáveis e >= 20 mca em 5
        # (amostra 5, nó 61, bomba 335 desligada por nível; amostras 15–18, nó 10). Operação normal, sem vazamento.
        self.assertEqual(dict(levels), {"indisponivel": 1, "monitorar": 90, "atencao": 73, "acionar_equipe": 5})
        self.assertEqual(sorted(r["sample_index"] for r in rows if r["level"] == "acionar_equipe"), [5, 15, 16, 17, 18])
        self.assertEqual(rows[0]["sample_index"], 0)
        for row in rows[1:]:
            drop = row["payload"]["pressure_point"]["drop_mca"]
            expected = "acionar_equipe" if drop >= 20 else "atencao" if drop >= 10 else "monitorar"
            self.assertEqual(row["level"], expected)
        self.assertTrue(all(row["payload"]["experiment_rf"]["status"] == "disponivel" for row in rows))


if __name__ == "__main__":
    unittest.main()
