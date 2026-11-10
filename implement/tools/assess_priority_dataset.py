"""Valida elegibilidade F07; não treina nem modifica a aplicação ou o banco."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.analysis.priority_dataset import assess_complementary, assess_dataset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--dataset", type=Path)
    source.add_argument("--complementary", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="Arquivo novo; não sobrescreve evidência")
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError("Evidência já existe; use caminho novo")
    path = args.dataset or args.complementary / "manifest.json"
    content = path.read_bytes()
    report = assess_dataset(json.loads(content)) if args.dataset else assess_complementary(args.complementary)
    report["input_sha256"] = hashlib.sha256(content).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps({key: report[key] for key in ("status", "reasons")}, ensure_ascii=False))
    return 0 if report["status"] == "eligible" else 2


if __name__ == "__main__":
    raise SystemExit(main())
