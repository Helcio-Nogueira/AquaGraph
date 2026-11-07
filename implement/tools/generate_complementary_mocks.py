"""Gera somente o enriquecimento mock Net3, sem simular ou conectar ao banco."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.adapters.net3_inventory import pipe_inventory
from src.mock_data.generator import build_dataset, write_dataset, DEFAULT_SEED, REFERENCE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--reference", type=datetime.fromisoformat, default=REFERENCE)
    args = parser.parse_args()
    reference_dir = ROOT / "data/reference/net3"
    ids, network_hash = pipe_inventory(reference_dir / "Net3.inp", reference_dir / "provenance.json")
    dataset = build_dataset(ids, network_hash, seed=args.seed, reference=args.reference)
    write_dataset(dataset, args.output)
    print(json.dumps(dataset["manifest.json"]["counts"], ensure_ascii=False))


if __name__ == "__main__":
    main()
