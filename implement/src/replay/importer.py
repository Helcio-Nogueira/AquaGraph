"""Importação transacional de preparação aprovada; nunca executa WNTR."""

import csv
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path

from src.persistence.postgres import Postgres, literal


def _hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preparation_payload(directory: Path) -> dict:
    directory = Path(directory).resolve()
    manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("status") != "passed" or manifest.get("contract_version") != 1 or manifest.get("source") != "simulado":
        raise ValueError("Exige preparação v1 aprovada e simulada")
    expected_files = {"samples.csv", "nodes.csv", "links.csv", "scenario.json", "epanet_report.rpt"}
    if set(manifest["files"]) != expected_files:
        raise ValueError("Lista de arquivos da preparação divergente")
    for name, expected in manifest["files"].items():
        if _hash(directory / name) != expected:
            raise ValueError(f"Checksum divergente: {name}")
    if manifest["network_sha256"] != manifest["input_sha256_after"] or manifest["sector_id"] != "net3":
        raise ValueError("Referência/rede divergente")
    if manifest["units"] != {"pressao_mca":"mca", "carga_hidraulica_m":"m", "demanda_ls":"L/s", "vazao_ls":"L/s", "velocidade_ms":"m/s", "perda_carga_m":"m", "qualidade_trace_pct":"%"}:
        raise ValueError("Unidades da preparação divergentes")
    counts = manifest["counts"]
    start = datetime.fromisoformat(manifest["simulated_start"])
    if start.utcoffset() is None:
        raise ValueError("Origem simulada exige timezone")

    def read(name, mapping):
        with (directory / name).open(encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(mapping):
                raise ValueError(f"Colunas divergentes: {name}")
            result = []
            for raw in reader:
                row = {}
                for key, (destination, convert) in mapping.items():
                    if raw[key] is None:
                        raise ValueError("Linha CSV incompleta")
                    value = convert(raw[key])
                    if isinstance(value, float) and not math.isfinite(value):
                        raise ValueError("Valor não finito")
                    row[destination] = value
                result.append(row)
            return result

    samples = read("samples.csv", {
        "indice_amostra": ("sample_index",int), "instante_relativo_s": ("elapsed_s",int),
        "data_hora_simulada": ("simulated_at",str)})
    nodes = read("nodes.csv", {
        "indice_amostra": ("sample_index",int), "instante_relativo_s": ("elapsed_s",int),
        "no_id": ("node_id",str), "no_tipo": ("node_type",str), "pressao_mca": ("pressure_mca",float),
        "carga_hidraulica_m": ("head_m",float), "demanda_ls": ("demand_ls",float), "qualidade_trace_pct": ("quality_pct",float)})
    links = read("links.csv", {
        "indice_amostra": ("sample_index",int), "instante_relativo_s": ("elapsed_s",int),
        "ligacao_id": ("link_id",str), "ligacao_tipo": ("link_type",str), "no_montante_id": ("start_node_id",str),
        "no_jusante_id": ("end_node_id",str), "vazao_ls": ("flow_ls",float),
        "velocidade_ms": ("velocity_ms",lambda value: float(value) if value else None),
        "perda_carga_m": ("headloss_m",float), "estado_codigo": ("status_code",int)})
    for row in links:
        if row["velocity_ms"] is None and row["link_type"] != "Pump":
            raise ValueError("Velocidade ausente permitida somente para Pump")
    if (len(samples),len(nodes),len(links)) != (counts["samples"],counts["node_rows"],counts["link_rows"]):
        raise ValueError("Contagens CSV divergentes do manifesto")
    for row in nodes + links:
        if row.pop("elapsed_s") != row["sample_index"] * 3600:
            raise ValueError("Tempo por elemento inconsistente")
    return {"preparation": {
        "id": manifest["id"], "scenario_id": manifest["scenario_id"], "network_sha256": manifest["network_sha256"],
        "manifest_sha256": _hash(manifest_path), "simulated_start": manifest["simulated_start"],
        "sample_step_s": 3600, "sample_count": counts["samples"], "node_count": counts["nodes"], "link_count": counts["links"],
        "source": manifest["source"], "created_at": manifest["created_at_utc"], "manifest": manifest,
    }, "samples": samples, "nodes": nodes, "links": links}


def import_preparation(directory: Path, database: Postgres | None = None) -> dict:
    payload = preparation_payload(directory)
    database = database or Postgres("aquagraph_preparer")
    return database.query("aq_api.import_preparation(" + literal(json.dumps(payload, allow_nan=False)) + "::jsonb)")
