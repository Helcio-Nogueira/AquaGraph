"""UI de consulta; todo acesso ao banco passa pelos serviços somente de leitura."""
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import streamlit as st

from src.services.attention_service import pressure_attention
from src.services.network_query import NetworkQueryService, pipe_detail
from src.services.priority_service import prioritize
from src.services.risk_monitor import MODEL_ID as RISK_MODEL_ID
from src.ui import (help_texts, live_monitor, maintenance_prioritizer, priority_experiment_panel, risk_panel,
                    scenario_entry, theme, ui_state)
from src.ui.schematic_map import map_figure


# Rótulos de apresentação da consulta detalhada (campos do contrato em snake_case ficam intactos no dado).
ASSET_FIELDS = {"material": "Material", "material_origem": "Origem do material", "material_hipotese": "Hipótese de material",
                "ano_instalacao": "Ano de instalação", "data_instalacao": "Data de instalação", "idade_anos": "Idade (anos)",
                "profundidade_m": "Profundidade (m)", "qualidade_cadastro": "Qualidade do cadastro",
                "atualizado_em": "Atualizado em"}
MODEL_FIELDS = {"no_montante_id": "Nó de montante", "no_jusante_id": "Nó de jusante", "diametro_mm": "Diâmetro (mm)",
                "extensao_m": "Extensão (m)", "origem": "Origem"}


def shown(value):
    return "Desconhecido" if value is None else str(value)


def readable(field: str, labels: dict) -> str:
    return labels.get(field) or field.replace("_", " ").capitalize()


def display(value, date_only: bool = False) -> str:
    """Valor para leitura em pt-BR (2 casas, instante dd/mm/aaaa); ausente segue "Desconhecido"."""
    if value is None:
        return "Desconhecido"
    if isinstance(value, bool):
        return "sim" if value else "não"
    if isinstance(value, float):
        return theme.number(value, 2)
    if isinstance(value, str) and len(value) >= 19 and value[10:11] == "T":
        try:
            moment = datetime.fromisoformat(value)
        except ValueError:
            return value
        return moment.strftime("%d/%m/%Y") if date_only else theme.instant(value)
    return str(value)


def instant(value: str | None) -> str:
    return theme.instant(value)


def hydraulic_card(detail):
    asset = detail["asset"] or {}
    rows = [
        {"Grandeza": "Identificador", "Valor": detail["pipe_id"]},
        {"Grandeza": "Material", "Valor": shown(asset.get("material"))},
    ]
    link = detail["link"]
    def reading(value, unit):
        return "Leitura ausente neste instante" if value is None else f"{value} {unit}"
    rows.extend([
        {"Grandeza": "Vazão (L/s)", "Valor": reading((link or {}).get("flow_ls"), "L/s")},
        {"Grandeza": "Velocidade (m/s)", "Valor": reading((link or {}).get("velocity_ms"), "m/s")},
    ])
    for node_id in detail["node_ids"]:
        pressure = detail["endpoints"].get(node_id, {}).get("pressure_mca")
        rows.append({"Grandeza": "Pressão no nó " + node_id + " (mca)", "Valor": reading(pressure, "mca")})
    return rows


def card_tiles(detail):
    link = detail["link"] or {}
    def tile(label, value, unit, digits=2):
        if value is None:
            return (label, "Leitura ausente", "", "missing")
        return (label, theme.number(value, digits), unit, "")
    items = [tile("Vazão", link.get("flow_ls"), "L/s"), tile("Velocidade", link.get("velocity_ms"), "m/s")]
    for node_id in detail["node_ids"]:
        items.append(tile("Pressão nó " + node_id, detail["endpoints"].get(node_id, {}).get("pressure_mca"), "mca"))
    return items


def set_detail(opened):
    st.session_state["detail_open"] = opened


def select_pipe(pipe_id):
    st.session_state["selected_pipe"] = pipe_id
    st.session_state["pipe_choice"] = pipe_id


def select_from_list():
    st.session_state["selected_pipe"] = st.session_state["pipe_choice"]


def select_from_map():
    points = st.session_state.get("schematic-map", {}).get("selection", {}).get("points", [])
    allowed = st.session_state.get("allowed_pipe_ids", [])
    # Nós também são desenhados; só pontos de tubulação (customdata) selecionam.
    for point in reversed(points):
        ident = point.get("customdata")
        if ident in allowed:
            select_pipe(ident)
            return


def render_header(slot, status: dict | None, sample: dict | None, screen: str = "monitoramento", pill=None):
    if screen == "simulacao":
        origin = st.session_state.get("scenario_origin") or {}
        # O título já diz qual é a tela; "paused" (âmbar) fica só para reprodução pausada.
        pills = [("", "Origem fixada · amostra " + str(origin.get("sample_index", "—"))),
                 ("synthetic", "Cenário hipotético — não altera a Tela 1")]
        slot.markdown(theme.header("AquaGraph · Simulação e Testes de Rede",
                                   "Comparação referência × alternativa · WNTR/EPANET sob demanda", pills),
                      unsafe_allow_html=True)
        return
    # Selo único de estado (ao vivo, chave desligada, serviço parado ou estado da reprodução).
    pills = [pill or live_monitor.status_pill(status, follow=False)]
    if sample is not None:
        pills.append(("", f"Snapshot exibido · amostra {sample['sample_index']}"))
    pills.append(("synthetic", "Dados sintéticos Net3 — não é telemetria real"))
    slot.markdown(theme.header("AquaGraph · Centro Operacional",
                               "Sistema Nervoso Digital da Água Urbana · Rede Net3 · setor único", pills),
                  unsafe_allow_html=True)


def render_kpis(summary: dict, sample: dict, status: dict):
    with st.container(key="aq-kpis"):  # chave: 2 colunas no celular (CSS do tema)
        columns = st.columns(4, gap="small")
        columns[0].metric("Total de tubulações", summary["pipes"], help=help_texts.KPI_PIPES)
        columns[1].metric("Extensão monitorada", theme.number(summary["length_km"], 1) + " km", help=help_texts.KPI_LENGTH)
        columns[2].metric("Instante simulado", instant(sample["simulated_at"]), help=help_texts.KPI_INSTANT)
        columns[3].metric("Amostra liberada", sample["sample_index"], help=help_texts.kpi_sample(status))


def render_attention(attention: dict):
    """Banner F04 descritivo; o cálculo está em attention_service."""
    if attention["status"] == "indisponivel":
        st.markdown(theme.alert("Ponto de atenção investigativo indisponível", attention["reason"] +
                                " A consulta não inicia nem avança o relógio.", "Heurística descritiva", neutral=True),
                    unsafe_allow_html=True)
        st.caption(help_texts.attention())
        return
    if attention["status"] == "sem_desvio_relevante":
        st.markdown(theme.alert("Sem ponto de atenção no instante exibido",
                                f"Nenhuma junção com queda de pressão acima do limiar heurístico de "
                                f"{theme.number(attention['threshold_mca'], 1)} mca em relação à média das "
                                f"{attention['released_samples']} amostras liberadas.", "Heurística descritiva",
                                neutral=True), unsafe_allow_html=True)
        st.caption(help_texts.attention())
        return
    candidates = attention["candidate_pipes"]
    st.markdown(theme.alert(
        f"Ponto de atenção investigativo · nó {attention['node_id']}",
        f"Maior queda de pressão em relação à média das {attention['released_samples']} amostras liberadas: "
        f"{theme.signed(attention['deviation_mca'])} mca (atual {theme.number(attention['pressure_mca'])} · média "
        f"{theme.number(attention['mean_pressure_mca'])} mca). Anomalia descritiva — não é vazamento confirmado nem "
        "detecção F10; a série Net3 de referência não contém vazamento injetado.", "Heurística descritiva",
        kind="search"), unsafe_allow_html=True)  # laranja da área de busca; vermelho fica para "Acionar equipe"
    area = ("área não calculada" if attention["search_km"] is None else
            f"{theme.number(attention['search_km'], 2)} km de {theme.number(attention['total_km'], 1)} km")
    st.markdown(theme.levels([
        ("A", "done", "Nível A — por setor", "Net3 · setor único do MVP (DEC-016).", "Alcançado", "ok"),
        ("B", "active" if candidates else "", "Nível B — por trecho: área de busca delimitada",
         f"{len(candidates)} trecho(s) candidato(s) adjacentes ao nó {attention['node_id']} · {area}.",
         "Alcançado" if candidates else "Não sustentado", "ok" if candidates else "out"),
        ("C", "", "Nível C — ponto exato", "Ponto exato na tubulação.", "Fora do escopo", "out"),
    ]), unsafe_allow_html=True)
    st.caption(help_texts.attention())
    if candidates:
        columns = st.columns(min(len(candidates), 6))
        for column, ident in zip(columns, candidates):
            column.button("Inspecionar trecho " + ident, key="candidate-" + ident, on_click=select_pipe, args=(ident,),
                          width="stretch")


def render_full_detail(snapshot, pipe_id, layout):
    """Um título e seções; cadastro e modelo à esquerda, hidráulica e histórico à direita."""
    detail = pipe_detail(snapshot, pipe_id, layout)
    asset = detail["asset"] or {}
    st.subheader("Consulta detalhada — " + pipe_id)
    registry, hydraulics = st.columns(2, gap="medium")
    with registry:
        st.markdown(theme.section("Cadastro complementar — origem mock", "estimativas sintéticas"), unsafe_allow_html=True)
        rows = [{"Campo": label, "Valor": display(asset.get(field), date_only=field == "data_instalacao")}
                for field, label in ASSET_FIELDS.items()]
        st.dataframe(rows, hide_index=True, width="stretch")
        st.caption("Idade referida à data do dataset; estimativas sintéticas, não cadastro real.")
        st.markdown(theme.section("Modelo hidráulico de referência — origem Net3"), unsafe_allow_html=True)
        st.dataframe([{"Campo": readable(k, MODEL_FIELDS), "Valor": display(v)}
                      for k, v in asset.get("modelo_hidraulico", {}).items()], hide_index=True, width="stretch")
    with hydraulics:
        st.markdown(theme.section("Hidráulica liberada — origem simulado", "instante exibido"), unsafe_allow_html=True)
        if detail["link"] is None:
            st.info("Dados hidráulicos não disponíveis para este trecho neste instante.")
        else:
            link = detail["link"]
            hydraulic = [{"Grandeza": "Vazão (L/s)", "Valor": display(link.get("flow_ls"))},
                         {"Grandeza": "Velocidade (m/s)", "Valor": display(link.get("velocity_ms"))}]
            for node_id in (link["start_node_id"], link["end_node_id"]):
                hydraulic.append({"Grandeza": "Pressão no nó " + node_id + " (mca)",
                                  "Valor": display(detail["endpoints"].get(node_id, {}).get("pressure_mca"))})
            st.dataframe(hydraulic, hide_index=True, width="stretch")
        st.markdown(theme.section("Histórico e inventário disponíveis — origem mock"), unsafe_allow_html=True)
        st.caption("Inventário acústico sem medição. Sem leituras SCADA disponíveis.")
        if detail["history"]:
            for record in detail["history"]:
                with st.expander(record["kind"] + " · " + record["record_id"]):
                    st.json(record["data"])
        else:
            st.info("Sem histórico disponível para este trecho no instante liberado.")


def render_quick_card(snapshot, selected, layout, assets, service=None, replay=None):
    detail = pipe_detail(snapshot, selected, layout)
    asset = detail["asset"] or {}
    model = asset.get("modelo_hidraulico", {})
    facts = ["Material: " + shown(asset.get("material"))]
    if model.get("diametro_mm") is not None:
        facts.append("DN " + theme.number(model["diametro_mm"], 0) + " mm")
    if model.get("extensao_m") is not None:
        facts.append(theme.number(model["extensao_m"], 0) + " m")
    with st.container(border=True, key="aq-card-quick"):
        st.markdown(theme.card_head("Ficha rápida · Tubulação selecionada · Net3", "Trecho " + selected,
                                    " · ".join(facts)), unsafe_allow_html=True)
        st.markdown(theme.tiles(card_tiles(detail)), unsafe_allow_html=True)
        st.caption(help_texts.QUICK_CARD)
        st.caption("Cadastro: origem mock · Hidráulica: origem simulado")
        st.button("Ver mais opções", key="open-detail", on_click=set_detail, args=(True,), width="stretch",
                  help=help_texts.OPEN_DETAIL)
        st.button("Simular intervenção a partir deste instante", key="open-scenario", type="primary",
                  on_click=scenario_entry.open_scenario, width="stretch", help=help_texts.OPEN_SCENARIO)
        # Expanders com estado no servidor: não fecham quando a página recarrega ao vivo.
        with ui_state.tracked_expander("Valores da ficha em tabela", "exp_card_table"):
            st.dataframe(hydraulic_card(detail), hide_index=True, width="stretch")
        st.caption(f"Tubulações com cadastro visível: {len(assets)}")
        if service is not None and detail["node_ids"]:
            live_monitor.render_history(service, replay, selected, detail["node_ids"], snapshot["sample"])


def render_scenario(service):
    """Tela 2: usa apenas a origem fixada e o traçado da mesma rede; não consulta o replay."""
    origin = st.session_state.get("scenario_origin") or {}
    layout, nodes = {}, {}
    if origin.get("network_sha256"):
        try:
            layout = service.schematic_layout(origin["network_sha256"])
            nodes = service.schematic_nodes(origin["network_sha256"])
        except (OSError, ValueError, KeyError):
            st.warning("Traçado esquemático indisponível para a rede da origem.")
    scenario_entry.render(layout, nodes)


def main():
    st.set_page_config(page_title="AquaGraph | Centro Operacional", layout="wide")
    st.markdown(theme.CSS, unsafe_allow_html=True)
    service = NetworkQueryService()
    # Cabeçalho reservado no topo e preenchido após a consulta do snapshot desta execução.
    header_slot = st.empty()
    if st.session_state.get("screen") == "simulacao":
        # Widgets da Tela 1 não são desenhados aqui; persist_state="page" conserva seus valores no retorno.
        render_header(header_slot, None, None, "simulacao")
        render_scenario(service)
        return
    runs = service.replays()
    # O cabeçalho só é redesenhado depois do snapshot (sem piscar "indisponível" a cada recarga).
    st.info("Demonstração sintética. Os dados não representam operação real de concessionária.")
    help_texts.render_screen_help("monitoramento")
    if not runs:
        render_header(header_slot, None, None)
        st.warning("Nenhuma reprodução disponível. Prepare o replay pelo procedimento de integração.")
        return
    with ui_state.tracked_expander("Opções técnicas da demonstração", "exp_options"):
        choices = [r["replay_id"] for r in runs]
        # Padrão: reprodução em execução mais recente; senão a de integração. Valor já presente na
        # sessão (inclusive ao voltar da Tela 2) prevalece sobre o padrão.
        preferred = live_monitor.default_replay(runs)
        default = {} if "replay_choice" in st.session_state else {
            "index": choices.index(preferred) if preferred in choices else None}
        # persist_state="page": a escolha sobrevive à Tela 2 e à consulta detalhada (widget não desenhado);
        # sem isso o navegador recriava o widget no padrão e a recarga ao vivo trocava a reprodução.
        replay = st.selectbox("Reprodução", choices, key="replay_choice", placeholder="Selecione uma reprodução",
                              help=help_texts.REPLAY_CHOICE, persist_state="page", **default)
        if replay is None:
            render_header(header_slot, None, None)
            st.info("Selecione uma reprodução disponível para abrir o monitoramento.")
            return
        datasets = service.datasets(replay)
        if not datasets:
            render_header(header_slot, None, None)
            st.warning("Sem dataset visível: nenhuma amostra liberada ou cadastro ainda não importado.")
            return
        dataset = st.selectbox("Dataset complementar", datasets, key="dataset_choice", help=help_texts.DATASET_CHOICE,
                               persist_state="page")
        refresh = st.button("Atualizar consulta", key="refresh_snapshot", help=help_texts.REFRESH)
    follow_column, status_column = st.columns([1, 3], gap="small", vertical_alignment="center")
    with follow_column:
        follow = live_monitor.follow_toggle(replay, next((r for r in runs if r["replay_id"] == replay), None))
    context = (replay, dataset)
    changed = st.session_state.get("monitoring_context") != context
    # Ao vivo: amostra nova (ou mudança de estado) recarrega; consulta leve, sem avançar o relógio.
    status = live_monitor.read_status(service, replay, RISK_MODEL_ID) if follow else None
    live = st.session_state.pop("live_reload", False) or (
        follow and not changed and live_monitor.is_stale(status, live_monitor.shown_view(st.session_state.get("monitoring_snapshot"))))
    if changed or refresh or live or "monitoring_snapshot" not in st.session_state:
        st.session_state["monitoring_snapshot"] = service.snapshot(replay, dataset)
        st.session_state["monitoring_context"] = context
    if changed:
        st.session_state["selected_pipe"] = None
        st.session_state["detail_open"] = False
    snapshot = st.session_state["monitoring_snapshot"]
    sample = snapshot["sample"]
    # Avaliação mostrada pelo painel: o fragmento recarrega quando sai uma avaliação mais nova.
    overview = risk_panel.load(service, replay, RISK_MODEL_ID, sample["sample_index"]) if sample else None
    stalled = None if status is None else bool(status.get("stalled"))
    view = live_monitor.shown_view(snapshot, risk_panel.shown_assessment(overview) if sample else None, stalled)
    render_header(header_slot, snapshot["status"], sample,
                  pill=live_monitor.status_pill(snapshot["status"], follow, bool(stalled)))
    with status_column:
        live_monitor.render_status(service, replay, view, follow, RISK_MODEL_ID)
    if sample is None:
        st.warning("Nenhuma amostra liberada. A consulta não inicia nem avança o relógio.")
        return
    st.caption(f"Instante exibido: {sample['simulated_at']} · Amostra {sample['sample_index']} · Estado: {snapshot['status']['state']} · "
               f"Origem hidráulica: {sample['source']} · Disponibilizada em: {sample['available_at']} · "
               "Mapa, ficha e detalhes usam este mesmo instante; ao vivo ou Atualizar consulta carregam a última amostra liberada.")
    st.session_state.setdefault("detail_open", False)
    problems = [r for r in snapshot["records"] if r["sem_vinculo"] or r["conflito"]]
    if problems:
        with ui_state.tracked_expander("Registros sem vínculo ou com conflito", "exp_problems"):
            st.json(problems)
    assets = [r for r in snapshot["records"] if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"]]
    layout, nodes, summary = {}, {}, None
    try:
        layout = service.schematic_layout(sample["network_sha256"])
        nodes = service.schematic_nodes(sample["network_sha256"])
        summary = service.network_summary(sample["network_sha256"])
    except (OSError, ValueError, KeyError):
        st.warning("Traçado esquemático indisponível para esta referência. Use a consulta por lista.")
    pipe_ids = sorted(set(layout) | {r["trecho_id"] for r in assets})
    if not pipe_ids:
        st.warning("Nenhuma tubulação disponível neste contexto.")
        return
    render_kpis(summary or {"pipes": len(pipe_ids), "length_km": None}, sample, snapshot["status"])
    st.session_state["allowed_pipe_ids"] = pipe_ids
    if st.session_state.get("selected_pipe") not in pipe_ids:
        st.session_state["selected_pipe"] = pipe_ids[0]
    if st.session_state.get("detail_open"):
        st.button("Voltar ao mapa", key="back-map", on_click=set_detail, args=(False,))
        render_full_detail(snapshot, st.session_state["selected_pipe"], layout)
        return
    risk_panel.render(overview, sample["sample_index"], select_pipe)
    attention = pressure_attention(snapshot, layout, (summary or {}).get("lengths_m"))
    render_attention(attention)
    evaluations = prioritize(snapshot, layout, dataset)
    selected = st.session_state["selected_pipe"]
    map_column, card_column = st.columns([3, 1.25], gap="medium")
    with map_column:
        st.markdown(theme.section("Mapa operacional", "Net3 · traçado esquemático de desenho · sem fundo cartográfico"),
                    unsafe_allow_html=True)
        priority_layer = st.toggle("Camada de prioridade preventiva (F07)", key="priority_layer", persist_state="page",
                                   help=help_texts.PRIORITY_LAYER)
        if layout:
            st.plotly_chart(map_figure(layout, selected, nodes=nodes, candidates=attention.get("candidate_pipes", ()),
                                       attention_node=attention.get("node_id") if attention["status"] == "atencao" else None,
                                       priority=maintenance_prioritizer.layer(evaluations) if priority_layer else None),
                            width="stretch", key="schematic-map", on_select=select_from_map, selection_mode="points",
                            config={"displayModeBar": False})
        else:
            st.info("Sem coordenadas de desenho válidas. Consulta por lista disponível.")
        st.caption(help_texts.MAP_LEGEND)
        st.session_state["pipe_choice"] = selected
        st.selectbox("Consulta alternativa por lista", pipe_ids, key="pipe_choice", on_change=select_from_list,
                     persist_state="page")
    with card_column:
        render_quick_card(snapshot, selected, layout, assets, service, replay)
    maintenance_prioritizer.render(evaluations)
    priority_experiment_panel.render(snapshot, selected, layout)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração pelo procedimento documentado.")
