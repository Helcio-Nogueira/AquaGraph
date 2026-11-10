"""TAV-05: acompanhamento ao vivo da Tela 1 — apenas apresentação e consulta de leitura.

Um fragmento leve consulta a cada ~2 s só o estado/cursor da reprodução pelo papel
leitor; quando sai amostra nova (ou o estado muda), recarrega a página inteira. Nunca
avança o relógio nem escreve no banco: a liberação continua com o worker agendado.
"""
from datetime import datetime

import plotly.graph_objects as go
import streamlit as st

from src.ui import theme

POLL_SECONDS = 2
PREFERRED_REPLAY = "net3-integracao-mocks-v1"
FOLLOW_KEY = "live_follow"
HISTORY_SAMPLES = 24


def default_replay(runs: list[dict]) -> str | None:
    """Reprodução em execução iniciada mais recentemente; senão a de integração; senão nenhuma."""
    running = [run for run in runs if run.get("state") == "executando" and run.get("started_at")]
    if running:
        return max(running, key=lambda run: (datetime.fromisoformat(run["started_at"]), run["replay_id"]))["replay_id"]
    return PREFERRED_REPLAY if any(run["replay_id"] == PREFERRED_REPLAY for run in runs) else None


def is_stale(status: dict | None, snapshot: dict | None) -> bool:
    """Há amostra nova ou mudança de estado em relação ao snapshot exibido."""
    if status is None or snapshot is None:
        return False
    shown = snapshot.get("sample") or {}
    return (status["cursor"] != shown.get("sample_index", -1)
            or status["state"] != (snapshot.get("status") or {}).get("state"))


def reload_due(service, replay: str, snapshot: dict | None) -> bool:
    """Consulta leve do cursor; falha transitória não derruba a página (mantém o instante exibido)."""
    try:
        return is_stale(service.run_status(replay), snapshot)
    except (OSError, RuntimeError, ValueError):
        return False


def follow_toggle(replay: str, run: dict | None) -> bool:
    """Chave "Acompanhar ao vivo": ligada por padrão ao escolher reprodução em execução."""
    if st.session_state.get("live_follow_for") != replay:
        st.session_state[FOLLOW_KEY] = (run or {}).get("state") == "executando"
        st.session_state["live_follow_for"] = replay
    return st.toggle("Acompanhar ao vivo", key=FOLLOW_KEY,
                     help="Consulta o cursor da reprodução a cada ~2 s e carrega a amostra nova assim que é "
                          "liberada. Não avança o relógio. Desligado, vale o botão “Atualizar consulta”.")


def _seconds(value: float | None) -> str:
    return "—" if value is None else f"{round(value):d} s"


def _timing(status: dict) -> str:
    since, upcoming = status.get("since_release_s"), status.get("next_release_in_s")
    text = f"Última amostra liberada há {_seconds(since)}"
    if upcoming is not None:
        text += (" · próxima a qualquer instante" if upcoming < 1 else f" · próxima em ~{_seconds(upcoming)}")
        text += " (estimativa; o agendador pode atrasar cerca de 2 s)"
    return text + ". A consulta não avança o relógio."


@st.fragment(run_every=POLL_SECONDS)
def _poll(service, replay: str, snapshot: dict):
    try:
        status = service.run_status(replay)
    except (OSError, RuntimeError, ValueError):
        st.caption("Acompanhamento ao vivo: banco temporariamente indisponível; nova tentativa em ~2 s.")
        return
    if is_stale(status, snapshot):
        st.session_state["live_reload"] = True
        st.rerun()  # página inteira: mapa, ficha, painel e cabeçalho no mesmo instante
    st.caption(_timing(status or {}))


def render_status(service, replay: str, snapshot: dict, follow: bool):
    state = (snapshot.get("status") or {}).get("state")
    if not follow:
        st.caption("Acompanhamento ao vivo desligado: o instante exibido fica fixo até “Atualizar consulta”.")
    elif state == "executando":
        _poll(service, replay, snapshot)
    else:
        st.caption(f"Reprodução {state or 'indisponível'}: acompanhamento ao vivo parado, sem novas consultas "
                   "automáticas. Retomar a reprodução e usar “Atualizar consulta”.")


def live_pill(status: dict | None, follow: bool):
    """Selo do cabeçalho enquanto acompanha uma reprodução em execução."""
    if not follow or (status or {}).get("state") != "executando":
        return None
    seconds = status.get("seconds_per_hour")
    return ("live", f"Ao vivo · 1 h simulada a cada {seconds} s") if seconds else ("live", "Ao vivo")


def history_figure(history: dict) -> go.Figure:
    """Vazão e pressões das pontas nas amostras liberadas até o instante exibido (valores já consultados)."""
    points = history["points"]
    # Eixo de datas (instantes simulados reais): ticks curtos sem sobrepor nem fundir horários repetidos.
    labels = [point["simulated_at"] for point in points]
    figure = go.Figure()
    figure.add_trace(go.Scatter(x=labels, y=[point["flow_ls"] for point in points], name="Vazão (L/s)",
                                line={"color": theme.PIPE, "width": 2}, mode="lines+markers", marker={"size": 4}))
    colors = (theme.SELECTED, theme.CANDIDATE)
    for color, node in zip(colors, history["node_ids"]):
        figure.add_trace(go.Scatter(x=labels, y=[point["pressures"].get(node) for point in points],
                                    name=f"Pressão nó {node} (mca)", yaxis="y2",
                                    line={"color": color, "width": 1.5, "dash": "dot"}, mode="lines"))
    figure.update_layout(height=210, margin={"l": 4, "r": 4, "t": 4, "b": 4}, paper_bgcolor=theme.MAP_BACKGROUND,
                         plot_bgcolor=theme.MAP_BACKGROUND, font={"color": "#cfe6f3", "size": 10},
                         legend={"orientation": "h", "y": -0.25, "font": {"size": 9}},
                         yaxis={"title": "L/s", "gridcolor": "#15344a"},
                         yaxis2={"title": "mca", "overlaying": "y", "side": "right", "showgrid": False},
                         xaxis={"gridcolor": "#15344a", "nticks": 4, "type": "date", "tickformat": "%d/%m %Hh",
                                "tickangle": 0},
                         hovermode="x unified")
    return figure


def render_history(service, replay: str, pipe_id: str, node_ids: list[str], sample: dict):
    st.markdown(theme.section("Evolução nas amostras liberadas",
                              f"até a amostra {sample['sample_index']} · últimas {HISTORY_SAMPLES}"), unsafe_allow_html=True)
    try:
        history = service.pipe_history(replay, pipe_id, node_ids, sample["sample_index"], HISTORY_SAMPLES)
    except (OSError, RuntimeError, ValueError):
        st.info("Evolução do trecho indisponível nesta consulta.")
        return
    if len(history["points"]) < 2:
        st.caption("A evolução aparece a partir da segunda amostra liberada.")
        return
    st.plotly_chart(history_figure(history), width="stretch", key="pipe-history", config={"displayModeBar": False})
    st.caption("Somente amostras já liberadas até o instante exibido; nenhuma amostra futura é lida.")
