"""UI de consulta; todo acesso ao banco passa pelos serviços somente de leitura."""
from datetime import datetime
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import streamlit as st

from src.services.attention_service import pressure_attention
from src.services.network_query import NetworkQueryService, pipe_detail
from src.services.priority_service import prioritize
from src.services.risk_monitor import MODEL_ID as RISK_MODEL_ID
from src.ui import (assistant_panel, help_texts, live_monitor, maintenance_prioritizer, navigation,
                    priority_experiment_panel, risk_panel, scenario_entry, theme, ui_state)
from src.ui.schematic_map import legend_items, map_figure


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


def render_header(slot, status: dict | None, sample: dict | None, screen: str = "monitoramento", pill=None,
                  summary: dict | None = None):
    if screen == "simulacao":
        origin = st.session_state.get("scenario_origin") or {}
        # O título já diz qual é a tela; "paused" (âmbar) fica só para reprodução pausada.
        pills = [("", "Origem fixada · amostra " + str(origin.get("sample_index", "—"))),
                 ("synthetic", "Cenário hipotético — não altera a Tela 1")]
        show_header(slot, screen, theme.header("AquaGraph · Simulação e Testes de Rede",
                                               "Comparação referência × alternativa · WNTR/EPANET sob demanda", pills))
        return
    # Selo único de estado (ao vivo, chave desligada, serviço parado ou estado da reprodução).
    pills = [pill or live_monitor.status_pill(status, follow=False)]
    if sample is not None:
        pills.append(("", f"Snapshot exibido · amostra {sample['sample_index']}"))
    pills.append(("synthetic", "Dados sintéticos Net3 — não é telemetria real"))
    subtitle, detail = "Sistema Nervoso Digital da Água Urbana · Rede Net3 · setor único", ""
    if summary:
        # Números estáticos do modelo (antes uma fileira de métricas) no subtítulo; a ajuda fica no title.
        subtitle += (f" · {summary['pipes']} tubulações · {theme.number(summary['length_km'], 1)} km "
                     "(modelo Net3, não cadastro real)")
        detail = help_texts.KPI_PIPES + " " + help_texts.KPI_LENGTH
    show_header(slot, screen, theme.header("AquaGraph · Centro Operacional", subtitle, pills, detail))


HEADER_CACHE = "_aq_header:"  # último cabeçalho desenhado, por tela (session_state)
LIST_TTL_S = 5  # listas de reproduções e datasets: mudam raramente; nada nelas reflete a amostra exibida


def show_header(slot, screen: str, html: str):
    st.session_state[HEADER_CACHE + screen] = html
    slot.markdown(html, unsafe_allow_html=True)


def restore_header(slot, screen: str):
    """Revisão r2: `st.empty()` limpa o cabeçalho no início de cada execução e ele só voltava depois das
    consultas (~1 s sumido e o conteúdo subindo ~80 px a cada recarga ao vivo). Repõe o último cabeçalho
    desenhado já no início; a versão nova o substitui depois do snapshot."""
    cached = st.session_state.get(HEADER_CACHE + screen)
    if cached:
        slot.markdown(cached, unsafe_allow_html=True)


def session_cached(key: str, loader):
    """Cache curto por sessão para leituras que não dependem da amostra exibida (abrir/fechar um expander
    com estado recarrega a página inteira). Uma sessão nova sempre lê do banco."""
    now = time.monotonic()
    hit = st.session_state.get(key)
    if hit is not None and now - hit[0] < LIST_TTL_S:
        return hit[1]
    value = loader()
    st.session_state[key] = (now, value)
    return value


def technical_caption(snapshot: dict) -> str:
    """Legenda técnica completa do instante exibido (fica em "Opções técnicas")."""
    sample, state = snapshot["sample"], (snapshot.get("status") or {}).get("state")
    return (f"Instante exibido: {theme.instant(sample['simulated_at'])} · Amostra {sample['sample_index']} · Estado: "
            f"{live_monitor.STATE_LABEL.get(state, state or 'indisponível')} · Origem hidráulica: {sample['source']} · "
            f"Disponibilizada em: {theme.instant(sample['available_at'], seconds=True)} · Mapa, ficha e detalhes usam "
            "este mesmo instante; ao vivo ou Atualizar consulta carregam a última amostra liberada.")


def render_search(attention: dict, overview: dict | None):
    """Área de busca: banner F04 do instante exibido + prioridade de ocorrência gravada, num só bloco.

    Um só conjunto de botões de trecho candidato (F04 e, se diferirem, os da avaliação gravada).
    """
    recorded_html, recorded = risk_panel.operational(overview)
    st.markdown(theme.section("Área de busca", "ponto de atenção F04 · área de busca, não ponto exato"),
                unsafe_allow_html=True)
    candidates = []
    if attention["status"] == "indisponivel":
        st.markdown(theme.alert("Ponto de atenção investigativo indisponível", attention["reason"] +
                                " A consulta não inicia nem avança o relógio.", "Heurística descritiva", neutral=True,
                                extra=recorded_html), unsafe_allow_html=True)
    elif attention["status"] == "sem_desvio_relevante":
        st.markdown(theme.alert("Sem ponto de atenção no instante exibido",
                                f"Nenhuma junção com queda de pressão acima do limiar heurístico de "
                                f"{theme.number(attention['threshold_mca'], 1)} mca em relação à média das "
                                f"{attention['released_samples']} amostras liberadas.", "Heurística descritiva",
                                neutral=True, extra=recorded_html), unsafe_allow_html=True)
    else:
        candidates = attention["candidate_pipes"]
        node = attention["node_id"]
        area = ("área não calculada" if attention["search_km"] is None else
                f"{theme.number(attention['search_km'], 2)} km de {theme.number(attention['total_km'], 1)} km")
        reach = f"{len(candidates)} trecho(s) candidato(s) adjacentes ao nó {node} · {area}"
        levels = theme.chips([
            ("A", "Nível A — por setor · Alcançado", "ok", "Net3 · setor único do MVP (DEC-016)."),
            ("B", "Nível B — por trecho: área de busca delimitada · " + ("Alcançado" if candidates else "Não sustentado"),
             "ok" if candidates else "out", reach + "."),
            ("C", "Nível C — ponto exato · Fora do escopo", "out", "Ponto exato na tubulação."),
        ])
        st.markdown(theme.alert(
            f"Ponto de atenção investigativo · nó {node}",
            f"Maior queda de pressão em relação à média das {attention['released_samples']} amostras liberadas: "
            f"{theme.signed(attention['deviation_mca'])} mca (atual {theme.number(attention['pressure_mca'])} · média "
            f"{theme.number(attention['mean_pressure_mca'])} mca). Área de busca: {reach}. Anomalia descritiva — não é "
            "vazamento confirmado nem detecção F10; a série Net3 de referência não contém vazamento injetado.",
            "Heurística descritiva", kind="search", extra=levels + recorded_html), unsafe_allow_html=True)
    st.caption(help_texts.attention())
    pipes = list(dict.fromkeys([*candidates, *recorded]))
    if pipes:
        with st.container(horizontal=True, gap="small", key="aq-search-pipes"):
            for ident in pipes:
                st.button("Inspecionar trecho " + ident, key="candidate-" + ident, on_click=select_pipe, args=(ident,),
                          width="content")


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
        theme.table(rows)
        st.caption("Estimativas sintéticas, não cadastro real.")
        st.markdown(theme.section("Modelo hidráulico de referência — origem Net3"), unsafe_allow_html=True)
        theme.table([{"Campo": readable(k, MODEL_FIELDS), "Valor": display(v)}
                      for k, v in asset.get("modelo_hidraulico", {}).items()])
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
            theme.table(hydraulic)
        st.markdown(theme.section("Histórico e inventário disponíveis — origem mock"), unsafe_allow_html=True)
        st.caption("Inventário acústico sem medição. Sem leituras SCADA disponíveis.")
        if detail["history"]:
            for record in detail["history"]:
                with st.expander(record["kind"] + " · " + record["record_id"]):
                    st.json(record["data"])
        else:
            st.info("Sem histórico disponível para este trecho no instante liberado.")


def render_quick_card(snapshot, selected, layout, assets):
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
            theme.table(hydraulic_card(detail))
        st.caption(f"Tubulações com cadastro visível: {len(assets)}")


def render_evolution(service, replay, snapshot, selected, layout):
    """Evolução do trecho selecionado, sob o mapa (coluna larga): equilibra as duas colunas da linha do mapa."""
    node_ids = pipe_detail(snapshot, selected, layout)["node_ids"]
    if node_ids:
        live_monitor.render_history(service, replay, selected, node_ids, snapshot["sample"])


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


def render_problems(snapshot: dict):
    problems = [r for r in snapshot["records"] if r["sem_vinculo"] or r["conflito"]]
    if problems:
        with ui_state.tracked_expander("Registros sem vínculo ou com conflito", "exp_problems"):
            st.json(problems)


def render_map(layout, nodes, selected, attention, evaluations, pipe_ids):
    """Mapa à esquerda da linha principal: título e camada F07 numa linha, legenda em chips do modo ativo."""
    with st.container(horizontal=True, vertical_alignment="center", gap="medium", key="aq-map-head"):
        # Nota curta: título e chave da camada F07 cabem numa linha (~720 px a 1440).
        st.markdown(theme.section("Mapa operacional", "Net3 · esquemático, sem fundo cartográfico"),
                    unsafe_allow_html=True, width="content")
        priority_layer = st.toggle("Camada de prioridade preventiva (F07)", key="priority_layer", persist_state="session",
                                   help=help_texts.PRIORITY_LAYER)
    searching = attention["status"] == "atencao"
    if layout:
        st.plotly_chart(map_figure(layout, selected, nodes=nodes, candidates=attention.get("candidate_pipes", ()),
                                   attention_node=attention.get("node_id") if searching else None,
                                   priority=maintenance_prioritizer.layer(evaluations) if priority_layer else None),
                        width="stretch", key="schematic-map", on_select=select_from_map, selection_mode="points",
                        config={"displayModeBar": False})
    else:
        st.info("Sem coordenadas de desenho válidas. Consulta por lista disponível.")
    st.markdown(theme.legend(legend_items(bool(priority_layer), searching)), unsafe_allow_html=True)
    st.caption(help_texts.MAP_HINT)
    st.session_state["pipe_choice"] = selected
    st.selectbox("Consulta alternativa por lista", pipe_ids, key="pipe_choice", on_change=select_from_list,
                 persist_state="session")


def centro_operacional():
    """Seção 1 do menu: Tela 1 (monitoramento) e Tela 2 (simulação), como antes da navegação (DEC-031)."""
    st.set_page_config(page_title="AquaGraph | Centro Operacional", layout="wide")
    service = NetworkQueryService()
    # Cabeçalho reservado no topo e preenchido após a consulta do snapshot desta execução.
    header_slot = st.empty()
    restore_header(header_slot, "simulacao" if st.session_state.get("screen") == "simulacao" else "monitoramento")
    if st.session_state.get("screen") == "simulacao":
        # Widgets da Tela 1 não são desenhados aqui; persist_state="session" conserva seus valores no retorno.
        render_header(header_slot, None, None, "simulacao")
        render_scenario(service)
        return
    runs = session_cached("_aq_runs", service.replays)
    # O cabeçalho só é redesenhado depois do snapshot (sem piscar "indisponível" a cada recarga).
    # Ordem da Tela 1 (TUI-02 P1.1): cabeçalho → nota sintética → linha de controles (ao vivo, opções, ajuda) →
    # status ao vivo → nível gravado → linha do mapa (mapa | área de busca, ficha, evolução) → listas, F07, RF
    # e limitações. Objetivo: nível, mapa e ficha na primeira dobra a 1440 × 900.
    st.markdown(theme.note("Demonstração sintética. Os dados não representam operação real de concessionária."),
                unsafe_allow_html=True)
    # Alinhamento no topo: com "center", abrir o Glossário (coluna alta) empurrava a chave ao vivo e os
    # outros expanders para o meio da coluna aberta, ~1.500 px abaixo.
    follow_column, options_column, guide_column, terms_column = st.columns([0.85, 1.25, 1, 1], gap="small",
                                                                           vertical_alignment="top")
    help_texts.render_screen_help("monitoramento", (guide_column, terms_column))
    if not runs:
        render_header(header_slot, None, None)
        st.warning("Nenhuma reprodução disponível. Prepare o replay pelo procedimento de integração.")
        return
    # Popover: abre por cima do conteúdo, sem empurrar a página (pedido de 10/11).
    with options_column, st.popover("Opções técnicas da demonstração", icon=":material/tune:", width="stretch"):
        choices = [r["replay_id"] for r in runs]
        # Padrão: reprodução em execução mais recente; senão a de integração. Valor já presente na
        # sessão (inclusive ao voltar da Tela 2) prevalece sobre o padrão.
        preferred = live_monitor.default_replay(runs)
        default = {} if "replay_choice" in st.session_state else {
            "index": choices.index(preferred) if preferred in choices else None}
        # persist_state="session": a escolha sobrevive à Tela 2 e à consulta detalhada (widget não desenhado);
        # sem isso o navegador recriava o widget no padrão e a recarga ao vivo trocava a reprodução.
        replay = st.selectbox("Reprodução", choices, key="replay_choice", placeholder="Selecione uma reprodução",
                              help=help_texts.REPLAY_CHOICE, persist_state="session", **default)
        if replay is None:
            render_header(header_slot, None, None)
            st.info("Selecione uma reprodução disponível para abrir o monitoramento.")
            return
        datasets = session_cached("_aq_datasets:" + replay, lambda: service.datasets(replay))
        if not datasets:
            render_header(header_slot, None, None)
            st.warning("Sem dataset visível: nenhuma amostra liberada ou cadastro ainda não importado.")
            return
        dataset = st.selectbox("Dataset complementar", datasets, key="dataset_choice", help=help_texts.DATASET_CHOICE,
                               persist_state="session")
        refresh = st.button("Atualizar consulta", key="refresh_snapshot", help=help_texts.REFRESH)
        technical = st.empty()  # legenda técnica completa do instante, preenchida depois do snapshot
        if st.session_state.get("_aq_technical"):
            technical.caption(st.session_state["_aq_technical"])  # mantém o texto durante a recarga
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
    # Traçado e resumo (cache por hash do INP) antes do cabeçalho: os números do modelo vão no subtítulo.
    layout, nodes, summary, drawing_failed = {}, {}, None, False
    if sample is not None:
        try:
            layout = service.schematic_layout(sample["network_sha256"])
            nodes = service.schematic_nodes(sample["network_sha256"])
            summary = service.network_summary(sample["network_sha256"])
        except (OSError, ValueError, KeyError):
            drawing_failed = True
    # Avaliação mostrada pelo painel: o fragmento recarrega quando sai uma avaliação mais nova.
    overview = risk_panel.load(service, replay, RISK_MODEL_ID, sample["sample_index"]) if sample else None
    stalled = None if status is None else bool(status.get("stalled"))
    view = live_monitor.shown_view(snapshot, risk_panel.shown_assessment(overview) if sample else None, stalled)
    render_header(header_slot, snapshot["status"], sample,
                  pill=live_monitor.status_pill(snapshot["status"], follow, bool(stalled)), summary=summary)
    # Criado só depois das consultas: durante a recarga a versão anterior fica no lugar (sem salto).
    status_column = st.container(key="aq-live-status")  # linha curta do instante + texto do acompanhamento
    with status_column:
        if sample is not None:
            # Linha curta fora de "Opções técnicas"; a legenda completa (origem, disponibilização) fica lá.
            st.caption(f"Instante exibido {theme.instant(sample['simulated_at'])} · amostra {sample['sample_index']} · mapa, "
                       "ficha e detalhes usam este instante.", help=help_texts.instant_line(snapshot["status"]))
        live_monitor.render_status(service, replay, view, follow, RISK_MODEL_ID)
    if sample is None:
        st.warning("Nenhuma amostra liberada. A consulta não inicia nem avança o relógio.")
        return
    st.session_state["_aq_technical"] = technical_caption(snapshot)
    technical.caption(st.session_state["_aq_technical"])
    if drawing_failed:
        st.warning("Traçado esquemático indisponível para esta referência. Use a consulta por lista.")
    st.session_state.setdefault("detail_open", False)
    assets = [r for r in snapshot["records"] if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"]]
    pipe_ids = sorted(set(layout) | {r["trecho_id"] for r in assets})
    if not pipe_ids:
        st.warning("Nenhuma tubulação disponível neste contexto.")
        return
    st.session_state["allowed_pipe_ids"] = pipe_ids
    if st.session_state.get("selected_pipe") not in pipe_ids:
        st.session_state["selected_pipe"] = pipe_ids[0]
    if st.session_state.get("detail_open"):
        st.button("Voltar ao mapa", key="back-map", on_click=set_detail, args=(False,))
        render_full_detail(snapshot, st.session_state["selected_pipe"], layout)
        render_problems(snapshot)
        return
    risk_panel.render_band(overview, sample["sample_index"])
    attention = pressure_attention(snapshot, layout, (summary or {}).get("lengths_m"))
    evaluations = prioritize(snapshot, layout, dataset)
    selected = st.session_state["selected_pipe"]
    # Mapa e, logo abaixo, a evolução do trecho (coluna larga); à direita, área de busca e ficha. Antes a
    # evolução ficava à direita e sobrava um vão de ~900 px sob o mapa (pedido de 10/11, DEC-031).
    map_column, side_column = st.columns([2.3, 1.7], gap="medium")
    with map_column:
        render_map(layout, nodes, selected, attention, evaluations, pipe_ids)
        render_evolution(service, replay, snapshot, selected, layout)
    with side_column:
        render_search(attention, overview)
        render_quick_card(snapshot, selected, layout, assets)
    risk_panel.render_lists(overview)
    maintenance_prioritizer.render(evaluations)
    priority_experiment_panel.render(snapshot, selected, layout)
    risk_panel.render_limits(overview)
    render_problems(snapshot)


def main():
    """Entrada do aplicativo: tema, menu lateral com as três seções, rodapé e o botão do assistente (F09)."""
    st.set_page_config(page_title="AquaGraph", layout="wide", initial_sidebar_state="expanded")
    st.markdown(theme.CSS, unsafe_allow_html=True)
    page = navigation.build(centro_operacional)
    section = navigation.section_key(page)
    assistant_panel.apply_pending(section)  # ações da última resposta, antes de qualquer widget da página
    assistant = assistant_panel.slot()  # lugar fixo do assistente na árvore (preenchido depois da página)
    page.run()
    navigation.render_footer()  # depois da página: mostra a amostra que ela acabou de exibir
    assistant_panel.render(section, assistant)  # botão discreto no canto inferior direito e copiloto (fechado)


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, KeyError):
        st.error("Não foi possível consultar a integração local. Verifique o PostgreSQL e a migração pelo procedimento documentado.")
