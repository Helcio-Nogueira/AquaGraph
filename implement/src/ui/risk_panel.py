"""TAV-05: painel "Situações mais críticas" — apresenta as avaliações gravadas pelo serviço agendado.

Níveis, motivos, recomendações, limiares e listas vêm do payload de
`src/services/risk_monitor.py` (DEC-029). Aqui só há o mapeamento de cores e rótulos
de apresentação; nenhum limiar ou regra de risco é calculado na interface.
"""
import streamlit as st

from src.services.risk_monitor import truncated
from src.ui import help_texts, theme, ui_state
from src.ui.maintenance_prioritizer import CATEGORY_LABEL

# Mapeamento de apresentação (cor semântica por nível gravado), não regra de risco.
LEVEL_STYLE = {"monitorar": "ok", "atencao": "warn", "acionar_equipe": "alert", "indisponivel": "neutral"}
LAUNCH_HINT = (r"Para iniciar: ..\.venv\Scripts\python.exe -B tools/demo_ao_vivo.py (em implement; cria reprodução nova "
               "com avaliação agendada) ou tools/replay_db.py serve --replay-id <id> --avaliar-riscos.")


def _style(level: str | None) -> str:
    return LEVEL_STYLE.get(level, "neutral")


def _operational_rows(point: dict, style: str = "neutral") -> list[tuple[str, str, str, str]]:
    """`style` = classe do nível gravado: o badge "maior queda" usa a cor do nível, não um âmbar fixo."""
    if point.get("node_id") is None:
        return []
    drop = point.get("drop_mca")
    # Truncado em 2 casas (como o motivo gravado): o número exibido não cruza o limiar do nível.
    rows = [("Nó " + point["node_id"],
             ("sem queda abaixo da média" if not drop else f"queda {theme.number(truncated(drop), 2)} mca") +
             f" · atual {theme.number(point.get('pressure_mca'), 1)} · "
             f"média {theme.number(point.get('mean_pressure_mca'), 1)} mca ({point.get('released_samples', '—')} amostras)",
             "maior queda", theme.RISK_BADGE.get(style, "out"))]
    if point.get("search_km") is not None:
        rows.append(("Área", f"{theme.number(point['search_km'], 2)} km de busca em {theme.number(point.get('total_km'), 1)} km",
                     "nível B", "ok"))
    return rows


def _f07_rows(section: dict) -> list[tuple[str, str, str, str]]:
    # Rótulo com acento e cor por categoria (tokens F07 do tema); a categoria vem gravada no payload.
    return [(f"{item['position']}º · {item['pipe_id']}",
             f"índice {theme.number(item['score'], 3)} · incerteza {item['uncertainty']}",
             CATEGORY_LABEL.get(item["category"], item["category"]), "f07-" + item["category"])
            for item in section.get("items", [])]


def _rf_rows(section: dict) -> list[tuple[str, str, str, str]]:
    # "Acima do corte" é informação da fila experimental, não alerta: badge ciano.
    return [(f"{item['position']}º · {item['pipe_id']}",
             f"escore RF {theme.number(item['raw_score'], 3)} · {item['action']}",
             "acima do corte" if item["candidate"] else "abaixo do corte", "info" if item["candidate"] else "out")
            for item in section.get("items", [])]


def _preventive(title: str, section: dict, rows):
    st.markdown(f"**{title}**")
    st.caption(section.get("label", ""))
    if section.get("status") != "disponivel":
        st.caption("Indisponível nesta avaliação: " + str(section.get("reason", "sem motivo registrado")))
        return
    st.markdown(theme.risk_rows(rows(section)), unsafe_allow_html=True)


def load(service, replay: str, model_id: str, shown_sample: int) -> dict | None:
    """Avaliações gravadas até a amostra exibida (papel leitor); None se a consulta falhar."""
    try:
        return service.risk_overview(replay, model_id, shown_sample)
    except (OSError, RuntimeError, ValueError):
        return None


def shown_assessment(overview: dict | None) -> int | None:
    """Amostra da avaliação que o painel mostra (-1 sem avaliação; None se a consulta falhou)."""
    if overview is None:
        return None
    current = overview.get("current")
    return -1 if current is None else current["sample_index"]


STRIP_SHOWN = 5  # quadradinhos visíveis; o resto fica em "Ver histórico"


def _history_rows(history: list[dict], current_sample: int) -> list[dict]:
    """Linhas do histórico, da mais recente para a mais antiga, só com o que foi gravado em cada avaliação."""
    rows = []
    for item in reversed(history):
        drop = item.get("drop_mca")
        if item["level"] == "indisponivel" or drop is None:
            detail = "Sem média para comparar (a comparação exige ao menos 2 amostras)."
        elif drop <= 0:
            detail = f"Nenhuma queda abaixo da média · ponto {item.get('node_id') or '—'}"
        else:
            detail = f"Maior queda: {theme.number(truncated(drop), 2)} mca no nó {item.get('node_id') or '—'}"
        rows.append({"kind": _style(item["level"]), "sample": item["sample_index"],
                     "instant": f"Amostra {item['sample_index']} · {theme.instant(item['simulated_at'])} simulado",
                     "label": item.get("level_label") or item["level"], "detail": detail,
                     "current": item["sample_index"] == current_sample})
    return rows


def render_band(overview: dict | None, shown_sample: int):
    """Faixa do nível gravado e faixa de histórico (topo da Tela 1); `overview` None degrada só o painel."""
    if overview is None:
        st.markdown(theme.section("Situações mais críticas · avaliação agendada", "consulta indisponível"),
                    unsafe_allow_html=True)
        st.info("Avaliações agendadas indisponíveis nesta consulta. Conferir o PostgreSQL e a migração 005 "
                "(tools/replay_db.py apply). O restante da Tela 1 segue funcionando.")
        return
    st.markdown(theme.section("Situações mais críticas · avaliação agendada",
                              "gravada pelo serviço a cada amostra liberada · heurística declarada, não modelo treinado"),
                unsafe_allow_html=True)
    st.caption(help_texts.risk_panel())
    current = overview.get("current")
    if current is None:
        st.markdown(theme.alert("Sem avaliação agendada gravada para esta reprodução",
                                "Nenhuma amostra liberada até a exibida foi avaliada pelo serviço agendado. " + LAUNCH_HINT,
                                "Avaliação agendada", neutral=True), unsafe_allow_html=True)
        return
    payload = current["payload"]
    style = _style(current["level"])
    meta = (f"Amostra {current['sample_index']} · instante simulado {theme.instant(current['simulated_at'])} · "
            f"execução agendada {theme.instant(current['assessed_at'], seconds=True)} · modelo {payload.get('model_id')}")
    st.markdown(theme.risk_band(style, payload.get("level_label", current["level"]), payload.get("reason", ""),
                                payload.get("recommendation", ""), meta), unsafe_allow_html=True)
    if current["sample_index"] < shown_sample:
        st.caption(f"A amostra exibida ({shown_sample}) ainda não foi avaliada pelo serviço; mostrando a avaliação "
                   f"da amostra {current['sample_index']}.")
    history = overview.get("history") or []
    if history:
        cells = [(_style(item["level"]), str(item["sample_index"]),
                  f"Amostra {item['sample_index']} · {theme.instant(item['simulated_at'])} · {item.get('level_label') or item['level']}",
                  item["sample_index"] == current["sample_index"]) for item in history]
        with st.container(key="aq-risk-history", horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(theme.risk_strip_box(cells[-STRIP_SHOWN:], len(history)), unsafe_allow_html=True,
                        width="stretch")
            with st.popover(f"Ver histórico ({len(history)})", icon=":material/history:", key="risk-history"):
                st.markdown(f"**Histórico das avaliações** · últimas {len(history)} amostras")
                st.markdown(theme.risk_history(_history_rows(history, current["sample_index"])),
                            unsafe_allow_html=True)
                st.caption("Cada quadradinho é uma hora simulada. Queda = média das amostras liberadas até ali menos "
                           "a pressão naquela hora, no ponto de maior queda.")
        st.caption("Verde monitorar · âmbar atenção (!) · vermelho acionar (!!) · cinza indisponível · contorno = "
                   "amostra na tela.")


def operational(overview: dict | None) -> tuple[str, list[str]]:
    """Prioridade de ocorrência gravada (para o bloco "Área de busca"): HTML do tema e trechos candidatos."""
    current = (overview or {}).get("current")
    if current is None:
        return "", []
    point = current["payload"].get("pressure_point") or {}
    rows = _operational_rows(point, _style(current["level"]))
    body = theme.risk_rows(rows) if rows else theme.alert_note("Sem ponto operacional nesta avaliação.")
    head = theme.kicker(f"Prioridade de ocorrência · avaliação agendada da amostra {current['sample_index']}")
    return head + theme.alert_note(help_texts.RISK_OPERATIONAL) + body, list(point.get("candidate_pipes") or [])


def render_lists(overview: dict | None):
    """Top 5 preventivos gravados (F07 e RF), num expander logo abaixo do mapa: não somam ao nível."""
    current = (overview or {}).get("current")
    if current is None:
        return
    payload = current["payload"]
    with ui_state.tracked_expander("Prioridade preventiva gravada nesta avaliação · Top 5 F07 e RF", "exp_risk_preventive"):
        st.markdown("**Prioridade preventiva · 12 meses (lista separada, não soma ao nível)**")
        st.caption(help_texts.risk_preventive())
        f07, rf = st.columns(2, gap="medium")
        with f07:
            _preventive("Top 5 · F07 heurística", payload.get("priorities_f07") or {}, _f07_rows)
        with rf:
            _preventive("Top 5 · fila RF experimental", payload.get("experiment_rf") or {}, _rf_rows)


def render_limits(overview: dict | None):
    """Limitações e método da avaliação agendada (fim da Tela 1); estado aberto guardado no servidor."""
    current = (overview or {}).get("current")
    if current is None:
        return
    payload = current["payload"]
    with ui_state.tracked_expander("Limitações e método da avaliação agendada", "exp_risk_limits"):
        thresholds = payload.get("thresholds_mca") or {}
        st.markdown(f"Método `{payload.get('method')}` · classificação `{payload.get('classification')}` · limiares "
                    f"declarados: atenção ≥ {theme.number(thresholds.get('atencao'), 0)} mca, acionar equipe ≥ "
                    f"{theme.number(thresholds.get('acionar_equipe'), 0)} mca (DEC-029, provisória).")
        for item in payload.get("limitations") or []:
            st.markdown("- " + item)
