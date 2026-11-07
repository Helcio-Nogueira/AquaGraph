"""Cria uma reprodução nova pausada para inspecionar a integração, sem serviço automático."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.replay.importer import import_preparation
from src.replay.postgres import ReplayWorker
from src.services.integration_service import prepare_complementary, import_complementary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay_id", help="ID novo; não sobrescreve reprodução existente")
    args = parser.parse_args()
    preparation = import_preparation(ROOT / "data/prepared/net3/reference-v1")
    dataset = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1", ROOT / "data/reference/net3", preparation["id"]))
    worker = ReplayWorker()
    worker.create(args.replay_id, preparation["id"])
    worker.transition(args.replay_id, "start")
    state = worker.transition(args.replay_id, "pause")
    print(json.dumps({"replay_id":args.replay_id,"dataset_id":dataset["id"],"state":state}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
