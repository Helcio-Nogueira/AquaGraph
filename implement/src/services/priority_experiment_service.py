"""Consulta experimental F07 sobre snapshot liberado; sem treino ou escrita."""
from pathlib import Path

from src.analysis.priority_experiment import load_experiment, local_explanation, predict_json
from src.analysis.priority_review import load_review
from src.services.network_query import pipe_detail

DEFAULT_EXPERIMENT = Path(__file__).resolve().parents[2] / "data/models/f07/synthetic-v1"
DEFAULT_REVIEW = Path(__file__).resolve().parents[2] / "data/models/f07/review-v2"


def active_experiment(directory=DEFAULT_EXPERIMENT, review_directory=DEFAULT_REVIEW):
    model, evaluation = load_experiment(directory)
    if Path(review_directory).exists():
        selected, policy, review = load_review(review_directory)
        if selected["dataset_sha256"] != model["dataset_sha256"]:
            raise ValueError("Política pertence a outro dataset")
        return selected, evaluation, policy, review
    return model, evaluation, {"threshold": .5, "model_id": model["model_id"], "weights_preserved": True}, None


def snapshot_features(snapshot, pipe_id, layout):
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
    return features


def inspect_experiment(snapshot, pipe_id, layout, directory=DEFAULT_EXPERIMENT):
    model, evaluation, policy, review = active_experiment(directory)
    features = snapshot_features(snapshot, pipe_id, layout)
    prediction = predict_json(model, features)
    prediction["candidate_at_threshold"] = prediction["raw_score"] >= policy["threshold"]
    detail = pipe_detail(snapshot, pipe_id, layout)
    counts = {r["node_id"]: r.get("samples") for r in snapshot.get("pressure_stats", [])}
    return dict(model_id=model["model_id"], dataset_id=model["dataset_id"],
                sample_index=snapshot["sample"]["sample_index"], pipe_id=pipe_id,
                prediction=prediction, explanation=local_explanation(model, features), policy=policy,
                comparisons=review["comparisons"] if review else None,
                metrics=evaluation["metrics"], split=evaluation["split"]["class_counts"],
                limitations=evaluation["limitations"], features=features,
                pressure_evidence=dict(node_ids=detail["node_ids"], samples_by_node={n: counts.get(n) for n in detail["node_ids"]},
                                       through_sample=snapshot["sample"]["sample_index"],
                                       aggregation="Média das pressões médias já liberadas nos dois nós; não é a leitura instantânea da ficha"))


def rank_experiment(snapshot, layout, directory=DEFAULT_EXPERIMENT):
    model, evaluation, policy, review = active_experiment(directory)
    ids = sorted(set(layout) | {r["trecho_id"] for r in snapshot["records"] if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"]})
    rows = []
    for ident in ids:
        features = snapshot_features(snapshot, ident, layout)
        prediction = predict_json(model, features)
        candidate = prediction["raw_score"] >= policy["threshold"]
        rows.append(dict(pipe_id=ident, **prediction, candidate=candidate,
                         action="Cadastro/inspeção exploratória" if prediction["missing"] else
                         "Inspeção preventiva experimental" if candidate else "Acompanhamento"))
    rows.sort(key=lambda row: (-row["priority_score"], -row["raw_score"], row["pipe_id"]))
    return dict(rows=rows, model_id=model["model_id"], threshold=policy["threshold"],
                sample_index=snapshot["sample"]["sample_index"], dataset_id=model["dataset_id"])
