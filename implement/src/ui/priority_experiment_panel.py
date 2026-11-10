"""Apresentação do experimento treinado; não substitui o ranking heurístico."""
import streamlit as st

from src.services.priority_experiment_service import inspect_experiment, rank_experiment
from src.ui import help_texts, theme, ui_state

PARTITIONS = {"train": "Treino", "test": "Teste temporal"}


def _value(value) -> str:
    """Valor de fator em pt-BR para leitura; não converte nem recalcula o dado."""
    if value is None:
        return "Desconhecido"
    if isinstance(value, bool):
        return "sim" if value else "não"
    if isinstance(value, float):
        return theme.number(value, 2)
    return str(value)


def _rounded(value, digits: int = 3):
    """Número arredondado para coluna numérica (ordenável); ausente fica vazio, sem virar zero."""
    return None if value is None else round(value, digits)


def _queue_columns() -> dict:
    """Ajuda nos cabeçalhos e precisão uniforme (3 casas) nas colunas numéricas, que seguem ordenáveis."""
    config = help_texts.column_help(help_texts.RF_COLUMNS)
    for name in ("Escore RF", "Atenção por ausência"):
        config[name] = st.column_config.NumberColumn(help=help_texts.RF_COLUMNS[name], format="%.3f")
    return config


def select_ranked_pipe(pipe_id):
    st.session_state["selected_pipe"] = pipe_id
    st.session_state["pipe_choice"] = pipe_id


def render(snapshot, pipe_id, layout):
    with ui_state.tracked_expander("Modelo treinado F07 · experimento sintético", "exp_rf_panel"):
        st.warning("Treinado exclusivamente em dados sintéticos. Não validado operacionalmente e não calibrado. "
                   "O ranking preventivo acima continua usando a heurística v2.")
        try:
            result = inspect_experiment(snapshot, pipe_id, layout)
            ranked = rank_experiment(snapshot, layout)
        except (OSError, ValueError, KeyError, TypeError):
            st.info("Experimento indisponível ou artefato inválido. Prepare pelo CLI tools/train_priority_experiment.py.")
            return
        prediction = result["prediction"]
        st.markdown("**Fila experimental de inspeções — atenção por ausência, depois escore RF**")
        st.caption(help_texts.RF_QUEUE)
        budget = st.select_slider("Limite ilustrativo de inspeções (K)", [5, 10, 20, 30, 50, 60],
                                  value=st.session_state.get("rf_budget_saved", 30), key="rf_budget",
                                  help=help_texts.RF_BUDGET)
        st.session_state["rf_budget_saved"] = budget
        queue = ranked["rows"][:budget]
        st.dataframe([{"Posição": i, "Trecho": row["pipe_id"], "Escore RF": row["raw_score"],
                       "Atenção por ausência": row["priority_score"], "Acima do corte RF": row["candidate"],
                       "Fatores ausentes": ", ".join(row["missing"]) or "—", "Ação": row["action"]}
                      for i, row in enumerate(queue, 1)], hide_index=True, width="stretch", key="rf-inspection-queue",
                     column_config=_queue_columns())
        ids = [row["pipe_id"] for row in queue]
        default = {} if "rf_pipe_choice" in st.session_state else {"index": ids.index(pipe_id) if pipe_id in ids else 0}
        choice = st.selectbox("Trecho da fila RF para inspecionar", ids, key="rf_pipe_choice", persist_state="page",
                              **default)
        st.button("Inspecionar trecho da fila RF no mapa", key="rf-select", on_click=select_ranked_pipe, args=(choice,))
        st.caption("K é ilustrativo. Índice 1,0 por ausência mantém atenção conservadora e pode mudar a ordem versus "
                   "o escore bruto; completar cadastro não é previsão de falha. Selecionar sincroniza mapa/lista/ficha.")
        st.caption(f"Trecho {pipe_id} · amostra {result['sample_index']} · modelo {result['model_id']} · "
                   f"dataset {result['dataset_id']}. Horizonte experimental: 12 meses.")
        left, right = st.columns(2)
        left.metric("Escore RF experimental (0–1)", theme.number(prediction["raw_score"], 3))
        right.metric("Índice com proteção por ausência", theme.number(prediction["priority_score"], 3))
        st.info(f"Trecho {pipe_id} · corte experimental {theme.number(result['policy']['threshold'], 2)} · " +
                ("candidato preventivo pelo escore RF" if prediction["candidate_at_threshold"] else "abaixo do corte RF") +
                ". Não é alerta de vazamento atual. A atenção cadastral é separada.")
        if prediction["missing"]:
            st.caption("Ausências: " + ", ".join(prediction["missing"]) +
                       ". Proteção = 1,0 para impedir rebaixamento por incompletude; não é probabilidade de falha.")
        st.caption("Aplicação exploratória ao cadastro mock atual, de distribuição diferente do gerador de treino. "
                   "As métricas abaixo pertencem apenas ao teste sintético temporal, não a este trecho observado.")
        pressure = result["pressure_evidence"]
        st.caption("Pressão usada pela RF: médias das amostras liberadas até a amostra " + str(pressure["through_sample"]) +
                   " nos nós " + ", ".join(pressure["node_ids"]) +
                   ". A ficha rápida mostra as pressões instantâneas; os valores temporais podem diferir.")
        # Colunas numéricas (3 casas) para ordenar por valor; "localized" mostra vírgula decimal em pt-BR.
        st.dataframe([{"Fator": row["feature"], "Valor na origem": _value(row["value"]),
                       "Δ escore por ablação": _rounded(row["raw_score_delta"])}
                      for row in result["explanation"]], hide_index=True, width="stretch",
                     column_config={"Δ escore por ablação": st.column_config.NumberColumn(format="localized")})
        st.caption("Ablação: diferença de escore ao substituir um fator pela referência do treino. "
                   "Contribuições não são aditivas nem causais.")
        st.markdown("**Avaliação temporal sintética versus baseline constante**")
        st.dataframe([{"Modelo": name, "ROC AUC": _rounded(metrics["roc_auc"]),
                       "Average precision": _rounded(metrics["average_precision"]), "Brier": _rounded(metrics["brier"])}
                      for name, metrics in result["metrics"].items()], hide_index=True, width="stretch",
                     column_config={column: st.column_config.NumberColumn(format="localized")
                                    for column in ("ROC AUC", "Average precision", "Brier")})
        st.dataframe([{"Partição": PARTITIONS.get(name, name), "Negativos": counts.get("negative"),
                       "Positivos": counts.get("positive")} for name, counts in result["split"].items()],
                     hide_index=True, width="content", key="rf-partitions")
        st.caption("Classes por partição do teste sintético temporal · validação operacional: não · calibrado: não.")
        if result["comparisons"]:
            comparison = result["comparisons"]["original_2023"]
            st.dataframe([{"Versão (teste 2023)": label, "Corte": theme.number(row["threshold"], 2), "TP": row["tp"],
                           "FN": row["fn"], "FP": row["fp"], "Precisão": theme.number(row["precision"], 3),
                           "Recall": theme.number(row["recall"], 3), "F1": theme.number(row["f1"], 3)}
                          for label, row in (("Original 0,50", comparison["before"]), ("Em uso: mesmas árvores, corte validado", comparison["deployed"]))],
                         hide_index=True, width="stretch")
        for limitation in result["limitations"]:
            st.caption(limitation)
