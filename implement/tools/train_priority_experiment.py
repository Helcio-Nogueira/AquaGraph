"""Treina RF em base sintética nova, sem alterar replay, mocks ou INP."""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.adapters.net3_inventory import pipe_details
from src.analysis.priority_experiment import SEED, synthetic_dataset, write_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Diretório novo")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()
    reference = ROOT / "data/reference/net3"
    topology, network_hash = pipe_details(reference / "Net3.inp", reference / "provenance.json")
    report = write_experiment(synthetic_dataset(topology, network_hash, args.seed), args.output)
    print(report["status"], report["metrics"], flush=True)


if __name__ == "__main__":
    main()
