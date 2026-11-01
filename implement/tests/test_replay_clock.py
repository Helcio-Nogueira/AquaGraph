"""Relógio injetado; testes de núcleo, sem alegação de replay PostgreSQL."""

from datetime import datetime, timedelta, timezone
import unittest

from src.replay.clock import ReplayClock


class ReplayClockTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2026, 11, 1, tzinfo=timezone.utc)
        self.initial = ReplayClock("test-replay", "test-preparation", 169)

    def test_limites_59_60_segundos_e_idempotencia(self):
        running, released = self.initial.start(self.now)
        self.assertEqual(released, (0,))
        at59, released = running.tick(self.now + timedelta(seconds=59))
        self.assertEqual(released, ())
        self.assertEqual(at59.cursor, 0)
        at60, released = at59.tick(self.now + timedelta(seconds=60))
        self.assertEqual(released, (1,))
        repeated, released = at60.tick(self.now + timedelta(seconds=60))
        self.assertEqual(released, ())
        self.assertEqual(repeated.cursor, 1)
        self.assertEqual(self.initial.cursor, -1)

    def test_tick_atrasado_libera_contiguamente_sem_consulta_futura(self):
        running, _ = self.initial.start(self.now)
        with self.assertRaises(ValueError):
            running.require_released(1)
        delayed, released = running.tick(self.now + timedelta(seconds=180))
        self.assertEqual(released, (1, 2, 3))
        delayed.require_released(3)
        with self.assertRaises(ValueError):
            delayed.require_released(4)
        for invalid in (-1, True, "1"):
            with self.assertRaises(ValueError):
                delayed.require_released(invalid)

    def test_pausa_nao_consume_tempo_e_preserva_fracao(self):
        running, _ = self.initial.start(self.now)
        paused, _ = running.pause(self.now + timedelta(seconds=30))
        self.assertEqual(paused.state, "pausada")
        unchanged, released = paused.tick(self.now + timedelta(hours=1))
        self.assertEqual(unchanged, paused)
        self.assertEqual(released, ())
        resumed = paused.resume(self.now + timedelta(hours=1))
        before, _ = resumed.tick(self.now + timedelta(hours=1, seconds=29))
        self.assertEqual(before.cursor, 0)
        after, released = before.tick(self.now + timedelta(hours=1, seconds=30))
        self.assertEqual(after.cursor, 1)
        self.assertEqual(released, (1,))

    def test_conclusao_em_168_minutos_sem_loop(self):
        running, _ = self.initial.start(self.now)
        completed, released = running.tick(self.now + timedelta(minutes=168))
        self.assertEqual(completed.cursor, 168)
        self.assertEqual(completed.state, "concluida")
        self.assertEqual(len(released), 168)
        later, released = completed.tick(self.now + timedelta(days=1))
        self.assertEqual(later, completed)
        self.assertEqual(released, ())
        with self.assertRaises(ValueError):
            completed.start(self.now + timedelta(days=1))

    def test_rejeita_retrocesso_timezone_e_transicao_invalida(self):
        running, _ = self.initial.start(self.now)
        with self.assertRaises(ValueError):
            running.tick(self.now - timedelta(seconds=1))
        with self.assertRaises(ValueError):
            running.tick(datetime(2026, 11, 1))
        with self.assertRaises(ValueError):
            running.resume(self.now)
        with self.assertRaises(ValueError):
            self.initial.pause(self.now)

    def test_uma_amostra_conclui_no_inicio_e_instancias_isoladas(self):
        single = ReplayClock("single", "test-preparation", 1)
        completed, released = single.start(self.now)
        self.assertEqual(completed.state, "concluida")
        self.assertEqual(released, (0,))
        self.assertEqual(self.initial.state, "pendente")


if __name__ == "__main__":
    unittest.main()
