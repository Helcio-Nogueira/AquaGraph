"""F01: orquestra validação/persistência; sem UI, fórmulas ou simulação."""

import hashlib
import json
from pathlib import Path

from src.adapters.complementary_adapter import ComplementaryAdapter
from src.persistence.postgres import Postgres, literal


def dataset_identifier(preparation_id: str, manifest_sha256: str) -> str:
    """ID determinístico do dataset complementar importado para uma preparação."""
    return "mock-" + hashlib.sha256((preparation_id + ":" + manifest_sha256).encode()).hexdigest()


def prepare_complementary(directory: Path, reference_dir: Path, preparation_id: str) -> dict:
    result = ComplementaryAdapter().load(directory, reference_dir / "Net3.inp", reference_dir / "provenance.json")
    # Timestamp de ingestão não altera identidade do conteúdo nem idempotência.
    canonical = {"manifest": result["manifest"], "records": result["records"],
                 "report": {k: v for k, v in result["report"].items() if k != "data_importacao"}}
    payload_hash = hashlib.sha256(json.dumps(canonical, sort_keys=True, ensure_ascii=False, allow_nan=False).encode("utf-8")).hexdigest()
    ident = dataset_identifier(preparation_id, result["manifest_sha256"])
    return {**result, "id": ident, "preparation_id": preparation_id, "payload_sha256": payload_hash}


def import_complementary(payload: dict, database: Postgres | None = None) -> dict:
    database = database or Postgres("aquagraph_preparer")
    return database.query("aq_api.import_complementary(" + literal(json.dumps(payload, ensure_ascii=False, allow_nan=False)) + "::jsonb)")
