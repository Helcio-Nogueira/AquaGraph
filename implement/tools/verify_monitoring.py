"""Suíte local da Tela 1: PostgreSQL real/AppTest, sem alegar clique de navegador."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--test-log", required=True, type=Path)
    args = parser.parse_args()
    output, log = args.output.resolve(), args.test_log.resolve()
    if not all(p.is_relative_to(ROOT) for p in (output, log)):
        raise ValueError("Evidências devem ficar dentro de implement")
    if output.exists() or log.exists():
        raise FileExistsError("Preservar evidências anteriores; indicar novos caminhos")
    output.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    inputs = [ROOT / "data/reference/net3/Net3.inp", *sorted((ROOT / "data/prepared/net3/reference-v1").glob("*.csv")),
              *sorted((ROOT.parent / "mocks/net3-complementar/v1").glob("*.json"))]
    initial = {str(p.relative_to(ROOT.parent)).replace("\\", "/"): sha(p) for p in inputs}
    evidence = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
                "environment": "PostgreSQL local aquagraph_dev; Python unittest e Streamlit AppTest",
                "browser_validation": "não realizada: browser access host indisponível",
                "map_events": "seleções Plotly simuladas no protocolo WidgetStates/AppTest; não cliques físicos",
                "missing_reading": "fixture de snapshot incompleto no AppTest; banco/referência preservados",
                "dependencies": {name: version(name) for name in ("streamlit", "plotly", "wntr")},
                "input_sha256": initial}
    old = os.environ.get("AQUAGRAPH_POSTGRES_TESTS")
    try:
        os.environ["AQUAGRAPH_POSTGRES_TESTS"] = "1"
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"), top_level_dir=str(ROOT / "tests"))
        with log.open("w", encoding="utf-8") as stream:
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        evidence["tests"] = {"run": result.testsRun, "failures":len(result.failures), "errors":len(result.errors), "skipped":len(result.skipped)}
        evidence["reference_inputs_unchanged"] = all(sha(p) == initial[str(p.relative_to(ROOT.parent)).replace("\\", "/")] for p in inputs)
        evidence["status"] = "passed" if result.wasSuccessful() and not result.skipped and evidence["reference_inputs_unchanged"] else "failed"
    except Exception as error:
        evidence.update(status="failed", error=f"{type(error).__name__}: {error}")
    finally:
        if old is None:
            os.environ.pop("AQUAGRAPH_POSTGRES_TESTS", None)
        else:
            os.environ["AQUAGRAPH_POSTGRES_TESTS"] = old
        evidence["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        evidence["test_log_sha256"] = sha(log) if log.exists() else None
        sources = ("src/ui/app.py", "src/ui/schematic_map.py", "src/services/network_query.py", "src/adapters/net3_inventory.py",
                   "tests/test_mock_integration.py", "tests/test_schematic_map.py", "tools/verify_monitoring.py")
        evidence["source_sha256"] = {p: sha(ROOT / p) for p in sources}
        output.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": evidence["status"], "tests": evidence.get("tests"), "reference_inputs_unchanged":evidence.get("reference_inputs_unchanged")}, ensure_ascii=False))
    return 0 if evidence["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
