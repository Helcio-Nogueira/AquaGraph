"""Verifica o limite de confiança dos arquivos, antes de conectar ao banco."""

import csv
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from src.replay.importer import preparation_payload


PREPARED = Path(__file__).resolve().parents[1] / "data/prepared/net3/reference-v1"


class ReplayImporterTests(unittest.TestCase):
    def test_velocidade_ausente_somente_para_bomba(self):
        for link_type in ("Pipe", "Valve", "Pump"):
            with self.subTest(link_type=link_type), tempfile.TemporaryDirectory() as directory:
                copy = Path(directory) / "copy"
                shutil.copytree(PREPARED, copy)
                path = copy / "links.csv"
                with path.open(encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream)
                    columns, rows = reader.fieldnames, list(reader)
                rows[0].update(ligacao_tipo=link_type, velocidade_ms="")
                with path.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.DictWriter(stream, fieldnames=columns)
                    writer.writeheader()
                    writer.writerows(rows)
                manifest_path = copy / "manifest.json"
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifest["files"]["links.csv"] = hashlib.sha256(path.read_bytes()).hexdigest()
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                if link_type == "Pump":
                    self.assertIsNone(preparation_payload(copy)["links"][0]["velocity_ms"])
                else:
                    with self.assertRaisesRegex(ValueError, "somente para Pump"):
                        preparation_payload(copy)

    def test_checksum_alterado_e_rejeitado_antes_da_importacao(self):
        with tempfile.TemporaryDirectory() as directory:
            copy = Path(directory) / "copy"
            shutil.copytree(PREPARED,copy)
            with (copy / "nodes.csv").open("a",encoding="utf-8") as stream:
                stream.write("conteudo sintetico adulterado\n")
            with self.assertRaisesRegex(ValueError,"Checksum divergente"):
                preparation_payload(copy)

    def test_manifesto_falho_nao_e_tratado_como_preparacao_valida(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "manifest.json").write_text(json.dumps({"status":"failed","contract_version":1,"source":"simulado"}),encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"aprovada"):
                preparation_payload(root)
