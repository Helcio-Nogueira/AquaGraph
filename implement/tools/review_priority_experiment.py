"""Reproduz benchmark e escolhe candidato/limiar só na validação temporal."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.analysis.priority_review import save_review

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / "data/models/f07/synthetic-v1")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = save_review(args.source, args.output)
    print(json.dumps(dict(policy=report["policy"], validation=report["validation_configurations"],
                          comparisons={name: {k: v[k] for k in ("before", "after", "deployed", "before_raw_top_k", "after_raw_top_k", "deployed_protected_top_k")}
                                       for name, v in report["comparisons"].items()}), ensure_ascii=False, indent=2))
