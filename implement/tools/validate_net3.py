"""PND-010/016: obter e validar Net3; utilitário de evidência, não adaptador do produto.

Executar no venv aprovado. --acquire copia somente a referência da distribuição
WNTR 1.5.0 instalada, verificando seu RECORD. Não instala nem baixa dependências.

--output é obrigatório e precisa ser um diretório que ainda não existe; prefira um
caminho fora do repositório (ex.: %TEMP%). Se ele já existir, o comando recusa antes
de qualquer ação (inclusive --acquire) e não escreve nada (TNET3-06, DEC-025).
"""

import argparse
import base64
from datetime import datetime, timezone
import hashlib
from importlib import metadata
import json
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import traceback
import uuid
import warnings


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "data" / "reference" / "net3"
REQUIRED_WNTR = "1.5.0"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def copy_verified(distribution, relative, destination):
    record = next(item for item in distribution.files if str(item).replace("\\", "/") == relative)
    source = Path(distribution.locate_file(record)).resolve()
    digest = base64.urlsafe_b64encode(hashlib.sha256(source.read_bytes()).digest()).decode().rstrip("=")
    require(record.hash is not None and record.hash.mode == "sha256", f"RECORD sem SHA-256: {relative}")
    require(digest == record.hash.value, f"Arquivo difere do RECORD instalado: {relative}")
    if destination.exists():
        require(sha256(destination) == sha256(source), f"Destino existente divergente: {destination}")
    else:
        shutil.copyfile(source, destination)
    return {"source_path": str(source), "distribution_relative_path": relative,
            "record_sha256_base64url": digest, "record_match": True,
            "sha256": sha256(destination), "bytes": destination.stat().st_size}


def acquire():
    distribution = metadata.distribution("wntr")
    require(distribution.version == REQUIRED_WNTR, f"WNTR exigido: {REQUIRED_WNTR}; encontrado: {distribution.version}")
    REFERENCE.mkdir(parents=True, exist_ok=True)
    model = copy_verified(distribution, "wntr/library/networks/Net3.inp", REFERENCE / "Net3.inp")
    license_info = copy_verified(distribution, "wntr-1.5.0.dist-info/licenses/LICENSE.md", REFERENCE / "LICENSE-WNTR.md")
    provenance_path = REFERENCE / "provenance.json"
    if not provenance_path.exists():
        write_json(provenance_path, {
            "id": "net3-wntr-1.5.0-reference", "artifact_kind": "modelo_net3",
            "classification": "sintetico", "classification_note": "Modelo de exemplo EPANET; não é medição operacional nem mock cadastral AquaGraph.",
            "location": "implement/data/reference/net3/Net3.inp", "source": "USEPA/WNTR installed distribution model library",
            "version": REQUIRED_WNTR, "upstream_commit": None,
            "upstream_commit_note": "Distribuição instalada não informa commit; a versão e o RECORD identificam a origem local.",
            "obtained_at_utc": datetime.now(timezone.utc).isoformat(),
            "execution_id": "net3-acquire-" + uuid.uuid4().hex,
            "model": model, "license": license_info,
            "license_terms": "WNTR Revised BSD, com avisos de terceiros; cópia integral preservada em LICENSE-WNTR.md.",
            "official_documentation": "https://usepa.github.io/WNTR/libraries.html",
            "upstream_repository": "https://github.com/USEPA/WNTR",
            "configuration": "Nenhuma alteração do INP; copiar bytes da distribuição instalada.",
            "network_version": model["sha256"], "experimental_changes": [],
        })
    print("Referencia obtida/verificada:", REFERENCE / "Net3.inp", flush=True)


def sections(path):
    result, current = {}, None
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.split(";", 1)[0].strip()
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1]
            result.setdefault(current, [])
        elif line and current:
            result[current].append(line)
    return result


def recusar_saida_existente(output):
    """Mensagem de recusa se `output` já existe (diretório ou arquivo); None se é novo."""
    if output.exists() or output.is_symlink():
        return (f"Recusado: --output já existe: {output}. Use um diretório novo, de preferência "
                "fora do repositório (ex.: %TEMP%); nada foi escrito e --acquire não foi executado.")
    return None


def validate(output):
    # Nunca sobrescrever evidência de execução anterior: o diretório é criado aqui,
    # com exist_ok=False, e só então o manifesto (de sucesso ou de falha) é gravado nele.
    try:
        output.mkdir(parents=True, exist_ok=False)
    except FileExistsError:
        print(recusar_saida_existente(output) or f"Recusado: --output já existe: {output}", file=sys.stderr, flush=True)
        return 2
    manifest = {
        "id": "net3-validation-" + uuid.uuid4().hex,
        "created_at_utc": datetime.now(timezone.utc).isoformat(), "status": "running",
        "scope": "Aquisição, inspeção e EPS de validação local; sem replay, banco ou cenário de produto.",
        "python": sys.version, "platform": platform.platform(), "required_wntr": REQUIRED_WNTR,
        "dependencies": {}, "warnings": [], "failures": [], "random_seed": None,
        "randomness": "Nenhuma aleatoriedade introduzida.", "experimental_changes": [],
    }
    inp = REFERENCE / "Net3.inp"
    try:
        for name in ("wntr", "numpy", "pandas", "scipy", "networkx", "matplotlib"):
            manifest["dependencies"][name] = metadata.version(name)
        require(manifest["dependencies"]["wntr"] == REQUIRED_WNTR, "Versão WNTR incompatível; não executar substituta.")
        require(sys.version_info[:2] == (3, 12), "Executar com Python 3.12 conforme DEC-002.")
        provenance = json.loads((REFERENCE / "provenance.json").read_text(encoding="utf-8"))
        before = sha256(inp)
        manifest.update({"input_path": str(inp), "input_sha256": before,
                         "network_version": before, "scenario_id": "net3-reference-unchanged",
                         "provenance": provenance})
        require(before == provenance["model"]["sha256"], "Referência difere da proveniência registrada.")
        require(sha256(REFERENCE / "LICENSE-WNTR.md") == provenance["license"]["sha256"], "Licença difere da cópia registrada.")
        import numpy as np
        import wntr

        raw = sections(inp)
        wn = wntr.network.WaterNetworkModel(str(inp))
        manifest["title"] = wn.title
        manifest["options"] = wn.options.to_dict()
        manifest["input_sections"] = {key: len(value) for key, value in raw.items()}
        manifest["input_units"] = {
            "flow": wn.options.hydraulic.inpfile_units, "length_head_elevation": "ft",
            "pipe_diameter": "in", "pressure": "psi",
            "coordinate_crs": None, "coordinate_note": "Coordenadas de desenho sem CRS declarado; não tratar como WGS84.",
            "quality": "TRACE Lake, percentual de água proveniente de Lake",
        }
        require(wn.options.hydraulic.inpfile_units == "GPM", "Revisar unidades observadas: este relatório de conversão exige GPM.")
        manifest["counts_observed"] = {
            "junctions": wn.num_junctions, "reservoirs": wn.num_reservoirs, "tanks": wn.num_tanks,
            "nodes_total": wn.num_nodes, "pipes": wn.num_pipes, "pumps": wn.num_pumps,
            "valves": wn.num_valves, "links_total": wn.num_links,
            "elements_total": wn.num_nodes + wn.num_links,
            "patterns": wn.num_patterns, "curves": wn.num_curves, "controls": wn.num_controls,
        }
        manifest["node_ids"] = wn.node_name_list
        manifest["link_ids"] = wn.link_name_list
        manifest["patterns"] = {name: pattern.multipliers.tolist() for name, pattern in wn.patterns()}
        manifest["controls"] = {name: str(control) for name, control in wn.controls()}
        manifest["curves"] = {name: {"type": curve.curve_type, "points_si": curve.points} for name, curve in wn.curves()}
        manifest["boundary_conditions_si"] = {
            "reservoirs": {name: {"base_head_m": node.base_head, "head_pattern": node.head_pattern_name}
                           for name, node in wn.reservoirs()},
            "tanks": {name: {"elevation_m": node.elevation, "initial_level_m": node.init_level,
                              "min_level_m": node.min_level, "max_level_m": node.max_level,
                              "diameter_m": node.diameter} for name, node in wn.tanks()},
            "input_status": raw.get("STATUS", []), "input_demands": raw.get("DEMANDS", []),
            "input_pumps": raw.get("PUMPS", []),
        }
        graph = wn.to_graph().to_undirected()
        import networkx as nx
        manifest["topology"] = {"components": nx.number_connected_components(graph),
                                "self_loops": list(nx.selfloop_edges(graph)),
                                "coordinates_count": len(raw.get("COORDINATES", []))}
        require(nx.is_connected(graph), "Topologia desconectada.")
        require(not list(nx.selfloop_edges(graph)), "Topologia contém autorreferência.")
        print("Contagens observadas:", manifest["counts_observed"], flush=True)
        print("Executando EPS original de", wn.options.time.duration, "segundos...", flush=True)
        with tempfile.TemporaryDirectory(prefix="aquagraph-net3-") as work:
            prefix = str(Path(work) / "net3-validation")
            simulator = wntr.sim.EpanetSimulator(wn)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                results = simulator.run_sim(file_prefix=prefix, version=2.2, convergence_error=True)
            manifest["warnings"] = [str(item.message) for item in caught]
            report = Path(prefix + ".rpt")
            shutil.copyfile(report, output / "epanet_report.rpt")
            report_text = report.read_text(errors="replace")
            require("ERROR" not in report_text.upper(), "EPANET reportou ERROR; consultar epanet_report.rpt.")
            manifest["epanet_report_warning_lines"] = [line.strip() for line in report_text.splitlines() if "WARNING" in line.upper()]
            manifest["engine"] = {"requested": "EPANET 2.2", "wrapper": "wntr.sim.EpanetSimulator",
                                  "convergence_error": True, "report_header": report_text.splitlines()[:12],
                                  "result_error_code": results.error_code}
            require(results.error_code is None, "WNTR sinalizou falha/convergência parcial nos resultados.")
        times = list(range(int(wn.options.time.report_start), int(wn.options.time.duration) + 1, int(wn.options.time.report_timestep)))
        fields = {
            "pressure_m": results.node["pressure"], "head_m": results.node["head"],
            "demand_m3s": results.node["demand"], "flow_m3s": results.link["flowrate"],
            "velocity_ms": results.link["velocity"],
        }
        summary, metrics = {}, {}
        for name, frame in fields.items():
            require(frame.index.tolist() == times, f"Série temporal incompleta: {name}")
            expected = wn.node_name_list if name in ("pressure_m", "head_m", "demand_m3s") else wn.link_name_list
            require(set(frame.columns) == set(expected), f"Associação física divergente: {name}")
            values = frame.to_numpy()
            require(np.isfinite(values).all(), f"Valores não finitos: {name}")
            varying = int(((frame.max() - frame.min()).abs() > 1e-8).sum())
            metrics[name] = {"min": float(values.min()), "max": float(values.max()),
                             "varying_elements": varying, "elements": len(frame.columns)}
            summary[name + "_min"] = frame.min(axis=1)
            summary[name + "_max"] = frame.max(axis=1)
        require(metrics["pressure_m"]["varying_elements"] > 0, "Pressões sem variabilidade temporal.")
        require(metrics["flow_m3s"]["varying_elements"] > 0, "Vazões sem variabilidade temporal.")
        pressure = fields["pressure_m"]
        negative = pressure.where(pressure < 0).stack().dropna()
        manifest["pressure_observations"] = {
            "negative_samples": int(len(negative)),
            "negative_node_ids": sorted(set(negative.index.get_level_values(1))),
            "minimum_location": ({"elapsed_seconds": int(negative.idxmin()[0]),
                                  "node_id": negative.idxmin()[1], "pressure_m": float(negative.min())}
                                 if len(negative) else None),
            "interpretation": "Valores negativos preservados. Convergência numérica não comprova aceitabilidade operacional do regime DDA.",
        }
        import pandas as pd
        pd.DataFrame(summary).rename_axis("elapsed_seconds").to_csv(output / "timeseries_summary_si.csv")
        manifest["results"] = {"samples": len(times), "first_second": times[0], "last_second": times[-1],
                               "units": "SI do WNTR: pressão/carga em m, vazão/demanda em m3/s, velocidade em m/s",
                               "metrics": metrics, "note": "Não são contratos de produto; conversão posterior de vazão para L/s é necessária."}
        manifest["input_sha256_after"] = sha256(inp)
        require(manifest["input_sha256_after"] == before, "A referência foi modificada.")
        manifest["status"] = "passed"
        manifest["limitations"] = [
            "Validação computacional local; não é calibração nem validação operacional de concessionária.",
            "Não cria setor, mocks, sensores, adaptadores, banco, replay ou aplicação.",
            "CRS das coordenadas desconhecido; não exportar diretamente como WGS84.",
            "Preserva opções originais, inclusive UNBALANCED CONTINUE; consultar avisos e relatório EPANET.",
            "Resumo temporal não substitui exportação de todas as séries para o replay.",
        ]
    except Exception:
        manifest["status"] = "failed"
        manifest["failures"].append(traceback.format_exc())
        traceback.print_exc()
    finally:
        manifest["finished_at_utc"] = datetime.now(timezone.utc).isoformat()
        manifest["evidence_files"] = {p.name: sha256(p) for p in output.iterdir() if p.is_file()}
        write_json(output / "manifest.json", manifest)
    print("Validacao:", manifest["status"], "| manifesto:", output / "manifest.json", flush=True)
    return 0 if manifest["status"] == "passed" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--acquire", action="store_true", help="Copiar referência/licença do WNTR 1.5.0 instalado, validando RECORD")
    parser.add_argument("--output", type=Path, required=True,
                        help="Diretório NOVO para as evidências (obrigatório; recusado se já existir). "
                             "Prefira um caminho fora do repositório, ex.: %%TEMP%%")
    args = parser.parse_args(argv)
    output = args.output.resolve()
    # A checagem vem antes de --acquire: com saída existente, nada é adquirido nem validado.
    recusa = recusar_saida_existente(output)
    if recusa:
        print(recusa, file=sys.stderr, flush=True)
        return 2
    if args.acquire:
        acquire()
    return validate(output)


if __name__ == "__main__":
    raise SystemExit(main())
