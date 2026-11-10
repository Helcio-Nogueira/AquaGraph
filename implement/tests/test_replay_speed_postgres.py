"""TAV-01 (DEC-028): velocidade do replay escolhida na criação, no PostgreSQL real.

Opt-in (AQUAGRAPH_POSTGRES_TESTS=1), migração 004 aplicada. IDs exclusivos
`tav-test-<uuid>`; reproduções são preservadas para auditoria e encerradas no tearDown.
Instantes injetados existem só na API do worker, para testes determinísticos.
"""

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
import uuid

from src.persistence.postgres import Postgres, literal
from src.replay.importer import import_preparation
from src.replay.postgres import ReplayReader, ReplayWorker

ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "data/prepared/net3/reference-v1"


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "Integração PostgreSQL real requer opt-in")
class ReplaySpeedPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.preparation_id = json.loads((PREPARED / "manifest.json").read_text(encoding="utf-8"))["id"]
        import_preparation(PREPARED)

    def setUp(self):
        self.worker, self.reader, self.admin = ReplayWorker(), ReplayReader(), Postgres("aquagraph_admin")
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

    def test_30_segundos_por_hora_libera_amostra_1_aos_30s_e_2_aos_60s(self):
        ident = self.new(30)
        self.assertEqual(self.reader.status(ident)["seconds_per_hour"], 30)
        self.assertEqual(self.worker.transition(ident, "start", at=self.t)["released"], [0])
        steps = ((29.999, 0, []), (30, 1, [1]), (59.999, 1, []), (60, 2, [2]))
        for seconds, cursor, released in steps:
            with self.subTest(seconds=seconds):
                result = self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=seconds))
                self.assertEqual((result["cursor"], result["released"]), (cursor, released))
        self.assertIsNone(self.reader.sample(ident, 3)["sample"])
        available = [self.reader.sample(ident, index)["sample"]["available_at"] for index in range(3)]
        self.assertEqual([datetime.fromisoformat(value) - self.t for value in available],
                         [timedelta(0), timedelta(seconds=30), timedelta(seconds=60)])
        # Pausa congela; retomada conserva a fração da meia hora real ativa.
        self.worker.transition(ident, "pause", at=self.t + timedelta(seconds=75))
        self.worker.transition(ident, "resume", at=self.t + timedelta(hours=1))
        self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(hours=1, seconds=14.999))["released"], [])
        self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(hours=1, seconds=15))["released"], [3])
        completed = self.worker.transition(ident, "tick", at=self.t + timedelta(hours=3))  # > 168 x 30 s ativos
        self.assertEqual((completed["state"], completed["cursor"]), ("concluida", 168))

    def test_60_segundos_por_hora_inalterado_com_e_sem_parametro(self):
        for seconds_per_hour in (None, 60):
            with self.subTest(seconds_per_hour=seconds_per_hour):
                ident = self.new(seconds_per_hour)
                self.assertEqual(self.reader.status(ident)["seconds_per_hour"], 60)
                self.worker.transition(ident, "start", at=self.t)
                self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=30))["released"], [])
                self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=59.999))["cursor"], 0)
                self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=60))["released"], [1])
                self.assertEqual(self.worker.transition(ident, "tick", at=self.t + timedelta(seconds=150))["released"], [2])

    def test_velocidade_invalida_recusada_pelo_banco(self):
        for value in (45, 0, -30, 120, 3600):
            ident = "tav-test-invalid-" + uuid.uuid4().hex
            with self.subTest(value=value):
                with self.assertRaisesRegex(RuntimeError, "Velocidade invalida"):
                    self.worker.create(ident, self.preparation_id, value)
                self.assertIsNone(self.reader.status(ident))
        with self.assertRaises(ValueError):
            self.worker.create("tav-test-invalid-" + uuid.uuid4().hex, self.preparation_id, "30")
        ident = "tav-test-invalid-" + uuid.uuid4().hex
        with self.assertRaisesRegex(RuntimeError, "replay_runs_acceleration_check"):
            self.admin.execute("BEGIN; SET LOCAL ROLE aquagraph_replay_owner; INSERT INTO aq_private.replay_runs"
                               f"(id,preparation_id,acceleration) VALUES({literal(ident)},{literal(self.preparation_id)},90); COMMIT;")
        self.assertIsNone(self.reader.status(ident))

    def test_somente_worker_cria_com_velocidade(self):
        prep = literal(self.preparation_id)
        for role in ("aquagraph_preparer", "aquagraph_scheduler", "aquagraph_reader"):
            ident = "tav-test-role-" + uuid.uuid4().hex
            with self.subTest(role=role), self.assertRaises(RuntimeError):
                Postgres(role).execute(f"SELECT aq_api.create_replay({literal(ident)},{prep},30);")
            self.assertIsNone(self.reader.status(ident))


if __name__ == "__main__":
    unittest.main()
