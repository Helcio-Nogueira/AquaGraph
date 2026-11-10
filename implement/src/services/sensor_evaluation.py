"""F06 (T06-01/T06-02): sensores virtuais avaliados sobre duas hipóteses simuladas a partir da origem da Tela 2.

Método (DEC-030, provisória — aguarda ratificação do PO):
- Hipóteses H1 × H2 no mesmo horizonte e passo, executadas pelo serviço F05
  (`run_scenario`: execução pareada WNTR/EPANET 2.2 com as mesmas verificações de
  reprodução e pré-origem). Modalidade "sem_evento_x_vazamento" (objetivo
  detecção): H1 = referência sem evento, H2 = vazamento de Q L/s no trecho de
  origem. Modalidade "vazamento_x_vazamento" (objetivo discriminação): H1 =
  vazamento no trecho de origem, H2 = o mesmo Q em outro trecho escolhido.
- Sensor virtual: junção → pressão (mca); tubulação → vazão (L/s).
  Δ(t) = H2(t) − H1(t) nos instantes do horizonte; pico = max |Δ(t)| e o
  primeiro instante em que ocorre.
- Limiar do instrumento L (assumido, configurável): 0,5 mca e 1,0 L/s, com piso de
  0,2 mca (CA-008: ΔP < 0,2 mca é desprezível) e 0,1 L/s (limiar de efeito da F05);
  abaixo disso a diferença se confunde com o ruído de convergência da execução
  pareada (até 1e-2, DEC-024) e o limiar é recusado.
- sem_ganho = pico < L; ganho = 0 se sem_ganho, senão min(1, pico / (5·L)).
- Prioridade: alta se ganho ≥ 0,6 (pico ≥ 3L); média se ganho ≥ 0,4 (pico ≥ 2L);
  baixa nos demais casos, inclusive sem ganho.
- Sugestões: os 5 pontos individuais de maior pico/L entre todas as junções e
  tubulações, um ponto por vez; sem otimização combinatória (fora do escopo).

Regra heurística declarada, não modelo treinado nem otimização. Sensores e
limiares nunca entram na simulação: as hipóteses são calculadas uma vez sem eles
(`simulate_hypotheses`) e a avaliação (`evaluate_sensors`) é função pura sobre as
séries. Nada é gravado em banco; a Tela 1 e a reprodução não são alteradas.
"""

from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import uuid

from src.domain.models import RecomendacaoSensor
from src.services.scenario_diff import SIGNIFICANT_LS
from src.services.scenario_service import (REFERENCE_DIR, TOLERANCE_FLOW_LS, TOLERANCE_PRESSURE_MCA,
                                           LeakIntervention, ScenarioBlocked, run_scenario)
from src.simulation.scenario_runner import STEP_S, _natural, element_catalog

VERSION = "f06-sensores-virtuais-v1"
PRESSURE, FLOW = "pressão", "vazão"
UNITS = {PRESSURE: "mca", FLOW: "L/s"}
DETECTION, DISCRIMINATION = "sem_evento_x_vazamento", "vazamento_x_vazamento"
OBJECTIVES = {DETECTION: "detecção", DISCRIMINATION: "discriminação"}
# Custo de cada modalidade: execuções pareadas da F05 (cada uma = referência + alternativa desde t=0).
EXECUTION_PLANS = {
    DETECTION: "1 execução pareada (2 simulações EPANET: H1 é a referência, H2 a alternativa)",
    DISCRIMINATION: "2 execuções pareadas (4 simulações EPANET: a referência é calculada nas duas e conferida "
                    "entre si; H1 e H2 são as alternativas)",
}
DEFAULT_PRESSURE_THRESHOLD_MCA = 0.5  # plan.md F06; resolução/ruído assumido, não medido
DEFAULT_FLOW_THRESHOLD_LS = 1.0       # DEC-030; resolução/ruído assumido, não medido
# Pisos (DEC-030): CA-008 trata ΔP < 0,2 mca como desprezível; 0,1 L/s é o limiar de efeito da F05.
# Abaixo deles o Δ se confunde com o ruído de convergência da execução pareada (≤ 1e-2, DEC-024).
MIN_PRESSURE_THRESHOLD_MCA = 0.2
MIN_FLOW_THRESHOLD_LS = SIGNIFICANT_LS
GAIN_SATURATION_MULTIPLE = 5          # ganho = 1 quando o pico atinge 5 × o limiar
HIGH_GAIN, MEDIUM_GAIN = 0.6, 0.4
SUGGESTIONS = 5
GAIN_RULE = ("sem_ganho quando o maior |Δ| entre as hipóteses no horizonte fica abaixo do limiar L do instrumento; "
             f"caso contrário ganho = min(1, |Δ|máx / ({GAIN_SATURATION_MULTIPLE}·L)). Prioridade alta se ganho ≥ "
             f"{HIGH_GAIN:g} (|Δ| ≥ 3L), média se ≥ {MEDIUM_GAIN:g} (|Δ| ≥ 2L), baixa nos demais casos.")
ACOUSTIC_INVENTORY = Path(__file__).resolve().parents[3] / "mocks" / "net3-complementar" / "v1" / "sensores_acusticos.json"

__all__ = ["DETECTION", "DISCRIMINATION", "EXECUTION_PLANS", "FLOW", "MIN_FLOW_THRESHOLD_LS", "MIN_PRESSURE_THRESHOLD_MCA", "PRESSURE",
           "HypothesisPair", "ScenarioBlocked", "Thresholds",
           "VirtualSensor", "candidates", "default_sensors", "evaluate_sensors", "evaluate_virtual_sensor",
           "evaluate_virtual_sensors", "hypothesis_labels", "recommendation_record", "simulate_hypotheses"]


@dataclass(frozen=True)
class VirtualSensor:
    """Ponto de leitura hipotético: não é cadastrado, não tem leitura e não entra no modelo hidráulico."""

    grandeza: str  # "pressão" (junção, mca) | "vazão" (tubulação, L/s)
    elemento_id: str
    virtual: bool = True

    def __post_init__(self):
        if self.grandeza not in UNITS:
            raise ValueError("Sensor virtual mede pressão (nó) ou vazão (trecho).")
        if not isinstance(self.elemento_id, str) or not self.elemento_id:
            raise ValueError("Sensor virtual exige identificador do elemento.")
        if self.virtual is not True:
            raise ValueError("F06 avalia somente sensores virtuais.")


@dataclass(frozen=True)
class Thresholds:
    """Limiar do instrumento (resolução/ruído assumido, não medido), recusado abaixo do piso declarado."""

    pressao_mca: float = DEFAULT_PRESSURE_THRESHOLD_MCA
    vazao_ls: float = DEFAULT_FLOW_THRESHOLD_LS

    def __post_init__(self):
        for value, floor, unit in ((self.pressao_mca, MIN_PRESSURE_THRESHOLD_MCA, "mca"),
                                   (self.vazao_ls, MIN_FLOW_THRESHOLD_LS, "L/s")):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError("Limiar do instrumento deve ser número finito.")
            if value < floor:
                raise ValueError(f"Limiar de {_number(value, 3)} {unit} abaixo do piso de {_number(floor, 1)} {unit}: "
                                 "diferenças menores são desprezíveis (CA-008) ou se confundem com o ruído de "
                                 "convergência da simulação; limiar recusado (DEC-030).")

    def of(self, grandeza: str) -> float:
        return float(self.pressao_mca if grandeza == PRESSURE else self.vazao_ls)


@dataclass(frozen=True)
class HypothesisPair:
    modalidade: str
    vazao_ls: float = 10.0
    outro_trecho_id: str | None = None


def _number(value: float, digits: int = 3) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


@lru_cache(maxsize=4)
def _catalog(inp_sha256: str) -> dict:
    catalog = element_catalog(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json")
    if catalog["network_sha256"] != inp_sha256:
        raise ScenarioBlocked("Modelo Net3 alterado durante a leitura do catálogo.")
    return catalog


def candidates(origin: dict) -> dict:
    """Junções, tubulações e trechos aceitos para vazamento na rede da origem (cópia)."""
    current = hashlib.sha256((REFERENCE_DIR / "Net3.inp").read_bytes()).hexdigest()
    if current != origin["network_sha256"]:
        raise ScenarioBlocked("Modelo Net3 diverge do hash da preparação da origem.")
    return deepcopy(_catalog(current))


def default_sensors(origin: dict, catalog: dict) -> list[VirtualSensor]:
    """Padrão útil: pressão nas pontas do trecho de origem que são junções e vazão no próprio trecho."""
    nodes = [VirtualSensor(PRESSURE, node) for node in origin["pipe_nodes"] if node in catalog["node_context"]]
    pipes = [VirtualSensor(FLOW, origin["pipe_id"])] if origin["pipe_id"] in catalog["pipe_context"] else []
    return nodes + pipes


def hypothesis_labels(origin: dict, pair: HypothesisPair) -> list[str]:
    """Descrição curta de H1 e H2 (mesmo texto na revisão, no resultado e nas justificativas)."""
    pipe, flow = origin["pipe_id"], _number(float(pair.vazao_ls), 1)
    if pair.modalidade == DETECTION:
        return ["sem evento", f"vazamento de {flow} L/s no trecho {pipe}"]
    return [f"vazamento de {flow} L/s no trecho {pipe}",
            f"vazamento de {flow} L/s no trecho {pair.outro_trecho_id or '—'}"]


def _clock(origin: dict, offset_s: int) -> str:
    return (datetime.fromisoformat(origin["simulated_at"]) + timedelta(seconds=offset_s)).strftime("%d/%m %H:%M")


def _series(run: dict, kind: str, source: str, ids: list[str]) -> dict:
    values = run["deltas"][kind]
    missing = [ident for ident in ids if ident not in values]
    if missing:
        raise ScenarioBlocked("Execução sem série para " + ", ".join(missing[:6]) + "; avaliação recusada.")
    return {ident: list(values[ident][source]) for ident in ids}


def _divergence(first: dict, second: dict, times: list[int]) -> list[dict]:
    """Ligações cujo estado (aberta/fechada) difere entre as hipóteses: acionamento de controle mudou."""
    found = []
    for link in sorted(set(first) & set(second), key=_natural):
        steps = [times[i] for i, (a, b) in enumerate(zip(first[link], second[link])) if a != b]
        if steps:
            found.append({"link_id": link, "times_s": steps})
    return found


def simulate_hypotheses(origin: dict, pair: HypothesisPair, horizon_h: int) -> dict:
    """Executa as duas hipóteses sem qualquer sensor; o resultado não depende da lista de sensores."""
    origin = deepcopy(origin)
    catalog = candidates(origin)
    pipe = origin["pipe_id"]
    flow = pair.vazao_ls
    labels = hypothesis_labels(origin, pair)
    if pair.modalidade == DETECTION:
        if pair.outro_trecho_id is not None:
            raise ScenarioBlocked("Modalidade sem evento × vazamento não usa outro trecho.")
        run = run_scenario(origin, LeakIntervention(pipe, flow), horizon_h)
        runs, sources = [run], [(run, "ref"), (run, "alt")]
        hypotheses = [
            {"id": run["base_id"], "label": "H1 · " + labels[0], "short": labels[0],
             "description": f"Referência reconstituída sem intervenção a partir da origem {origin['origin_id']}."},
            {"id": run["scenario_id"], "label": "H2 · " + labels[1], "short": labels[1],
             "description": run["intervention"]["precedence"]},
        ]
        status = (run["status"]["ref"], run["status"]["alt"])
        event_pipes = [pipe]
    elif pair.modalidade == DISCRIMINATION:
        other = pair.outro_trecho_id
        if not other or other == pipe:
            raise ScenarioBlocked("Escolha outro trecho, diferente do trecho de origem, para a hipótese H2.")
        if other not in catalog["leak_supported"]:
            raise ScenarioBlocked(f"Trecho {other} não aceita vazamento hipotético (inexistente, operado por "
                                  "controle automático, com retenção ou fechado).")
        first = run_scenario(origin, LeakIntervention(pipe, flow), horizon_h)
        second = run_scenario(origin, LeakIntervention(other, flow), horizon_h)
        for kind, tolerance in (("pressure", TOLERANCE_PRESSURE_MCA), ("flow", TOLERANCE_FLOW_LS)):
            gap = max((abs(a - b) for ident, item in first["deltas"][kind].items() if ident in second["deltas"][kind]
                       for a, b in zip(item["ref"], second["deltas"][kind][ident]["ref"])), default=0.0)
            if gap > tolerance:
                raise ScenarioBlocked("Referências das duas execuções divergem; avaliação recusada.")
        runs, sources = [first, second], [(first, "alt"), (second, "alt")]
        hypotheses = [{"id": first["scenario_id"], "label": "H1 · " + labels[0], "short": labels[0],
                       "description": first["intervention"]["precedence"]},
                      {"id": second["scenario_id"], "label": "H2 · " + labels[1], "short": labels[1],
                       "description": second["intervention"]["precedence"]}]
        status = (first["status"]["alt"], second["status"]["alt"])
        event_pipes = [pipe, other]
    else:
        raise ScenarioBlocked("Modalidade de hipóteses não suportada.")
    times = list(runs[0]["deltas"]["times_s"])
    junctions, pipes = catalog["junctions"], list(catalog["pipes"])
    pressure = [_series(run, "pressure", source, junctions) for run, source in sources]
    flows = [_series(run, "flow", source, pipes) for run, source in sources]
    verification = [run["verification"] for run in runs]
    exclusive = sorted({ident for run in runs for ident in run["deltas"]["only_alternative"]["nodes"]
                        + run["deltas"]["only_alternative"]["links"]}, key=_natural)
    limitations = []
    for run in runs:
        limitations.extend(item for item in run["limitations"] if item not in limitations)
    return {
        "hypotheses_id": "hipoteses-" + uuid.uuid4().hex[:12], "version": VERSION,
        "created_at": datetime.now(timezone.utc).isoformat(), "engine": runs[0]["engine"],
        "wntr_version": runs[0]["wntr_version"], "network_sha256": runs[0]["network_sha256"],
        "origin": origin, "horizon_h": int(horizon_h), "step_s": STEP_S,
        "modality": pair.modalidade, "objective": OBJECTIVES[pair.modalidade], "leak_ls": float(flow),
        "event_pipes": event_pipes, "hypotheses": hypotheses, "times_s": times,
        "pressure_mca": {ident: [pressure[0][ident], pressure[1][ident]] for ident in junctions},
        "flow_ls": {ident: [flows[0][ident], flows[1][ident]] for ident in pipes},
        "control_divergence": _divergence(status[0], status[1], times),
        "verification_summary": {
            "executions": len(runs), "simulations": 2 * len(runs), "plan": EXECUTION_PLANS[pair.modalidade],
            "reproduction_pressure_mca": max(v["reproduction"]["max_pressure_mca"] for v in verification),
            "reproduction_flow_ls": max(v["reproduction"]["max_flow_ls"] for v in verification),
            "pre_origin_pressure_mca": max(v["pre_origin"]["pressure_mca"] for v in verification),
            "pre_origin_flow_ls": max(v["pre_origin"]["flow_ls"] for v in verification),
            "pre_origin_steps": verification[0]["pre_origin"]["steps"],
        },
        "executions": [{"execution_id": run["execution_id"], "scenario_id": run["scenario_id"], "base_id": run["base_id"],
                        "version": run["version"], "intervention": run["intervention"],
                        "verification": run["verification"], "state_at_origin": run["state_at_origin"],
                        "warnings": run["warnings"]} for run in runs],
        "excluded": {"exclusive_to_one_hypothesis": exclusive, **catalog["not_candidates"]},
        "context": {"nodes": catalog["node_context"], "pipes": catalog["pipe_context"]},
        "limitations": limitations,
    }


def _assess(hypotheses: dict, sensor: VirtualSensor, thresholds: Thresholds) -> dict:
    is_pressure = sensor.grandeza == PRESSURE
    table = hypotheses["pressure_mca" if is_pressure else "flow_ls"]
    if sensor.elemento_id not in table:
        kind = "junção" if is_pressure else "tubulação"
        raise ValueError(f"{sensor.elemento_id} não é {kind} avaliável nesta rede.")
    first, second = table[sensor.elemento_id]
    times, origin = hypotheses["times_s"], hypotheses["origin"]
    deltas = [b - a for a, b in zip(first, second)]
    index = max(range(len(deltas)), key=lambda i: (abs(deltas[i]), -i))
    peak, limit, unit = abs(deltas[index]), thresholds.of(sensor.grandeza), UNITS[sensor.grandeza]
    ratio = peak / limit
    no_gain = peak < limit
    gain = 0.0 if no_gain else min(1.0, ratio / GAIN_SATURATION_MULTIPLE)
    priority = "alta" if gain >= HIGH_GAIN else "media" if gain >= MEDIUM_GAIN else "baixa"
    offset = times[index] - times[0]
    moment = f"{_clock(origin, offset)}, +{offset // STEP_S} h após a origem"
    element = ("nó " if is_pressure else "trecho ") + sensor.elemento_id
    context = hypotheses["context"]["nodes" if is_pressure else "pipes"].get(sensor.elemento_id, [])
    h1, h2 = (f"H{n} ({item['short']})" for n, item in enumerate(hypotheses["hypotheses"], start=1))
    if no_gain:
        text = (f"A instalação de sensor {'neste nó' if is_pressure else 'neste trecho'} não melhora a discriminação "
                f"entre as hipóteses investigadas. Sensor de {sensor.grandeza} no {element}: a maior diferença prevista "
                f"entre {h1} e {h2} no horizonte de {hypotheses['horizon_h']} h é {_number(peak)} {unit} "
                f"(às {moment}), abaixo do limiar assumido do instrumento de {_number(limit, 2)} {unit}. Um instrumento "
                "com essa resolução não distinguiria as hipóteses; a cobertura espacial adicional não melhora a "
                "investigação. ")
        text += ("Contexto hidráulico do ponto (topologia do modelo): " + "; ".join(context) + "." if context else
                 "Nenhum isolamento topológico identificado junto ao ponto (reservatório, tanque, bomba, válvula ou "
                 "ramal); a diferença prevista é pequena neste horizonte e com esta vazão.")
    else:
        text = (f"Sensor de {sensor.grandeza} no {element}: a maior diferença prevista entre {h1} e {h2} é "
                f"{_number(peak)} {unit} (Δ = H2 − H1 = {'+' if deltas[index] > 0 else '−'}{_number(peak)} {unit}, às {moment}), "
                f"{_number(ratio, 1)} × o limiar assumido de {_number(limit, 2)} {unit}. Um instrumento com essa "
                f"resolução distinguiria as hipóteses neste ponto; ganho {_number(gain, 2)} pela regra declarada "
                "(DEC-030). Indicação sobre modelo sintético Net3, não comprovação de campo.")
        if context:
            text += " Contexto hidráulico do ponto (topologia do modelo): " + "; ".join(context) + "."
    return {"grandeza": sensor.grandeza, "elemento_tipo": "nó" if is_pressure else "trecho",
            "elemento_id": sensor.elemento_id, "unidade": unit, "pico_abs": peak, "delta_no_pico": deltas[index],
            "instante_s": times[index], "offset_h": offset // STEP_S, "instante": _clock(origin, offset),
            "h1_no_pico": first[index], "h2_no_pico": second[index], "limiar": limit, "razao_limiar": ratio,
            "ganho": gain, "sem_ganho": no_gain, "prioridade": priority, "contexto": list(context),
            "justificativa": text}


def _recommendation(hypotheses: dict, row: dict, thresholds: Thresholds) -> RecomendacaoSensor:
    key = f"{hypotheses['hypotheses_id']}|{row['grandeza']}|{row['elemento_id']}|{thresholds.of(row['grandeza'])!r}"
    is_pressure = row["grandeza"] == PRESSURE
    return RecomendacaoSensor(
        id="REC-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12], tipo_recomendacao="instalacao",
        grandeza=row["grandeza"], justificativa=row["justificativa"],
        cenarios_avaliados=[item["id"] for item in hypotheses["hypotheses"]], prioridade=row["prioridade"],
        criado_em=datetime.now(timezone.utc),
        localizacao_sugerida_no_id=row["elemento_id"] if is_pressure else None,
        localizacao_sugerida_trecho_id=None if is_pressure else row["elemento_id"],
        ganho_observabilidade=row["ganho"], sem_ganho=row["sem_ganho"])


def _rank(row: dict):
    return (-row["razao_limiar"], row["grandeza"] != FLOW, _natural(row["elemento_id"]))


def _acoustic_inventory() -> list[dict] | None:
    try:
        records = json.loads(ACOUSTIC_INVENTORY.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return records if isinstance(records, list) else None


def transparency(hypotheses: dict, thresholds: Thresholds) -> dict:
    """T06-04: método, limitações e ausências exibidos ao lado do resultado."""
    inventory = _acoustic_inventory()
    if inventory is None:
        inventory_text = ("Inventário mock complementar indisponível; nenhum sensor físico foi considerado na "
                          "avaliação.")
    else:
        states = sorted({str(item.get("status_comunicacao")) for item in inventory})
        inventory_text = (f"Sem instrumentação física de pressão ou vazão: a Net3 não tem sensores cadastrados e o mock "
                          f"complementar (net3-complementar/v1) só traz {len(inventory)} sensores acústicos de "
                          f"inventário com status {', '.join(states)}, sem coordenadas nem leituras, fora deste cálculo. "
                          "O ganho de cada ponto é absoluto, não incremental sobre sensores existentes.")
    limitations = [
        "Acústica não é simulada pelo EPANET e fica fora do cálculo; sensores acústicos não são avaliados.",
        f"Limiar do instrumento assumido ({_number(thresholds.pressao_mca, 2)} mca para pressão, "
        f"{_number(thresholds.vazao_ls, 2)} L/s para vazão; piso {_number(MIN_PRESSURE_THRESHOLD_MCA, 1)} mca / "
        f"{_number(MIN_FLOW_THRESHOLD_LS, 1)} L/s): resolução/ruído típico declarado, não medido nem calibrado em "
        "campo; deriva, falhas de comunicação e erro de instalação não modelados.",
        "Modelo demand-driven: o vazamento é demanda fixa no ponto médio do trecho, sem dependência de pressão; "
        "consumos seguem os padrões do Net3.",
        "Sugestões avaliam um ponto por vez, sem otimização combinatória: ganhos não se somam e pontos redundantes "
        "(no mesmo caminho de vazão) podem aparecer juntos.",
        "Seleção e avaliação usam as mesmas duas hipóteses; não há avaliação em cenários independentes (CA-016 "
        "pendente) nem outras causas (consumo anômalo, manobras, ruptura).",
        f"Diferenças lidas no passo do modelo ({hypotheses['step_s'] // 3600} h); transientes entre passos não "
        "são representados.",
        "Vazão no trecho do vazamento é lida na metade ligada ao nó inicial do INP (ID original) do trecho "
        "dividido; o sentido do escoamento pode ser o inverso do traçado do INP.",
        "Dados sintéticos Net3: a avaliação compara hipóteses simuladas, não telemetria real; não é validação "
        "operacional.",
    ]
    divergence, warning = hypotheses["control_divergence"], None
    if divergence:
        names = ", ".join(item["link_id"] for item in divergence[:6])
        warning = (f"Controles automáticos mudaram de estado entre as hipóteses (ligações {names}): parte das "
                   "diferenças vem do acionamento antecipado ou adiado desses controles, sensível ao nível de tanque "
                   "que os dispara, e não só do evento hipotético.")
        limitations.insert(0, warning)
    excluded = hypotheses["excluded"]
    absences = [
        inventory_text,
        "Ausentes no cálculo: leituras reais, ruído medido dos instrumentos, custo e viabilidade de instalação.",
        "Fora dos candidatos: nível de tanques (" + ", ".join(excluded["tanks"]) + "), reservatórios ("
        + ", ".join(excluded["reservoirs"]) + "), bombas (" + ", ".join(excluded["pumps"] or ["nenhuma"])
        + ") e válvulas (" + ", ".join(excluded["valves"] or ["nenhuma"]) + ").",
    ]
    if excluded["exclusive_to_one_hypothesis"]:
        absences.append("Elementos criados só numa hipótese (ponto do vazamento e metade ligada ao nó final do "
                        "INP) não são candidatos: " + ", ".join(excluded["exclusive_to_one_hypothesis"]) + ".")
    return {"method": [GAIN_RULE, f"Objetivo: {hypotheses['objective']}; modalidade {hypotheses['modality']}; "
                                  f"horizonte {hypotheses['horizon_h']} h; vazamento {_number(hypotheses['leak_ls'], 1)} L/s."],
            "limitations": limitations + [item for item in hypotheses["limitations"] if item not in limitations],
            "absences": absences, "control_warning": warning}


def evaluate_sensors(hypotheses: dict, sensors: list[VirtualSensor], thresholds: Thresholds = Thresholds()) -> dict:
    """Função pura sobre as séries das hipóteses: não executa simulação nem altera `hypotheses`."""
    unique = list(dict.fromkeys(sensors))
    for sensor in unique:
        if not isinstance(sensor, VirtualSensor):
            raise TypeError("Use VirtualSensor para descrever sensores virtuais.")
    rows = [_assess(hypotheses, sensor, thresholds) for sensor in unique]
    recommendations = [_recommendation(hypotheses, row, thresholds) for row in rows]
    for row, recommendation in zip(rows, recommendations):
        row["recomendacao_id"] = recommendation.id
    network = [_assess(hypotheses, VirtualSensor(PRESSURE, ident), thresholds) for ident in hypotheses["pressure_mca"]]
    network += [_assess(hypotheses, VirtualSensor(FLOW, ident), thresholds) for ident in hypotheses["flow_ls"]]
    ranked = sorted(network, key=_rank)
    selected = {(row["grandeza"], row["elemento_id"]) for row in rows}
    suggestions = [{**row, "posicao": rank, "ja_selecionado": (row["grandeza"], row["elemento_id"]) in selected}
                   for rank, row in enumerate(ranked[:SUGGESTIONS], start=1)]
    with_gain = sorted((row for row in rows if not row["sem_ganho"]), key=_rank)
    return {
        "evaluation_id": "avaliacao-" + uuid.uuid4().hex[:12], "hypotheses_id": hypotheses["hypotheses_id"],
        "version": VERSION, "thresholds": {"pressao_mca": thresholds.pressao_mca, "vazao_ls": thresholds.vazao_ls},
        "gain_rule": GAIN_RULE, "rows": rows, "recommendations": recommendations, "suggestions": suggestions,
        "summary": {"sensors": len(rows), "pressure": sum(row["grandeza"] == PRESSURE for row in rows),
                    "flow": sum(row["grandeza"] == FLOW for row in rows),
                    "sem_ganho": sum(row["sem_ganho"] for row in rows), "best": with_gain[0] if with_gain else None,
                    "network_points": len(network), "network_points_with_gain": sum(not row["sem_ganho"] for row in network)},
        "transparency": transparency(hypotheses, thresholds),
    }


def evaluate_virtual_sensor(hypotheses: dict, elemento_id: str, grandeza: str,
                            thresholds: Thresholds = Thresholds()) -> RecomendacaoSensor:
    """Contrato §5.2B: um ponto, uma grandeza → `RecomendacaoSensor` com `sem_ganho` e justificativa.

    Avalia só o ponto pedido (o ranking da rede e a transparência ficam em `evaluate_sensors`)."""
    row = _assess(hypotheses, VirtualSensor(grandeza, elemento_id), thresholds)
    return _recommendation(hypotheses, row, thresholds)


def evaluate_virtual_sensors(origin: dict, pair: HypothesisPair, horizon_h: int, sensors: list[VirtualSensor],
                             thresholds: Thresholds = Thresholds()) -> dict:
    hypotheses = simulate_hypotheses(origin, pair, horizon_h)
    return {"hypotheses": hypotheses, "evaluation": evaluate_sensors(hypotheses, sensors, thresholds)}


def recommendation_record(recommendation: RecomendacaoSensor) -> dict:
    """Forma JSON do contrato 2.12 (datas ISO 8601)."""
    record = asdict(recommendation)
    record["criado_em"] = recommendation.criado_em.isoformat()
    return record
