"""Verifica o limite de confiança dos arquivos, antes de conectar ao banco."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest

from src.replay.importer import preparation_payload


PREPARED = Path(__file__).resolve().parents[1] / "data/prepared/net3/reference-v1"


class ReplayImporterTests(unittest.TestCase):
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
