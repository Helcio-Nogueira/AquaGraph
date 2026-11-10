"""F07 experimental: geração sintética, treino RF e exportação JSON reproduzível.

Não usa o histórico mock existente como rótulo, não modifica INP/banco, não
treina durante consultas. Import de scikit-learn restrito à função de treino.
"""
from collections import Counter
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import hashlib
from importlib.metadata import version
import json
import math
from pathlib import Path
import random
import statistics
import struct

from src.analysis.priority_dataset import FEATURES, assess_dataset, year_after

SEED = 707031
MODEL_ID = "f07-random-forest-sintetico-v1"
MATERIALS = ("ferro fundido", "ferro ductil", "pvc", "pead")
NUMERIC = FEATURES[1:]
PARAMETERS = dict(n_estimators=128, max_depth=6, min_samples_leaf=5, random_state=SEED, n_jobs=1)


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def digest(value):
    return hashlib.sha256(encoded(value)).hexdigest()


def synthetic_dataset(topology, network_sha256, seed=SEED):
    """Oito origens anuais por Pipe; probabilidades geradoras são INVENTADAS."""
    rows = []
    for ident, pipe in sorted(topology.items()):
        rng = random.Random(hashlib.sha256(f"{seed}:{ident}".encode()).hexdigest())
        material, installed, history = rng.choice(MATERIALS), rng.randint(1960, 2015), 0
        for year in range(2018, 2026):
            origin = datetime(year, 1, 1, tzinfo=timezone.utc)
            end = year_after(origin)
            age, pressure = year - installed, round(rng.uniform(20, 75), 2)
            # Relação geradora declarada, não estimada de concessionária.
            logit = (-3.5 + .035 * age + .8 * (material == "ferro fundido")
                     + .3 * history + .008 * pressure + .0005 * pipe["diametro_mm"] + .0002 * pipe["extensao_m"])
            probability = min(.85, max(.03, 1 / (1 + math.exp(-logit))))
            failure = rng.random() < probability
            values = dict(material=material, idade_anos=age, diametro_mm=pipe["diametro_mm"],
                          extensao_m=pipe["extensao_m"], falhas_anteriores=history, pressao_media_mca=pressure)
            for name in ("material", "idade_anos", "falhas_anteriores"):
                if rng.random() < .08:
                    values[name] = None
            events = []
            if failure:
                at = origin + timedelta(days=rng.randint(1, 350))
                events.append(dict(id=f"synthetic-{ident}-{year}", type=rng.choice(("rompimento", "vazamento")),
                                   occurred_at=at.isoformat(), known_at=(at + timedelta(days=1)).isoformat(),
                                   repair_id=f"synthetic-repair-{ident}-{year}"))
            rows.append(dict(asset_id=ident, snapshot_at=origin.isoformat(),
                             features={name: dict(value=values[name], known_at=origin.isoformat()) for name in FEATURES},
                             outcome=dict(observed_from=origin.isoformat(), observed_until=end.isoformat(),
                                          coverage_complete=True, known_at=end.isoformat(), events=events)))
            history += int(failure)
    return dict(contract_version=1, id=f"f07-synthetic-{seed}-v1", source="sintetico",
                as_of="2026-11-01T00:00:00+00:00", split_at="2023-01-01T00:00:00+00:00", rows=rows,
                generator=dict(version=1, seed=seed, network_sha256=network_sha256,
                               reference="Dimensões Net3; materiais/instalação/pressão/cobertura/eventos sintéticos.",
                               label_rule="sigmoid(-3.5+.035*idade+.8*(ferro fundido)+.3*falhas+.008*pressao+.0005*diametro+.0002*extensao), limitada .03..85; Bernoulli",
                               limitation="Aprender esta relação artificial não comprova validade operacional."))


def fit_preprocessing(rows):
    medians = {}
    for name in NUMERIC:
        values = [row["features"][name] for row in rows if row["features"][name] is not None]
        if not values:
            raise ValueError("Treino sem valores observados: " + name)
        medians[name] = float(statistics.median(values))
    counts = Counter(row["features"]["material"].lower() for row in rows if row["features"]["material"] is not None)
    if not counts:
        raise ValueError("Treino sem valores observados: material")
    reference = {**medians, "material": sorted(counts, key=lambda key: (-counts[key], key))[0]}
    return dict(numeric_medians=medians, materials=list(MATERIALS), reference=reference,
                fitted_on="train_only", feature_names=["material=" + m for m in MATERIALS] + list(NUMERIC) + ["ausente=" + n for n in FEATURES])


def vector(values, preprocessing):
    material = (values.get("material") or "").lower()
    missing = [name for name in FEATURES if values.get(name) is None or (name == "material" and material not in MATERIALS)]
    result = [float(material == m) for m in MATERIALS]
    result += [float(values[name]) if values.get(name) is not None else preprocessing["numeric_medians"][name] for name in NUMERIC]
    # sklearn converte entradas da floresta a float32; preservar a mesma rota JSON.
    return [struct.unpack("f", struct.pack("f", v))[0] for v in result + [float(name in missing) for name in FEATURES]], missing


def predict_json(model, features):
    """Inferência das árvores exportadas; não importa scikit-learn/pickle."""
    values, missing = vector(features, model["preprocessing"])
    probabilities = []
    for tree in model["trees"]:
        node = 0
        for _ in range(len(tree["left"])):
            if tree["left"][node] == -1:
                probabilities.append(tree["positive"][node])
                break
            node = tree["left"][node] if values[tree["feature"][node]] <= tree["threshold"][node] else tree["right"][node]
        else:
            raise ValueError("Árvore exportada inválida")
    if not probabilities:
        raise ValueError("Modelo sem árvores")
    raw = sum(probabilities) / len(probabilities)
    # RF não é monotônica: guardrail conserva atenção máxima se há ausência.
    return dict(raw_score=raw, priority_score=1.0 if missing else raw, missing=missing,
                operational_validation=False, calibrated=False)


def train_experiment(dataset):
    """Uma configuração pré-fixada; teste não seleciona hiperparâmetros/limiar."""
    if dataset.get("source") != "sintetico":
        raise ValueError("Esta rotina é exclusiva do experimento sintético autorizado")
    assessment = assess_dataset(dataset)
    if assessment["status"] != "eligible":
        raise ValueError("Dataset bloqueado: " + "; ".join(assessment["reasons"]))
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import average_precision_score, brier_score_loss, confusion_matrix, roc_auc_score
    train = [assessment["rows"][i] for i in assessment["train_indices"]]
    test = [assessment["rows"][i] for i in assessment["test_indices"]]
    preprocessing = fit_preprocessing(train)
    matrix = lambda rows: np.asarray([vector(row["features"], preprocessing)[0] for row in rows], dtype=np.float32)
    y_train, y_test = np.asarray([r["target"] for r in train]), np.asarray([r["target"] for r in test])
    forest = RandomForestClassifier(**PARAMETERS).fit(matrix(train), y_train)
    positive_index = list(forest.classes_).index(1)
    model = dict(model_id=MODEL_ID + "-" + digest(dataset)[:12], source="sintetico", dataset_id=dataset["id"], dataset_sha256=digest(dataset),
                 preprocessing=preprocessing, horizon_months=12, parameters=PARAMETERS, trees=[])
    for estimator in forest.estimators_:
        tree = estimator.tree_
        counts = tree.value[:, 0, :]
        probability = counts[:, positive_index] / counts.sum(axis=1)
        model["trees"].append(dict(left=tree.children_left.tolist(), right=tree.children_right.tolist(),
                                   feature=tree.feature.tolist(), threshold=tree.threshold.tolist(), positive=probability.tolist()))
    scores = forest.predict_proba(matrix(test))[:, positive_index]
    exported = np.asarray([predict_json(model, row["features"])["raw_score"] for row in test])
    if not np.allclose(scores, exported, atol=1e-12, rtol=0):
        raise ValueError("Inferência JSON diverge do modelo treinado")
    def metrics(values):
        return dict(roc_auc=float(roc_auc_score(y_test, values)), average_precision=float(average_precision_score(y_test, values)),
                    brier=float(brier_score_loss(y_test, values)), threshold=.5,
                    confusion_matrix=confusion_matrix(y_test, values >= .5, labels=[0, 1]).tolist())
    baseline = float(y_train.mean())
    importance = []
    for name in FEATURES:
        drops = []
        for repeat in range(5):
            shuffled = deepcopy(test)
            values = [r["features"][name] for r in shuffled]
            random.Random(f"{SEED}:{name}:{repeat}").shuffle(values)
            for row, value in zip(shuffled, values):
                row["features"][name] = value
            drops.append(float(roc_auc_score(y_test, scores) - roc_auc_score(y_test, forest.predict_proba(matrix(shuffled))[:, positive_index])))
        importance.append(dict(feature=name, roc_auc_drop_mean=statistics.mean(drops), repeats=5))
    report = dict(status="trained_synthetic_only", model_id=model["model_id"], dataset_id=dataset["id"], dataset_sha256=digest(dataset),
                  source="sintetico", operational_validation=False, calibrated=False, parameters=PARAMETERS,
                  split=assessment, metrics=dict(random_forest=metrics(scores), constant_train_prevalence=metrics(np.full(len(test), baseline))),
                  baseline_prevalence=baseline, permutation_importance=importance,
                  max_export_error=float(np.max(np.abs(scores - exported))),
                  versions={n: version(n) for n in ("scikit-learn", "numpy", "scipy")},
                  limitations=["Somente gerador sintético; não é validação de concessionária.",
                               "Mesmos ativos em anos distintos; não comprova generalização para ativos novos.",
                               "Um corte e uma semente; sem calibração nem seleção de hiperparâmetros no teste.",
                               "Importância por permutação não é causal; features correlacionadas limitam interpretação."])
    return model, report


def local_explanation(model, features):
    original = predict_json(model, features)
    rows = []
    for name in FEATURES:
        alternative = dict(features, **{name: model["preprocessing"]["reference"][name]})
        rows.append(dict(feature=name, value=features.get(name),
                         raw_score_delta=original["raw_score"] - predict_json(model, alternative)["raw_score"],
                         method="Ablação individual contra referência do treino; não aditiva nem causal"))
    return rows


def write_experiment(dataset, output):
    output = Path(output)
    if output.exists():
        raise FileExistsError("Experimento já existe; indicar diretório novo")
    model, report = train_experiment(dataset)
    output.mkdir(parents=True, exist_ok=False)
    files = {"dataset.json": dataset, "model.json": model, "evaluation.json": report}
    hashes = {}
    for name, value in files.items():
        content = encoded(value)
        (output / name).write_bytes(content)
        hashes[name] = hashlib.sha256(content).hexdigest()
    manifest = dict(contract_version=1, status="trained_synthetic_only", model_id=model["model_id"], source="sintetico",
                    operational_validation=False, files=hashes)
    (output / "manifest.json").write_bytes(encoded(manifest))
    return report


def load_experiment(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    if manifest.get("status") != "trained_synthetic_only" or manifest.get("source") != "sintetico" or manifest.get("operational_validation") is not False:
        raise ValueError("Artefato não é experimento sintético identificado")
    if set(manifest["files"]) != {"dataset.json", "model.json", "evaluation.json"}:
        raise ValueError("Arquivos do experimento divergentes")
    files = {}
    for name, expected in manifest["files"].items():
        content = (directory / name).read_bytes()
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError("Hash do experimento divergente: " + name)
        files[name] = json.loads(content)
    if files["model.json"]["dataset_sha256"] != digest(files["dataset.json"]):
        raise ValueError("Modelo não pertence ao dataset")
    model, report = files["model.json"], files["evaluation.json"]
    if (model.get("source") != "sintetico" or report.get("source") != "sintetico"
            or report.get("operational_validation") is not False or report.get("calibrated") is not False
            or report.get("model_id") != model.get("model_id")
            or report.get("dataset_sha256") != model.get("dataset_sha256")
            or manifest.get("model_id") != model.get("model_id")):
        raise ValueError("Metadados do experimento inconsistentes")
    return files["model.json"], files["evaluation.json"]
