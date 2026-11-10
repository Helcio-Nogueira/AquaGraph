"""Seção "Onde instalar sensores" (DEC-031, provisória): cobertura de cada ponto da rede sobre um conjunto
pequeno e declarado de hipóteses de vazamento.

Reaproveita a F06 (`sensor_evaluation`) e a F05 (`scenario_service`); não há hidráulica aqui.
Regra (heurística declarada, não modelo treinado nem otimização):
- Hipóteses: até `MAX_HYPOTHESES` vazamentos de `LEAK_LS` L/s, horizonte `HORIZON_H` h, a partir da amostra
  liberada exibida (`capture_origin`). Ordem: trechos candidatos da área de busca da avaliação agendada
  (até `MAX_SEARCH_PIPES`) e, em seguida, as primeiras tubulações do ranking F07 até completar o limite.
  Trecho que não aceita vazamento hipotético (controle, retenção ou fechado) fica de fora, com motivo.
- Cada hipótese é "sem evento × vazamento" (modalidade detecção da F06): uma execução pareada WNTR/EPANET.
- Ponto: junção → pressão (mca); tubulação → vazão (L/s). O ponto detecta a hipótese quando o maior |Δ| no
  horizonte atinge o limiar do instrumento (padrões e pisos da DEC-030), isto é, `sem_ganho` é falso.
- Cobertura = número de hipóteses detectadas. Ordem: cobertura (desc.), maior |Δ|/limiar (desc.), vazão antes
  de pressão e identificador natural. Ranking ponto a ponto: coberturas não se somam entre pontos.

Nada é gravado em banco; a reprodução e o Centro Operacional não são alterados.
"""

from dataclasses import dataclass
import time

from src.services.scenario_service import ScenarioBlocked, capture_origin, max_horizon_h
from src.services.sensor_evaluation import (DETECTION, FLOW, PRESSURE, UNITS, HypothesisPair, Thresholds,
                                            VirtualSensor, candidates, evaluate_sensors, simulate_hypotheses)
from src.simulation.scenario_runner import _natural

VERSION = "secao-sensores-cobertura-v1"
LEAK_LS = 10.0
HORIZON_H = 6
MAX_SEARCH_PIPES = 4
MAX_HYPOTHESES = 8
TOP_POINTS = 10
SEARCH, F07 = "área de busca", "F07"
METHOD = (f"Até {MAX_HYPOTHESES} hipóteses de vazamento de {LEAK_LS:g} L/s, {HORIZON_H} h a partir da amostra "
          f"exibida: trechos da área de busca da avaliação agendada (até {MAX_SEARCH_PIPES}) e depois o ranking F07. "
          "Cada hipótese é comparada com a rede sem evento (F06, detecção). Um ponto detecta a hipótese quando o "
          "maior |Δ| atinge o limiar do instrumento (DEC-030); cobertura = hipóteses detectadas.")
LIMITATIONS = (
    "Ranking ponto a ponto, não otimização combinatória: coberturas não se somam entre pontos.",
    "Hipóteses só de vazamento, em poucos trechos escolhidos por regra declarada; outras causas ficam fora.",
    "Dados sintéticos Net3 e limiar do instrumento assumido, não medido.",
)
UNSUPPORTED = "não aceita vazamento hipotético (controle automático, retenção ou fechado)"

__all__ = ["HORIZON_H", "LEAK_LS", "MAX_HYPOTHESES", "MAX_SEARCH_PIPES", "TOP_POINTS", "compute", "coverage",
           "hypothesis_plan", "reduce_hypothesis"]


@dataclass(frozen=True)
class _Planned:
    pipe_id: str
    source: str
    label: str


def hypothesis_plan(search_pipes, ranked_pipes, leak_supported, *, max_search: int = MAX_SEARCH_PIPES,
                    limit: int = MAX_HYPOTHESES) -> dict:
    """Lista declarada de trechos: área de busca primeiro, depois o ranking F07; sem repetição e no limite."""
    supported = set(leak_supported)
    items, skipped, seen = [], [], set()

    def consider(pipe_id: str, source: str, label: str) -> bool:
        if pipe_id in seen:
            return False
        seen.add(pipe_id)
        if pipe_id not in supported:
            skipped.append({"pipe_id": pipe_id, "source": source, "reason": UNSUPPORTED})
            return False
        items.append(_Planned(pipe_id, source, label))
        return True

    from_search = 0
    for pipe_id in search_pipes or ():
        if len(items) >= limit or from_search >= max_search:
            break
        from_search += consider(pipe_id, SEARCH, "área de busca")
    for position, pipe_id in enumerate(ranked_pipes or (), start=1):
        if len(items) >= limit:
            break
        consider(pipe_id, F07, f"F07 {position}º")
    return {"items": [{"pipe_id": item.pipe_id, "source": item.source, "label": item.label} for item in items],
            "skipped": skipped, "limit": limit, "max_search": max_search}


def reduce_hypothesis(hypotheses: dict, thresholds: Thresholds) -> dict:
    """Resumo compacto de uma hipótese (o resto das séries é descartado): pico, razão e detecção por ponto."""
    sensors = ([VirtualSensor(PRESSURE, ident) for ident in hypotheses["pressure_mca"]]
               + [VirtualSensor(FLOW, ident) for ident in hypotheses["flow_ls"]])
    rows = evaluate_sensors(hypotheses, sensors, thresholds)["rows"]
    return {(row["grandeza"], row["elemento_id"]): {"pico_abs": row["pico_abs"], "razao_limiar": row["razao_limiar"],
                                                     "detecta": not row["sem_ganho"]} for row in rows}


def _rank(point: dict):
    return (-point["cobertura"], -point["razao_max"], point["grandeza"] != FLOW, _natural(point["elemento_id"]))


def coverage(evaluated: list[dict], *, top: int = TOP_POINTS) -> dict:
    """`evaluated`: [{"pipe_id", "points": saída de `reduce_hypothesis`}]. Função pura (sem simulação)."""
    total = len(evaluated)
    keys = sorted({key for item in evaluated for key in item["points"]}, key=lambda k: (k[0], _natural(k[1])))
    points = []
    for grandeza, ident in keys:
        found = [(item["pipe_id"], item["points"][(grandeza, ident)]) for item in evaluated
                 if (grandeza, ident) in item["points"]]
        detected = [pipe for pipe, value in found if value["detecta"]]
        peak = max(found, key=lambda pair: pair[1]["razao_limiar"])
        points.append({"grandeza": grandeza, "elemento_id": ident, "unidade": UNITS[grandeza],
                       "cobertura": len(detected), "hipoteses": total, "detecta_em": detected,
                       "pico_max": peak[1]["pico_abs"], "razao_max": peak[1]["razao_limiar"],
                       "pico_hipotese": peak[0]})
    ranked = sorted(points, key=_rank)
    covering = [point for point in ranked if point["cobertura"] > 0]
    best = [{**point, "posicao": position} for position, point in enumerate(covering[:top], start=1)]
    return {"points": best, "summary": {
        "hypotheses": total, "points_total": len(points), "points_detecting": len(covering),
        "points_all": sum(point["cobertura"] == total for point in covering) if total else 0,
        "best": best[0] if best else None}}


def compute(snapshot: dict, replay_id: str, dataset_id: str, search_pipes, ranked_pipes, *,
            thresholds: Thresholds = Thresholds(), leak_ls: float = LEAK_LS, horizon_h: int = HORIZON_H,
            simulate=simulate_hypotheses, clock=time.perf_counter) -> dict:
    """Simula as hipóteses declaradas a partir da amostra exibida e devolve a cobertura por ponto.

    `simulate` e `clock` são injetáveis (testes); hipótese bloqueada pelo motor fica registrada com motivo.
    """
    sample = (snapshot or {}).get("sample")
    if not sample:
        raise ScenarioBlocked("Sem amostra liberada exibida; cálculo indisponível.")
    started = clock()
    catalog = candidates({"network_sha256": sample["network_sha256"]})
    plan = hypothesis_plan(search_pipes, ranked_pipes, catalog["leak_supported"])
    if not plan["items"]:
        raise ScenarioBlocked("Nenhum trecho aceito para vazamento hipotético entre a área de busca e o ranking F07.")
    evaluated, hypotheses = [], []
    horizon = None
    for item in plan["items"]:
        begun = clock()
        record = {**item, "status": "bloqueada", "reason": None, "detected_points": 0}
        try:
            origin = capture_origin(snapshot, replay_id, dataset_id, item["pipe_id"])
            horizon = min(int(horizon_h), max_horizon_h(origin))
            if horizon < 1:
                raise ScenarioBlocked("Amostra exibida no fim do modelo Net3: não há horizonte para simular.")
            reduced = reduce_hypothesis(simulate(origin, HypothesisPair(DETECTION, float(leak_ls)), horizon), thresholds)
        except ScenarioBlocked as error:
            record["reason"] = str(error)
        else:
            evaluated.append({"pipe_id": item["pipe_id"], "points": reduced})
            record.update(status="avaliada", detected_points=sum(value["detecta"] for value in reduced.values()))
        record["elapsed_s"] = clock() - begun
        hypotheses.append(record)
    result = coverage(evaluated)
    return {
        "version": VERSION, "replay_id": replay_id, "dataset_id": dataset_id,
        "sample_index": sample["sample_index"], "simulated_at": sample["simulated_at"],
        "network_sha256": sample["network_sha256"], "leak_ls": float(leak_ls), "horizon_h": horizon,
        "thresholds": {"pressao_mca": thresholds.pressao_mca, "vazao_ls": thresholds.vazao_ls},
        "plan": plan, "hypotheses": hypotheses, **result,
        "timings": {"total_s": clock() - started, "per_hypothesis_s": [item["elapsed_s"] for item in hypotheses]},
        "method": METHOD, "limitations": list(LIMITATIONS),
    }
