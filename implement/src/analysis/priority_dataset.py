"""T07-01/T07-08: gate de dados e split purgado; sem treino, banco ou UI.

Contrato auxiliar em contracts/f07-treinamento.md. Cobertura incompleta não
vira zero falhas; atributos disponíveis depois da origem nunca entram em treino.
"""
import calendar
from collections import Counter
from datetime import datetime, timezone
import math

FEATURES = ("material", "idade_anos", "diametro_mm", "extensao_m", "falhas_anteriores", "pressao_media_mca")
FAILURES = {"rompimento", "vazamento"}
EVENT_TYPES = FAILURES | {"manutencao_preventiva"}


def moment(value):
    if not isinstance(value, str):
        raise ValueError("Data exige texto ISO 8601 com timezone")
    result = datetime.fromisoformat(value)
    if result.utcoffset() is None:
        raise ValueError("Data exige timezone")
    return result.astimezone(timezone.utc)


def year_after(value):
    """12 meses de calendário; 29/fev vence em 28/fev no ano seguinte."""
    day = min(value.day, calendar.monthrange(value.year + 1, value.month)[1])
    return value.replace(year=value.year + 1, day=day)


def _text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(field + " exige texto não vazio")


def _row(row, as_of):
    _text(row["asset_id"], "asset_id")
    origin = moment(row["snapshot_at"])
    if origin > as_of:
        raise ValueError("Origem posterior ao conhecimento do dataset")
    if set(row["features"]) != set(FEATURES):
        raise ValueError("Features divergentes do contrato")
    values = {}
    for name in FEATURES:
        feature = row["features"][name]
        if moment(feature["known_at"]) > origin:
            raise ValueError("Feature futura: " + name)
        value = feature["value"]
        if value is not None:
            if name == "material":
                _text(value, name)
            elif type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError("Feature numérica inválida: " + name)
            elif name == "falhas_anteriores" and (type(value) is not int or value < 0):
                raise ValueError("Contagem de falhas inválida")
            elif name in ("diametro_mm", "extensao_m") and value <= 0:
                raise ValueError("Dimensão não positiva: " + name)
            elif name == "idade_anos" and value < 0:
                raise ValueError("Idade negativa")
        values[name] = value
    outcome = row["outcome"]
    start, end, known = (moment(outcome[key]) for key in ("observed_from", "observed_until", "known_at"))
    horizon = year_after(origin)
    if type(outcome["coverage_complete"]) is not bool:
        raise ValueError("coverage_complete exige booleano")
    if not outcome["coverage_complete"] or start > origin or end < horizon:
        raise ValueError("Cobertura incompleta: desfecho censurado, não é negativo")
    if end < start or known < end or known > as_of:
        raise ValueError("Conhecimento/cobertura do desfecho incoerente")
    events, ids, target = outcome["events"], set(), 0
    if not isinstance(events, list):
        raise ValueError("events exige lista")
    for event in events:
        _text(event["id"], "event.id")
        if event["id"] in ids:
            raise ValueError("Evento duplicado no desfecho")
        ids.add(event["id"])
        if event["type"] not in EVENT_TYPES:
            raise ValueError("Tipo de evento inválido")
        at, available = moment(event["occurred_at"]), moment(event["known_at"])
        if not start <= at <= end or not at <= available <= known:
            raise ValueError("Cronologia do evento incoerente")
        repair = event["repair_id"]
        if repair is not None:
            _text(repair, "repair_id")
        if origin < at <= horizon and event["type"] in FAILURES and repair is not None:
            target = 1
    return {"asset_id": row["asset_id"], "snapshot_at": origin.isoformat(),
            "horizon_end": horizon.isoformat(), "outcome_known_at": known.isoformat(),
            "features": values, "target": target}


def assess_dataset(dataset):
    """Elegibilidade estrutural, não valida representatividade ou qualidade da fonte."""
    if not isinstance(dataset, dict) or dataset.get("contract_version") != 1 or type(dataset.get("contract_version")) is not int:
        raise ValueError("Exige contrato F07 v1")
    _text(dataset["id"], "id")
    if dataset["source"] not in ("real", "sintetico"):
        raise ValueError("Natureza real/sintetico deve ser explícita")
    as_of, split = moment(dataset["as_of"]), moment(dataset["split_at"])
    if split >= as_of:
        raise ValueError("Corte deve preceder conhecimento do dataset")
    if not isinstance(dataset["rows"], list):
        raise ValueError("rows exige lista")
    rows, rejected, excluded, train, test = [], [], [], [], []
    # Duplicatas são recusadas em ambos os lados, sem escolher um vencedor.
    keys = []
    for raw in dataset["rows"]:
        try:
            _text(raw["asset_id"], "asset_id")
            keys.append((raw["asset_id"], moment(raw["snapshot_at"])))
        except (KeyError, TypeError, ValueError):
            keys.append(None)
    counts = Counter(key for key in keys if key is not None)
    for index, raw in enumerate(dataset["rows"]):
        try:
            if keys[index] is not None and counts[keys[index]] > 1:
                raise ValueError("Ativo/origem duplicados")
            row = _row(raw, as_of)
        except (KeyError, TypeError, ValueError) as error:
            rejected.append({"row_index": index, "reason": str(error)})
            continue
        row["row_index"] = index
        if moment(row["horizon_end"]) <= split and moment(row["outcome_known_at"]) <= split:
            train.append(len(rows))
        elif split <= moment(row["snapshot_at"]) < year_after(split):
            test.append(len(rows))
        else:
            excluded.append({"row_index": index, "reason": "Origem fora do split purgado de treino/teste"})
        rows.append(row)
    reasons = []
    if rejected:
        reasons.append("Linhas inválidas/censuradas: corrigir ou selecionar explicitamente outra versão do dataset")
    class_counts = {}
    for name, indices in (("train", train), ("test", test)):
        found = Counter(rows[index]["target"] for index in indices)
        class_counts[name] = {"negative": found[0], "positive": found[1]}
        if not found[0] or not found[1]:
            reasons.append("Partição " + name + " exige exemplos positivos e negativos observados")
    return {"contract_version": 1, "dataset_id": dataset["id"], "source": dataset["source"],
            "status": "blocked" if reasons else "eligible", "reasons": reasons,
            "split_at": split.isoformat(), "as_of": as_of.isoformat(), "rows": rows,
            "train_indices": train, "test_indices": test, "class_counts": class_counts,
            "rejected": rejected, "excluded": excluded,
            "operational_validation": False,
            "limitations": ["Elegibilidade estrutural não comprova calibração nem representatividade.",
                            "Dados sintéticos só suportam experimento sintético."]}


def assess_complementary(directory):
    """Diagnóstico explícito do dataset atual: nunca fabrica janelas/rótulos."""
    import hashlib
    import json
    from pathlib import Path
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    for name, expected in manifest["files"].items():
        if Path(name).name != name or hashlib.sha256((directory / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Hash/caminho complementar inválido")
    assets = json.loads((directory / "atributos.json").read_text(encoding="utf-8"))
    events = json.loads((directory / "eventos.json").read_text(encoding="utf-8"))
    kinds = Counter(event["tipo"] for event in events)
    return {"status": "blocked", "source": manifest["fonte"], "assets": len(assets),
            "events_by_type": dict(kinds), "eligible_labeled_rows": 0,
            "reasons": ["Ausência de períodos completos de observação por ativo.",
                        "Ausência de snapshots históricos disponíveis antes dos eventos.",
                        "Ativo sem evento não comprova rótulo negativo de 12 meses.",
                        "Fonte mock não sustenta validação preditiva operacional."],
            "training_performed": False, "operational_validation": False}
