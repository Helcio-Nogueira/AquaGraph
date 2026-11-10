"""Tela 2 — Simulação e Testes de Rede (F05, T05-08 a T05-11; F06 T06-03): apenas apresentação.

Cálculos hidráulicos e deltas ficam em src/services/scenario_service.py; a
avaliação de sensores virtuais (terceiro tipo de intervenção) fica em
src/services/sensor_evaluation.py e é desenhada por src/ui/sensor_planner.py.
Esta tela não consulta o banco, não altera o snapshot da Tela 1 e não avança o relógio.
"""
from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st

from src.services.scenario_diff import rows_at, summary_at
from src.services.scenario_service import (LeakIntervention, PumpIntervention, ScenarioBlocked, capture_origin,
                                           max_horizon_h, pumps, run_scenario)
from src.ui import help_texts, sensor_planner, theme
from src.ui.schematic_map import delta_map_figure, delta_scale_bound

HORIZONS = [0, 1, 3, 6, 12, 24]
KINDS = ["Manobra de bomba", "Vazamento hipotético no trecho", sensor_planner.KIND]


def open_scenario():
    """Callback de “Simular intervenção a partir deste instante”: fixa a origem da Tela 1."""
    replay, dataset = st.session_state.get("monitoring_context", (None, None))
    try:
        origin = capture_origin(st.session_state.get("monitoring_snapshot"), replay, dataset,
                                st.session_state.get("selected_pipe"))
    except ScenarioBlocked as error:
        st.session_state["scenario_origin"] = None
        st.session_state["scenario_pending_reason"] = str(error)
    else:
        st.session_state["scenario_origin"] = origin
        st.session_state["scenario_pending_reason"] = None
    st.session_state["scenario_result"] = None
    st.session_state["scenario_error"] = None
    sensor_planner.clear()
    st.session_state["screen"] = "simulacao"


def back_to_monitoring():
    st.session_state["screen"] = "monitoramento"


def clear_result():
    st.session_state["scenario_result"] = None
    st.session_state["scenario_error"] = None
    sensor_planner.clear()  # tipo/horizonte mudaram: hipóteses de sensores voltam a pendente


def clock(origin: dict, offset_s: int) -> str:
    moment = datetime.fromisoformat(origin["simulated_at"]) + timedelta(seconds=offset_s)
    return moment.strftime("%d/%m %H:%M")


def intervention_from_state(origin: dict):
    if st.session_state.get("scenario_kind") == "Vazamento hipotético no trecho":
        return LeakIntervention(origin["pipe_id"], float(st.session_state.get("scenario_leak_ls", 10.0)))
    return PumpIntervention(st.session_state.get("scenario_pump", "10"), st.session_state.get("scenario_pump_status", "desligada"))


def execute(origin: dict):
    st.session_state["scenario_error"] = None
    try:
        st.session_state["scenario_result"] = run_scenario(origin, intervention_from_state(origin),
                                                           int(st.session_state.get("scenario_horizon", 6)))
    except ScenarioBlocked as error:
        st.session_state["scenario_result"] = None
        st.session_state["scenario_error"] = str(error)


def render_origin(origin: dict):
    st.markdown(theme.section("Origem fixada", "snapshot liberado na Tela 1 · cópia imutável"), unsafe_allow_html=True)
    with st.container(key="aq-kpis-origin"):  # 2 colunas no celular (CSS do tema)
        columns = st.columns(4, gap="small")
        columns[0].metric("Trecho de origem", origin["pipe_id"], help=help_texts.ORIGIN_METRICS["pipe"])
        columns[1].metric("Amostra de origem", origin["sample_index"], help=help_texts.ORIGIN_METRICS["sample"])
        columns[2].metric("Instante de origem", clock(origin, 0), help=help_texts.ORIGIN_METRICS["instant"])
        columns[3].metric("Vazão no trecho na origem", theme.number(origin["flow_ls"][origin["pipe_id"]]) + " L/s",
                          help=help_texts.ORIGIN_METRICS["flow"])
    st.caption(f"Reprodução {origin['replay_id']} · preparação {origin['preparation_id']} · rede {origin['network_sha256'][:12]}… · capturada em "
               f"{theme.instant(origin['captured_at'], seconds=True)} · origem {origin['origin_id']}. O monitoramento pode "
               "avançar sem alterar esta origem.")
    st.caption(help_texts.ORIGIN)


def render_form(origin: dict, catalog: list[dict]):
    st.markdown(theme.section("Intervenção hipotética", "revisada antes do cálculo"), unsafe_allow_html=True)
    left, right = st.columns([1.2, 1], gap="medium")
    with left:
        kind = st.radio("Tipo de intervenção", KINDS, key="scenario_kind", horizontal=True, on_change=clear_result,
                        help=help_texts.KIND)
        sensor_catalog = None
        if kind == sensor_planner.KIND:
            sensor_catalog = sensor_planner.render_controls(origin)
        elif kind == "Manobra de bomba":
            ids = [item["pump_id"] for item in catalog]
            st.session_state.setdefault("scenario_pump", "10" if "10" in ids else ids[0])
            pump_id = st.selectbox("Bomba", ids, key="scenario_pump", on_change=clear_result, help=help_texts.PUMP,
                                   format_func=lambda ident: f"Bomba {ident}" + ("" if next(i for i in catalog if i["pump_id"] == ident)["supported"] else " · não suportada"))
            pump = next(item for item in catalog if item["pump_id"] == pump_id)
            current = pump["status_at_origin"]
            default = "desligada" if current == "ligada" else "ligada"
            # Padrão = estado oposto ao da origem; refeito ao trocar bomba/origem ou quando o widget foi descartado.
            marker = (origin["origin_id"], pump_id)
            if st.session_state.get("scenario_pump_for") != marker or "scenario_pump_status" not in st.session_state:
                st.session_state["scenario_pump_status"] = default
                st.session_state["scenario_pump_for"] = marker
            st.radio("Estado a partir da origem", ["ligada", "desligada"], key="scenario_pump_status",
                     horizontal=True, on_change=clear_result, help=help_texts.PUMP_STATUS)
            st.caption(f"Estado na origem (amostra liberada): {current or 'desconhecido'} · {pump['controls']} controle(s) automático(s).")
            if not pump["supported"]:
                st.warning(pump["reason"])
        else:
            st.number_input("Vazão do vazamento hipotético (L/s)", min_value=1.0, max_value=100.0, value=10.0, step=1.0,
                            key="scenario_leak_ls", on_change=clear_result, help=help_texts.leak())
            st.caption(f"Demanda pontual adicional no ponto médio do trecho {origin['pipe_id']}, ativa a partir da origem. "
                       "Trechos com controle automático, válvula de retenção ou fechados são recusados.")
        limit = max_horizon_h(origin)
        horizons = [h for h in HORIZONS if h <= limit] or [0]
        if st.session_state.get("scenario_horizon") not in horizons:
            st.session_state["scenario_horizon"] = 6 if 6 in horizons else horizons[-1]
        st.select_slider("Horizonte comparado (h)", horizons, key="scenario_horizon", on_change=clear_result,
                         help=help_texts.horizon(limit))
        st.caption(help_texts.HORIZON_CAPTION)
    with right:
        if kind == sensor_planner.KIND:
            sensor_planner.render_review(origin, sensor_catalog)
            return
        intervention = intervention_from_state(origin)
        if isinstance(intervention, PumpIntervention):
            text = (f"Bomba {intervention.pump_id} → {intervention.status} a partir de {clock(origin, 0)}; "
                    "a intervenção prevalece sobre os controles por horário posteriores desta bomba; controles "
                    "anteriores preservados.")
        else:
            text = (f"Vazamento de {theme.number(intervention.flow_ls, 1)} L/s no ponto médio do trecho "
                    f"{intervention.pipe_id} a partir de {clock(origin, 0)}.")
        horizon = int(st.session_state.get("scenario_horizon", 6))
        st.markdown(theme.alert("Revisão da hipótese", text + f" Horizonte: {horizon} h ({clock(origin, 0)} → "
                                f"{clock(origin, horizon * 3600)}), passo 1 h, execução pareada desde t=0 em "
                                "WNTR/EPANET 2.2.", "Cenário hipotético", neutral=True), unsafe_allow_html=True)
        st.caption(help_texts.REVIEW)
        st.button("Executar simulação", key="run-scenario", type="primary", on_click=execute, args=(origin,),
                  width="stretch")


def render_pending():
    st.markdown(theme.alert("Resultado Pendente de Execução",
                            "Cenário alternativo criado e ainda não simulado. Nenhum valor numérico é exibido até a "
                            "execução — sem zeros fictícios (CA-006).", "Pendente", neutral=True), unsafe_allow_html=True)


def render_result(result: dict, layout: dict, nodes: dict):
    origin, deltas = result["origin"], result["deltas"]
    verification = result["verification"]
    st.markdown(theme.section("Resultado comparado", f"execução {result['execution_id']} · {result['engine']}"),
                unsafe_allow_html=True)
    times = deltas["times_s"]
    step = 0
    if len(times) > 1:
        step = st.select_slider("Instante comparado", list(range(len(times))), value=0, key="scenario_step",
                                help=help_texts.STEP,
                                format_func=lambda i: f"{clock(origin, times[i] - times[0])} (+{(times[i] - times[0]) // 3600} h)")
    summary = summary_at(deltas, step)
    pipe = origin["pipe_id"]
    flow = deltas["flow"].get(pipe)
    sensor_planner.render_checks([
        ("✓", "Reprodução verificada", "ok",
         f"Referência reconstituída: máx. |ΔP| {theme.number(verification['reproduction']['max_pressure_mca'], 4)} mca · "
         f"máx. |ΔQ| {theme.number(verification['reproduction']['max_flow_ls'], 4)} L/s (tolerância 0,001)."),
        ("✓", "Pré-origem idêntica", "ok",
         f"{verification['pre_origin']['steps']} passo(s) antes da origem; máx. |ΔP| "
         f"{theme.number(verification['pre_origin']['pressure_mca'], 4)} mca · |ΔQ| "
         f"{theme.number(verification['pre_origin']['flow_ls'], 4)} L/s (tolerância 0,01)."),
        ("i", "Tela 1 preservada", "out", "Resultado só na sessão da Tela 2; reprodução, cursor e amostras inalterados."),
    ])
    st.caption(help_texts.verification())
    reference, alternative = st.columns(2, gap="medium")
    endpoints = origin["pipe_nodes"]
    def tiles(source: str):
        items = [("Vazão trecho " + pipe, theme.number(flow[source][step]) if flow else "—", "L/s", "")]
        for node in endpoints:
            values = deltas["pressure"].get(node)
            items.append(("Pressão nó " + node, theme.number(values[source][step]) if values else "—", "mca", ""))
        return items
    # Acento lateral: ciano = referência, dourado = intervenção (mesmo par das curvas no horizonte).
    with reference:
        with st.container(border=True, key="aq-card-ref"):
            st.markdown(theme.card_head("Referência", "Sem intervenção", "Execução pareada do INP original"),
                        unsafe_allow_html=True)
            st.markdown(theme.tiles(tiles("ref"), cols=3), unsafe_allow_html=True)
    with alternative:
        with st.container(border=True, key="aq-card-alt"):
            st.markdown(theme.card_head("Alternativa", "Com intervenção", result["intervention"]["precedence"]),
                        unsafe_allow_html=True)
            st.markdown(theme.tiles(tiles("alt"), cols=3), unsafe_allow_html=True)
    st.caption(help_texts.REFERENCE_ALTERNATIVE)
    with st.container(key="aq-kpis-delta"):  # 2 colunas no celular (CSS do tema)
        columns = st.columns(5, gap="small")
        columns[0].metric("ΔQ no trecho (L/s)", theme.signed(flow["delta"][step]) if flow else "—",
                          help=help_texts.delta_metric("flow"))
        drop, rise = summary["largest_drop"], summary["largest_rise"]
        columns[1].metric("Maior queda ΔP (mca)", f"{theme.signed(drop['delta'])} · nó {drop['id']}" if drop else "Nenhuma",
                          help=help_texts.delta_metric("drop"))
        columns[2].metric("Maior elevação ΔP (mca)", f"{theme.signed(rise['delta'])} · nó {rise['id']}" if rise else "Nenhuma",
                          help=help_texts.delta_metric("rise"))
        columns[3].metric("Nós com |ΔP| ≥ 0,1 mca", f"{summary['nodes_changed']} de {summary['nodes']}",
                          help=help_texts.delta_metric("nodes"))
        columns[4].metric("Ligações com |ΔQ| ≥ 0,1 L/s", f"{summary['links_changed']} de {summary['links']}",
                          help=help_texts.delta_metric("links"))
    st.caption(help_texts.DELTAS)
    if summary["negative_alternative"]:
        st.warning("Pressão negativa na alternativa nos nós " + ", ".join(summary["negative_alternative"][:12]) +
                   ": resultado fora da validade física do modelo demand-driven, não falta d'água comprovada.")
        st.caption(help_texts.NEGATIVE_PRESSURE)
    map_column, table_column = st.columns([3, 1.3], gap="medium")
    with map_column:
        delta_by_node = {row["id"]: row["delta"] for row in rows_at(deltas, "pressure", step)}
        bound = delta_scale_bound(delta_by_node, nodes)
        scale = "" if bound is None else f" · escala relativa ±{theme.number(bound, 2)} mca"
        st.markdown(theme.section("Mapa de ΔP", "nós coloridos pela diferença alternativa − referência" + scale),
                    unsafe_allow_html=True)
        st.plotly_chart(delta_map_figure(layout, nodes, delta_by_node, pipe, bound=bound), width="stretch", key="delta-map",
                        config={"displayModeBar": False})
        st.caption(help_texts.DELTA_MAP)
    with table_column:
        st.markdown(theme.section("Maiores variações de pressão", "|ΔP|"), unsafe_allow_html=True)
        # Listas já ordenadas por |Δ| (Top 10 e Top 8). Valores numéricos (2 casas) para o clique no cabeçalho
        # ordenar por valor; o formato "localized" mostra vírgula decimal no navegador em pt-BR.
        nodes_rows = sorted(rows_at(deltas, "pressure", step), key=lambda row: (-abs(row["delta"]), row["id"]))[:10]
        st.dataframe([{"Nó": row["id"], "P ref (mca)": round(row["ref"], 2), "P alt (mca)": round(row["alt"], 2),
                       "ΔP (mca)": round(row["delta"], 2)} for row in nodes_rows], hide_index=True, width="stretch",
                     column_config=help_texts.column_help(help_texts.PRESSURE_COLUMNS,
                                                          ("P ref (mca)", "P alt (mca)", "ΔP (mca)")))
        st.caption(help_texts.PRESSURE_TABLE)
        st.markdown(theme.section("Maiores variações de vazão", "|ΔQ|"), unsafe_allow_html=True)
        links = sorted(rows_at(deltas, "flow", step), key=lambda row: (-abs(row["delta"]), row["id"]))[:8]
        st.dataframe([{"Ligação": row["id"], "Q ref (L/s)": round(row["ref"], 2), "Q alt (L/s)": round(row["alt"], 2),
                       "ΔQ (L/s)": round(row["delta"], 2)} for row in links], hide_index=True, width="stretch",
                     column_config=help_texts.column_help(help_texts.FLOW_COLUMNS,
                                                          ("Q ref (L/s)", "Q alt (L/s)", "ΔQ (L/s)")))
        st.caption(help_texts.FLOW_TABLE)
    if flow and len(times) > 1:
        st.markdown(theme.section("Curvas no horizonte", f"trecho {pipe} · referência × alternativa"), unsafe_allow_html=True)
        labels = [clock(origin, t - times[0]) for t in times]
        figure = go.Figure()
        # Ciano = referência; dourado tracejado = intervenção (o dourado só marca seleção/intervenção).
        figure.add_trace(go.Scatter(x=labels, y=flow["ref"], name="Q referência", line={"color": theme.PIPE, "width": 2}))
        figure.add_trace(go.Scatter(x=labels, y=flow["alt"], name="Q alternativa", line={"color": theme.SELECTED, "width": 2, "dash": "dash"}))
        theme.chart_layout(figure, 280, margin={"l": 10, "r": 10, "t": 10, "b": 10}, legend={"orientation": "h", "y": 1.12},
                           yaxis={"title": {"text": "L/s"}}, xaxis={"nticks": 4, "tickangle": 0})
        st.plotly_chart(figure, width="stretch", key="flow-series", config={"displayModeBar": False})
        st.caption(help_texts.CURVES)
    exclusive = deltas["only_alternative"]
    if exclusive["nodes"] or exclusive["links"]:
        st.caption(help_texts.exclusive(exclusive["nodes"] + exclusive["links"]))
    with st.expander("Proveniência, versões e limitações"):
        st.json({"execution_id": result["execution_id"], "scenario_id": result["scenario_id"], "base_id": result["base_id"],
                 "version": result["version"], "engine": result["engine"], "wntr": result["wntr_version"],
                 "network_sha256": result["network_sha256"], "intervention": result["intervention"],
                 "state_at_origin": result["state_at_origin"], "verification": result["verification"],
                 "warnings": result["warnings"]})
        for item in result["limitations"]:
            st.markdown("- " + item)


def render(layout: dict, nodes: dict):
    st.button("← Voltar ao monitoramento", key="back-monitoring", on_click=back_to_monitoring)
    help_texts.render_screen_help("simulacao")
    origin = st.session_state.get("scenario_origin")
    if origin is None:
        st.markdown(theme.alert("Cenário pendente", st.session_state.get("scenario_pending_reason") or
                                "Selecione um trecho na Tela 1 e acione “Simular intervenção a partir deste instante”.",
                                "Pendente", neutral=True), unsafe_allow_html=True)
        return
    render_origin(origin)
    try:
        catalog = pumps(origin)
    except (OSError, ValueError) as error:
        st.error("Catálogo de bombas indisponível: " + str(error))
        return
    render_form(origin, catalog)
    if st.session_state.get("scenario_kind") == sensor_planner.KIND:
        sensor_planner.render_outcome(layout, nodes)
        return
    if st.session_state.get("scenario_error"):
        st.error("Execução bloqueada: " + st.session_state["scenario_error"])
    result = st.session_state.get("scenario_result")
    if result is None:
        render_pending()
        return
    render_result(result, layout, nodes)
