"""F07 (T07-04): ranking preventivo na Tela 1 — apenas apresentação do priority_service."""
import streamlit as st

from src.services.priority_service import ELEVATED_BADGE, MODEL_ID
from src.ui import theme

CATEGORY_LABEL = {"critica": "Crítica", "alta": "Alta", "media": "Média", "baixa": "Baixa", "insignificante": "Insignificante"}
ELEVATED = ("alta", "indeterminada")


def layer(evaluations) -> dict:
    """Categoria e incerteza por trecho para a camada do mapa."""
    return {item.trecho_id: (item.categoria, item.incerteza_cadastral in ELEVATED) for item in evaluations}


def _select(pipe_id):
    st.session_state["selected_pipe"] = pipe_id
    st.session_state["pipe_choice"] = pipe_id


def render(evaluations):
    st.markdown(theme.section("Priorização preventiva · F07",
                              "propensão relativa em 12 meses · heurística transparente, não modelo treinado"),
                unsafe_allow_html=True)
    if not evaluations:
        st.info("Sem trechos avaliáveis no snapshot liberado.")
        return
    elevated = [item for item in evaluations if item.incerteza_cadastral in ELEVATED]
    columns = st.columns(4, gap="small")
    columns[0].metric("Trechos avaliados", len(evaluations))
    columns[1].metric("Críticos ou altos", sum(item.categoria in ("critica", "alta") for item in evaluations))
    columns[2].metric("Incerteza elevada", len(elevated), help=ELEVATED_BADGE)
    columns[3].metric("Horizonte", "12 meses", help="Índice relativo; não é probabilidade calibrada (PND-011).")
    only_elevated = st.toggle("Somente " + ELEVATED_BADGE.lower(), key="priority_only_elevated", persist_state="page")
    rows = []
    for position, item in enumerate(evaluations, start=1):
        if only_elevated and item.incerteza_cadastral not in ELEVATED:
            continue
        rows.append({
            "Posição": position, "Trecho": item.trecho_id, "Índice heurístico": item.score_prioridade,
            "Categoria": CATEGORY_LABEL[item.categoria],
            "Incerteza cadastral": item.incerteza_cadastral + (" · " + ELEVATED_BADGE if item.incerteza_cadastral in ELEVATED else ""),
            "Fatores ausentes": ", ".join(item.fatores_ausentes) or "—",
            "Recomendação": item.recomendacao,
        })
    st.dataframe(rows, hide_index=True, width="stretch", height=320, key="priority-table",
                 column_config={"Índice heurístico": st.column_config.ProgressColumn(
                     "Índice heurístico", min_value=0.0, max_value=1.0, format="%.3f")})
    ids = [item.trecho_id for item in evaluations]
    choice = st.selectbox("Detalhar avaliação do trecho", ids, key="priority_choice", persist_state="page")
    item = next(entry for entry in evaluations if entry.trecho_id == choice)
    left, right = st.columns([1.4, 1], gap="medium")
    with left:
        # Colunas textuais: “ausente” e números convivem sem conversão ambígua.
        st.dataframe([{"Fator": factor.nome,
                       "Valor normalizado": "ausente" if factor.valor is None else theme.number(factor.valor, 3),
                       "Peso": "—" if factor.peso is None else theme.number(factor.peso, 2), "Descrição": factor.descricao}
                      for factor in item.fatores], hide_index=True, width="stretch")
    with right:
        badge = (f"{CATEGORY_LABEL[item.categoria]} · índice {theme.number(item.score_prioridade, 3)} · incerteza "
                 f"{item.incerteza_cadastral}")
        st.markdown(theme.alert("Trecho " + item.trecho_id, item.recomendacao, badge,
                                neutral=item.incerteza_cadastral not in ELEVATED), unsafe_allow_html=True)
        st.button("Ver trecho " + item.trecho_id + " no mapa", key="priority-select", on_click=_select,
                  args=(item.trecho_id,), width="stretch")
        st.caption(f"Modelo {MODEL_ID} · dataset {item.dataset_id} · avaliado em {item.data_avaliacao:%d/%m/%Y %H:%M}. "
                   "Pesos declarados, sem treino nem validação temporal (DEC-008 pendente, PND-011). "
                   "Ausência de histórico não equivale a ausência de risco.")
