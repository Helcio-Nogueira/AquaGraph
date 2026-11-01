"""TNET3-03: verifica exportação real da referência aprovada, sem banco ou replay."""

import csv
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from src.simulation.preparation import digest, prepare_reference


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data/reference/net3"


class HydraulicPreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace = tempfile.TemporaryDirectory(prefix="aquagraph-preparation-test-")
        cls.addClassCleanup(cls.workspace.cleanup)
        cls.output = Path(cls.workspace.name) / "prepared"
        cls.start = datetime(2026, 11, 1, tzinfo=timezone.utc)
        prepare_reference(REFERENCE / "Net3.inp", REFERENCE / "provenance.json", cls.output,
                          scenario_id="net3-test-reference", simulated_start=cls.start)
        cls.manifest = json.loads((cls.output / "manifest.json").read_text(encoding="utf-8"))

    def read_rows(self, name):
        with (self.output / name).open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_series_completas_e_proveniencia(self):
        self.assertEqual(self.manifest["status"], "passed")
        self.assertEqual(self.manifest["source"], "simulado")
        self.assertEqual(self.manifest["sector_id"], "net3")
        self.assertEqual(self.manifest["counts"], {
            "samples": 169, "nodes": 97, "links": 119, "node_rows": 16393, "link_rows": 20111})
        self.assertEqual(len(self.read_rows("nodes.csv")), 16393)
        self.assertEqual(len(self.read_rows("links.csv")), 20111)
        samples = self.read_rows("samples.csv")
        self.assertEqual(len(samples), 169)
        self.assertEqual([int(s["indice_amostra"]) for s in samples], list(range(169)))
        for index, sample in enumerate(samples):
            self.assertEqual(int(sample["instante_relativo_s"]), index * 3600)
            self.assertEqual(datetime.fromisoformat(sample["data_hora_simulada"]), self.start + timedelta(hours=index))

    def test_hashes_referencia_e_arquivos(self):
        self.assertEqual(self.manifest["network_sha256"], digest(REFERENCE / "Net3.inp"))
        self.assertEqual(self.manifest["input_sha256_after"], self.manifest["network_sha256"])
        for name, expected in self.manifest["files"].items():
            with self.subTest(arquivo=name):
                self.assertEqual(digest(self.output / name), expected)

    def test_conversao_vazao_e_pressao_conferida_com_evidencia_si(self):
        nodes, links = self.read_rows("nodes.csv"), self.read_rows("links.csv")
        with (REFERENCE / "validation-detailed/timeseries_summary_si.csv").open(encoding="utf-8") as stream:
            expected = list(csv.DictReader(stream))
        for index in (0, 47, 168):
            sample_nodes = [row for row in nodes if int(row["indice_amostra"]) == index]
            sample_links = [row for row in links if int(row["indice_amostra"]) == index]
            self.assertAlmostEqual(min(float(r["pressao_mca"]) for r in sample_nodes), float(expected[index]["pressure_m_min"]), places=5)
            self.assertAlmostEqual(max(float(r["vazao_ls"]) for r in sample_links), float(expected[index]["flow_m3s_max"]) * 1000, places=4)
            self.assertAlmostEqual(min(float(r["demanda_ls"]) for r in sample_nodes), float(expected[index]["demand_m3s_min"]) * 1000, places=4)

    def test_bombas_e_perdas_assinadas_sem_inventar_velocidade(self):
        nodes = {(r["indice_amostra"], r["no_id"]): float(r["carga_hidraulica_m"]) for r in self.read_rows("nodes.csv")}
        pump_count = 0
        for link in self.read_rows("links.csv"):
            index = link["indice_amostra"]
            expected = nodes[index, link["no_montante_id"]] - nodes[index, link["no_jusante_id"]]
            self.assertAlmostEqual(float(link["perda_carga_m"]), expected)
            if link["ligacao_tipo"] == "Pump":
                pump_count += 1
                self.assertEqual(link["velocidade_ms"], "")
        self.assertEqual(pump_count, 338)

    def test_pressao_negativa_preservada(self):
        negative = [r for r in self.read_rows("nodes.csv") if float(r["pressao_mca"]) < 0]
        self.assertEqual(len(negative), 8)
        self.assertEqual({r["no_id"] for r in negative}, {"10"})
        self.assertEqual(self.manifest["pressure_diagnostics"]["negative_samples"], 8)

    def test_rejeita_destino_existente_timezone_ausente_e_hash_divergente(self):
        with self.assertRaises(FileExistsError):
            prepare_reference(REFERENCE / "Net3.inp", REFERENCE / "provenance.json", self.output,
                              scenario_id="test", simulated_start=self.start)
        with self.assertRaises(ValueError):
            prepare_reference(REFERENCE / "Net3.inp", REFERENCE / "provenance.json", self.output,
                              scenario_id="test", simulated_start=datetime(2026, 11, 1))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            origin = json.loads((REFERENCE / "provenance.json").read_text(encoding="utf-8"))
            origin["model"]["sha256"] = "divergente"
            (root / "origin.json").write_text(json.dumps(origin), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Hash INP"):
                prepare_reference(REFERENCE / "Net3.inp", root / "origin.json", root / "failed",
                                  scenario_id="test", simulated_start=self.start)
            failed = json.loads((root / "failed/manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(failed["status"], "failed")
            self.assertTrue(failed["failures"])


if __name__ == "__main__":
    unittest.main()
