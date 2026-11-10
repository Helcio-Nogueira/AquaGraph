"""Tela 2 — Sensores novos (virtuais) (F06, T06-03/T06-04): apenas apresentação.

Hipóteses, Δ, ganho, prioridade, sugestões, justificativas e limitações vêm de
src/services/sensor_evaluation.py. Sensor virtual não altera a rede: as duas
hipóteses são simuladas uma vez, sem sensores; trocar sensores ou limiares só
relê as mesmas séries (reavaliação instantânea, spec F06 §4.5). Mudar hipóteses
ou horizonte devolve o estado pendente. Não consulta o banco nem altera a Tela 1.
"""
from datetime import datetime, timedelta

import plotly.graph_objects as go
import streamlit as st

from src.services.sensor_evaluation import (DEFAULT_FLOW_THRESHOLD_LS, DEFAULT_PRESSURE_THRESHOLD_MCA, DETECTION,
                                            DISCRIMINATION, EXECUTION_PLANS, FLOW, MIN_FLOW_THRESHOLD_LS, MIN_PRESSURE_THRESHOLD_MCA,
                                            PRESSURE, HypothesisPair, ScenarioBlocked, Thresholds,
                                            VirtualSensor, candidates, default_sensors, evaluate_sensors,
                                            hypothesis_labels, recommendation_record, simulate_hypotheses)
from src.ui import help_texts, theme
from src.ui.schematic_map import sensor_map_figure

KIND = "Sensores novos (virtuais)"
MODALITIES = {DETECTION: "Sem evento × vazamento no trecho de origem (detecção)",
              DISCRIMINATION: "Vazamento no trecho de origem × vazamento em outro trecho (discriminação)"}
PRIORITY = {"alta": "alta", "media": "média", "baixa": "baixa"}


def clear():
    for key in ("sensor_hypotheses", "sensor_error", "sensor_evaluation"):
        st.session_state[key] = None


def clock(origin: dict, offset_s: int) -> str:
    return (datetime.fromisoformat(origin["simulated_at"]) + timedelta(seconds=offset_s)).strftime("%d/%m %H:%M")


def label(row: dict) -> str:
    return ("Pressão · nó " if row["grandeza"] == PRESSURE else "Vazão · trecho ") + row["elemento_id"]


def pair_from_state() -> HypothesisPair:
    modality = st.session_state.get("sensor_modality", DETECTION)
    other = st.session_state.get("sensor_other_pipe") if modality == DISCRIMINATION else None
    return HypothesisPair(modality, float(st.session_state.get("sensor_leak_ls", 10.0)), other)


def sensors_from_state() -> list[VirtualSensor]:
    return ([VirtualSensor(PRESSURE, ident) for ident in st.session_state.get("sensor_nodes") or []]
            + [VirtualSensor(FLOW, ident) for ident in st.session_state.get("sensor_pipes") or []])


def thresholds_from_state() -> Thresholds:
    return Thresholds(float(st.session_state.get("sensor_threshold_mca", DEFAULT_PRESSURE_THRESHOLD_MCA)),
                      float(st.session_state.get("sensor_threshold_ls", DEFAULT_FLOW_THRESHOLD_LS)))


def add_sensor(grandeza: str, elemento_id: str):
    key = "sensor_nodes" if grandeza == PRESSURE else "sensor_pipes"
    current = list(st.session_state.get(key) or [])
    if elemento_id not in current:
        st.session_state[key] = current + [elemento_id]


def add_suggestions(suggestions: list[dict]):
    for item in suggestions:
        add_sensor(item["grandeza"], item["elemento_id"])


def add_from_map():
    """Clique no mapa do resultado: nó → sensor de pressão; trecho → sensor de vazão (mesmas séries)."""
    hypotheses = st.session_state.get("sensor_hypotheses") or {}
    points = (st.session_state.get("sensor-map") or {}).get("selection", {}).get("points", [])
    for point in reversed(points):
        ident = point.get("customdata")
        if not isinstance(ident, str) or ":" not in ident:
            continue
        kind, element = ident.split(":", 1)
        if kind == "no" and element in hypotheses.get("pressure_mca", {}):
            add_sensor(PRESSURE, element)
            return
        if kind == "trecho" and element in hypotheses.get("flow_ls", {}):
            add_sensor(FLOW, element)
            return


def init_selection(origin: dict, catalog: dict):
    """Padrão útil (pontas do trecho de origem e o próprio trecho), refeito ao trocar de origem."""
    marker = origin["origin_id"]
    if st.session_state.get("sensor_selection_for") != marker or "sensor_nodes" not in st.session_state \
            or "sensor_pipes" not in st.session_state:
        defaults = default_sensors(origin, catalog)
        st.session_state["sensor_nodes"] = [s.elemento_id for s in defaults if s.grandeza == PRESSURE]
        st.session_state["sensor_pipes"] = [s.elemento_id for s in defaults if s.grandeza == FLOW]
        st.session_state["sensor_selection_for"] = marker


def execute(origin: dict):
    st.session_state["sensor_error"] = None
    st.session_state["sensor_evaluation"] = None
    try:
        st.session_state["sensor_hypotheses"] = simulate_hypotheses(origin, pair_from_state(),
                                                                    int(st.session_state.get("scenario_horizon", 6)))
    except ScenarioBlocked as error:
        st.session_state["sensor_hypotheses"] = None
        st.session_state["sensor_error"] = str(error)


def render_controls(origin: dict) -> dict | None:
    """Coluna esquerda do formulário; o horizonte é o mesmo controle da Tela 2."""
    st.markdown(theme.alert("Sensor virtual não altera a rede",
                            "Avalia onde medir: as duas hipóteses são simuladas sem sensores e cada sensor virtual só "
                            "lê a pressão (nó, mca) ou a vazão (trecho, L/s) prevista nelas. Nenhum elemento é "
                            "acrescentado ao modelo Net3.", "Sem efeito físico", neutral=True), unsafe_allow_html=True)
    try:
        catalog = candidates(origin)
    except (OSError, ScenarioBlocked) as error:
        st.error("Catálogo de nós e trechos indisponível: " + str(error))
        return None
    st.radio("Hipóteses comparadas", list(MODALITIES), format_func=MODALITIES.get, key="sensor_modality",
             on_change=clear, help=help_texts.MODALITY)
    st.number_input("Vazão do vazamento hipotético (L/s)", min_value=1.0, max_value=100.0, value=10.0, step=1.0,
                    key="sensor_leak_ls", on_change=clear, help=help_texts.sensor_leak())
    if st.session_state.get("sensor_modality") == DISCRIMINATION:
        options = [ident for ident in catalog["leak_supported"] if ident != origin["pipe_id"]]
        st.selectbox("Outro trecho com vazamento (H2)", options, key="sensor_other_pipe", on_change=clear,
                     format_func=lambda ident: "Trecho " + ident, help=help_texts.OTHER_PIPE)
    init_selection(origin, catalog)
    st.multiselect("Sensores virtuais de pressão (nós)", catalog["junctions"], key="sensor_nodes",
                   format_func=lambda ident: "Nó " + ident, help=help_texts.SENSOR_NODES)
    st.multiselect("Sensores virtuais de vazão (trechos)", list(catalog["pipes"]), key="sensor_pipes",
                   format_func=lambda ident: "Trecho " + ident, help=help_texts.SENSOR_PIPES)
    left, right = st.columns(2, gap="small")
    left.number_input("Limiar do instrumento · pressão (mca)", min_value=MIN_PRESSURE_THRESHOLD_MCA, max_value=20.0,
                      value=DEFAULT_PRESSURE_THRESHOLD_MCA, step=0.1, key="sensor_threshold_mca",
                      help=help_texts.threshold("pressure"))  # cita o piso (CA-008), lido da constante
    right.number_input("Limiar do instrumento · vazão (L/s)", min_value=MIN_FLOW_THRESHOLD_LS, max_value=100.0,
                       value=DEFAULT_FLOW_THRESHOLD_LS, step=0.5, key="sensor_threshold_ls",
                       help=help_texts.threshold("flow"))
    return catalog


def render_review(origin: dict, catalog: dict | None):
    pair = pair_from_state()
    first, second = hypothesis_labels(origin, pair)
    horizon = int(st.session_state.get("scenario_horizon", 6))
    nodes, pipes = len(st.session_state.get("sensor_nodes") or []), len(st.session_state.get("sensor_pipes") or [])
    text = (f"H1: {first}. H2: {second}. A partir de {clock(origin, 0)}, horizonte {horizon} h "
            f"({clock(origin, 0)} → {clock(origin, horizon * 3600)}), passo 1 h, WNTR/EPANET 2.2: "
            f"{EXECUTION_PLANS.get(pair.modalidade, '—')}. "
            f"{nodes} sensor(es) de pressão e {pipes} de vazão; limiar assumido "
            f"{theme.number(st.session_state.get('sensor_threshold_mca', DEFAULT_PRESSURE_THRESHOLD_MCA))} mca / "
            f"{theme.number(st.session_state.get('sensor_threshold_ls', DEFAULT_FLOW_THRESHOLD_LS))} L/s. "
            "Depois de executar, trocar sensores ou limiares reavalia sem nova simulação.")
    st.markdown(theme.alert("Revisão da avaliação", text, "Sensores virtuais", neutral=True), unsafe_allow_html=True)
    st.caption(help_texts.SENSOR_REVIEW)
    st.button("Executar avaliação de sensores", key="run-sensors", type="primary", on_click=execute, args=(origin,),
              width="stretch", disabled=catalog is None)


def render_pending():
    st.markdown(theme.alert("Resultado Pendente de Execução",
                            "Avaliação de sensores virtuais ainda não executada. Nenhum Δ, ganho ou sugestão é exibido "
                            "até a execução — sem números fictícios (CA-006).", "Pendente", neutral=True),
                unsafe_allow_html=True)


def current_evaluation(hypotheses: dict) -> dict:
    sensors, thresholds = sensors_from_state(), thresholds_from_state()
    key = (hypotheses["hypotheses_id"], tuple(sensors), thresholds)
    cached = st.session_state.get("sensor_evaluation")
    if not cached or cached["key"] != key:
        cached = {"key": key, "value": evaluate_sensors(hypotheses, sensors, thresholds)}
        st.session_state["sensor_evaluation"] = cached
    return cached["value"]


def _map_items(rows: list[dict]) -> list[dict]:
    """Classe de cor = campos do serviço (sem_ganho/prioridade); hover só formata valores já calculados."""
    items = []
    for row in rows:
        status = "sem ganho" if row["sem_ganho"] else f"ganho {theme.number(row['ganho'])}"
        prefix = f"S{row['posicao']} · " if "posicao" in row else ""
        items.append({**row, "classe": "sem_ganho" if row["sem_ganho"] else row["prioridade"],
                      "hover": f"{prefix}{label(row)}<br>|Δ| máx. {theme.number(row['pico_abs'], 3)} {row['unidade']} "
                               f"· limiar {theme.number(row['limiar'])}<br>{status}"})
    return items


def render_curves(hypotheses: dict, rows: list[dict]):
    times = hypotheses["times_s"]
    if not rows or len(times) < 2:
        return
    origin = hypotheses["origin"]
    options = [f"{row['grandeza']}|{row['elemento_id']}" for row in rows]
    if st.session_state.get("sensor_curve") not in options:
        st.session_state["sensor_curve"] = options[0]
    choice = st.selectbox("Curvas H1 × H2 no ponto", options, key="sensor_curve", help=help_texts.SENSOR_CURVES,
                          format_func=lambda value: label({"grandeza": value.split("|", 1)[0],
                                                           "elemento_id": value.split("|", 1)[1]}))
    kind, ident = choice.split("|", 1)
    first, second = hypotheses["pressure_mca" if kind == PRESSURE else "flow_ls"][ident]
    unit = "mca" if kind == PRESSURE else "L/s"
    labels = [clock(origin, t - times[0]) for t in times]
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=labels, y=first, name=hypotheses["hypotheses"][0]["label"],
                                line={"color": theme.PIPE, "width": 2}))
    figure.add_trace(go.Scatter(x=labels, y=second, name=hypotheses["hypotheses"][1]["label"],
                                line={"color": theme.SELECTED, "width": 2, "dash": "dash"}))
    theme.chart_layout(figure, 260, margin={"l": 10, "r": 10, "t": 10, "b": 10}, legend={"orientation": "h", "y": 1.15},
                       yaxis={"title": {"text": unit}}, xaxis={"nticks": 4, "tickangle": 0})
    st.plotly_chart(figure, width="stretch", key="sensor-series", config={"displayModeBar": False})


def render_transparency(evaluation: dict):
    """T06-04: justificativas, método, limitações e ausências ao lado do mapa."""
    st.markdown(theme.section("Justificativas, limitações e ausências", "transparência da recomendação"),
                unsafe_allow_html=True)
    with st.container(border=True, height=540, key="aq-transparency"):  # texto 0,875rem (CSS do tema)
        st.markdown("**Justificativas por sensor**")
        if not evaluation["rows"]:
            st.caption("Nenhum sensor selecionado.")
        for row in evaluation["rows"]:
            status = "sem ganho" if row["sem_ganho"] else f"ganho {theme.number(row['ganho'])}"
            st.markdown(f"- **{label(row)} · {status}** — {row['justificativa']}")
        transparency = evaluation["transparency"]
        for title, key in (("Método", "method"), ("Limitações", "limitations"), ("Ausências", "absences")):
            st.markdown(f"**{title}**")
            st.markdown("\n".join("- " + item for item in transparency[key]))


def render_suggestions(evaluation: dict):
    suggestions = evaluation["suggestions"]
    st.markdown(theme.section("Sugestões · 5 pontos individuais de maior ganho",
                              "todas as junções e trechos · um ponto por vez · sem otimização combinatória"),
                unsafe_allow_html=True)
    st.caption(help_texts.suggestions())
    if suggestions and suggestions[0]["sem_ganho"]:
        st.info("Nenhum ponto da rede supera o limiar do instrumento para estas hipóteses; as sugestões abaixo "
                "também ficam sem ganho.")
    with st.container(key="aq-suggestions"):  # linhas alinhadas ao botão (CSS do tema)
        for item in suggestions:
            # Uma linha por sugestão; o ganho vira badge na cor da classe (mesmos tokens do mapa).
            gain = "sem_ganho" if item["sem_ganho"] else item["prioridade"]
            badge = "sem ganho" if item["sem_ganho"] else f"ganho {theme.number(item['ganho'])} · {PRIORITY[item['prioridade']]}"
            row, action = st.columns([5, 1.2], gap="small", vertical_alignment="center")
            row.markdown(theme.risk_rows([(f"S{item['posicao']}",
                                           f"{label(item)} · |Δ| máx. {theme.number(item['pico_abs'], 3)} {item['unidade']} "
                                           f"às {item['instante']} (+{item['offset_h']} h)", badge, "gain-" + gain)]),
                         unsafe_allow_html=True)
            action.button("Já selecionado" if item["ja_selecionado"] else "Acrescentar",
                          key=f"add-suggestion-{item['posicao']}", disabled=item["ja_selecionado"], on_click=add_sensor,
                          args=(item["grandeza"], item["elemento_id"]), width="stretch")
    st.button("Acrescentar as sugestões à seleção", key="add-suggestions", on_click=add_suggestions,
              args=(suggestions,), disabled=all(item["ja_selecionado"] for item in suggestions))
    st.caption("Ganhos não se somam: pontos no mesmo caminho de vazão tendem a ser redundantes. Acrescentar só relê "
               "as séries já simuladas.")


def render_checks(checks: list[tuple[str, str, str, str]]):
    """Verificações numa linha de chips (as duas saídas da Tela 2); os números ficam no expander e no title."""
    st.markdown(theme.chips(checks), unsafe_allow_html=True)
    with st.expander(theme.CHECKS_LABEL):
        st.markdown(theme.checks_markdown(checks))


def render_result(hypotheses: dict, evaluation: dict, layout: dict, nodes: dict):
    summary, verification = evaluation["summary"], hypotheses["verification_summary"]
    st.markdown(theme.section("Avaliação de sensores virtuais",
                              f"hipóteses {hypotheses['hypotheses_id']} · avaliação {evaluation['evaluation_id']} · "
                              f"{hypotheses['engine']}"), unsafe_allow_html=True)
    render_checks([
        ("✓", "Reprodução verificada", "ok",
         f"{verification['plan']}: máx. |ΔP| "
         f"{theme.number(verification['reproduction_pressure_mca'], 4)} mca · máx. |ΔQ| "
         f"{theme.number(verification['reproduction_flow_ls'], 4)} L/s (tolerância 0,001)."),
        ("✓", "Pré-origem idêntica", "ok",
         f"{verification['pre_origin_steps']} passo(s) antes da origem; máx. |ΔP| "
         f"{theme.number(verification['pre_origin_pressure_mca'], 4)} mca · |ΔQ| "
         f"{theme.number(verification['pre_origin_flow_ls'], 4)} L/s (tolerância 0,01)."),
        ("i", "Física inalterada pelos sensores", "out",
         "Hipóteses simuladas sem sensores, só ao executar; a seleção só escolhe onde ler as séries. Tela 1 e "
         "reprodução preservadas."),
    ])
    columns = st.columns(2, gap="medium")
    # Acento lateral igual ao das curvas H1 × H2: ciano = H1, dourado tracejado = H2.
    for number, (column, item) in enumerate(zip(columns, hypotheses["hypotheses"]), start=1):
        with column:
            with st.container(border=True, key=f"aq-card-h{number}"):
                st.markdown(theme.card_head(f"Hipótese {item['label'][:2]} · objetivo {hypotheses['objective']}",
                                            item["short"], item["description"]), unsafe_allow_html=True)
    best = summary["best"]
    with st.container(key="aq-kpis-sensors"):  # 2 colunas no celular (CSS do tema)
        metrics = st.columns(4, gap="small")
        metrics[0].metric("Sensores avaliados", summary["sensors"],
                          help=f"{summary['pressure']} de pressão · {summary['flow']} de vazão")
        metrics[1].metric("Sem ganho", f"{summary['sem_ganho']} de {summary['sensors']}", help=help_texts.NO_GAIN)
        metrics[2].metric("Melhor ponto selecionado",
                          f"{best['elemento_tipo'].capitalize()} {best['elemento_id']} · {theme.number(best['ganho'])}"
                          if best else "Nenhum com ganho",
                          help=f"{label(best)} · ganho {theme.number(best['ganho'])} · |Δ| máx. "
                               f"{theme.number(best['pico_abs'], 3)} {best['unidade']}" if best else
                          "Nenhum sensor selecionado supera o limiar do instrumento.")
        metrics[3].metric("Pontos da rede com ganho",
                          f"{summary['network_points_with_gain']} de {summary['network_points']}",
                          help="Cada junção (pressão) e tubulação (vazão) avaliada isoladamente.")
    if hypotheses["control_divergence"]:
        st.warning(evaluation["transparency"]["control_warning"])
    if summary["sensors"] and summary["sem_ganho"] == summary["sensors"]:
        st.markdown(theme.alert("Nenhum sensor selecionado distingue as hipóteses",
                                "Todos os pontos selecionados ficam abaixo do limiar do instrumento: acrescentá-los "
                                "não melhora a investigação. Veja as sugestões ponto a ponto.", "Sem ganho",
                                kind="warn"), unsafe_allow_html=True)
    map_column, panel_column = st.columns([3, 1.3], gap="medium")
    with map_column:
        st.markdown(theme.section("Mapa de sensores virtuais", "cor pela classe de ganho · sugestões S1–S5 destacadas"),
                    unsafe_allow_html=True)
        if layout:
            st.plotly_chart(sensor_map_figure(layout, nodes, _map_items(evaluation["rows"]),
                                              _map_items(evaluation["suggestions"]), hypotheses["event_pipes"]),
                            width="stretch", key="sensor-map", on_select=add_from_map, selection_mode="points",
                            config={"displayModeBar": False})
        else:
            st.info("Sem traçado de desenho; use as listas de seleção.")
        st.caption("Círculo = pressão (nó) · losango = vazão (trecho) · verde = ganho alto, verde-água = médio, "
                   "verde-acinzentado = baixo (marginal), contorno cinza vazado = sem ganho · anel lilás = sugestão · "
                   "dourado = trecho(s) do vazamento hipotético. Clique num nó ou trecho para acrescentar sensor; "
                   "desenho sem CRS.")
    with panel_column:
        render_transparency(evaluation)
    st.markdown(theme.section("Avaliação por sensor", "maior |Δ| = |H2 − H1| no horizonte e instante em que ocorre"),
                unsafe_allow_html=True)
    st.caption(help_texts.gain())
    if evaluation["rows"]:
        st.dataframe([{"Sensor": label(row), "|Δ| máx.": theme.number(row["pico_abs"], 3), "Unidade": row["unidade"],
                       "Instante": f"{row['instante']} (+{row['offset_h']} h)", "Limiar": theme.number(row["limiar"]),
                       "Ganho": theme.number(row["ganho"]), "Sem ganho": "sim" if row["sem_ganho"] else "não",
                       "Prioridade": PRIORITY[row["prioridade"]], "Justificativa": row["justificativa"]}
                      for row in evaluation["rows"]], hide_index=True, width="stretch",
                     column_config=help_texts.column_help(help_texts.SENSOR_COLUMNS))
    else:
        st.info("Nenhum sensor selecionado; acrescente nós ou trechos, pelo mapa, pelas listas ou pelas sugestões.")
    render_curves(hypotheses, evaluation["rows"])
    render_suggestions(evaluation)
    with st.expander("Recomendações (RecomendacaoSensor, contrato 2.12) em JSON"):
        st.json([recommendation_record(item) for item in evaluation["recommendations"]])
    with st.expander("Proveniência, versões e verificação"):
        st.json({"hypotheses_id": hypotheses["hypotheses_id"], "evaluation_id": evaluation["evaluation_id"],
                 "version": hypotheses["version"], "engine": hypotheses["engine"], "wntr": hypotheses["wntr_version"],
                 "network_sha256": hypotheses["network_sha256"], "origin_id": hypotheses["origin"]["origin_id"],
                 "modality": hypotheses["modality"], "objective": hypotheses["objective"],
                 "hypotheses": hypotheses["hypotheses"], "horizon_h": hypotheses["horizon_h"],
                 "thresholds": evaluation["thresholds"], "gain_rule": evaluation["gain_rule"],
                 "control_divergence": hypotheses["control_divergence"], "executions": hypotheses["executions"]})


def render_outcome(layout: dict, nodes: dict):
    if st.session_state.get("sensor_error"):
        st.error("Avaliação bloqueada: " + st.session_state["sensor_error"])
    hypotheses = st.session_state.get("sensor_hypotheses")
    if hypotheses is None:
        render_pending()
        return
    try:
        evaluation = current_evaluation(hypotheses)
    except ValueError as error:
        st.error("Seleção de sensores ou limiar inválido: " + str(error))
        return
    render_result(hypotheses, evaluation, layout, nodes)
