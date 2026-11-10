"""Gera catálogo EPANET de perturbações normais e vazamentos ativos isolados."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.simulation.priority_hydraulic_catalog import build_catalog
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    reference = ROOT / "data/reference/net3"
    assets = json.loads((ROOT.parent / "mocks/net3-complementar/v1/atributos.json").read_text(encoding="utf-8"))
    report = build_catalog(reference / "Net3.inp", reference / "provenance.json", {r["trecho_id"]: r for r in assets}, args.output)
    print(json.dumps(report["counts"], ensure_ascii=False))
