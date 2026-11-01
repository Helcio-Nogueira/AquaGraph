"""CLI de preparação completa: não inicia replay, banco ou agendador."""

import argparse
from datetime import datetime
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.simulation.preparation import prepare_reference


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--scenario-id", required=True)
    parser.add_argument("--simulated-start", type=datetime.fromisoformat, required=True,
                        help="Data de demonstração explícita, ISO 8601 com timezone")
    args = parser.parse_args()
    reference = Path(__file__).resolve().parents[1] / "data" / "reference" / "net3"
    print(prepare_reference(reference / "Net3.inp", reference / "provenance.json", args.output,
                            scenario_id=args.scenario_id, simulated_start=args.simulated_start))
