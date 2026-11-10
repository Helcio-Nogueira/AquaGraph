"""DEC-027: diagnóstico congelado, seleção na validação e comparação top-K."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import statistics

from src.analysis.priority_experiment import (FEATURES, PARAMETERS, SEED, digest, encoded, fit_preprocessing,
                                             load_experiment, predict_json, vector)

CAPACITIES = (5, 10, 20, 30, 50, 60)
CANDIDATES = (
    ("original", {}),
    ("balanced", {"class_weight": "balanced_subsample"}),
    ("balanced_deep", {"class_weight": "balanced_subsample", "max_depth": 10, "min_samples_leaf": 3}),
    ("balanced_shallow", {"class_weight": "balanced_subsample", "max_depth": 4, "min_samples_leaf": 10}),
)


def classification(scores, targets, threshold):
    import math
    if len(scores) != len(targets) or not scores or not 0 <= threshold <= 1:
        raise ValueError("Métricas exigem listas alinhadas não vazias e corte em [0,1]")
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in scores) or any(type(y) is not int or y not in (0, 1) for y in targets):
        raise ValueError("Escores/rótulos inválidos para avaliação")
    pairs = [(int(p >= threshold), int(y)) for p, y in zip(scores, targets)]
    tp = sum(p == y == 1 for p, y in pairs)
    fp = sum(p == 1 and y == 0 for p, y in pairs)
    fn = sum(p == 0 and y == 1 for p, y in pairs)
    tn = sum(p == y == 0 for p, y in pairs)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0
    f2 = 5 * tp / (5 * tp + fp + 4 * fn) if 5 * tp + fp + 4 * fn else 0.0
    return dict(threshold=threshold, tp=tp, fn=fn, fp=fp, tn=tn, precision=precision,
                recall=recall, f1=f1, f2=f2, confusion_matrix=[[tn, fp], [fn, tp]])


def score_rows(model, rows):
    return [predict_json(model, row["features"]) for row in rows]


def rank_indices(predictions, rows, protected=False):
    return sorted(range(len(rows)), key=lambda i: (-(predictions[i]["priority_score"] if protected else predictions[i]["raw_score"]),
                                                    -predictions[i]["raw_score"], rows[i]["asset_id"]))


def top_k(predictions, rows, protected=False):
    indices = rank_indices(predictions, rows, protected)
    positives = sum(row["target"] for row in rows)
    return [{"k": k, "hits": sum(rows[i]["target"] for i in indices[:k]),
             "precision_at_k": sum(rows[i]["target"] for i in indices[:k]) / min(k, len(rows)),
             "recall_at_k": sum(rows[i]["target"] for i in indices[:k]) / positives if positives else 0}
            for k in CAPACITIES if k <= len(rows)]


def fit_rows(rows, overrides):
    """Fit só nas linhas fornecidas; exportação compatível com inferência v1."""
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    params = {**PARAMETERS, **overrides}
    preprocessing = fit_preprocessing(rows)
    x = np.asarray([vector(row["features"], preprocessing)[0] for row in rows], dtype=np.float32)
    y = [row["target"] for row in rows]
    forest = RandomForestClassifier(**params).fit(x, y)
    positive = list(forest.classes_).index(1)
    model = dict(model_id="f07-rf-review-" + digest({"rows": rows, "parameters": params})[:12], source="sintetico",
                 preprocessing=preprocessing, parameters=params, horizon_months=12, trees=[])
    for estimator in forest.estimators_:
        tree = estimator.tree_
        counts = tree.value[:, 0, :]
        model["trees"].append(dict(left=tree.children_left.tolist(), right=tree.children_right.tolist(),
                                  feature=tree.feature.tolist(), threshold=tree.threshold.tolist(),
                                  positive=(counts[:, positive] / counts.sum(axis=1)).tolist()))
    expected = forest.predict_proba(x)[:, positive]
    actual = [p["raw_score"] for p in score_rows(model, rows)]
    if max(abs(a - b) for a, b in zip(expected, actual)) > 1e-12:
        raise ValueError("Exportação candidata diverge do sklearn")
    return model


def inventory(dataset):
    rows = dataset["rows"]
    result = {}
    for name in FEATURES:
        values = [r["features"][name]["value"] for r in rows]
        known = [v for v in values if v is not None]
        result[name] = dict(missing=sum(v is None for v in values), distinct=len(set(known)))
        if name == "material":
            result[name]["values"] = dict(Counter(known))
        else:
            result[name].update(min=min(known), max=max(known), median=statistics.median(known))
    events = [event for r in rows for event in r["outcome"]["events"]]
    return dict(rows=len(rows), assets=len({r["asset_id"] for r in rows}),
                event_ids=len({e["id"] for e in events}), event_rows=len(events),
                events_by_type=dict(Counter(e["type"] for e in events)),
                feature_combinations=len({tuple(r["features"][n]["value"] for n in FEATURES) for r in rows}),
                predictors=len(FEATURES), encoded_columns=15, features=result,
                hydraulic_scenarios=0, hydraulic_origin="Pressão escalar uniforme sintética; não é EPANET",
                latent_event_probability_used_as_feature=False)


def evaluate_review(source):
    from sklearn.metrics import average_precision_score, roc_auc_score
    source = Path(source)
    original, evaluation = load_experiment(source)
    dataset = json.loads((source / "dataset.json").read_text(encoding="utf-8"))
    all_rows = evaluation["split"]["rows"]
    train = [r for r in all_rows if r["horizon_end"] <= "2022-01-01T00:00:00+00:00" and r["outcome_known_at"] <= "2022-01-01T00:00:00+00:00"]
    validation = [r for r in all_rows if r["snapshot_at"].startswith("2022-")]
    final_train = [all_rows[i] for i in evaluation["split"]["train_indices"]]
    test = [all_rows[i] for i in evaluation["split"]["test_indices"]]
    future = [r for r in all_rows if r["snapshot_at"].startswith("2024-")]
    validation_results, fitted = [], {}
    # Nenhum escore de teste participa desta seleção.
    for name, overrides in CANDIDATES:
        model = fit_rows(train, overrides)
        fitted[name] = model
        predictions = score_rows(model, validation)
        scores, targets = [p["raw_score"] for p in predictions], [r["target"] for r in validation]
        rank = top_k(predictions, validation)
        validation_results.append(dict(name=name, parameters=model["parameters"],
                                       top30=next(r["hits"] for r in rank if r["k"] == 30),
                                       average_precision=float(average_precision_score(targets, scores)),
                                       roc_auc=float(roc_auc_score(targets, scores))))
    best = max(validation_results, key=lambda r: (r["top30"], r["average_precision"]))
    baseline = validation_results[0]
    selected = best if best["top30"] >= baseline["top30"] + 2 else baseline
    val_predictions = score_rows(fitted[selected["name"]], validation)
    thresholds = [classification([p["raw_score"] for p in val_predictions], [r["target"] for r in validation], t / 100)
                  for t in range(5, 100, 5)]
    chosen = max(thresholds, key=lambda r: (r["f2"], r["precision"], r["threshold"]))
    if selected["name"] == "original":
        model = deepcopy(original)  # preservar exatamente as árvores já verificadas
    else:
        model = fit_rows(final_train, dict(CANDIDATES)[selected["name"]])
        model.update(dataset_id=dataset["id"], dataset_sha256=digest(dataset))
    reports = {}
    for name, rows in (("original_2023", test), ("additional_2024", future)):
        old, new = score_rows(original, rows), score_rows(model, rows)
        targets = [r["target"] for r in rows]
        reports[name] = dict(count=len(rows), positives=sum(targets),
            before=classification([p["raw_score"] for p in old], targets, .5),
            after=classification([p["raw_score"] for p in new], targets, chosen["threshold"]),
            before_raw_top_k=top_k(old, rows), after_raw_top_k=top_k(new, rows),
            before_protected_top_k=top_k(old, rows, True), after_protected_top_k=top_k(new, rows, True),
            predictions=[dict(asset_id=r["asset_id"], target=r["target"], snapshot_at=r["snapshot_at"],
                              before_score=a["raw_score"], after_score=b["raw_score"], missing=b["missing"])
                         for r, a, b in zip(rows, old, new)])
    old = score_rows(original, test)
    ranks = {index: rank for rank, index in enumerate(rank_indices(old, test), 1)}
    false_negatives = [dict(asset_id=r["asset_id"], rank=ranks[i], score=old[i]["raw_score"],
                            missing=old[i]["missing"]) for i, r in enumerate(test) if r["target"] and old[i]["raw_score"] < .5]
    policy = dict(version=1, source="sintetico", operational_validation=False, calibrated=False,
                  model_id=model["model_id"], original_model_id=original["model_id"], dataset_sha256=digest(dataset),
                  threshold=chosen["threshold"], threshold_objective="F2 em validação 2022, grade fixa 0,05..0,95",
                  selected_configuration=selected["name"], weights_preserved=selected["name"] == "original",
                  selection="Top-30 na validação; ganho mínimo dois positivos versus original; desempate AP",
                  runtime_order="attention_desc,raw_score_desc,asset_id_asc", illustrative_capacities=list(CAPACITIES))
    candidate_policy = deepcopy(policy)
    # Gate de adoção, não nova rodada de tuning: rejeitar degradação top-30 nos
    # cenários finais e manter a referência verificada, como solicitado pelo PO.
    worsened = any(next(x["hits"] for x in result["after_raw_top_k"] if x["k"] == 30) <
                   next(x["hits"] for x in result["before_raw_top_k"] if x["k"] == 30) for result in reports.values())
    if worsened:
        original_validation = score_rows(fitted["original"], validation)
        baseline_cuts = [classification([p["raw_score"] for p in original_validation], [r["target"] for r in validation], t / 100)
                         for t in range(5, 100, 5)]
        baseline_chosen = max(baseline_cuts, key=lambda r: (r["f2"], r["precision"], r["threshold"]))
        model = deepcopy(original)
        policy.update(model_id=original["model_id"], threshold=baseline_chosen["threshold"],
                      selected_configuration="original_preserved", weights_preserved=True,
                      adoption="Candidata rejeitada: top-30 pior nos testes; árvores originais preservadas. Só corte validado muda.")
    else:
        baseline_cuts, baseline_chosen = [], None
        policy["adoption"] = "Configuração passou pelo gate top-30; escolhida na validação, sem ajuste no teste."
    for name, rows in (("original_2023", test), ("additional_2024", future)):
        deployed = score_rows(model, rows)
        reports[name]["deployed"] = classification([p["raw_score"] for p in deployed], [r["target"] for r in rows], policy["threshold"])
        reports[name]["deployed_raw_top_k"] = top_k(deployed, rows)
        reports[name]["deployed_protected_top_k"] = top_k(deployed, rows, True)
    report = dict(status="reviewed_synthetic_only", policy=policy, inventory=inventory(dataset),
                  partitions=dict(fit=len(train), validation=len(validation), refit=len(final_train), test=len(test), additional=len(future)),
                  validation_configurations=validation_results, validation_thresholds=thresholds,
                  validation_selected=chosen, comparisons=reports, false_negatives_original=false_negatives,
                  candidate_policy=candidate_policy, preserved_validation_thresholds=baseline_cuts,
                  preserved_validation_selected=baseline_chosen,
                  original_test_previously_disclosed=True,
                  limitation="Teste 2023 é regressão já divulgada; 2024 não participa de seleção. Sem validação operacional.")
    return model, policy, report


def save_review(source, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Preservar revisão anterior; use diretório novo")
    model, policy, report = evaluate_review(source)
    output.mkdir(parents=True, exist_ok=False)
    files = {"model.json": model, "policy.json": policy, "review.json": report}
    hashes = {}
    import hashlib
    for name, data in files.items():
        content = encoded(data)
        (output / name).write_bytes(content)
        hashes[name] = hashlib.sha256(content).hexdigest()
    (output / "manifest.json").write_bytes(encoded(dict(version=1, status="reviewed_synthetic_only", files=hashes)))
    return report


def load_review(directory):
    import hashlib
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "reviewed_synthetic_only" or set(manifest["files"]) != {"model.json", "policy.json", "review.json"}:
        raise ValueError("Revisão inválida")
    values = {}
    for name, expected in manifest["files"].items():
        content = (directory / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError("Hash da revisão divergente")
        values[name] = json.loads(content)
    model, policy, report = (values[n] for n in ("model.json", "policy.json", "review.json"))
    if policy["model_id"] != model["model_id"] or policy["source"] != "sintetico" or policy["operational_validation"] is not False:
        raise ValueError("Modelo/política incompatíveis")
    return model, policy, report
