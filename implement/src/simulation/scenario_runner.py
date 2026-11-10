"""F05 (T05-09/T05-10): execução pareada Net3/WNTR sob demanda; detalhes EPANET isolados aqui.

Reconstituição (spec F05 §4.2): o motor EPANET não exporta checkpoint completo.
Usa-se execução pareada desde t=0 a partir do INP original verificado por hash:
- referência: INP inalterado, mesma configuração da preparação (EPANET 2.2);
- alternativa: cópia em memória com a intervenção aplicada somente em t_origem.
Antes de t_origem as duas execuções devem coincidir (verificado em tempo de
execução); em t_origem a referência deve reproduzir a amostra liberada.
Nenhuma amostra da reprodução posterior à origem é lida: o horizonte é
resultado novo das duas execuções, nunca série observada.

Política de precedência: a intervenção prevalece sobre os controles automáticos
da bomba a partir de t_origem; controles anteriores são preservados. Só é
suportada quando todos os controles da bomba são por tempo de simulação
(bomba 10 da Net3). Controles condicionais (por nível de tanque, bomba 335)
não podem ser suspensos apenas após t_origem sem alterar o período anterior;
a execução é bloqueada com motivo explícito.

Vazamento hipotético: só em trechos abertos, sem válvula de retenção e sem
controles automáticos (a divisão do trecho não replica controles na metade
nova). Nó desconectado no relatório EPANET recusa o resultado. O horizonte não
ultrapassa a duração do modelo (168 h).

Catálogo F06 (`element_catalog`): junções, tubulações, trechos aceitos para
vazamento e fatos topológicos para justificar sensores virtuais; não simula.

Nada aqui grava em banco, altera o INP ou o estado da Tela 1.
"""

from dataclasses import dataclass
import hashlib
from importlib import metadata
import json
from pathlib import Path
import tempfile

ENGINE = "WNTR 1.5.0 / EPANET 2.2"
STEP_S = 3600
MAX_HORIZON_H = 24
MAX_LEAK_LS = 100.0


class ScenarioBlocked(ValueError):
    """Execução recusada com motivo explícito; nenhum resultado parcial é exibido."""


@dataclass(frozen=True)
class PumpIntervention:
    pump_id: str
    status: str  # "ligada" | "desligada"
    kind: str = "bomba"


@dataclass(frozen=True)
class LeakIntervention:
    pipe_id: str
    flow_ls: float
    kind: str = "vazamento"


def _load(inp: Path, provenance: Path):
    inp, provenance = Path(inp), Path(provenance)
    digest = hashlib.sha256(inp.read_bytes()).hexdigest()
    if digest != json.loads(provenance.read_text(encoding="utf-8"))["model"]["sha256"]:
        raise ScenarioBlocked("Hash do INP Net3 diverge da proveniência; reconstituição recusada.")
    import wntr

    return wntr, wntr.network.WaterNetworkModel(str(inp)), digest


def pump_catalog(inp: Path, provenance: Path) -> list[dict]:
    """Enumera bombas existentes e se a intervenção é suportada pela política de precedência."""
    from wntr.network.controls import SimTimeCondition

    _, network, _ = _load(inp, provenance)
    catalog = []
    for pump_id, pump in network.pumps():
        controls = [control for _, control in network.controls()
                    if any(action.target()[0] is pump for action in control.actions())]
        conditional = [c for c in controls if not isinstance(c.condition, SimTimeCondition)]
        catalog.append({
            "pump_id": pump_id, "start_node_id": pump.start_node_name, "end_node_id": pump.end_node_name,
            "controls": len(controls), "supported": not conditional,
            "reason": None if not conditional else
            f"Bomba {pump_id} tem {len(conditional)} controle(s) condicional(is) por nível de tanque; suspendê-los "
            "somente após a origem alteraria o período anterior (equivalência não demonstrada). Execução bloqueada.",
        })
    return catalog


def _run(wntr, network, duration_s: int, directory: str, name: str):
    network.options.time.duration = duration_s
    # Qualidade não afeta a hidráulica; desligada para execução sob demanda.
    network.options.quality.parameter = "NONE"
    # Avisos vêm do relatório EPANET desta execução (warnings.catch_warnings não é seguro entre sessões).
    try:
        results = wntr.sim.EpanetSimulator(network).run_sim(
            file_prefix=str(Path(directory) / name), version=2.2, convergence_error=True)
    except Exception as error:  # EPANET/WNTR: falha descritiva sem travar a interface
        raise ScenarioBlocked(f"Simulação {name} falhou no motor: {type(error).__name__}: {error}") from None
    report = Path(directory) / (name + ".rpt")
    text = report.read_text(errors="replace") if report.exists() else ""
    if "ERROR" in text.upper():
        raise ScenarioBlocked(f"EPANET reportou erro na execução {name}.")
    warning_lines = [line.strip() for line in text.splitlines() if "WARNING" in line.upper()]
    disconnected = [line for line in warning_lines if "DISCONNECTED" in line.upper()]
    if disconnected:
        raise ScenarioBlocked(f"Execução {name} com nó desconectado ({disconnected[0]}); resultado recusado.")
    return results, warning_lines


def _series(results, origin_s: int, end_s: int) -> dict:
    times = list(range(origin_s, end_s + 1, STEP_S))
    pressure = results.node["pressure"].loc[times]
    flow = results.link["flowrate"].loc[times] * 1000
    status = results.link["status"].loc[times]
    return {
        "times_s": times,
        "pressure_mca": {node: [float(v) for v in pressure[node]] for node in pressure.columns},
        "flow_ls": {link: [float(v) for v in flow[link]] for link in flow.columns},
        "status": {link: [int(v) for v in status[link]] for link in status.columns},
    }


def _pre_origin_gap(reference, alternative, origin_s: int) -> dict:
    if origin_s == 0:
        return {"pressure_mca": 0.0, "flow_ls": 0.0, "steps": 0}
    times = list(range(0, origin_s, STEP_S))
    nodes = [n for n in reference.node["pressure"].columns if n in alternative.node["pressure"].columns]
    links = [k for k in reference.link["flowrate"].columns if k in alternative.link["flowrate"].columns]
    dp = (alternative.node["pressure"].loc[times, nodes] - reference.node["pressure"].loc[times, nodes]).abs().max().max()
    dq = ((alternative.link["flowrate"].loc[times, links] - reference.link["flowrate"].loc[times, links]).abs() * 1000).max().max()
    return {"pressure_mca": float(dp), "flow_ls": float(dq), "steps": len(times)}


def run_paired(inp: Path, provenance: Path, origin_s: int, horizon_h: int, intervention) -> dict:
    """Executa referência e alternativa desde t=0; retorna séries de t_origem a t_origem+horizonte."""
    if type(origin_s) is not int or origin_s < 0 or origin_s % STEP_S:
        raise ScenarioBlocked("Instante de origem inválido: exige múltiplo inteiro de 3600 s.")
    if type(horizon_h) is not int or not 0 <= horizon_h <= MAX_HORIZON_H:
        raise ScenarioBlocked(f"Horizonte inválido: exige inteiro entre 0 e {MAX_HORIZON_H} h.")
    end_s = origin_s + horizon_h * STEP_S
    wntr, reference_model, digest = _load(inp, provenance)
    _, alternative_model, _ = _load(inp, provenance)
    if reference_model.options.time.hydraulic_timestep != STEP_S or reference_model.options.time.report_timestep != STEP_S:
        raise ScenarioBlocked("Passo hidráulico/relatório diferente do passo da reprodução (3600 s).")
    model_end = int(reference_model.options.time.duration)
    if end_s > model_end:
        raise ScenarioBlocked(f"Horizonte ultrapassa a duração do modelo Net3 ({model_end // STEP_S} h): "
                              f"máximo {(model_end - origin_s) // STEP_S} h a partir desta origem.")
    applied = _apply(wntr, alternative_model, intervention, origin_s, end_s)
    with tempfile.TemporaryDirectory(prefix="aquagraph-scenario-", ignore_cleanup_errors=True) as directory:
        reference, reference_warnings = _run(wntr, reference_model, end_s, directory, "referencia")
        alternative, alternative_warnings = _run(wntr, alternative_model, end_s, directory, "alternativa")
    return {
        "engine": ENGINE, "wntr_version": metadata.version("wntr"), "network_sha256": digest,
        "origin_s": origin_s, "horizon_h": horizon_h, "step_s": STEP_S,
        "state_at_origin": _state_record(reference_model, reference, origin_s),
        "applied": applied, "pre_origin_gap": _pre_origin_gap(reference, alternative, origin_s),
        "reference": _series(reference, origin_s, end_s), "alternative": _series(alternative, origin_s, end_s),
        "warnings": {"referencia": reference_warnings, "alternativa": alternative_warnings},
    }


def _state_record(network, results, origin_s: int) -> dict:
    """Spec F05 §4.2: opções, relógio, tanques, contornos, bombas e controles no instante de origem."""
    options = network.options
    pressure, status = results.node["pressure"].loc[origin_s], results.link["status"].loc[origin_s]
    return {
        "hydraulic": {"headloss": options.hydraulic.headloss, "accuracy": options.hydraulic.accuracy,
                      "trials": options.hydraulic.trials, "demand_multiplier": options.hydraulic.demand_multiplier},
        "time": {"hydraulic_timestep_s": options.time.hydraulic_timestep,
                 "pattern_timestep_s": options.time.pattern_timestep, "pattern_start_s": options.time.pattern_start,
                 "start_clocktime_s": options.time.start_clocktime, "origin_s": origin_s},
        "tank_levels_m": {tank: float(pressure[tank]) for tank in network.tank_name_list},
        "reservoir_heads_m": {name: float(node.base_head) for name, node in network.reservoirs()},
        "pump_status": {pump: int(status[pump]) for pump in network.pump_name_list},
        "controls": len(list(network.controls())),
    }


def time_controls_in_window(inp: Path, provenance: Path, pump_id: str, origin_s: int, end_s: int) -> int:
    """Controles por horário da bomba após a origem (exclusive) até o fim do horizonte (inclusive)."""
    from wntr.network.controls import SimTimeCondition

    _, network, _ = _load(inp, provenance)
    if pump_id not in network.pump_name_list:
        return 0
    pump = network.get_link(pump_id)
    return sum(1 for _, control in network.controls()
               if any(action.target()[0] is pump for action in control.actions())
               and isinstance(control.condition, SimTimeCondition)
               and origin_s < control.condition._threshold <= end_s)


def _leak_unsupported(wntr, network, pipe) -> bool:
    """Trecho operado por controle automático, com retenção ou fechado: vazamento hipotético não suportado."""
    controlled = any(action.target()[0] is pipe for _, control in network.controls() for action in control.actions())
    return controlled or pipe.check_valve or pipe.initial_status != wntr.network.LinkStatus.Open


def _natural(ident: str):
    return (not ident.isdigit(), int(ident) if ident.isdigit() else 0, ident)


def element_catalog(inp: Path, provenance: Path) -> dict:
    """F06: junções, tubulações e fatos topológicos do modelo para sensores virtuais; não simula.

    Fatos de contexto são leitura da topologia do INP (adjacência a reservatório,
    tanque, bomba ou válvula; ramal sem reservatório/tanque), não inferência causal.
    """
    import networkx as nx

    wntr, network, digest = _load(inp, provenance)
    sources = {**{name: "reservatório" for name in network.reservoir_name_list},
               **{name: "tanque" for name in network.tank_name_list}}
    node_context = {}
    for junction in sorted(network.junction_name_list, key=_natural):
        facts = []
        for link_name in sorted(network.get_links_for_node(junction), key=_natural):
            link = network.get_link(link_name)
            other = link.end_node_name if link.start_node_name == junction else link.start_node_name
            if link.link_type == "Pump":
                facts.append(f"adjacente à bomba {link_name} ({link.start_node_name} → {link.end_node_name})")
            elif link.link_type == "Valve":
                facts.append(f"adjacente à válvula {link_name}")
            if other in network.reservoir_name_list:
                facts.append(f"ligado diretamente ao reservatório {other} (carga fixa no modelo) pela ligação {link_name}")
            elif other in network.tank_name_list:
                facts.append(f"ligado diretamente ao tanque {other} pela ligação {link_name} (o nível do tanque evolui "
                             "com o balanço de vazões e amortece variações de pressão nas vizinhanças)")
        node_context[junction] = facts
    graph = nx.MultiGraph()
    for name, link in network.links():
        graph.add_edge(link.start_node_name, link.end_node_name, key=name)
    simple = nx.Graph(graph)
    bridges = {frozenset(edge) for edge in nx.bridges(simple)
               if graph.number_of_edges(*edge) == 1}
    pipe_context, leak_supported = {}, []
    for pipe_name in sorted(network.pipe_name_list, key=_natural):
        pipe = network.get_link(pipe_name)
        start, end = pipe.start_node_name, pipe.end_node_name
        facts = [f"liga o reservatório {node} (carga fixa no modelo) à rede" if node in network.reservoir_name_list
                 else f"liga o tanque {node} à rede (nível evolui com o balanço de vazões)"
                 for node in (start, end) if node in sources]
        if frozenset((start, end)) in bridges:
            cut = simple.copy()
            cut.remove_edge(start, end)
            for side in (start, end):
                component = nx.node_connected_component(cut, side)
                if not component & set(sources):
                    members = sorted(component, key=_natural)
                    facts.append(f"ramal sem reservatório ou tanque ({len(members)} nó(s): "
                                 f"{', '.join(members[:6])}{'…' if len(members) > 6 else ''}); no modelo "
                                 "demand-driven a vazão é a soma das demandas do ramal e só muda com evento dentro dele")
        if _leak_unsupported(wntr, network, pipe):
            facts.append("operado por controle automático, válvula de retenção ou estado inicial fechado")
        else:
            leak_supported.append(pipe_name)
        pipe_context[pipe_name] = facts
    return {
        "network_sha256": digest,
        "junctions": sorted(network.junction_name_list, key=_natural),
        "pipes": {name: [network.get_link(name).start_node_name, network.get_link(name).end_node_name]
                  for name in sorted(network.pipe_name_list, key=_natural)},
        "leak_supported": leak_supported,
        "node_context": node_context, "pipe_context": pipe_context,
        "not_candidates": {"tanks": sorted(network.tank_name_list, key=_natural),
                           "reservoirs": sorted(network.reservoir_name_list, key=_natural),
                           "pumps": sorted(network.pump_name_list, key=_natural),
                           "valves": sorted(network.valve_name_list, key=_natural)},
    }


def _apply(wntr, network, intervention, origin_s: int, end_s: int) -> dict:
    from wntr.network import LinkStatus
    from wntr.network.controls import Control, ControlAction, SimTimeCondition

    if isinstance(intervention, PumpIntervention):
        if intervention.pump_id not in network.pump_name_list:
            raise ScenarioBlocked(f"Bomba {intervention.pump_id} não existe no modelo Net3.")
        if intervention.status not in ("ligada", "desligada"):
            raise ScenarioBlocked("Estado de bomba não suportado: use ligada ou desligada.")
        pump = network.get_link(intervention.pump_id)
        removed = []
        for name, control in list(network.controls()):
            if not any(action.target()[0] is pump for action in control.actions()):
                continue
            if not isinstance(control.condition, SimTimeCondition):
                raise ScenarioBlocked(f"Bomba {intervention.pump_id} tem controle condicional ({control}); "
                                      "precedência a partir da origem não é demonstrável. Execução bloqueada.")
            if control.condition._threshold >= origin_s:
                network.remove_control(name)
                removed.append(str(control))
        target = LinkStatus.Open if intervention.status == "ligada" else LinkStatus.Closed
        network.add_control("aquagraph-intervencao", Control(SimTimeCondition(network, "=", origin_s),
                                                              ControlAction(pump, "status", target)))
        return {"kind": "bomba", "pump_id": intervention.pump_id, "status": intervention.status,
                "removed_controls": removed,
                "precedence": "Intervenção prevalece sobre os controles automáticos desta bomba a partir da origem; "
                              f"{len(removed)} controle(s) por horário posteriores suspensos na cópia."}
    if isinstance(intervention, LeakIntervention):
        if intervention.pipe_id not in network.pipe_name_list:
            raise ScenarioBlocked(f"Trecho {intervention.pipe_id} não existe no modelo Net3.")
        if not isinstance(intervention.flow_ls, (int, float)) or isinstance(intervention.flow_ls, bool) \
                or not 0 < intervention.flow_ls <= MAX_LEAK_LS:
            raise ScenarioBlocked(f"Vazamento hipotético inválido: exige vazão entre 0 e {MAX_LEAK_LS:g} L/s.")
        pipe = network.get_link(intervention.pipe_id)
        if _leak_unsupported(wntr, network, pipe):
            # split_pipe não replica controles na metade nova; o trecho dividido sairia da operação modelada.
            raise ScenarioBlocked(f"Trecho {intervention.pipe_id} é operado por controle automático, válvula de "
                                  "retenção ou estado inicial fechado; vazamento hipotético não suportado nele.")
        junction_id, downstream_id = intervention.pipe_id + "-VZ", intervention.pipe_id + "-VZ-B"
        if junction_id in network.node_name_list or downstream_id in network.link_name_list:
            raise ScenarioBlocked("Identificador reservado do vazamento já existe no modelo.")
        # Divide o trecho no ponto médio da cópia: montante mantém o ID original.
        wntr.morph.split_pipe(network, intervention.pipe_id, downstream_id, junction_id,
                              add_pipe_at_end=True, split_at_point=0.5, return_copy=False)
        steps = end_s // STEP_S + 1
        network.add_pattern("aquagraph-vazamento", [0.0 if i * STEP_S < origin_s else 1.0 for i in range(steps)])
        network.get_node(junction_id).add_demand(intervention.flow_ls / 1000, "aquagraph-vazamento")
        return {"kind": "vazamento", "pipe_id": intervention.pipe_id, "flow_ls": float(intervention.flow_ls),
                "leak_node_id": junction_id, "downstream_pipe_id": downstream_id,
                "precedence": "Demanda pontual adicional (demand-driven) no ponto médio do trecho, ativa somente "
                              "a partir da origem; não modela dependência de pressão do orifício."}
    raise ScenarioBlocked("Intervenção não suportada.")
