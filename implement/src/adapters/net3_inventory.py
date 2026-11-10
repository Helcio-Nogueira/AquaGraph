"""Leitura de IDs Net3; sintaxe EPANET/WNTR isolada do gerador cadastral."""

import hashlib
import json
import math
from pathlib import Path


def pipe_inventory(inp: Path, provenance: Path) -> tuple[list[str], str]:
    network, network_hash = _network(inp, provenance)
    ids = sorted(network.pipe_name_list)
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Inventário de tubulações vazio ou duplicado")
    return ids, network_hash


def _network(inp: Path, provenance: Path):
    inp, provenance = Path(inp), Path(provenance)
    network_hash = hashlib.sha256(inp.read_bytes()).hexdigest()
    origin = json.loads(provenance.read_text(encoding="utf-8"))
    if network_hash != origin["model"]["sha256"]:
        raise ValueError("Hash Net3 diverge da proveniência")
    import wntr

    network = wntr.network.WaterNetworkModel(str(inp))
    return network, network_hash


def pipe_details(inp: Path, provenance: Path) -> tuple[dict, str]:
    network, network_hash = _network(inp, provenance)
    return {ident: {"no_montante_id": pipe.start_node_name,
                    "no_jusante_id": pipe.end_node_name,
                    "diametro_mm": float(pipe.diameter) * 1000,
                    "extensao_m": float(pipe.length), "origem": "modelo_net3"}
            for ident, pipe in network.pipes()}, network_hash


def _position(value):
    if value is None or len(value) != 2 or not all(math.isfinite(v) for v in value):
        return None
    return [float(value[0]), float(value[1])]


def node_layout(inp: Path, provenance: Path) -> tuple[dict, str]:
    """Posições de desenho e tipo de cada nó, sem CRS; nós sem coordenada válida são omitidos."""
    network, network_hash = _network(inp, provenance)
    layout = {}
    for node_id, node in network.nodes():
        point = _position(node.coordinates)
        if point is not None:
            layout[node_id] = {"node_type": node.node_type, "coordinates": point}
    return layout, network_hash


def pipe_layout(inp: Path, provenance: Path) -> tuple[dict, str]:
    """Retorna o traçado do modelo como coordenadas esquemáticas, sem CRS."""
    network, network_hash = _network(inp, provenance)
    position = _position
    coordinates = {node_id: position(node.coordinates) for node_id, node in network.nodes()}
    layout = {}
    for ident, pipe in network.pipes():
        points = [coordinates[pipe.start_node_name], *[position(p) for p in pipe.vertices], coordinates[pipe.end_node_name]]
        if any(p is None for p in points) or len({tuple(p) for p in points}) < 2:
            continue
        layout[ident] = {
            "start_node_id": pipe.start_node_name,
            "end_node_id": pipe.end_node_name,
            "coordinates": points,
        }
    return layout, network_hash
