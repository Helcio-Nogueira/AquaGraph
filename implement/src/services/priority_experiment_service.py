"""Consulta experimental F07 sobre snapshot liberado; sem treino ou escrita."""
from pathlib import Path

from src.analysis.priority_experiment import load_experiment, local_explanation, predict_json
from src.services.network_query import pipe_detail

DEFAULT_EXPERIMENT = Path(__file__).resolve().parents[2] / "data/models/f07/synthetic-v1"


def inspect_experiment(snapshot, pipe_id, layout, directory=DEFAULT_EXPERIMENT):
    model, evaluation = load_experiment(directory)
    detail = pipe_detail(snapshot, pipe_id, layout)
    asset = detail["asset"] or {}
    hydraulic_model = asset.get("modelo_hidraulico", {})
    stats = {r["node_id"]: r["mean_pressure_mca"] for r in snapshot.get("pressure_stats", [])}
    ends = [stats.get(ident) for ident in detail["node_ids"]]
    failures = sum(1 for r in detail["history"] if r["kind"] == "eventos" and r["data"].get("tipo") in ("rompimento", "vazamento"))
    features = dict(material=asset.get("material"), idade_anos=asset.get("idade_anos"),
                    diametro_mm=hydraulic_model.get("diametro_mm"), extensao_m=hydraulic_model.get("extensao_m"),
                    falhas_anteriores=failures if failures else None,
                    pressao_media_mca=sum(ends) / 2 if len(ends) == 2 and all(v is not None for v in ends) else None)
    return dict(model_id=model["model_id"], dataset_id=model["dataset_id"],
                sample_index=snapshot["sample"]["sample_index"], pipe_id=pipe_id,
                prediction=predict_json(model, features), explanation=local_explanation(model, features),
                metrics=evaluation["metrics"], split=evaluation["split"]["class_counts"],
                limitations=evaluation["limitations"], features=features)
