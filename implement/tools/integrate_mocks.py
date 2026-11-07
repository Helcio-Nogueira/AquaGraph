"""Importação explícita complementar; não inicia relógio ou interface."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.services.integration_service import prepare_complementary, import_complementary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("preparation_id")
    args = parser.parse_args()
    payload = prepare_complementary(args.directory, ROOT / "data/reference/net3", args.preparation_id)
    result = import_complementary(payload)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
