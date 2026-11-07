"""Leitura de IDs Net3; sintaxe EPANET/WNTR isolada do gerador cadastral."""

import hashlib
import json
from pathlib import Path


def pipe_inventory(inp: Path, provenance: Path) -> tuple[list[str], str]:
    inp, provenance = Path(inp), Path(provenance)
    network_hash = hashlib.sha256(inp.read_bytes()).hexdigest()
    origin = json.loads(provenance.read_text(encoding="utf-8"))
    if network_hash != origin["model"]["sha256"]:
        raise ValueError("Hash Net3 diverge da proveniência")
    import wntr

    network = wntr.network.WaterNetworkModel(str(inp))
    ids = sorted(network.pipe_name_list)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Inventário de tubulações vazio ou duplicado")
    return ids, network_hash
