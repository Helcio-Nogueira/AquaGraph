"""UI de consulta; todo acesso ao banco passa pelos serviços somente de leitura."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import streamlit as st

from src.services.network_query import NetworkQueryService, pipe_detail
from src.ui.schematic_map import map_figure


def shown(value):
    return "Desconhecido" if value is None else str(value)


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


def set_detail(opened):
    st.session_state["detail_open"] = opened


def select_from_list():
    st.session_state["selected_pipe"] = st.session_state["pipe_choice"]


def select_from_map():
    points = st.session_state.get("schematic-map", {}).get("selection", {}).get("points", [])
    if points:
        ident = points[-1].get("customdata")
        if ident in st.session_state.get("allowed_pipe_ids", []):
            st.session_state["selected_pipe"] = ident
            st.session_state["pipe_choice"] = ident


def render_full_detail(snapshot, pipe_id, layout):
    detail = pipe_detail(snapshot, pipe_id, layout)
    asset = detail["asset"] or {}
    st.subheader("Consulta detalhada — " + pipe_id)
    st.subheader("Cadastro complementar — origem mock")
    rows = [{"Campo": field, "Valor": shown(asset.get(field))} for field in
            ("material", "material_origem", "material_hipotese", "ano_instalacao", "data_instalacao", "idade_anos", "profundidade_m", "qualidade_cadastro", "atualizado_em")]
    st.dataframe(rows, hide_index=True, width="stretch")
    st.caption("Idade referida à data do dataset; estimativas sintéticas, não cadastro real.")
    st.subheader("Modelo hidráulico de referência — origem Net3")
    st.dataframe([{"Campo": k, "Valor": shown(v)} for k, v in asset.get("modelo_hidraulico", {}).items()],
                 hide_index=True, width="stretch")
    st.subheader("Hidráulica liberada — origem simulado")
    if detail["link"] is None:
        st.info("Dados hidráulicos não disponíveis para este trecho neste instante.")
    else:
        link = detail["link"]
        hydraulic = [{"Grandeza": "Vazão (L/s)", "Valor": shown(link.get("flow_ls"))},
                     {"Grandeza": "Velocidade (m/s)", "Valor": shown(link.get("velocity_ms"))}]
        for node_id in (link["start_node_id"], link["end_node_id"]):
            hydraulic.append({"Grandeza": "Pressão no nó " + node_id + " (mca)",
                              "Valor": shown(detail["endpoints"].get(node_id, {}).get("pressure_mca"))})
        st.dataframe(hydraulic, hide_index=True, width="stretch")
    st.subheader("Histórico e inventário disponíveis — origem mock")
    st.caption("Inventário acústico sem medição. Sem leituras SCADA disponíveis.")
    if detail["history"]:
        for record in detail["history"]:
            with st.expander(record["kind"] + " · " + record["record_id"]):
                st.json(record["data"])
    else:
        st.info("Sem histórico disponível para este trecho no instante liberado.")


def main():
    st.set_page_config(page_title="AquaGraph | Rede Net3", layout="wide")
    st.markdown("""<style>
    .stApp {background:#071522;color:#e9f3fa}
    .stMainBlockContainer {padding-top:2rem;max-width:1700px}
    [data-testid="stVerticalBlockBorderWrapper"] {background:#0b2030;border-radius:12px}
    </style>""", unsafe_allow_html=True)
    st.title("AquaGraph · Centro operacional")
    st.caption("Monitoramento Net3 · Setor único · Hidráulica simulada EPANET/WNTR")
    st.info("Demonstração sintética. Os dados não representam operação real de concessionária.")
    service = NetworkQueryService()
    runs = service.replays()
    if not runs:
        st.warning("Nenhuma reprodução disponível. Prepare o replay pelo procedimento de integração.")
        return
    with st.expander("Opções técnicas da demonstração"):
        choices = [r["replay_id"] for r in runs]
        preferred = "net3-integracao-mocks-v1"
        replay = st.selectbox("Reprodução", choices,
                              index=choices.index(preferred) if preferred in choices else None,
                              key="replay_choice", placeholder="Selecione uma reprodução")
        if replay is None:
            st.info("Selecione uma reprodução disponível para abrir o monitoramento.")
            return
        datasets = service.datasets(replay)
        if not datasets:
            st.warning("Sem dataset visível: nenhuma amostra liberada ou cadastro ainda não importado.")
            return
        dataset = st.selectbox("Dataset complementar", datasets, key="dataset_choice")
        refresh = st.button("Atualizar consulta", key="refresh_snapshot")
    context = (replay, dataset)
    changed = st.session_state.get("monitoring_context") != context
    if changed or refresh or "monitoring_snapshot" not in st.session_state:
        st.session_state["monitoring_snapshot"] = service.snapshot(replay, dataset)
        st.session_state["monitoring_context"] = context
    if changed:
        st.session_state["selected_pipe"] = None
        st.session_state["detail_open"] = False
    snapshot = st.session_state["monitoring_snapshot"]
    sample = snapshot["sample"]
    if sample is None:
        st.warning("Nenhuma amostra liberada. A consulta não inicia nem avança o relógio.")
        return
    st.caption(f"Instante exibido: {sample['simulated_at']} · Amostra {sample['sample_index']} · Estado: {snapshot['status']['state']}")
    st.caption(f"Origem hidráulica: {sample['source']} · Disponibilizada em: {sample['available_at']}")
    st.caption("Mapa, ficha e detalhes usam este mesmo instante. Atualizar consulta carrega a última amostra liberada.")
    st.session_state.setdefault("detail_open", False)
    problems = [r for r in snapshot["records"] if r["sem_vinculo"] or r["conflito"]]
    if problems:
        with st.expander("Registros sem vínculo ou com conflito"):
            st.json(problems)
    assets = [r for r in snapshot["records"] if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"]]
    layout = {}
    try:
        layout = service.schematic_layout(sample["network_sha256"])
    except (OSError, ValueError, KeyError):
        st.warning("Traçado esquemático indisponível para esta referência. Use a consulta por lista.")
    pipe_ids = sorted(set(layout) | {r["trecho_id"] for r in assets})
    if not pipe_ids:
        st.warning("Nenhuma tubulação disponível neste contexto.")
        return
    st.session_state["allowed_pipe_ids"] = pipe_ids
    if st.session_state.get("selected_pipe") not in pipe_ids:
        st.session_state["selected_pipe"] = pipe_ids[0]
    selected = st.session_state["selected_pipe"]
    if st.session_state.get("detail_open"):
        st.button("Voltar ao mapa", key="back-map", on_click=set_detail, args=(False,))
        render_full_detail(snapshot, selected, layout)
        return
    map_column, card_column = st.columns([3, 1.25], gap="medium")
    with map_column:
        st.subheader("Mapa operacional")
        st.caption("Mapa esquemático da Net3 · traçado de desenho · sem fundo cartográfico")
        if layout:
            st.plotly_chart(map_figure(layout, selected), width="stretch", key="schematic-map",
                            on_select=select_from_map, selection_mode="points", config={"displayModeBar": False})
        else:
            st.info("Sem coordenadas de desenho válidas. Consulta por lista disponível.")
        st.caption("Clique na linha de uma tubulação para consultar sua ficha. Dourado: trecho selecionado.")
        st.session_state["pipe_choice"] = selected
        st.selectbox("Consulta alternativa por lista", pipe_ids, key="pipe_choice", on_change=select_from_list)
    with card_column:
        with st.container(border=True):
            st.subheader("Ficha rápida · " + selected)
            st.caption("Cadastro: origem mock · Hidráulica: origem simulado")
            st.dataframe(hydraulic_card(pipe_detail(snapshot, selected, layout)), hide_index=True, width="stretch")
            st.button("Ver mais opções", key="open-detail", on_click=set_detail, args=(True,))
            st.metric("Tubulações com cadastro visível", len(assets))


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração pelo procedimento documentado.")
