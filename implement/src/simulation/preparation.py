"""TNET3-03: prepara séries Net3 completas; detalhes WNTR/EPANET isolados aqui."""

import csv
from datetime import datetime, timedelta, timezone
import hashlib
from importlib import metadata
import json
from pathlib import Path
import shutil
import sys
import tempfile
import traceback
import uuid
import warnings


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_json(path: Path, data: dict) -> None:
    """JSON em UTF-8 com LF em qualquer plataforma (DEC-041, item 5; TNET3-08): o hash do manifesto não varia."""
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8",
                    newline="\n")


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def prepare_reference(inp: Path, provenance: Path, output: Path, *,
                      scenario_id: str, simulated_start: datetime) -> Path:
    """Exporta diretório novo conforme contracts/replay-temporal.md v1.

    Exige Python 3.12 / WNTR 1.5.0 e referência com hash de proveniência.
    Erros são propagados e registrados no manifesto (status failed). Consumidores
    devem rejeitar diretórios sem status passed e hashes válidos.
    Não modifica INP, opções originais ou banco e não executa o replay.
    """
    if simulated_start.utcoffset() is None:
        raise ValueError("simulated_start exige timezone")
    if not isinstance(scenario_id, str) or not scenario_id.strip():
        raise ValueError("scenario_id obrigatório")
    inp, provenance, output = Path(inp).resolve(), Path(provenance).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "contract_version": 1, "id": "net3-preparation-" + uuid.uuid4().hex,
        "scenario_id": scenario_id, "sector_id": "net3", "source": "simulado",
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "status": "preparing",
        "simulated_start": simulated_start.isoformat(), "temporal_origin": "demonstracao_sintetica",
        "motor": "WNTR 1.5.0 / EPANET 2.2", "seed": None,
        "experimental_changes": [], "warnings": [], "failures": [],
        "replay_configuration": {"sample_step_s": 3600, "acceleration": 60,
                                 "real_seconds_per_sample": 60, "poll_interval_s": 1},
    }
    before = None
    try:
        _require(sys.version_info[:2] == (3, 12), "Python 3.12 obrigatório")
        manifest["dependencies"] = {name: metadata.version(name) for name in ("wntr", "numpy", "pandas", "scipy", "networkx", "matplotlib")}
        _require(manifest["dependencies"]["wntr"] == "1.5.0", "WNTR 1.5.0 obrigatório")
        origin = json.loads(provenance.read_text(encoding="utf-8"))
        before = digest(inp)
        _require(before == origin["model"]["sha256"], "Hash INP diverge da proveniência")
        manifest.update({"network_sha256": before, "network_version": before,
                         "input_path": str(inp), "input_provenance": origin})
        import numpy as np
        import wntr

        wn = wntr.network.WaterNetworkModel(str(inp))
        manifest["options"] = wn.options.to_dict()
        _require(wn.options.time.report_timestep == 3600, "Passo original não é horário")
        _require(wn.options.time.report_start == 0, "Relatório deve iniciar no instante zero")
        with tempfile.TemporaryDirectory(prefix="aquagraph-prepare-") as temporary:
            prefix = str(Path(temporary) / "reference")
            with warnings.catch_warnings(record=True) as captured:
                warnings.simplefilter("always")
                results = wntr.sim.EpanetSimulator(wn).run_sim(
                    file_prefix=prefix, version=2.2, convergence_error=True)
            manifest["warnings"] = [str(item.message) for item in captured]
            report = Path(prefix + ".rpt")
            shutil.copyfile(report, output / "epanet_report.rpt")
            report_text = report.read_text(errors="replace")
            _require("ERROR" not in report_text.upper(), "EPANET reportou ERROR")
            manifest["report_warning_lines"] = [line.strip() for line in report_text.splitlines() if "WARNING" in line.upper()]
            _require(results.error_code is None, "Resultado hidráulico incompleto")
        expected_times = list(range(0, int(wn.options.time.duration) + 1, 3600))
        node_fields = ("pressure", "head", "demand", "quality")
        link_fields = ("flowrate", "velocity", "status")
        for group, fields, names in ((results.node, node_fields, wn.node_name_list),
                                    (results.link, link_fields, wn.link_name_list)):
            for name in fields:
                frame = group[name]
                _require(frame.index.tolist() == expected_times, f"Tempos incompletos em {name}")
                _require(set(frame.columns) == set(names), f"IDs divergentes em {name}")
                _require(np.isfinite(frame.to_numpy()).all(), f"Valores não finitos em {name}")
        _require(wn.options.quality.parameter == "TRACE", "Qualidade exige interpretação específica; esta preparação espera TRACE")
        sample_columns = ["indice_amostra", "instante_relativo_s", "data_hora_simulada"]
        node_columns = ["indice_amostra", "instante_relativo_s", "no_id", "no_tipo", "pressao_mca",
                        "carga_hidraulica_m", "demanda_ls", "qualidade_trace_pct"]
        link_columns = ["indice_amostra", "instante_relativo_s", "ligacao_id", "ligacao_tipo",
                        "no_montante_id", "no_jusante_id", "vazao_ls", "velocidade_ms", "perda_carga_m", "estado_codigo"]
        with (output / "samples.csv").open("w", encoding="utf-8", newline="") as samples_file, \
             (output / "nodes.csv").open("w", encoding="utf-8", newline="") as nodes_file, \
             (output / "links.csv").open("w", encoding="utf-8", newline="") as links_file:
            samples_writer, nodes_writer, links_writer = csv.writer(samples_file), csv.writer(nodes_file), csv.writer(links_file)
            samples_writer.writerow(sample_columns)
            nodes_writer.writerow(node_columns)
            links_writer.writerow(link_columns)
            for index, elapsed in enumerate(expected_times):
                samples_writer.writerow([index, elapsed, (simulated_start + timedelta(seconds=elapsed)).isoformat()])
                for node_id, node in wn.nodes():
                    nodes_writer.writerow([
                        index, elapsed, node_id, node.node_type,
                        float(results.node["pressure"].at[elapsed, node_id]),
                        float(results.node["head"].at[elapsed, node_id]),
                        float(results.node["demand"].at[elapsed, node_id]) * 1000,
                        float(results.node["quality"].at[elapsed, node_id]),
                    ])
                for link_id, link in wn.links():
                    links_writer.writerow([
                        index, elapsed, link_id, link.link_type, link.start_node_name, link.end_node_name,
                        float(results.link["flowrate"].at[elapsed, link_id]) * 1000,
                        float(results.link["velocity"].at[elapsed, link_id]) if link.link_type == "Pipe" else None,
                        float(results.node["head"].at[elapsed, link.start_node_name]) - float(results.node["head"].at[elapsed, link.end_node_name]),
                        int(results.link["status"].at[elapsed, link_id]),
                    ])
        negative = results.node["pressure"].where(results.node["pressure"] < 0).stack().dropna()
        manifest["pressure_diagnostics"] = {"negative_samples": len(negative),
            "node_ids": sorted(set(negative.index.get_level_values(1))),
            "minimum_mca": float(results.node["pressure"].min().min())}
        manifest["counts"] = {"samples": len(expected_times), "nodes": wn.num_nodes, "links": wn.num_links,
                              "node_rows": len(expected_times) * wn.num_nodes, "link_rows": len(expected_times) * wn.num_links}
        manifest["units"] = {"pressao_mca": "mca", "carga_hidraulica_m": "m", "demanda_ls": "L/s",
                             "vazao_ls": "L/s", "velocidade_ms": "m/s", "perda_carga_m": "m", "qualidade_trace_pct": "%"}
        manifest["coordinate_crs"] = None
        manifest["files"] = {path.name: digest(path) for path in output.iterdir() if path.is_file()}
        _write_json(output / "scenario.json", {"id": scenario_id, "tipo": "referencia", "setor_id": "net3",
                    "network_sha256": before, "instante_inicial_simulado": simulated_start.isoformat(),
                    "origem_temporal": "demonstracao_sintetica", "alteracoes": []})
        manifest["files"]["scenario.json"] = digest(output / "scenario.json")
        manifest["status"] = "passed"
    except Exception:
        manifest["status"] = "failed"
        manifest["failures"].append(traceback.format_exc())
        raise
    finally:
        if before is not None:
            after = digest(inp)
            manifest["input_sha256_after"] = after
            if after != before:
                manifest["status"] = "failed"
                manifest["failures"].append("INP modificado durante preparação")
        manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        _write_json(output / "manifest.json", manifest)
    _require(manifest["status"] == "passed", "Preparação inválida; consultar manifesto")
    return output / "manifest.json"
