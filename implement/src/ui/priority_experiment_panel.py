"""Apresentação do experimento treinado; não substitui o ranking heurístico."""
import streamlit as st

from src.services.priority_experiment_service import inspect_experiment


def render(snapshot, pipe_id, layout):
    with st.expander("Modelo treinado F07 · experimento sintético"):
        st.warning("Treinado exclusivamente em dados sintéticos. Não validado operacionalmente e não calibrado. "
                   "O ranking preventivo acima continua usando a heurística v2.")
        try:
            result = inspect_experiment(snapshot, pipe_id, layout)
        except (OSError, ValueError, KeyError, TypeError):
            st.info("Experimento indisponível ou artefato inválido. Prepare pelo CLI tools/train_priority_experiment.py.")
            return
        prediction = result["prediction"]
        st.caption(f"Trecho {pipe_id} · amostra {result['sample_index']} · modelo {result['model_id']} · "
                   f"dataset {result['dataset_id']}. Horizonte experimental: 12 meses.")
        left, right = st.columns(2)
        left.metric("Escore RF experimental (0–1)", f"{prediction['raw_score']:.3f}")
        right.metric("Índice com proteção por ausência", f"{prediction['priority_score']:.3f}")
        if prediction["missing"]:
            st.caption("Ausências: " + ", ".join(prediction["missing"]) +
                       ". Proteção = 1,0 para impedir rebaixamento por incompletude; não é probabilidade de falha.")
        st.caption("Aplicação exploratória ao cadastro mock atual, de distribuição diferente do gerador de treino. "
                   "As métricas abaixo pertencem apenas ao teste sintético temporal, não a este trecho observado.")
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
        for limitation in result["limitations"]:
            st.caption(limitation)
