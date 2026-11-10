"""TAV-04 (DEC-028/DEC-029): lançador da Tela 1 ao vivo.

O teste com PostgreSQL é opt-in (AQUAGRAPH_POSTGRES_TESTS=1) e usa ID exclusivo
`tav-test-launcher-<uuid>`, preservado para auditoria e encerrado no tearDown.
"""

import contextlib
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]


def launcher():
    spec = importlib.util.spec_from_file_location("demo_ao_vivo", ROOT / "tools/demo_ao_vivo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class LauncherTests(unittest.TestCase):
    def test_id_padrao_novo_por_execucao(self):
        self.assertEqual(launcher().default_replay_id(datetime(2026, 11, 10, 14, 30, 5)), "net3-ao-vivo-20261110-143005")

    def test_aviso_da_avaliacao_nao_contradiz_o_nivel(self):
        module = launcher()
        base = {"sample_index": 3, "simulated_at": "2026-11-01T03:00:00+00:00", "level_label": "Monitorar"}
        for drop, expected in ((9.996, "nó 50 · queda 9.99 mca"), (0.0, "nó 50 · sem queda abaixo da média")):
            output = io.StringIO()
            with self.subTest(drop=drop), contextlib.redirect_stdout(output):
                module.print_assessment({**base, "pressure_point": {"node_id": "50", "drop_mca": drop}}, {})
            self.assertIn(expected, output.getvalue())

    def test_argumentos_invalidos_recusados_antes_do_banco(self):
        for argv in (["--segundos-por-hora", "45"], ["--iteracoes", "0"]):
            module = launcher()
            with self.subTest(argv=argv), patch.object(module, "import_preparation") as importer, \
                    contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                module.main(argv)
            importer.assert_not_called()


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "Integração PostgreSQL real requer opt-in")
class LauncherPostgresTests(unittest.TestCase):
    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        from src.services.network_query import NetworkQueryService
        self.reader, self.worker, self.query = ReplayReader(), ReplayWorker(), NetworkQueryService()
        self.replay_id = "tav-test-launcher-" + uuid.uuid4().hex

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status and status["state"] not in ("concluida", "falhou"):
            at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else datetime.now(timezone.utc)
            self.worker.transition(self.replay_id, "fail", at=at)

    def test_lancador_cria_30s_inicia_avalia_e_pausa(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = launcher().main(["--replay-id", self.replay_id, "--iteracoes", "2"])
        self.assertEqual(result["final_state"]["state"], "pausada")
        self.assertTrue(result["risk_assessment"])
        status = self.reader.status(self.replay_id)
        self.assertEqual((status["seconds_per_hour"], status["state"]), (30, "pausada"))
        self.assertEqual(self.query.datasets(self.replay_id)[0], result["dataset_id"])
        rows = self.query.risk_assessments(self.replay_id)
        self.assertEqual([(row["sample_index"], row["level"]) for row in rows][:1], [(0, "indisponivel")])
        self.assertIn("[avaliação] amostra 0", output.getvalue())
        self.assertIn("streamlit run implement/src/ui/app.py", output.getvalue())

    def test_erro_inesperado_no_servico_pausa_a_reproducao(self):
        module = launcher()
        with patch.object(module, "serve", side_effect=RuntimeError("falha sintética do serviço")), \
                contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "falha sintética"):
            module.main(["--replay-id", self.replay_id, "--sem-avaliacao"])
        self.assertEqual(self.reader.status(self.replay_id)["state"], "pausada")

    def test_ctrl_c_preserva_estatisticas_e_pausa(self):
        module = launcher()

        def interrupted(**kwargs):
            kwargs["stats"].update(polls=7, processed=3)
            raise KeyboardInterrupt

        with patch.object(module, "serve", side_effect=interrupted), contextlib.redirect_stdout(io.StringIO()):
            result = module.main(["--replay-id", self.replay_id, "--sem-avaliacao"])
        self.assertEqual(result["service_stats"], {"polls": 7, "processed": 3, "interrupted": True})
        self.assertEqual(result["final_state"]["state"], "pausada")

    def test_pausa_que_falha_nao_mascara_erro_original(self):
        module = launcher()
        original = module.ReplayWorker.transition

        def no_pause(worker, replay_id, action, **kwargs):
            if action == "pause":
                raise RuntimeError("banco indisponível (fixture)")
            return original(worker, replay_id, action, **kwargs)

        output = io.StringIO()
        with patch.object(module, "serve", side_effect=RuntimeError("falha sintética do serviço")), \
                patch.object(module.ReplayWorker, "transition", no_pause), \
                patch.object(module.ReplayReader, "status", side_effect=RuntimeError("banco indisponível (fixture)")), \
                contextlib.redirect_stdout(output), self.assertRaisesRegex(RuntimeError, "falha sintética do serviço"):
            module.main(["--replay-id", self.replay_id, "--sem-avaliacao"])
        self.assertIn(f"tools/replay_db.py control {self.replay_id} pause", output.getvalue())
        self.assertEqual(self.reader.status(self.replay_id)["state"], "executando")  # tearDown encerra

    def test_lancador_sem_avaliacao_so_libera(self):
        with contextlib.redirect_stdout(io.StringIO()):
            result = launcher().main(["--replay-id", self.replay_id, "--segundos-por-hora", "60", "--sem-avaliacao",
                                      "--iteracoes", "1"])
        self.assertFalse(result["risk_assessment"])
        self.assertEqual(self.reader.status(self.replay_id)["seconds_per_hour"], 60)
        self.assertEqual(self.query.risk_assessments(self.replay_id), [])
        self.assertEqual(self.query.risk_pending(self.replay_id, 5), [0])


if __name__ == "__main__":
    unittest.main()
