"""Fronteira psql testada sem conectar, inclusive ausência e timeout."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from src.persistence.postgres import Postgres


class PostgresClientTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "runtime.json"
        self.config = {"host":"127.0.0.1","port":55432,"database":"aquagraph_dev",
                       "binaries":"not-executed","passfile":"not-a-real-credential-file"}
        self.path.write_text(json.dumps(self.config),encoding="utf-8")

    def test_consulta_ausente_e_null_json_sem_senha_em_argumentos(self):
        client = Postgres("aquagraph_reader",self.path)
        with patch("src.persistence.postgres.subprocess.run",return_value=Mock(returncode=0,stdout="null\n")) as run:
            self.assertIsNone(client.query("NULL"))
        self.assertNotIn("PGPASSWORD",run.call_args.kwargs["env"])
        self.assertNotIn(self.config["passfile"],run.call_args.args[0])
        self.assertFalse(run.call_args.kwargs.get("shell",False))

    def test_timeout_vira_erro_tratavel_pelo_worker_sem_expor_sql(self):
        client = Postgres("aquagraph_reader",self.path)
        with patch("src.persistence.postgres.subprocess.run",side_effect=subprocess.TimeoutExpired("psql",120)):
            with self.assertRaisesRegex(RuntimeError,"Tempo limite psql"):
                client.execute("SELECT 1;")

    def test_recusa_instancia_fora_do_desenvolvimento_autorizado(self):
        self.config["database"] = "production-not-allowed"
        self.path.write_text(json.dumps(self.config),encoding="utf-8")
        with self.assertRaises(ValueError):
            Postgres("aquagraph_reader",self.path)
