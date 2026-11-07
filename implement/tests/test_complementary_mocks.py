"""PND-019: reprodutibilidade, cronologia, proveniência e isolamento da Net3."""

from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from src.adapters.net3_inventory import pipe_inventory
from src.mock_data.generator import build_dataset, encoded, records_as_of, write_dataset, REFERENCE


ROOT = Path(__file__).resolve().parents[1]
REFERENCE_DIR = ROOT / "data/reference/net3"
DATASET = ROOT.parent / "mocks/net3-complementar/v1"


class ComplementaryMockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inp = REFERENCE_DIR / "Net3.inp"
        cls.ids, cls.network_hash = pipe_inventory(cls.inp, REFERENCE_DIR / "provenance.json")
        cls.dataset = build_dataset(cls.ids, cls.network_hash)

    def test_dataset_versionado_reproduzido_byte_a_byte_sem_alterar_referencia(self):
        reverse = build_dataset(list(reversed(self.ids)), self.network_hash)
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dataset"
            write_dataset(reverse, output)
            for name, value in self.dataset.items():
                self.assertEqual((output / name).read_bytes(), encoded(value))
                self.assertEqual((DATASET / name).read_bytes(), encoded(value), name)
        self.assertEqual(hashlib.sha256(self.inp.read_bytes()).hexdigest(), self.network_hash)

    def test_cobertura_exclusiva_de_pipes_e_hashes(self):
        rows = self.dataset["atributos.json"]
        self.assertEqual(len(rows), 117)
        self.assertEqual({r["trecho_id"] for r in rows}, set(self.ids))
        manifest = self.dataset["manifest.json"]
        self.assertEqual(manifest["fonte"], "mock")
        self.assertEqual(manifest["network_sha256"], self.network_hash)
        self.assertEqual(manifest["sector_id"], "net3")
        for name, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256(encoded(self.dataset[name])).hexdigest(), digest)
            self.assertEqual(len(self.dataset[name]), manifest["counts"][name])
            for row in self.dataset[name]:
                self.assertEqual(row["fonte"], "mock")
                self.assertIn(row["trecho_id"], self.ids)

    def test_faixas_idades_e_desconhecidos_preservados(self):
        rows = self.dataset["atributos.json"]
        self.assertTrue(any(r["material"] is None for r in rows))
        self.assertTrue(any(r["data_instalacao"] is None for r in rows))
        self.assertTrue(any(r["profundidade_m"] is None for r in rows))
        for row in rows:
            if row["material"] is None:
                self.assertEqual(row["material_origem"], "desconhecido")
            else:
                self.assertEqual(row["material_origem"], "estimativa")
                self.assertTrue(row["material_hipotese"])
            if row["data_instalacao"] is None:
                self.assertIsNone(row["idade_anos"])
                self.assertIsNone(row["ano_instalacao"])
            else:
                installed = datetime.fromisoformat(row["data_instalacao"])
                self.assertTrue(1960 <= installed.year <= 2015)
                age = REFERENCE.year - installed.year - ((REFERENCE.month, REFERENCE.day) < (installed.month, installed.day))
                self.assertEqual(row["idade_anos"], age)
            if row["profundidade_m"] is not None:
                self.assertTrue(0.6 <= row["profundidade_m"] <= 2.0)

    def test_eventos_cronologicos_vinculados_e_identidade_preservada(self):
        assets = {r["trecho_id"]: r for r in self.dataset["atributos.json"]}
        inspections = {r["id"]: r for r in self.dataset["inspecoes.json"]}
        interventions = {r["id"]: r for r in self.dataset["intervencoes.json"]}
        self.assertEqual({r["tipo"] for r in self.dataset["eventos.json"]}, {"rompimento", "vazamento", "manutencao_preventiva"})
        for event in self.dataset["eventos.json"]:
            inspection, intervention = inspections[event["inspecao_id"]], interventions[event["intervencao_id"]]
            self.assertEqual(event["trecho_id"], inspection["trecho_id"])
            self.assertEqual(event["trecho_id"], intervention["trecho_id"])
            self.assertEqual(intervention["inspecao_id"], inspection["id"])
            installed = datetime.fromisoformat(assets[event["trecho_id"]]["data_instalacao"])
            occurred, known = datetime.fromisoformat(event["ocorrido_em"]), datetime.fromisoformat(event["atualizado_em"])
            self.assertTrue(installed <= occurred <= known <= REFERENCE)
            self.assertEqual(records_as_of([event], known - timedelta(microseconds=1)), [])
            self.assertEqual(records_as_of([event], known), [event])
        self.assertTrue(any(r["tipo"] == "substituicao_trecho" for r in interventions.values()))

    def test_inventario_acustico_sem_medicao_ou_geografia_ficticia(self):
        sensors = self.dataset["sensores_acusticos.json"]
        self.assertGreater(len(sensors), 0)
        for sensor in sensors:
            self.assertIsNone(sensor["coordenadas"])
            self.assertIsNone(sensor["ultima_comunicacao"])
            self.assertEqual(sensor["status_comunicacao"], "desativado")
            self.assertNotIn("valor", sensor)

    def test_semente_e_data_explicitas_sem_sobrescrita(self):
        changed = build_dataset(self.ids, self.network_hash, seed=19020)
        self.assertNotEqual(changed["atributos.json"], self.dataset["atributos.json"])
        self.assertEqual(records_as_of(self.dataset["atributos.json"], REFERENCE - timedelta(seconds=1)), [])
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "dataset"
            write_dataset(self.dataset, output)
            before = (output / "manifest.json").read_bytes()
            with self.assertRaises(FileExistsError):
                write_dataset(changed, output)
            self.assertEqual((output / "manifest.json").read_bytes(), before)
        with self.assertRaises(ValueError):
            build_dataset(self.ids, self.network_hash, reference=datetime(2026, 11, 1))
        with self.assertRaises(ValueError):
            records_as_of([], datetime(2026, 11, 1))

    def test_rejeita_ids_duplicados_e_referencia_adulterada(self):
        with self.assertRaises(ValueError):
            build_dataset(["1", "1"], self.network_hash)
        with tempfile.TemporaryDirectory() as directory:
            inp = Path(directory) / "Net3.inp"
            inp.write_bytes(self.inp.read_bytes() + b"\n; altered\n")
            with self.assertRaisesRegex(ValueError, "Hash Net3"):
                pipe_inventory(inp, REFERENCE_DIR / "provenance.json")


if __name__ == "__main__":
    unittest.main()
