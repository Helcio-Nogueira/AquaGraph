"""T07-01/T07-08: treino real sobre fixture sintético, sem validação operacional."""
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from src.analysis.priority_dataset import FEATURES, assess_complementary, assess_dataset, year_after
from src.analysis.priority_experiment import (encoded, fit_preprocessing, load_experiment, local_explanation,
                                             predict_json, synthetic_dataset, train_experiment, write_experiment)

ROOT = Path(__file__).resolve().parents[1]
TOPOLOGY = {str(i): {"diametro_mm": 180.0 + 17 * i, "extensao_m": 100.0 + 30 * i} for i in range(24)}


class PriorityDatasetTests(unittest.TestCase):
    def dataset(self):
        return synthetic_dataset(TOPOLOGY, "a" * 64)

    def test_dataset_atual_bloqueia_sem_inventar_negativos(self):
        report = assess_complementary(ROOT.parent / "mocks/net3-complementar/v1")
        self.assertEqual(report["status"], "blocked")
        self.assertEqual(report["eligible_labeled_rows"], 0)
        self.assertEqual(report["events_by_type"], {"rompimento": 2, "vazamento": 9, "manutencao_preventiva": 4})

    def test_gerador_reproduz_bytes_e_nao_muda_entrada(self):
        original = deepcopy(TOPOLOGY)
        self.assertEqual(encoded(self.dataset()), encoded(self.dataset()))
        self.assertEqual(TOPOLOGY, original)
        self.assertNotEqual(encoded(self.dataset()), encoded(synthetic_dataset(TOPOLOGY, "a" * 64, seed=12)))

    def test_horizonte_calendario_e_split_sem_desfecho_de_teste_no_treino(self):
        self.assertEqual(year_after(datetime(2020, 2, 29, tzinfo=timezone.utc)).isoformat(), "2021-02-28T00:00:00+00:00")
        result = assess_dataset(self.dataset())
        self.assertEqual(result["status"], "eligible")
        split = datetime.fromisoformat(result["split_at"])
        for index in result["train_indices"]:
            row = result["rows"][index]
            self.assertLessEqual(datetime.fromisoformat(row["horizon_end"]), split)
            self.assertLessEqual(datetime.fromisoformat(row["outcome_known_at"]), split)
        for index in result["test_indices"]:
            self.assertGreaterEqual(datetime.fromisoformat(result["rows"][index]["snapshot_at"]), split)
        self.assertFalse(set(result["train_indices"]) & set(result["test_indices"]))

    def test_feature_futura_censura_duplicata_e_sem_reparo_nao_passam_silenciosamente(self):
        for mutation in ("future", "censored", "duplicate", "bad_id"):
            with self.subTest(mutation=mutation):
                dataset = self.dataset()
                if mutation == "future":
                    dataset["rows"][0]["features"]["material"]["known_at"] = "2026-01-01T00:00:00+00:00"
                elif mutation == "censored":
                    dataset["rows"][0]["outcome"]["coverage_complete"] = False
                elif mutation == "duplicate":
                    dataset["rows"].append(deepcopy(dataset["rows"][0]))
                else:
                    dataset["rows"][0]["asset_id"] = []
                result = assess_dataset(dataset)
                self.assertEqual(result["status"], "blocked")
                self.assertTrue(result["rejected"])
        dataset = self.dataset()
        index = next(i for i, r in enumerate(dataset["rows"]) if r["outcome"]["events"])
        dataset["rows"][index]["outcome"]["events"][0]["repair_id"] = None
        result = assess_dataset(dataset)
        row = next(r for r in result["rows"] if r["row_index"] == index)
        self.assertEqual(row["target"], 0)

    def test_origem_que_cruza_corte_e_rotulo_tardio_sao_purgados(self):
        dataset = self.dataset()
        row = deepcopy(dataset["rows"][0])
        row["asset_id"], row["snapshot_at"] = "purged", "2022-06-01T00:00:00+00:00"
        row["outcome"].update(observed_from=row["snapshot_at"], observed_until="2023-06-01T00:00:00+00:00",
                              known_at="2023-06-01T00:00:00+00:00", events=[])
        dataset["rows"].append(row)
        dataset["rows"][0]["outcome"]["known_at"] = "2024-01-01T00:00:00+00:00"
        result = assess_dataset(dataset)
        excluded = {item["row_index"] for item in result["excluded"]}
        self.assertIn(0, excluded)
        self.assertIn(len(dataset["rows"]) - 1, excluded)

    def test_particao_sem_ambas_classes_bloqueia_treinamento(self):
        dataset = self.dataset()
        for row in dataset["rows"]:
            row["outcome"]["events"] = []
        result = assess_dataset(dataset)
        self.assertEqual(result["status"], "blocked")
        with self.assertRaisesRegex(ValueError, "bloqueado"):
            train_experiment(dataset)


class PriorityTrainingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dataset = synthetic_dataset(TOPOLOGY, "a" * 64)
        cls.model, cls.report = train_experiment(cls.dataset)

    def test_treino_estimado_exportacao_equivalente_e_metricas_com_baseline(self):
        report = self.report
        self.assertLessEqual(report["max_export_error"], 1e-12)
        self.assertEqual(len(self.model["trees"]), 128)
        self.assertEqual(set(report["metrics"]), {"random_forest", "constant_train_prevalence"})
        self.assertEqual(report["metrics"]["constant_train_prevalence"]["roc_auc"], .5)
        self.assertFalse(report["operational_validation"])
        self.assertFalse(report["calibrated"])
        self.assertEqual({r["feature"] for r in report["permutation_importance"]}, set(FEATURES))

    def test_preprocessamento_ajustado_so_no_treino(self):
        assessment = self.report["split"]
        rows = [assessment["rows"][i] for i in assessment["train_indices"]]
        self.assertEqual(fit_preprocessing(rows), self.model["preprocessing"])
        modified = deepcopy(self.dataset)
        for row in modified["rows"]:
            if row["snapshot_at"].startswith("2023"):
                row["features"]["diametro_mm"]["value"] = 999999
        other, _ = train_experiment(modified)
        self.assertEqual(other["preprocessing"], self.model["preprocessing"])
        self.assertEqual(other["trees"], self.model["trees"])

    def test_ausencia_nao_reduz_atencao_e_explicacao_nao_muta_features(self):
        features = dict(self.model["preprocessing"]["reference"])
        before = deepcopy(features)
        complete = predict_json(self.model, features)
        for name in FEATURES:
            missing = dict(features, **{name: None})
            result = predict_json(self.model, missing)
            self.assertEqual(result["priority_score"], 1.0)
            self.assertGreaterEqual(result["priority_score"], complete["priority_score"])
            self.assertIn(name, result["missing"])
        explanation = local_explanation(self.model, features)
        self.assertEqual(features, before)
        self.assertEqual(len(explanation), 6)
        self.assertTrue(all("não aditiva" in e["method"] for e in explanation))

    def test_artefatos_recarregam_reproduzem_e_recusam_hash_ou_sobrescrita(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "experiment"
            write_experiment(self.dataset, output)
            model, _ = load_experiment(output)
            self.assertEqual(model, self.model)
            with self.assertRaises(FileExistsError):
                write_experiment(self.dataset, output)
            (output / "model.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Hash"):
                load_experiment(output)

    def test_nao_treina_fonte_real_como_se_fosse_experimento_autorizado(self):
        with self.assertRaisesRegex(ValueError, "exclusiva"):
            train_experiment(dict(self.dataset, source="real"))
