"""Seção 2 · Onde instalar sensores (DEC-031) — apenas apresentação.

Hipóteses, cobertura, ordem e limitações vêm de `src/services/sensor_placement.py`; a hidráulica é a da
F05/F06. O cálculo roda só ao clicar em "Calcular" e o resultado fica na sessão, por amostra exibida.
Nada é gravado em banco; o Centro Operacional não é alterado.
"""
import streamlit as st

from src.services import sensor_placement
from src.services.priority_service import prioritize
from src.services.scenario_service import ScenarioBlocked
from src.services.sensor_evaluation import PRESSURE, candidates
from src.ui import section_context, theme
from src.ui.schematic_map import siting_map_figure

RESULT_KEY = "_aq_siting"  # {"key": (reprodução, dataset, amostra, hash), "result" | "error"}; só o último
HELP_METHOD = sensor_placement.METHOD
HELP_TABLE = "Detecta = hipóteses em que o ponto veria o vazamento. Maior |Δ| = maior diferença prevista."


def _inputs(context: dict) -> tuple[list[str], list[str]]:
    """Área de busca da avaliação agendada exibida e ranking F07 do snapshot exibido (serviços existentes)."""
    current = (context["overview"] or {}).get("current")
    point = ((current or {}).get("payload") or {}).get("pressure_point") or {}
    ranked = [item.trecho_id for item in prioritize(context["snapshot"], context["layout"], context["dataset"])]
    return list(point.get("candidate_pipes") or []), ranked


def _point_label(point: dict) -> str:
    return ("Pressão · nó " if point["grandeza"] == PRESSURE else "Vazão · trecho ") + point["elemento_id"]


def _short(point: dict) -> str:
    return ("Nó " if point["grandeza"] == PRESSURE else "Trecho ") + point["elemento_id"]


def _calculate(context: dict, key: tuple, search: list[str], ranked: list[str]):
    try:
        with st.spinner("Simulando as hipóteses (WNTR/EPANET)…"):
            result = sensor_placement.compute(context["snapshot"], context["replay"], context["dataset"], search, ranked)
    except ScenarioBlocked as error:
        st.session_state[RESULT_KEY] = {"key": key, "error": str(error)}
    else:
        st.session_state[RESULT_KEY] = {"key": key, "result": result}


def _header(context: dict):
    pills = [("", f"Amostra exibida · {context['sample']['sample_index']}"),
             ("synthetic", "Dados sintéticos Net3 — não é telemetria real")]
    st.markdown(theme.header("AquaGraph · Onde instalar sensores",
                             "Cobertura de pontos de medição sobre hipóteses de vazamento · Rede Net3", pills),
                unsafe_allow_html=True)


def _summary(result: dict):
    summary = result["summary"]
    evaluated = summary["hypotheses"]
    best = summary["best"]
    with st.container(key="aq-kpis-siting"):
        columns = st.columns(3, gap="small")
        columns[0].metric("Hipóteses avaliadas", f"{evaluated} de {len(result['hypotheses'])}",
                          help="Vazamentos simulados com sucesso, de todos os planejados.")
        columns[1].metric("Pontos que detectam ao menos uma", f"{summary['points_detecting']} de {summary['points_total']}",
                          help="Junções (pressão) e tubulações (vazão) com |Δ| ≥ limiar em pelo menos uma hipótese.")
        columns[2].metric("Melhor ponto", _short(best) if best else "nenhum",
                          help=(f"{_point_label(best)}: detecta {best['cobertura']} de {evaluated} hipóteses." if best else
                                "Nenhum ponto atinge o limiar nestas hipóteses."))


def _hypotheses_chips(result: dict) -> str:
    """Uma pílula por hipótese (trecho e origem); motivo do bloqueio e tempo ficam no title."""
    items = []
    for item, elapsed in zip(result["hypotheses"], result["timings"]["per_hypothesis_s"]):
        ok = item["status"] == "avaliada"
        detail = (f"Vazamento de {theme.number(result['leak_ls'], 0)} L/s · simulado em {theme.number(elapsed, 1)} s"
                  if ok else "Bloqueada: " + str(item["reason"]))
        items.append(("✓" if ok else "!", f"Trecho {item['pipe_id']} · {item['label']}", "ok" if ok else "out", detail))
    return theme.chips(items)


def _result(context: dict, result: dict):
    _summary(result)
    evaluated = result["summary"]["hypotheses"]
    points = [{**point, "hover": f"{point['posicao']}º · {_point_label(point)} · detecta {point['cobertura']} de "
                                 f"{evaluated} · maior |Δ| {theme.number(point['pico_max'])} {point['unidade']}"}
              for point in result["points"]]
    hypothesis_pipes = [item["pipe_id"] for item in result["hypotheses"] if item["status"] == "avaliada"]
    map_column, side_column = st.columns([1.35, 1], gap="medium")
    with map_column:
        st.markdown(theme.section("Mapa dos melhores pontos", f"os {len(points)} primeiros · Net3 esquemático"),
                    unsafe_allow_html=True)
        st.plotly_chart(siting_map_figure(context["layout"], context["nodes"], points, hypothesis_pipes),
                        width="stretch", key="siting-map", config={"displayModeBar": False})
        st.markdown(theme.legend([(theme.SUGGESTION, "Melhores pontos (número = posição)", "dot"),
                                  (theme.SELECTED, "Trechos das hipóteses", "line")]), unsafe_allow_html=True)
    with side_column:
        st.markdown(theme.section("Melhores pontos", "ordem por cobertura"), unsafe_allow_html=True)
        st.caption("Pontos que mais hipóteses detectam.", help=HELP_TABLE)
        theme.table([{"Nº": point["posicao"], "Ponto": point["elemento_id"],
                      "Grandeza": "pressão (nó)" if point["grandeza"] == PRESSURE else "vazão (trecho)",
                      "Detecta": f"{point['cobertura']} de {evaluated}",
                      "Maior |Δ|": f"{theme.number(point['pico_max'])} {point['unidade']}"} for point in points])
        st.markdown(theme.section("Hipóteses simuladas", f"{theme.number(result['timings']['total_s'], 1)} s no total"),
                    unsafe_allow_html=True)
        st.markdown(_hypotheses_chips(result), unsafe_allow_html=True)
    thresholds = result["thresholds"]
    st.caption("Limitações: " + " ".join(result["limitations"]) +
               f" Limiar {theme.number(thresholds['pressao_mca'], 1)} mca / {theme.number(thresholds['vazao_ls'], 1)} L/s.",
               help=result["method"])


def render():
    st.set_page_config(page_title="AquaGraph | Onde instalar sensores", layout="wide")
    try:
        context = section_context.load()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração.")
        return
    if not context["ok"]:
        st.markdown(theme.header("AquaGraph · Onde instalar sensores", "Rede Net3",
                                 [("synthetic", "Dados sintéticos Net3")]), unsafe_allow_html=True)
        st.info(context["reason"])
        return
    _header(context)
    sample = context["sample"]
    search, ranked = _inputs(context)
    try:
        plan = sensor_placement.hypothesis_plan(search, ranked,
                                                candidates({"network_sha256": sample["network_sha256"]})["leak_supported"])
    except ScenarioBlocked as error:
        st.warning(str(error))
        return
    planned = ", ".join(f"{item['pipe_id']} ({item['label']})" for item in plan["items"])
    with st.container(horizontal=True, vertical_alignment="center", gap="medium", key="aq-siting-head"):
        st.caption(f"{section_context.caption(context)} · {len(plan['items'])} hipóteses de vazamento de "
                   f"{theme.number(sensor_placement.LEAK_LS, 0)} L/s em {sensor_placement.HORIZON_H} h.",
                   help=HELP_METHOD + " Trechos: " + (planned or "nenhum") + ".", width="stretch")
        clicked = st.button("Calcular", key="siting-calculate", type="primary", icon=":material/play_arrow:",
                            width="content", disabled=not plan["items"],
                            help="Simula agora as hipóteses listadas (alguns segundos).")
    key = (context["replay"], context["dataset"], sample["sample_index"], sample["network_sha256"])
    if clicked:
        _calculate(context, key, search, ranked)
    stored = st.session_state.get(RESULT_KEY)
    if not stored or stored["key"] != key:
        st.info("Clique em Calcular para simular as hipóteses a partir da amostra exibida.")
        return
    if "error" in stored:
        st.error("Cálculo recusado: " + stored["error"])
        return
    _result(context, stored["result"])
