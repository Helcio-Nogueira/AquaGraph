"""Regressão 5/34, split e adoção conservadora; sem alterar artefatos originais."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from src.analysis.priority_experiment import fit_preprocessing, load_experiment, train_experiment
from src.analysis.priority_review import (CANDIDATES, classification, evaluate_review, load_review, rank_indices, score_rows, top_k)
from src.services.priority_experiment_service import DEFAULT_EXPERIMENT, DEFAULT_REVIEW, inspect_experiment, rank_experiment

ROOT = Path(__file__).resolve().parents[1]


class PriorityReviewTests(unittest.TestCase):
    def test_retreino_congelado_reproduz_todas_arvores_e_metricas(self):
        dataset = json.loads((DEFAULT_EXPERIMENT / "dataset.json").read_text(encoding="utf-8"))
        model, report = train_experiment(dataset)
        original, evaluation = load_experiment(DEFAULT_EXPERIMENT)
        self.assertEqual(model, original)
        self.assertEqual(report, evaluation)

    def test_metricas_nao_truncam_linhas_desalinhadas_nem_aceitam_nan(self):
        for scores, targets in (([.2, .8], [1]), ([float("nan")], [1]), ([], [])):
            with self.subTest(scores=scores, targets=targets), self.assertRaises(ValueError):
                classification(scores, targets, .5)

    def test_reproduz_benchmark_34_positivos_e_29_falsos_negativos(self):
        model, evaluation = load_experiment(DEFAULT_EXPERIMENT)
        rows = [evaluation["split"]["rows"][i] for i in evaluation["split"]["test_indices"]]
        predictions = score_rows(model, rows)
        result = classification([r["raw_score"] for r in predictions], [r["target"] for r in rows], .5)
        self.assertEqual(result["confusion_matrix"], [[82, 1], [29, 5]])
        self.assertAlmostEqual(result["precision"], 5 / 6)
        self.assertAlmostEqual(result["recall"], 5 / 34)
        self.assertEqual(result["f1"], .25)
        self.assertEqual(next(r["hits"] for r in top_k(predictions, rows) if r["k"] == 30), 14)

    def test_preserva_arvores_e_aplica_corte_calculado_na_validacao(self):
        original, _ = load_experiment(DEFAULT_EXPERIMENT)
        model, policy, review = load_review(DEFAULT_REVIEW)
        self.assertEqual(model, original)
        self.assertEqual(policy["threshold"], .25)
        self.assertTrue(policy["weights_preserved"])
        self.assertEqual(review["partitions"], dict(fit=468, validation=117, refit=585, test=117, additional=117))
        candidate = review["comparisons"]["original_2023"]
        self.assertEqual(candidate["after"]["confusion_matrix"], [[35, 48], [6, 28]])
        self.assertEqual(candidate["deployed"]["confusion_matrix"], [[42, 41], [9, 25]])
        self.assertEqual(candidate["before_raw_top_k"], candidate["deployed_raw_top_k"])
        chosen = max(review["preserved_validation_thresholds"], key=lambda r: (r["f2"], r["precision"], r["threshold"]))
        self.assertEqual(chosen["threshold"], policy["threshold"])
        self.assertEqual(review["original_test_previously_disclosed"], True)

    def test_revisao_reproduz_decisoes_e_hashes_congelados(self):
        names = ("dataset.json", "model.json", "evaluation.json", "manifest.json")
        before = {name: hashlib.sha256((DEFAULT_EXPERIMENT / name).read_bytes()).hexdigest() for name in names}
        model, policy, report = evaluate_review(DEFAULT_EXPERIMENT)
        expected_model, expected_policy, expected_report = load_review(DEFAULT_REVIEW)
        self.assertEqual(model, expected_model)
        self.assertEqual(policy, expected_policy)
        self.assertEqual(report, expected_report)
        self.assertEqual(before, {name: hashlib.sha256((DEFAULT_EXPERIMENT / name).read_bytes()).hexdigest() for name in names})

    def test_mesmos_escores_com_outro_corte_nao_mudam_ordem(self):
        rows = [{"asset_id": str(i), "target": int(i % 2 == 0)} for i in range(10)]
        predictions = [{"raw_score": i / 10, "priority_score": i / 10} for i in range(10)]
        before = rank_indices(predictions, rows)
        self.assertNotEqual(classification([p["raw_score"] for p in predictions], [r["target"] for r in rows], .5)["tp"],
                            classification([p["raw_score"] for p in predictions], [r["target"] for r in rows], .2)["tp"])
        self.assertEqual(before, rank_indices(predictions, rows))

    def test_preprocessamento_recusa_material_totalmente_ausente(self):
        _, evaluation = load_experiment(DEFAULT_EXPERIMENT)
        rows = deepcopy([evaluation["split"]["rows"][i] for i in evaluation["split"]["train_indices"]])
        for row in rows:
            row["features"]["material"] = None
        with self.assertRaisesRegex(ValueError, "material"):
            fit_preprocessing(rows)

    def test_catalogo_hidraulico_preserva_atributos_e_nao_entrega_evento_no_pre(self):
        folder = ROOT / "data/models/f07/hydraulic-stress-v1"
        report = json.loads((folder / "catalog.json").read_text(encoding="utf-8"))
        manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["network_sha256"], manifest["input_sha256_after"])
        self.assertEqual(hashlib.sha256((folder / "catalog.json").read_bytes()).hexdigest(), manifest["files"]["catalog.json"])
        self.assertEqual(report["counts"]["scenarios"], 13)
        self.assertEqual(report["counts"]["distinct_active_leak_events"], 9)
        self.assertEqual(report["counts"]["original_pipe_time_points"], 111033)
        rows = {(r["scenario"], r["pipe_id"], r["window"]): r for r in report["summaries"]}
        for scenario in report["scenarios"]:
            if not scenario["active_leak_injected"]:
                continue
            for pipe in report["attributes"]:
                base = rows[("normal-reference", pipe, "pre_event")]
                alternative = rows[(scenario["id"], pipe, "pre_event")]
                self.assertEqual({k: v for k, v in base.items() if k != "scenario"},
                                 {k: v for k, v in alternative.items() if k != "scenario"})

    def test_modelo_com_metadados_inconsistentes_e_recusado_mesmo_com_hash_atualizado(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for name in ("dataset.json", "model.json", "evaluation.json", "manifest.json"):
                (output / name).write_bytes((DEFAULT_EXPERIMENT / name).read_bytes())
            report = json.loads((output / "evaluation.json").read_text(encoding="utf-8"))
            report["model_id"] = "outro-modelo"
            content = json.dumps(report).encode()
            (output / "evaluation.json").write_bytes(content)
            manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            manifest["files"]["evaluation.json"] = hashlib.sha256(content).hexdigest()
            (output / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "inconsistentes"):
                load_experiment(output)
