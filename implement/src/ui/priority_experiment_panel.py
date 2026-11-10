"""Apresentação do experimento treinado; não substitui o ranking heurístico."""
import streamlit as st

from src.services.priority_experiment_service import inspect_experiment, rank_experiment
from src.ui import help_texts


def select_ranked_pipe(pipe_id):
    st.session_state["selected_pipe"] = pipe_id
    st.session_state["pipe_choice"] = pipe_id


def render(snapshot, pipe_id, layout):
    with st.expander("Modelo treinado F07 · experimento sintético"):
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
                     column_config=help_texts.column_help(help_texts.RF_COLUMNS))
        ids = [row["pipe_id"] for row in queue]
        default = {} if "rf_pipe_choice" in st.session_state else {"index": ids.index(pipe_id) if pipe_id in ids else 0}
        choice = st.selectbox("Trecho da fila RF para inspecionar", ids, key="rf_pipe_choice", **default)
        st.button("Inspecionar trecho da fila RF no mapa", key="rf-select", on_click=select_ranked_pipe, args=(choice,))
        st.caption("K é ilustrativo. Índice 1,0 por ausência mantém atenção conservadora e pode mudar a ordem versus "
                   "o escore bruto; completar cadastro não é previsão de falha. Selecionar sincroniza mapa/lista/ficha.")
        st.caption(f"Trecho {pipe_id} · amostra {result['sample_index']} · modelo {result['model_id']} · "
                   f"dataset {result['dataset_id']}. Horizonte experimental: 12 meses.")
        left, right = st.columns(2)
        left.metric("Escore RF experimental (0–1)", f"{prediction['raw_score']:.3f}")
        right.metric("Índice com proteção por ausência", f"{prediction['priority_score']:.3f}")
        st.info(f"Trecho {pipe_id} · corte experimental {result['policy']['threshold']:.2f} · " +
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
        st.dataframe([{"Fator": row["feature"],
                       "Valor na origem": "Desconhecido" if row["value"] is None else str(row["value"]),
                       "Δ escore por ablação": row["raw_score_delta"]}
                      for row in result["explanation"]], hide_index=True, width="stretch")
        st.caption("Ablação: diferença de escore ao substituir um fator pela referência do treino. "
                   "Contribuições não são aditivas nem causais.")
        st.markdown("**Avaliação temporal sintética versus baseline constante**")
        st.dataframe([{"Modelo": name, "ROC AUC": metrics["roc_auc"],
                       "Average precision": metrics["average_precision"], "Brier": metrics["brier"]}
                      for name, metrics in result["metrics"].items()], hide_index=True, width="stretch")
        st.json({"classes_por_particao": result["split"], "validacao_operacional": False, "calibrado": False})
        if result["comparisons"]:
            comparison = result["comparisons"]["original_2023"]
            st.dataframe([{"Versão (teste 2023)": label, "Corte": row["threshold"], "TP": row["tp"], "FN": row["fn"],
                           "FP": row["fp"], "Precisão": row["precision"], "Recall": row["recall"], "F1": row["f1"]}
                          for label, row in (("Original 0,50", comparison["before"]), ("Em uso: mesmas árvores, corte validado", comparison["deployed"]))],
                         hide_index=True, width="stretch")
        for limitation in result["limitations"]:
            st.caption(limitation)
