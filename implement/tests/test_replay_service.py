"""Testes do laço/agendamento com colaboradores de teste explícitos."""

import threading
import unittest
from unittest.mock import Mock, patch

from src.replay.service import serve


class ReplayServiceTests(unittest.TestCase):
    def test_processa_lote_e_respeita_parada(self):
        scheduler = Mock()
        scheduler.schedule.return_value = 1
        worker = Mock()
        worker.work_once.side_effect = [{"processed":True}, {"processed":False}]
        result = serve(stop=threading.Event(),iterations=1,replay_id="test",scheduler=scheduler,worker=worker)
        self.assertEqual(result,{"polls":1,"scheduled":1,"processed":1,"failed_jobs":0,"transient_errors":0})
        scheduler.schedule.assert_called_once_with("test")

    def test_parada_nao_dispara_consulta_ou_simulacao(self):
        stop = threading.Event()
        stop.set()
        scheduler, worker = Mock(), Mock()
        result = serve(stop=stop,scheduler=scheduler,worker=worker)
        self.assertEqual(result["polls"],0)
        scheduler.schedule.assert_not_called()
        worker.work_once.assert_not_called()

    def test_falha_temporaria_nao_perde_estado_local_nem_encerra_laco(self):
        scheduler, worker = Mock(), Mock()
        scheduler.schedule.side_effect = RuntimeError("falha sintética de conexão")
        with self.assertLogs(level="WARNING"):
            result = serve(stop=threading.Event(),iterations=1,scheduler=scheduler,worker=worker)
        self.assertEqual(result["transient_errors"],1)
        self.assertEqual(result["processed"],0)
        worker.work_once.assert_not_called()

    def test_cadencia_compensa_tempo_de_processamento(self):
        stop, scheduler, worker = Mock(), Mock(), Mock()
        stop.is_set.return_value = False
        scheduler.schedule.return_value = 0
        worker.work_once.return_value = {"processed":False}
        with patch("src.replay.service.time.monotonic",side_effect=[0.0,0.25]):
            serve(stop=stop,iterations=2,scheduler=scheduler,worker=worker)
        stop.wait.assert_called_once_with(0.75)
