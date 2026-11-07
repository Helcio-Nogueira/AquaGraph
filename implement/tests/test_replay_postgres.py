"""PND-017: integração PostgreSQL real, opt-in, sem SQLite/mocks de persistência.

IDs de teste exclusivos são preservados para auditoria, encerrados em tearDown.
Requer schema aplicado, credenciais locais e AQUAGRAPH_POSTGRES_TESTS=1.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import threading
import time
import unittest
import uuid

from src.persistence.postgres import Postgres, literal
from src.replay.importer import import_preparation, preparation_payload
from src.replay.postgres import ReplayReader, ReplayScheduler, ReplayWorker
from src.replay.service import serve


ROOT = Path(__file__).resolve().parents[1]
PREPARED = ROOT / "data/prepared/net3/reference-v1"


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "Integração PostgreSQL real requer opt-in")
class ReplayPostgresTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((PREPARED / "manifest.json").read_text(encoding="utf-8"))
        cls.preparation_id = cls.manifest["id"]
        import_preparation(PREPARED)
        cls.reference_hash = hashlib.sha256((ROOT / "data/reference/net3/Net3.inp").read_bytes()).hexdigest()

    def setUp(self):
        self.worker, self.reader, self.admin = ReplayWorker(), ReplayReader(), Postgres("aquagraph_admin")
        self.replays = []
        self.t = datetime(2000, 1, 1, tzinfo=timezone.utc)  # relógio de teste explicitamente sintético

    def new(self):
        ident = "test-" + uuid.uuid4().hex
        self.worker.create(ident,self.preparation_id)
        self.replays.append(ident)
        return ident

    def tearDown(self):
        for ident in self.replays:
            status = self.reader.status(ident)
            if status and status["state"] not in ("concluida","falhou"):
                at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else datetime.now(timezone.utc)
                self.worker.transition(ident,"fail",at=at)

    def test_importacao_completa_idempotente_e_valores_preservados(self):
        self.assertTrue(import_preparation(PREPARED)["already_present"])
        p = literal(self.preparation_id)
        counts = self.admin.query(f"jsonb_build_object('samples',(SELECT count(*) FROM aq_private.hydraulic_samples WHERE preparation_id={p}),"
            f"'nodes',(SELECT count(*) FROM aq_private.hydraulic_node_results WHERE preparation_id={p}),"
            f"'links',(SELECT count(*) FROM aq_private.hydraulic_link_results WHERE preparation_id={p}),"
            f"'negative',(SELECT count(*) FROM aq_private.hydraulic_node_results WHERE preparation_id={p} AND pressure_mca<0),"
            f"'unknown_pump_velocity',(SELECT count(*) FROM aq_private.hydraulic_link_results WHERE preparation_id={p} AND link_type='Pump' AND velocity_ms IS NULL))")
        self.assertEqual(counts,{"samples":169,"nodes":16393,"links":20111,"negative":8,"unknown_pump_velocity":338})
        self.assertEqual(hashlib.sha256((ROOT / "data/reference/net3/Net3.inp").read_bytes()).hexdigest(),self.reference_hash)

    def test_importacao_invalida_faz_rollback_integral(self):
        payload = preparation_payload(PREPARED)
        ident = "invalid-import-" + uuid.uuid4().hex
        payload["preparation"]["id"] = ident
        # Contagem permanece correta, mas FK inválida falha após inserir cabeçalho/nós.
        payload["links"][-1]["end_node_id"] = "missing-node"
        with self.assertRaises(RuntimeError):
            Postgres("aquagraph_preparer").query("aq_api.import_preparation(" + literal(json.dumps(payload)) + "::jsonb)")
        self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.hydraulic_preparations WHERE id={literal(ident)})"),0)
        self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.hydraulic_samples WHERE preparation_id={literal(ident)})"),0)

    def test_banco_rejeita_velocidade_ausente_em_tubo_e_valvula(self):
        for link_type in ("Pipe", "Valve"):
            with self.subTest(link_type=link_type):
                payload = preparation_payload(PREPARED)
                ident = "invalid-velocity-" + uuid.uuid4().hex
                payload["preparation"]["id"] = ident
                payload["links"][0].update(link_type=link_type, velocity_ms=None)
                with self.assertRaisesRegex(RuntimeError, "hydraulic_link_velocity_required"):
                    Postgres("aquagraph_preparer").query("aq_api.import_preparation(" + literal(json.dumps(payload)) + "::jsonb)")
                for table in ("hydraulic_preparations", "hydraulic_samples", "hydraulic_node_results", "hydraulic_link_results"):
                    key = "id" if table == "hydraulic_preparations" else "preparation_id"
                    self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.{table} WHERE {key}={literal(ident)})"), 0)

    def test_interrupcao_real_da_conexao_reverte_e_permite_retentativa(self):
        ident = self.new()
        self.worker.transition(ident,"start",at=self.t)
        before = self.reader.status(ident)
        at = literal((self.t+timedelta(seconds=120)).isoformat())
        statement = f"BEGIN; SELECT aq_api.transition({literal(ident)},'tick',{at}::timestamptz); SELECT pg_sleep(10) /* {ident} */; COMMIT;"
        with ThreadPoolExecutor(max_workers=1) as executor:
            future = executor.submit(Postgres("aquagraph_worker").execute,statement)
            pid = None
            for _ in range(80):
                pid = self.admin.query(f"(SELECT to_jsonb(pid) FROM pg_stat_activity WHERE usename='aquagraph_worker' AND wait_event='PgSleep' AND query LIKE {literal('%'+ident+'%')} LIMIT 1)")
                if pid:
                    break
                time.sleep(0.05)
            self.assertIsNotNone(pid,"Backend de teste não chegou ao ponto de interrupção")
            # Somente o backend exclusivo deste teste local, identificado por UUID.
            self.assertTrue(self.admin.query(f"pg_terminate_backend({int(pid)})"))
            with self.assertRaises(RuntimeError):
                future.result(timeout=15)
        self.assertEqual(self.reader.status(ident),before)
        self.assertIsNone(self.reader.sample(ident,1)["sample"])
        retried = ReplayWorker().transition(ident,"tick",at=self.t+timedelta(seconds=120))
        self.assertEqual(retried["released"],[1,2])

    def test_id_existente_divergente_nao_sobrescreve_referencia(self):
        payload = preparation_payload(PREPARED)
        payload["preparation"]["manifest_sha256"] = "0" * 64
        with self.assertRaises(RuntimeError):
            Postgres("aquagraph_preparer").query("aq_api.import_preparation(" + literal(json.dumps(payload)) + "::jsonb)")
        self.assertTrue(import_preparation(PREPARED)["already_present"])

    def test_papeis_restritos_sem_acesso_futuro_ou_mutacao(self):
        ident = self.new()
        self.assertIsNone(self.reader.sample(ident,0)["sample"])
        self.worker.transition(ident,"start",at=self.t)
        released = self.reader.sample(ident,0)
        self.assertEqual(len(released["nodes"]),97)
        self.assertEqual(len(released["links"]),119)
        self.assertEqual(released["sample"]["source"],"simulado")
        self.assertIsNone(released["sample"]["analyzed_at"])
        self.assertIsNotNone(released["sample"]["ingested_at"])
        future = self.reader.sample(ident,1)
        self.assertIsNone(future["sample"])
        self.assertEqual(future["nodes"],[])
        for role in ("aquagraph_preparer","aquagraph_worker","aquagraph_scheduler","aquagraph_reader"):
            client = Postgres(role)
            with self.subTest(role=role):
                self.assertFalse(client.query("(SELECT rolsuper FROM pg_roles WHERE rolname=current_user)"))
                with self.assertRaises(RuntimeError):
                    client.execute("SELECT * FROM aq_private.hydraulic_node_results LIMIT 1;")
        with self.assertRaises(RuntimeError):
            self.reader.database.execute("SELECT aq_api.transition(" + literal(ident) + ",'tick');")
        with self.assertRaises(RuntimeError):
            self.reader.database.execute("UPDATE aq_operational.runs SET cursor=100;")
        # Nem o dono da referência a modifica acidentalmente (trigger append-only).
        with self.assertRaises(RuntimeError):
            self.admin.execute("BEGIN; SET LOCAL ROLE aquagraph_replay_owner; UPDATE aq_private.hydraulic_samples SET elapsed_s=elapsed_s; COMMIT;")

    def test_cursor_limites_pausa_retomada_conclusao_e_reinicio(self):
        ident = self.new()
        self.worker.transition(ident,"start",at=self.t)
        self.assertEqual(self.worker.transition(ident,"tick",at=self.t+timedelta(seconds=59))["cursor"],0)
        self.assertEqual(self.worker.transition(ident,"pause",at=self.t+timedelta(seconds=59))["state"],"pausada")
        self.worker.transition(ident,"resume",at=self.t+timedelta(hours=1))
        self.assertEqual(self.worker.transition(ident,"tick",at=self.t+timedelta(hours=1,seconds=1))["released"],[1])
        completed = self.worker.transition(ident,"tick",at=self.t+timedelta(days=1))
        self.assertEqual((completed["state"],completed["cursor"]),("concluida",168))
        self.assertEqual(self.worker.transition(ident,"tick",at=self.t+timedelta(days=2))["released"],[])
        with self.assertRaises(RuntimeError):
            self.worker.transition(ident,"start",at=self.t+timedelta(days=2))
        with self.assertRaises(RuntimeError):
            self.worker.create(ident,self.preparation_id)

    def test_workers_concorrentes_nao_duplicam_amostras(self):
        ident = self.new()
        self.worker.transition(ident,"start",at=self.t)
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: ReplayWorker().transition(ident,"tick",at=self.t+timedelta(seconds=60)),range(2)))
        self.assertEqual(sorted(len(result["released"]) for result in results),[0,1])
        self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.replay_releases WHERE replay_id={literal(ident)})"),2)
        stale = self.reader.status(ident)["revision"] - 1
        with self.assertRaises(RuntimeError):
            self.worker.transition(ident,"pause",at=self.t+timedelta(seconds=61),revision=stale)

    def test_falha_na_publicacao_reverte_cursor_e_liberacoes(self):
        ident = self.new()
        self.worker.transition(ident,"start",at=self.t)
        before = self.reader.status(ident)
        suffix = uuid.uuid4().hex
        function, trigger = "test_abort_" + suffix, "test_abort_" + suffix
        self.admin.execute(f"CREATE FUNCTION aq_private.{function}() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Injected publication failure'; END $$;"
            f"REVOKE ALL ON FUNCTION aq_private.{function}() FROM PUBLIC;"
            f"CREATE TRIGGER {trigger} BEFORE INSERT ON aq_private.replay_releases FOR EACH ROW WHEN (NEW.replay_id={literal(ident)} AND NEW.sample_index=2) EXECUTE FUNCTION aq_private.{function}();")
        try:
            with self.assertRaises(RuntimeError):
                self.worker.transition(ident,"tick",at=self.t+timedelta(seconds=120))
            self.assertEqual(self.reader.status(ident),before)
            self.assertIsNone(self.reader.sample(ident,1)["sample"])
            self.assertEqual(self.admin.query(f"(SELECT count(*) FROM aq_private.replay_releases WHERE replay_id={literal(ident)})"),1)
        finally:
            self.admin.execute(f"DROP TRIGGER {trigger} ON aq_private.replay_releases; DROP FUNCTION aq_private.{function}();")

    def test_fila_duravel_worker_concorrente_e_reconexao(self):
        ident = self.new()
        # Relógio de teste atrasado para tornar a fila devida sem sleeps de minutos.
        now = datetime.now(timezone.utc)
        self.worker.transition(ident,"start",at=now-timedelta(seconds=61))
        scheduler = ReplayScheduler()
        self.assertGreaterEqual(scheduler.schedule(ident),1)
        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(lambda _: ReplayWorker().work_once(ident),range(2)))
        self.assertTrue(any(result["processed"] for result in results))
        reconnected = ReplayReader()
        self.assertEqual(reconnected.status(ident)["cursor"],1)
        self.assertEqual(len(reconnected.sample(ident,1)["nodes"]),97)
        self.assertIsNone(reconnected.sample(ident,2)["sample"])
        duplicate_slots = self.admin.query(f"(SELECT count(*)-count(DISTINCT slot) FROM aq_private.replay_jobs WHERE replay_id={literal(ident)})")
        self.assertEqual(duplicate_slots,0)
        stats = serve(stop=threading.Event(),iterations=2,replay_id=ident)
        self.assertEqual(stats["polls"],2)
        self.assertEqual(stats["transient_errors"],0)

    def test_consulta_nao_avanca_cursor_e_reproducoes_isoladas(self):
        first, second = self.new(), self.new()
        self.worker.transition(first,"start",at=self.t)
        before = self.reader.status(first)
        for _ in range(3):
            self.reader.sample(first,168)
            self.reader.status(first)
        self.assertEqual(self.reader.status(first),before)
        self.assertEqual(self.reader.status(second)["cursor"],-1)
        self.assertIsNone(self.reader.sample(second,0)["sample"])
        with self.assertRaises(RuntimeError):
            self.worker.transition(first,"tick",at=self.t-timedelta(seconds=1))
        self.assertEqual(self.reader.status(first),before)


if __name__ == "__main__":
    unittest.main()
