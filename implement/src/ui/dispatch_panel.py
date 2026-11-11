"""Seção 3 · Envio de equipes (DEC-031) — apenas apresentação de `src/services/dispatch_service.py`.

"Agora" (avaliação agendada gravada, ocorrência) e "Planejado" (ranking F07, preventiva) ficam em listas
separadas. Não há cadastro de equipes: nenhum nome de equipe, tempo de deslocamento ou recurso é mostrado.
Cada destino tem "Enviar equipe" para o celular da equipe (demonstração mobile, `field_panel`); as listas
recarregam sozinhas para mostrar a etapa que a equipe informa no celular.
"""
import streamlit as st

from src.services import field_dispatch
from src.services.dispatch_service import RULE, dispatch
from src.services.priority_service import prioritize
from src.ui import field_panel, navigation, section_context, theme
from src.ui.risk_panel import LEVEL_STYLE
from src.ui.schematic_map import dispatch_legend, map_figure

HELP_NOW = "Vem da avaliação agendada gravada até a amostra exibida (limiares da DEC-029)."
HELP_PLANNED = "Primeiras posições do índice F07 (heurística v2, 12 meses). Não é probabilidade de falha."
FIELD_REFRESH_S = 3  # etapa informada no celular aparece no cartão sem recarregar a página


def _now_texts(order: dict) -> tuple[str, str]:
    area = ("área não calculada" if order["search_km"] is None else
            f"{theme.number(order['search_km'], 2)} km de busca")
    place = f"Nó {order['node_id']} · trechos {', '.join(order['candidate_pipes']) or '—'} · {area}"
    reason = ("Queda de pressão não calculada" if order["drop_mca"] is None else
              f"Queda de {theme.number(order['drop_mca'], 2)} mca abaixo da média")
    return place, reason


def _planned_texts(item: dict) -> tuple[str, str]:
    place = f"Trecho {item['pipe_id']}" + (" · também na área de busca" if item["in_search_area"] else "")
    return place, f"Índice {theme.number(item['score'], 3)} · incerteza {item['uncertainty']}"


def _now_card(order: dict) -> str:
    style = LEVEL_STYLE.get(order["priority"], "neutral")
    place, reason = _now_texts(order)
    return theme.order_card(style, order["priority_label"], theme.RISK_BADGE.get(style, "out"),
                            "Verificação na área de busca", [("Local", place), ("Motivo", reason)],
                            action=order["action"], note=order["notice"])


def _planned_card(item: dict) -> str:
    category = theme.F07_LABEL.get(item["category"], item["category"])
    place, reason = _planned_texts(item)
    return theme.order_card("f07-" + item["category"], f"{item['position']}º · {category}", "f07-" + item["category"],
                            place, [("Motivo", reason), ("Ação", item["action"])], detail=item["recommendation"])


def send_to_field(destination: str) -> tuple[dict, bool]:
    """Envio pedido pelo assistente (modo Agir): o mesmo chamado do botão "Enviar equipe" desta seção.

    destination: "ocorrencia" (ordem Agora), nó ou trecho da área de busca, ou trecho da lista planejada.
    LookupError quando o destino não está entre os que a seção mostra na amostra exibida."""
    context = section_context.load()
    if not context["ok"]:
        raise LookupError(context["reason"])
    sample = context["sample"]
    evaluations = prioritize(context["snapshot"], context["layout"], context["dataset"])
    result = dispatch(context["overview"], sample["sample_index"], evaluations)
    target = str(destination or "").strip()
    payload = None
    for order in result["now"]["orders"]:
        if target in ("ocorrencia", str(order["node_id"]), *order["candidate_pipes"]):
            payload = field_panel.now_payload(order, sample, *_now_texts(order),
                                              LEVEL_STYLE.get(order["priority"], "neutral"))
            break
    else:
        for item in result["planned"]["items"]:
            if target == item["pipe_id"]:
                payload = field_panel.planned_payload(item, sample, *_planned_texts(item))
                break
    if payload is None:
        if target == "ocorrencia":
            raise LookupError("sem ocorrência para envio na amostra exibida")
        raise LookupError(f"trecho {target} não está entre os destinos de Envio de equipes")
    network = field_dispatch.network_frame(context["layout"] or {}, context["nodes"])
    return field_dispatch.send(payload, network)


@st.fragment(run_every=FIELD_REFRESH_S)
def _render_lists(result: dict, sample: dict, network: dict):
    try:
        calls = field_dispatch.calls()
    except (OSError, ValueError):
        calls = []
    field_panel.phone_box(calls)
    now = result["now"]
    st.markdown(theme.section("Agora · ocorrência", "avaliação agendada gravada"), unsafe_allow_html=True)
    st.caption("Para onde enviar uma verificação neste instante.", help=HELP_NOW)
    if now["orders"]:
        for order in now["orders"]:
            style = LEVEL_STYLE.get(order["priority"], "neutral")
            with st.container(key=f"aq-ord-now-{order['node_id']}"):
                st.markdown(_now_card(order), unsafe_allow_html=True)
                payload = field_panel.now_payload(order, sample, *_now_texts(order), style)
                field_panel.action_bar(f"now-{order['node_id']}", style, payload, network, calls)
    else:
        st.markdown(theme.alert("Sem envio urgente", now["message"], "Avaliação agendada", kind="neutral"),
                    unsafe_allow_html=True)
    st.markdown(theme.section("Planejado · preventiva", "ranking F07 · 12 meses"), unsafe_allow_html=True)
    st.caption("Lista separada: não soma à ocorrência.", help=HELP_PLANNED)
    items = result["planned"]["items"]
    if items:
        for item in items:
            with st.container(key=f"aq-ord-plan-{item['pipe_id']}"):
                st.markdown(_planned_card(item), unsafe_allow_html=True)
                payload = field_panel.planned_payload(item, sample, *_planned_texts(item))
                field_panel.action_bar(f"plan-{item['pipe_id']}", f"f07-{item['category']}", payload, network,
                                       calls)
    else:
        st.info("Sem trechos avaliáveis no snapshot exibido.")


def _render_map(context: dict, result: dict):
    orders = result["now"]["orders"]
    search = [pipe for order in orders for pipe in order["candidate_pipes"]]
    planned = result["planned"]["items"]
    priority = {item["pipe_id"]: (item["category"], item["elevated"]) for item in planned}
    st.markdown(theme.section("Mapa dos destinos", "Net3 · esquemático"), unsafe_allow_html=True)
    if context["layout"]:
        st.plotly_chart(map_figure(context["layout"], None, nodes=context["nodes"], candidates=search,
                                   attention_node=orders[0]["node_id"] if orders else None, priority=priority,
                                   height=640),
                        width="stretch", key="dispatch-map", config={"displayModeBar": False})
    st.markdown(theme.legend(dispatch_legend(bool(search), [item["category"] for item in planned],
                                             any(item["elevated"] for item in planned))), unsafe_allow_html=True)
    targets = list(dict.fromkeys([*search, *(item["pipe_id"] for item in planned)]))
    if targets:
        with st.container(horizontal=True, vertical_alignment="bottom", gap="small", key="aq-dispatch-go"):
            choice = st.selectbox("Destino", targets, key="dispatch_target", width="stretch",
                                  format_func=lambda pipe: ("Agora · trecho " if pipe in search else "Planejado · trecho ") + pipe)
            if st.button("Ver no Centro Operacional", key="dispatch-open", icon=":material/map:", width="content",
                         help="Seleciona o trecho no mapa do Centro Operacional."):
                navigation.open_home_at(choice)


def render():
    st.set_page_config(page_title="AquaGraph | Envio de equipes", layout="wide")
    try:
        context = section_context.load()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração.")
        return
    pills = [("synthetic", "Dados sintéticos Net3 — não é telemetria real")]
    if not context["ok"]:
        st.markdown(theme.header("AquaGraph · Envio de equipes", "Rede Net3", pills), unsafe_allow_html=True)
        st.info(context["reason"])
        return
    sample = context["sample"]
    st.markdown(theme.header("AquaGraph · Envio de equipes", "Para onde enviar equipes · ocorrência e manutenção planejada",
                             [("", f"Amostra exibida · {sample['sample_index']}"), *pills]), unsafe_allow_html=True)
    st.caption(section_context.caption(context) + " · sem cadastro de equipes: só destinos e ações.", help=RULE)
    evaluations = prioritize(context["snapshot"], context["layout"], context["dataset"])
    result = dispatch(context["overview"], sample["sample_index"], evaluations)
    lists_column, map_column = st.columns([1, 1.15], gap="medium")
    network = field_dispatch.network_frame(context["layout"] or {}, context["nodes"])
    with lists_column:
        _render_lists(result, sample, network)
    with map_column:
        _render_map(context, result)
