"""TAV-02/TAV-03 (DEC-029): avaliação de riscos pura, monitor e serviço com colaboradores de teste.

Snapshots abaixo são fixtures sintéticos explícitos (pressões inventadas para os
limiares); não representam a série Net3 nem dados observados.
"""

from copy import deepcopy
import json
import threading
import unittest
from unittest.mock import Mock, patch

from src.replay.service import serve
from src.services import risk_monitor
from src.services.risk_monitor import RiskMonitor, assess, check_dataset, level_for, truncated

NODES = "ABCDEFGH"
# Cadeia sintética A-B-...-H com 7 trechos.
LAYOUT = {f"P{i}": {"start_node_id": NODES[i - 1], "end_node_id": NODES[i]} for i in range(1, 8)}
LENGTHS = {pipe: 100.0 for pipe in LAYOUT}
# Cadastro sintético mínimo e visível para os trechos da cadeia (fixture, não mock versionado).
ASSETS = [{"kind": "atributos", "record_id": "a-" + pipe, "trecho_id": pipe, "sem_vinculo": False, "conflito": False,
           "data": {"material": "PVC", "material_origem": "cadastro", "qualidade_cadastro": "completo",
                    "ano_instalacao": 2006, "idade_anos": 20,
                    "modelo_hidraulico": {"diametro_mm": 200.0, "extensao_m": 100.0}}} for pipe in LAYOUT]


def fixture_snapshot(drop: float, *, samples: int = 6, node: str = "B", index: int = 5, records=None) -> dict:
    """Junções a 50 mca de média; `node` fica `drop` mca abaixo dela no instante exibido."""
    return {"status": {"state": "executando", "cursor": index},
            "sample": {"sample_index": index, "simulated_at": "2026-11-01T05:00:00+00:00", "network_sha256": "f" * 64},
            "records": deepcopy(ASSETS) if records is None else records, "links": [],
            "nodes": [{"node_id": n, "node_type": "Junction", "pressure_mca": 50.0 - (drop if n == node else 0.0)}
                      for n in NODES],
            "pressure_stats": [{"node_id": n, "node_type": "Junction", "mean_pressure_mca": 50.0, "samples": samples}
                               for n in NODES]}


def fake_ranking(snapshot, layout):
    rows = [{"pipe_id": pipe, "raw_score": 0.5, "priority_score": 1.0, "missing": ["material"], "candidate": True,
             "action": "Cadastro/inspeção exploratória"} for pipe in sorted(layout)]
    return {"rows": rows, "model_id": "rf-fixture", "threshold": 0.25, "dataset_id": "rf-dataset-fixture",
            "sample_index": snapshot["sample"]["sample_index"]}


def unavailable_ranking(snapshot, layout):
    raise OSError("artefato RF ausente (fixture)")


class RiskAssessmentTests(unittest.TestCase):
    def test_niveis_nos_tres_limiares(self):
        cases = ((0.0, "monitorar"), (9.999, "monitorar"), (10.0, "atencao"), (19.999, "atencao"),
                 (20.0, "acionar_equipe"), (35.0, "acionar_equipe"))
        for drop, expected in cases:
            with self.subTest(drop=drop):
                self.assertEqual(level_for(drop), expected)
                payload = assess(fixture_snapshot(drop), LAYOUT, LENGTHS, "dataset-fixture", experiment=fake_ranking)
                self.assertEqual(payload["level"], expected)
                self.assertEqual(payload["level_label"], risk_monitor.LEVEL_LABELS[expected])
                self.assertEqual(payload["recommendation"], risk_monitor.RECOMMENDATIONS[expected])
                self.assertAlmostEqual(payload["pressure_point"]["drop_mca"], drop, places=6)
        self.assertEqual(risk_monitor.LEVEL_LABELS["atencao"], "Atenção do operador")
        self.assertEqual(risk_monitor.LEVEL_LABELS["acionar_equipe"], "Acionar equipe técnica")

    def test_payload_com_ponto_trechos_limiares_f07_rf_e_limitacoes(self):
        snapshot = fixture_snapshot(22.0, node="D")
        original = deepcopy(snapshot)
        payload = assess(snapshot, LAYOUT, LENGTHS, "dataset-fixture", experiment=fake_ranking)
        self.assertEqual(snapshot, original)
        json.dumps(payload, allow_nan=False)  # gravável como jsonb, sem NaN/objetos
        self.assertEqual((payload["model_id"], payload["sample_index"], payload["simulated_at"]),
                         (risk_monitor.MODEL_ID, 5, "2026-11-01T05:00:00+00:00"))
        self.assertEqual(payload["classification"], "heuristica_declarada_nao_treinada")
        self.assertEqual(payload["thresholds_mca"], {"atencao": 10.0, "acionar_equipe": 20.0})
        point = payload["pressure_point"]
        self.assertEqual((point["node_id"], point["pressure_mca"], point["mean_pressure_mca"]), ("D", 28.0, 50.0))
        self.assertEqual(point["candidate_pipes"], ["P3", "P4"])
        self.assertEqual(point["method"], "desvio_media_amostras_liberadas")
        self.assertIn("nó D, 22,00 mca abaixo da média das 6 amostras liberadas (igual ou acima de 20 mca)",
                      payload["reason"])
        self.assertIn("não é vazamento confirmado", payload["recommendation"])
        priorities = payload["priorities_f07"]
        self.assertEqual(priorities["status"], "disponivel")
        self.assertEqual(priorities["model_id"], "f07-heuristica-transparente-v2")
        self.assertIn("não modelo treinado", priorities["label"])
        self.assertEqual([item["position"] for item in priorities["items"]], [1, 2, 3, 4, 5])
        self.assertTrue(all({"category", "uncertainty", "recommendation"} <= set(item) for item in priorities["items"]))
        experiment = payload["experiment_rf"]
        self.assertEqual((experiment["status"], experiment["model_id"], len(experiment["items"])), ("disponivel", "rf-fixture", 5))
        self.assertFalse(experiment["operational_validation"])
        self.assertIn("sintéticos", experiment["label"])
        text = " ".join(payload["limitations"])
        for expected in ("sem vazamento injetado", "não calibrados", "Não é detecção F10", "não é prioridade preventiva"):
            self.assertIn(expected, text)

    def test_rf_indisponivel_nao_derruba_avaliacao(self):
        payload = assess(fixture_snapshot(12.0), LAYOUT, LENGTHS, "dataset-fixture", experiment=unavailable_ranking)
        self.assertEqual(payload["level"], "atencao")
        self.assertEqual(payload["experiment_rf"]["status"], "indisponivel")
        self.assertIn("OSError", payload["experiment_rf"]["reason"])
        self.assertEqual(payload["priorities_f07"]["status"], "disponivel")

    def test_experimento_rf_real_versionado_identificado_como_sintetico(self):
        payload = assess(fixture_snapshot(12.0), LAYOUT, LENGTHS, "dataset-fixture")
        experiment = payload["experiment_rf"]
        self.assertEqual(experiment["status"], "disponivel", experiment.get("reason"))
        self.assertTrue(experiment["model_id"].startswith("f07-random-forest-sintetico-v1"))
        self.assertFalse(experiment["calibrated"])
        self.assertEqual(len(experiment["items"]), 5)

    def test_dataset_sem_cadastro_visivel_nao_grava_listas_preventivas(self):
        conflicting = [{**record, "conflito": True} for record in ASSETS]
        for records in ([], conflicting):
            with self.subTest(records=len(records)):
                payload = assess(fixture_snapshot(12.0, records=records), LAYOUT, LENGTHS, "dataset-digitado-errado",
                                 experiment=fake_ranking)
                self.assertEqual(payload["level"], "atencao")
                for section in ("priorities_f07", "experiment_rf"):
                    self.assertEqual(payload[section]["status"], "indisponivel")
                    self.assertIn("Sem registros cadastrais visíveis do dataset dataset-digitado-errado",
                                  payload[section]["reason"])
                    self.assertNotIn("items", payload[section])

    def test_texto_da_queda_nao_contradiz_o_nivel(self):
        self.assertEqual(truncated(9.996), 9.99)
        payload = assess(fixture_snapshot(9.996), LAYOUT, LENGTHS, "dataset-fixture", experiment=fake_ranking)
        self.assertEqual(payload["level"], "monitorar")
        self.assertIn("nó B, 9,99 mca abaixo da média das 6 amostras liberadas (abaixo de 10 mca)", payload["reason"])
        payload = assess(fixture_snapshot(19.999), LAYOUT, LENGTHS, "dataset-fixture", experiment=fake_ranking)
        self.assertIn("19,99 mca abaixo da média das 6 amostras liberadas (entre 10 e 20 mca)", payload["reason"])
        payload = assess(fixture_snapshot(0.0), LAYOUT, LENGTHS, "dataset-fixture", experiment=fake_ranking)
        self.assertEqual(payload["level"], "monitorar")
        self.assertIn("Nenhuma junção abaixo da média das 6 amostras liberadas", payload["reason"])
        self.assertNotIn("0,00 mca abaixo", payload["reason"])

    def test_sem_base_de_comparacao_ou_dataset_fica_indisponivel(self):
        payload = assess(fixture_snapshot(30.0, samples=1, index=0), LAYOUT, LENGTHS, None, experiment=fake_ranking)
        self.assertEqual(payload["level"], "indisponivel")
        self.assertIsNone(payload["pressure_point"]["drop_mca"])
        self.assertIn("ao menos 2 amostras", payload["reason"])
        self.assertEqual(payload["priorities_f07"]["status"], "indisponivel")
        self.assertEqual(payload["experiment_rf"]["status"], "indisponivel")
        with self.assertRaises(ValueError):
            assess({"sample": None}, LAYOUT)


class FakeQuery:
    """Colaborador de teste: devolve snapshots sintéticos por índice, sem banco."""

    def __init__(self, pending):
        self.pending, self.calls = list(pending), []

    def risk_pending(self, replay_id, limit, exclude=()):
        self.calls.append(("pending", replay_id, limit, list(exclude)))
        return [index for index in self.pending if index not in exclude][:limit]

    def datasets(self, replay_id):
        return ["dataset-fixture"]

    def snapshot(self, replay_id, dataset_id, sample_index=None):
        self.calls.append(("snapshot", replay_id, dataset_id, sample_index))
        return fixture_snapshot(15.0, index=sample_index)

    def schematic_layout(self, network_sha256):
        return LAYOUT

    def network_summary(self, network_sha256):
        return {"lengths_m": LENGTHS}


class FakeWriter:
    def __init__(self, failing=()):
        self.failing, self.recorded = set(failing), []

    def record_assessment(self, replay_id, sample_index, model_id, level, payload):
        if sample_index in self.failing:
            raise RuntimeError("falha sintética de gravação")
        self.recorded.append((replay_id, sample_index, model_id, level, payload))
        return {"already_present": False, "divergent": False}


class RiskMonitorTests(unittest.TestCase):
    def test_lote_pequeno_por_ciclo_com_snapshot_da_amostra_exata(self):
        query, writer = FakeQuery([0, 1, 2]), FakeWriter()
        seen = []
        monitor = RiskMonitor("replay-fixture", query=query, writer=writer, batch_size=2, experiment=fake_ranking,
                              on_recorded=lambda payload, result: seen.append(payload["sample_index"]))
        self.assertEqual(monitor.run_once(), {"pending": 2, "recorded": 2, "already_present": 0, "failed": 0})
        self.assertEqual([call[3] for call in query.calls if call[0] == "snapshot"], [0, 1])
        self.assertEqual([(r[1], r[2], r[3]) for r in writer.recorded],
                         [(0, risk_monitor.MODEL_ID, "atencao"), (1, risk_monitor.MODEL_ID, "atencao")])
        self.assertEqual(writer.recorded[0][4]["dataset_id"], "dataset-fixture")
        self.assertEqual(seen, [0, 1])

    def test_falha_isolada_por_amostra_e_abandono_apos_tentativas(self):
        query, writer = FakeQuery([1, 2]), FakeWriter(failing={1})
        monitor = RiskMonitor("replay-fixture", "dataset-fixture", query=query, writer=writer, batch_size=2,
                              max_attempts=2, experiment=fake_ranking)
        with self.assertLogs(level="WARNING"):
            self.assertEqual(monitor.run_once(), {"pending": 2, "recorded": 1, "already_present": 0, "failed": 1})
        query.pending = [1]
        with self.assertLogs(level="WARNING"):
            self.assertEqual(monitor.run_once()["failed"], 1)
        self.assertEqual(monitor.abandoned, {1})
        self.assertEqual(monitor.run_once(), {"pending": 0, "recorded": 0, "already_present": 0, "failed": 0})
        self.assertEqual(query.calls[-1], ("pending", "replay-fixture", 2, [1]))

    def test_falha_ao_exibir_aviso_nao_conta_como_falha_de_avaliacao(self):
        writer = FakeWriter()
        monitor = RiskMonitor("replay-fixture", "dataset-fixture", query=FakeQuery([3]), writer=writer,
                              experiment=fake_ranking, on_recorded=Mock(side_effect=UnicodeEncodeError("cp1252", "·", 0, 1, "fixture")))
        with self.assertLogs(level="WARNING"):
            self.assertEqual(monitor.run_once(), {"pending": 1, "recorded": 1, "already_present": 0, "failed": 0})
        self.assertEqual([row[1] for row in writer.recorded], [3])
        self.assertEqual(monitor.failures, {})

    def test_dataset_explicito_precisa_estar_visivel(self):
        query = FakeQuery([])
        self.assertEqual(check_dataset(query, "replay-fixture", "dataset-fixture"), "dataset-fixture")
        with self.assertRaisesRegex(ValueError, "não está visível na reprodução replay-fixture. Visíveis: dataset-fixture"):
            check_dataset(query, "replay-fixture", "dataset-digitado-errado")
        self.assertEqual(RiskMonitor("replay-fixture", query=query, writer=FakeWriter()).batch_size, 1)

    def test_parametros_invalidos(self):
        for kwargs in ({"batch_size": 0}, {"max_attempts": 0}, {"batch_size": True}):
            with self.subTest(**kwargs), self.assertRaises(ValueError):
                RiskMonitor("replay-fixture", query=FakeQuery([]), writer=FakeWriter(), **kwargs)
        with self.assertRaises(ValueError):
            RiskMonitor(" ", query=FakeQuery([]), writer=FakeWriter())


class ServeWithRiskMonitorTests(unittest.TestCase):
    def collaborators(self):
        stop, scheduler, worker = Mock(), Mock(), Mock()
        stop.is_set.return_value = False
        scheduler.schedule.return_value = 1
        worker.work_once.side_effect = [{"processed": True}, {"processed": False}] * 2
        return stop, scheduler, worker

    def test_serve_avalia_apos_liberar(self):
        stop, scheduler, worker = self.collaborators()
        monitor = Mock()
        monitor.run_once.return_value = {"pending": 1, "recorded": 1, "already_present": 0, "failed": 0}
        with patch("src.replay.service.time.monotonic", side_effect=[0.0, 0.1]):
            stats = serve(stop=stop, iterations=2, replay_id="r", scheduler=scheduler, worker=worker, risk_monitor=monitor)
        self.assertEqual(stats, {"polls": 2, "scheduled": 2, "processed": 2, "failed_jobs": 0, "transient_errors": 0,
                                 "assessed": 2, "assessment_errors": 0})
        self.assertEqual(monitor.run_once.call_count, 2)

    def test_falha_na_avaliacao_nao_impede_liberacao(self):
        stop, scheduler, worker = self.collaborators()
        monitor = Mock()
        monitor.run_once.side_effect = RuntimeError("falha sintética de avaliação")
        with patch("src.replay.service.time.monotonic", side_effect=[0.0, 0.1]), self.assertLogs(level="WARNING"):
            stats = serve(stop=stop, iterations=2, replay_id="r", scheduler=scheduler, worker=worker, risk_monitor=monitor)
        self.assertEqual((stats["processed"], stats["assessment_errors"], stats["assessed"]), (2, 2, 0))
        self.assertEqual(worker.work_once.call_count, 4)

    def test_estatisticas_preservadas_quando_ctrl_c_interrompe(self):
        stats = {}
        scheduler = Mock(schedule=Mock(return_value=1))
        worker = Mock(work_once=Mock(side_effect=KeyboardInterrupt))
        with self.assertRaises(KeyboardInterrupt):
            serve(stop=threading.Event(), iterations=3, scheduler=scheduler, worker=worker, stats=stats)
        self.assertEqual(stats, {"polls": 0, "scheduled": 1, "processed": 0, "failed_jobs": 0, "transient_errors": 0})

    def test_sem_monitor_estatisticas_inalteradas(self):
        stats = serve(stop=threading.Event(), iterations=1, scheduler=Mock(schedule=Mock(return_value=0)),
                      worker=Mock(work_once=Mock(return_value={"processed": False})))
        self.assertEqual(set(stats), {"polls", "scheduled", "processed", "failed_jobs", "transient_errors"})


if __name__ == "__main__":
    unittest.main()
