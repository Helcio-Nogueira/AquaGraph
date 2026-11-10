"""TAV-05: acompanhamento ao vivo da Tela 1 — apenas apresentação e consulta de leitura.

Um fragmento leve consulta a cada ~2 s só o estado da reprodução pelo papel leitor
(cursor, estado, última avaliação gravada e indício de serviço parado); quando algo
muda em relação ao que a página exibe, recarrega a página inteira. Nunca avança o
relógio nem escreve no banco: a liberação continua com o worker agendado.
"""
from datetime import datetime, timezone

import plotly.graph_objects as go
import streamlit as st

from src.ui import theme

POLL_SECONDS = 2
PREFERRED_REPLAY = "net3-integracao-mocks-v1"
FOLLOW_KEY = "live_follow"
HISTORY_SAMPLES = 24
# Reprodução "ativa" para o padrão: o worker atualiza last_real_at a cada tick (1–2 s) enquanto o serviço roda.
RECENT_ACTIVITY_S = 30
CLOCK_SKEW_S = 5
STATE_LABEL = {"executando": "em execução", "pausada": "pausada", "concluida": "concluída", "falhou": "falhou",
               "pendente": "pendente"}


def default_replay(runs: list[dict], now: datetime | None = None) -> str | None:
    """Reprodução em execução com atividade recente do worker, a iniciada por último; senão a de integração.

    Reprodução que ficou `executando` sem serviço (Ctrl+C no serve, teste interrompido) não vira
    padrão: sem tick, `last_real_at` envelhece. Instante futuro (relógio de teste) também não conta.
    """
    now = now or datetime.now(timezone.utc)

    def active(run):
        if run.get("state") != "executando" or not run.get("started_at") or not run.get("last_real_at"):
            return False
        age = (now - datetime.fromisoformat(run["last_real_at"])).total_seconds()
        return -CLOCK_SKEW_S <= age <= RECENT_ACTIVITY_S

    running = [run for run in runs if active(run)]
    if running:
        return max(running, key=lambda run: (datetime.fromisoformat(run["started_at"]), run["replay_id"]))["replay_id"]
    return PREFERRED_REPLAY if any(run["replay_id"] == PREFERRED_REPLAY for run in runs) else None


def shown_view(snapshot: dict | None, assessed: int | None = None, stalled: bool | None = None) -> dict:
    """O que a página exibe: amostra, estado e, quando conhecidos, avaliação mostrada e indício de parada."""
    view = {"cursor": ((snapshot or {}).get("sample") or {}).get("sample_index", -1),
            "state": ((snapshot or {}).get("status") or {}).get("state")}
    if assessed is not None:
        view["assessed"] = assessed
    if stalled is not None:
        view["stalled"] = stalled
    return view


def is_stale(status: dict | None, view: dict | None) -> bool:
    """Amostra nova, mudança de estado, avaliação nova gravada ou mudança no indício de serviço parado."""
    if status is None or view is None:
        return False
    if status["cursor"] != view["cursor"] or status["state"] != view["state"]:
        return True
    latest = status.get("latest_assessed")
    if "assessed" in view and (-1 if latest is None else latest) > view["assessed"]:
        return True
    return "stalled" in view and bool(status.get("stalled")) != view["stalled"]


def read_status(service, replay: str, model_id: str | None = None) -> dict | None:
    """Consulta leve; falha transitória devolve None e a página mantém o instante exibido."""
    try:
        return service.run_status(replay, model_id)
    except (OSError, RuntimeError, ValueError):
        return None


def follow_toggle(replay: str, run: dict | None) -> bool:
    """Chave "Acompanhar ao vivo": ligada por padrão ao escolher reprodução em execução."""
    if st.session_state.get("live_follow_for") != replay:
        st.session_state[FOLLOW_KEY] = (run or {}).get("state") == "executando"
        st.session_state["live_follow_for"] = replay
    # persist_state="page": o valor sobrevive à Tela 2 e à consulta detalhada (widget não desenhado).
    return st.toggle("Acompanhar ao vivo", key=FOLLOW_KEY, persist_state="page",
                     help="Consulta o cursor da reprodução a cada ~2 s e carrega a amostra nova assim que é "
                          "liberada. Não avança o relógio. Desligado, vale o botão “Atualizar consulta”.")


def status_pill(status: dict | None, follow: bool, stalled: bool = False) -> tuple[str, str]:
    """Selo único do cabeçalho, coerente com o estado real e com a chave."""
    state = (status or {}).get("state")
    if state != "executando":
        return ("paused", "Monitoramento Operacional · reprodução " + STATE_LABEL.get(state, state or "indisponível"))
    if not follow:
        return ("paused", "Reprodução em execução · acompanhamento ao vivo desligado")
    if stalled:
        return ("paused", "Ao vivo · sem amostra nova — serviço de reprodução parado?")
    seconds = status.get("seconds_per_hour")
    return ("live", f"Ao vivo · 1 h simulada a cada {seconds} s" if seconds else "Ao vivo")


def _seconds(value: float | None) -> str:
    return "—" if value is None else f"{round(value):d} s"


def timing_text(status: dict) -> str:
    since, upcoming = status.get("since_release_s"), status.get("next_release_in_s")
    if status.get("stalled"):
        return (f"Sem amostra nova há {_seconds(since)} (esperada a cada {status.get('seconds_per_hour')} s): o serviço "
                "de reprodução (replay_db.py serve ou demo_ao_vivo.py) pode estar parado. A tela só consulta; não "
                "avança o relógio.")
    text = f"Última amostra liberada há {_seconds(since)}"
    if upcoming is not None:
        text += (" · próxima a qualquer instante" if upcoming < 1 else f" · próxima em ~{_seconds(upcoming)}")
        text += " (estimativa; o agendador pode atrasar cerca de 2 s)"
    return text + ". A consulta não avança o relógio."


def poll_decision(service, replay: str, view: dict, model_id: str | None) -> tuple[str, str]:
    """Uma consulta do fragmento: ("reload", "") quando a página está desatualizada, senão ("show", texto)."""
    status = read_status(service, replay, model_id)
    if status is None:
        return "show", "Acompanhamento ao vivo: banco temporariamente indisponível; nova tentativa em ~2 s."
    if is_stale(status, view):
        return "reload", ""
    return "show", timing_text(status)


@st.fragment(run_every=POLL_SECONDS)
def _poll(service, replay: str, view: dict, model_id: str | None):
    action, text = poll_decision(service, replay, view, model_id)
    if action == "reload":
        st.session_state["live_reload"] = True
        st.rerun()  # página inteira: mapa, ficha, painel e cabeçalho no mesmo instante
    st.caption(text)


def stopped_text(state: str | None, replay: str) -> str:
    """Mensagem e ação coerentes com o estado quando não há acompanhamento automático."""
    if state == "pausada":
        return (f"Reprodução pausada: acompanhamento ao vivo parado, sem consultas automáticas. Para continuar: "
                f"tools/replay_db.py control {replay} resume (com o serviço rodando) e “Atualizar consulta”.")
    if state == "concluida":
        return "Reprodução concluída: todas as amostras já foram liberadas; não há atualização a acompanhar."
    if state == "falhou":
        return "Reprodução falhou: não haverá amostras novas. Para acompanhar ao vivo, criar outra com tools/demo_ao_vivo.py."
    if state == "pendente":
        return f"Reprodução pendente, ainda não iniciada: tools/replay_db.py control {replay} start."
    return "Reprodução indisponível: acompanhamento ao vivo parado."


def render_status(service, replay: str, view: dict, follow: bool, model_id: str | None = None):
    if not follow:
        st.caption("Acompanhamento ao vivo desligado: o instante exibido fica fixo até “Atualizar consulta”.")
    elif view["state"] == "executando":
        _poll(service, replay, view, model_id)
    else:
        st.caption(stopped_text(view["state"], replay))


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
