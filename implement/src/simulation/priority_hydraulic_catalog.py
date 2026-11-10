"""Catálogo hidráulico de estresse F07; detalhes WNTR isolados, sem escrita no INP.

Não é base de falha anual: cenários de vazamento ativo não mudam o alvo F07.
Features pré-evento das alternativas vêm SEMPRE da referência intacta, para não
entregar ao modelo o ruído numérico causado pela divisão da tubulação.
"""
import hashlib
from pathlib import Path
import statistics
import tempfile

from src.analysis.priority_experiment import encoded
from src.simulation.scenario_runner import _load, _run

PIPES = ("109", "183", "325")
LEVELS = ((10.0, 2), (25.0, 6), (50.0, 12))


def build_catalog(inp, provenance, assets, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Catálogo já existe; preservar evidência")
    wntr, reference, network_hash = _load(inp, provenance)
    pipe_ids = reference.pipe_name_list
    definitions = [dict(id="normal-reference", demand=1.0), dict(id="normal-low-demand", demand=.8),
                   dict(id="normal-high-demand", demand=1.2), dict(id="normal-pump-cycle", demand=1.0, pump_cycle=True)]
    definitions += [dict(id=f"leak-{pipe}-{int(q)}-{duration}", demand=1.0, pipe=pipe, flow_ls=q, duration_h=duration)
                    for pipe in PIPES for q, duration in LEVELS]
    scenarios, summaries, attributes = [], [], {}
    for ident, pipe in reference.pipes():
        asset = assets.get(ident, {})
        attributes[ident] = dict(material=asset.get("material"), installed_at=asset.get("data_instalacao"),
                                 depth_m=asset.get("profundidade_m"), diameter_mm=pipe.diameter * 1000,
                                 length_m=pipe.length, source="Cadastro mock estável; dimensões do modelo Net3")
    with tempfile.TemporaryDirectory(prefix="aquagraph-hydraulic-review-") as temporary:
        base, base_warnings = _run(wntr, reference, 72 * 3600, temporary, "base")
        for definition in definitions:
            _, network, _ = _load(inp, provenance)
            network.options.hydraulic.demand_multiplier = definition["demand"]
            if definition.get("pump_cycle"):
                from wntr.network.controls import Control, ControlAction, SimTimeCondition
                pump = network.get_link("10")
                for hour, status in ((26, wntr.network.LinkStatus.Closed), (30, wntr.network.LinkStatus.Open)):
                    network.add_control(f"review-pump-{hour}", Control(SimTimeCondition(network, "=", hour * 3600),
                                                                     ControlAction(pump, "status", status)))
            if definition.get("pipe"):
                pipe_id, q, duration = definition["pipe"], definition["flow_ls"], definition["duration_h"]
                pipe = network.get_link(pipe_id)
                if pipe.check_valve or pipe.initial_status != wntr.network.LinkStatus.Open or any(
                        action.target()[0] is pipe for _, control in network.controls() for action in control.actions()):
                    raise ValueError("Trecho não elegível para vazamento de estresse: " + pipe_id)
                wntr.morph.split_pipe(network, pipe_id, pipe_id + "-review-B", pipe_id + "-review-node", return_copy=False)
                network.add_pattern("review-leak", [float(24 <= hour < 24 + duration) for hour in range(73)])
                network.get_node(pipe_id + "-review-node").add_demand(q / 1000, "review-leak")
            results, warnings = _run(wntr, network, 72 * 3600, temporary, definition["id"])
            before_source = base if definition.get("pipe") else results
            windows = (("pre_event", range(0, 24), before_source), ("during_window", range(24, 36), results),
                       ("post_window", range(36, 73), results))
            for ident in pipe_ids:
                pipe = reference.get_link(ident)
                for window, hours, source in windows:
                    times = [hour * 3600 for hour in hours]
                    pressure = [(float(source.node["pressure"].at[t, pipe.start_node_name]) +
                                 float(source.node["pressure"].at[t, pipe.end_node_name])) / 2 for t in times]
                    flow = [float(source.link["flowrate"].at[t, ident]) * 1000 for t in times]
                    velocity = [float(source.link["velocity"].at[t, ident]) for t in times]
                    summaries.append(dict(scenario=definition["id"], pipe_id=ident, window=window, samples=len(times),
                                          pressure_mean_mca=statistics.mean(pressure), pressure_min_mca=min(pressure),
                                          pressure_std_mca=statistics.pstdev(pressure),
                                          flow_mean_ls=statistics.mean(flow), flow_std_ls=statistics.pstdev(flow),
                                          velocity_mean_ms=statistics.mean(velocity), velocity_std_ms=statistics.pstdev(velocity)))
            scenarios.append({**definition, "event_id": definition["id"] if definition.get("pipe") else None,
                              "onset_h": 24 if definition.get("pipe") else None, "report_step_s": 3600,
                              "samples": 73, "active_leak_injected": bool(definition.get("pipe")),
                              "pre_event_features_from_unmodified_reference": bool(definition.get("pipe")),
                              "warnings": warnings, "negative_pressures_preserved": bool((results.node["pressure"] < 0).any().any())})
    report = dict(version=1, source="WNTR/EPANET 2.2, cenários sintéticos", network_sha256=network_hash,
                  scenarios=scenarios, attributes=attributes, summaries=summaries,
                  counts=dict(scenarios=len(scenarios), distinct_active_leak_events=9, normal_scenarios=4,
                              original_pipes=len(pipe_ids), original_pipe_time_points=13 * 73 * len(pipe_ids), summaries=len(summaries)),
                  seed=None, base_warnings=base_warnings,
                  limitations=["Não são rótulos de falha futura em 12 meses e não treinam o prognóstico F07.",
                               "9 intervenções independentes na mesma rede; leituras de um evento não são eventos novos.",
                               "Intensidade/duração/local do evento não são features de previsão.",
                               "Pressões negativas são resultados DDA fora da validade física; não são medições reais."])
    output.mkdir(parents=True, exist_ok=False)
    content = encoded(report)
    (output / "catalog.json").write_bytes(content)
    (output / "manifest.json").write_bytes(encoded(dict(status="simulated_stress_catalog", files={"catalog.json": hashlib.sha256(content).hexdigest()},
                                                       network_sha256=network_hash, input_sha256_after=hashlib.sha256(Path(inp).read_bytes()).hexdigest())))
    return report
