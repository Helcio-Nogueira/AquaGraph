"""F05 (T05-08 a T05-11): cenário hipotético a partir do snapshot liberado da Tela 1.

Orquestra captura imutável da origem, execução pareada e verificação; não
grava no banco, não altera a reprodução e não lê amostras futuras. Resultados
recebem execução e versão próprias e permanecem apenas na sessão da Tela 2.
"""

from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import uuid

from src.services.scenario_diff import scenario_deltas
from src.simulation.scenario_runner import (MAX_HORIZON_H, STEP_S, LeakIntervention, PumpIntervention,
                                            ScenarioBlocked, pump_catalog, run_paired, time_controls_in_window)

REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference" / "net3"
# Tolerâncias de reprodução (DEC-024): a saída binária do EPANET é float32; o
# erro observado entre execução e amostra preparada é ≤ 3e-5 L/s e 0 mca.
TOLERANCE_PRESSURE_MCA = 1e-3
TOLERANCE_FLOW_LS = 1e-3
# Pré-origem: dividir o trecho (vazamento) altera o sistema linear do EPANET e o
# caminho de convergência (ACCURACY 0,001); ruído observado ≤ 3,7e-3 L/s. Limite
# 10× abaixo dos limiares de efeito exibidos (0,1 mca / 0,1 L/s).
PRE_ORIGIN_PRESSURE_MCA = 1e-2
PRE_ORIGIN_FLOW_LS = 1e-2
MODEL_DURATION_S = 168 * 3600
VERSION = "f05-execucao-pareada-v1"

__all__ = ["LeakIntervention", "PumpIntervention", "ScenarioBlocked", "capture_origin", "max_horizon_h", "pumps",
           "run_scenario"]


def max_horizon_h(origin: dict) -> int:
    """Horizonte máximo dentro da duração do modelo Net3 a partir da origem."""
    return max(0, min(MAX_HORIZON_H, (MODEL_DURATION_S - int(origin["elapsed_s"])) // STEP_S))


def capture_origin(snapshot: dict, replay_id: str, dataset_id: str, pipe_id: str) -> dict:
    """T05-08: copia o estado liberado; falta de grandeza deixa a criação pendente com motivo."""
    sample = (snapshot or {}).get("sample")
    if not sample:
        raise ScenarioBlocked("Snapshot sem amostra liberada; cenário pendente.")
    missing = [key for key in ("sample_index", "elapsed_s", "simulated_at", "network_sha256", "preparation_id")
               if sample.get(key) is None]
    if missing:
        raise ScenarioBlocked("Snapshot incompleto; cenário pendente. Ausente: " + ", ".join(missing) + ".")
    nodes = {n["node_id"]: n.get("pressure_mca") for n in snapshot.get("nodes") or []}
    links = {k["link_id"]: k for k in snapshot.get("links") or []}
    if not nodes or not links or any(v is None for v in nodes.values()) \
            or any(k.get("flow_ls") is None for k in links.values()):
        raise ScenarioBlocked("Snapshot sem pressões nodais ou vazões completas; cenário pendente.")
    if pipe_id not in links:
        raise ScenarioBlocked(f"Trecho {pipe_id} sem leitura hidráulica no instante liberado; cenário pendente.")
    return deepcopy({
        "origin_id": "origem-" + uuid.uuid4().hex[:12], "replay_id": replay_id, "dataset_id": dataset_id,
        "preparation_id": sample["preparation_id"], "network_sha256": sample["network_sha256"],
        "sample_index": sample["sample_index"], "elapsed_s": sample["elapsed_s"],
        "simulated_at": sample["simulated_at"], "pipe_id": pipe_id,
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "pressure_mca": nodes,
        "flow_ls": {ident: link["flow_ls"] for ident, link in links.items()},
        "status_code": {ident: link.get("status_code") for ident, link in links.items()},
        "pipe_nodes": [links[pipe_id]["start_node_id"], links[pipe_id]["end_node_id"]],
    })


def pumps(origin: dict) -> list[dict]:
    catalog = pump_catalog(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json")
    for item in catalog:
        code = origin["status_code"].get(item["pump_id"])
        item["status_at_origin"] = None if code is None else ("ligada" if code == 1 else "desligada")
    return catalog


def _reproduction(origin: dict, reference: dict) -> dict:
    pressure = [abs(values[0] - origin["pressure_mca"][ident])
                for ident, values in reference["pressure_mca"].items() if ident in origin["pressure_mca"]]
    flow = [abs(values[0] - origin["flow_ls"][ident])
            for ident, values in reference["flow_ls"].items() if ident in origin["flow_ls"]]
    if len(pressure) != len(origin["pressure_mca"]) or len(flow) != len(origin["flow_ls"]):
        raise ScenarioBlocked("Referência reconstituída não contém todos os elementos da amostra liberada.")
    return {"max_pressure_mca": max(pressure), "max_flow_ls": max(flow), "nodes": len(pressure), "links": len(flow),
            "tolerance_pressure_mca": TOLERANCE_PRESSURE_MCA, "tolerance_flow_ls": TOLERANCE_FLOW_LS}


def run_scenario(origin: dict, intervention, horizon_h: int) -> dict:
    """T05-09 a T05-11: executa sob demanda; bloqueia sem resultado parcial se a equivalência falhar."""
    origin = deepcopy(origin)
    if isinstance(intervention, PumpIntervention):
        current = origin["status_code"].get(intervention.pump_id)
        same = current is not None and (current == 1) == (intervention.status == "ligada")
        end_s = int(origin["elapsed_s"]) + int(horizon_h) * STEP_S
        # Manter o estado só tem efeito se algum controle por horário mudaria a bomba no horizonte.
        if same and not time_controls_in_window(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json",
                                                intervention.pump_id, int(origin["elapsed_s"]), end_s):
            raise ScenarioBlocked(f"Bomba {intervention.pump_id} já está {intervention.status} na origem e nenhum "
                                  "controle automático a alteraria no horizonte; a manobra não altera o estado.")
    result = run_paired(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json",
                        int(origin["elapsed_s"]), horizon_h, intervention)
    if result["network_sha256"] != origin["network_sha256"]:
        raise ScenarioBlocked("Modelo Net3 diverge do hash da preparação da origem.")
    gap = result["pre_origin_gap"]
    if gap["pressure_mca"] > PRE_ORIGIN_PRESSURE_MCA or gap["flow_ls"] > PRE_ORIGIN_FLOW_LS:
        raise ScenarioBlocked("Execuções divergem antes da origem; equivalência pré-origem não demonstrada "
                              f"(máx. {gap['pressure_mca']:.4f} mca / {gap['flow_ls']:.4f} L/s).")
    gap = {**gap, "tolerance_pressure_mca": PRE_ORIGIN_PRESSURE_MCA, "tolerance_flow_ls": PRE_ORIGIN_FLOW_LS}
    reproduction = _reproduction(origin, result["reference"])
    if reproduction["max_pressure_mca"] > TOLERANCE_PRESSURE_MCA or reproduction["max_flow_ls"] > TOLERANCE_FLOW_LS:
        raise ScenarioBlocked(
            "Referência reconstituída não reproduz a amostra liberada dentro da tolerância "
            f"(máx. {reproduction['max_pressure_mca']:.4f} mca / {reproduction['max_flow_ls']:.4f} L/s).")
    limitations = [
        "Resultado hipotético calculado sob demanda; não é medição nem amostra da reprodução.",
        "Horizonte após a origem é projeção das duas execuções, sem leitura de amostras futuras.",
        "Nenhum comando é enviado a bombas, válvulas ou atuadores reais.",
        "Não infere clientes desabastecidos a partir de pressões calculadas.",
    ]
    if isinstance(intervention, LeakIntervention):
        limitations.append("Vazamento modelado como demanda fixa (demand-driven); pressões negativas indicam "
                           "resultado fora da validade física, não falta d'água comprovada.")
    return {
        "execution_id": "execucao-" + uuid.uuid4().hex[:12], "scenario_id": "alternativa-" + uuid.uuid4().hex[:12],
        "base_id": origin["origin_id"], "version": VERSION, "created_at": datetime.now(timezone.utc).isoformat(),
        "engine": result["engine"], "wntr_version": result["wntr_version"],
        "network_sha256": result["network_sha256"], "origin": origin, "horizon_h": horizon_h,
        "intervention": result["applied"], "verification": {"reproduction": reproduction, "pre_origin": gap},
        "state_at_origin": result["state_at_origin"],
        "deltas": scenario_deltas(result["reference"], result["alternative"]),
        # Estados das ligações (1 aberta / 0 fechada) por instante: F06 identifica controles que divergem.
        "status": {"times_s": list(result["reference"]["times_s"]), "ref": result["reference"]["status"],
                   "alt": result["alternative"]["status"]},
        "warnings": result["warnings"], "limitations": limitations,
    }
