"""F07 (T07-02/T07-03/T07-07): priorização preventiva com incerteza cadastral aditiva.

HEURÍSTICA TRANSPARENTE — não é o modelo preditivo treinado da DEC-008. Não há
base temporal elegível (PND-011) nem dependência de ML aprovada; os pesos abaixo
são declarados, não aprendidos. `propensao_falha_12m` recebe o índice heurístico
por exigência do contrato 2.13 e não é probabilidade calibrada.

Fatores (DEC-008): material, idade (ano de instalação), histórico de falhas
(eventos de vazamento/rompimento) e pressão média das amostras já liberadas.
Regras CA-009/DEC-014: fator ausente recebe imputação conservadora — o
percentil 75 dos valores observados no setor para aquele fator (0,75 se nenhum
foi observado), nunca o valor favorável — e soma um ajuste aditivo de incerteza; incerteza alta ou
indeterminada mantém o trecho no mínimo na categoria “media”. Ausência de
histórico não equivale a ausência de risco.
"""

from datetime import datetime, timedelta

from src.domain.models import AvaliacaoPrioridade, FatorPrioridade

MODEL_ID = "f07-heuristica-transparente-v1"
SOURCE = "heuristica_transparente_nao_treinada"
WEIGHTS = {"Material": 0.25, "Ano de Instalação": 0.25, "Histórico de Falhas": 0.30, "Pressão média": 0.20}
# Fragilidade relativa declarada (ordinal), não estimada de dados.
MATERIAL_FRAGILITY = {"ferro fundido": 0.8, "ferro ductil": 0.5, "pvc": 0.4, "pead": 0.3}
AGE_SATURATION_YEARS = 60
FAILURE_SATURATION = 2
FAILURE_KINDS = {"vazamento", "rompimento"}
CONSERVATIVE = 0.75  # imputação sem nenhum valor observado no setor para o fator
CONSERVATIVE_QUANTILE = 0.75  # fator ausente recebe o percentil 75 dos valores observados no setor
UNCERTAINTY_STEP = 0.05  # ajuste aditivo por fator crítico ausente
CRITICAL = ("Material", "Ano de Instalação", "Histórico de Falhas")
CATEGORIES = ((0.75, "critica"), (0.6, "alta"), (0.4, "media"), (0.2, "baixa"), (0.0, "insignificante"))
ELEVATED_BADGE = "Incerteza Elevada — Cadastro Incompleto"


def _category(score: float) -> str:
    return next(name for threshold, name in CATEGORIES if score >= threshold)


def _uncertainty(asset: dict | None, absent: list[str]) -> str:
    if asset is None:
        return "indeterminada"
    critical = [name for name in absent if name in CRITICAL]
    if len(critical) >= 2:
        return "alta"
    if critical or asset.get("qualidade_cadastro") != "cadastro" or asset.get("material_origem") != "cadastro":
        return "media"
    return "baixa"


def _pressure_scale(values: list[float]) -> tuple[float, float]:
    low, high = (min(values), max(values)) if values else (0.0, 1.0)
    return low, max(high - low, 1e-9)


def _quantile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def evaluate(pipe_ids: list[str], assets: dict, history: dict, mean_pressure: dict, *, evaluated_at: datetime,
             dataset_id: str) -> list[AvaliacaoPrioridade]:
    """Avalia trechos; `history[pipe]` = lista de registros (eventos/inspeções/intervenções) liberados."""
    low, span = _pressure_scale([v for v in mean_pressure.values() if v is not None])
    observations = [_observe(pipe_id, assets, history, mean_pressure, low, span) for pipe_id in pipe_ids]
    imputation = {}
    for name in WEIGHTS:
        values = [observed[name] for _, observed, _, _ in observations if name in observed]
        imputation[name] = _quantile(values, CONSERVATIVE_QUANTILE) if values else CONSERVATIVE
    evaluations = []
    for pipe_id, observed, absent, notes in observations:
        asset = assets.get(pipe_id)
        base = sum(WEIGHTS[name] * value for name, value in observed.items())
        imputed = sum(WEIGHTS[name] * imputation[name] for name in absent)
        adjustment = UNCERTAINTY_STEP * len([name for name in absent if name in CRITICAL])
        score = min(base + imputed + adjustment, 1.0)
        uncertainty = _uncertainty(asset, absent)
        category = _category(score)
        if uncertainty in ("alta", "indeterminada") and category in ("baixa", "insignificante"):
            category = "media"  # CA-009: incompletude nunca rebaixa a atenção preventiva
        factors = [FatorPrioridade(nome=name, valor=round(observed[name], 3), peso=WEIGHTS[name],
                                   descricao=notes[name] + f" · contribuição {WEIGHTS[name] * observed[name]:.3f}")
                   for name in WEIGHTS if name in observed]
        factors += [FatorPrioridade(nome=name, valor=None, peso=WEIGHTS[name],
                                    descricao=f"Ausente · imputação conservadora {imputation[name]:.3f} (P75 do setor) "
                                              f"· contribuição {WEIGHTS[name] * imputation[name]:.3f}") for name in absent]
        factors.append(FatorPrioridade(nome="ajuste_incerteza", valor=round(adjustment, 3), peso=None,
                                       descricao="Termo aditivo de incerteza cadastral (CA-009/DEC-014)"))
        evaluations.append(_assessment(pipe_id, score, factors, category, absent, uncertainty, evaluated_at, dataset_id))
    return sorted(evaluations, key=lambda item: (-item.score_prioridade, item.trecho_id))


def _observe(pipe_id, assets, history, mean_pressure, low, span):
    """Fatores observados (normalizados em [0, 1]), ausentes e notas explicativas de um trecho."""
    asset = assets.get(pipe_id)
    records = history.get(pipe_id) or []
    observed, absent, notes = {}, [], {}
    material = (asset or {}).get("material")
    if material is not None and material.lower() in MATERIAL_FRAGILITY:
        observed["Material"] = MATERIAL_FRAGILITY[material.lower()]
        notes["Material"] = material + (" (estimativa)" if asset.get("material_origem") == "estimativa" else "")
    else:
        absent.append("Material")
    age = (asset or {}).get("idade_anos")
    if (asset or {}).get("ano_instalacao") is not None and age is not None:
        observed["Ano de Instalação"] = min(age / AGE_SATURATION_YEARS, 1.0)
        notes["Ano de Instalação"] = f"{asset['ano_instalacao']} ({age} anos)"
    else:
        absent.append("Ano de Instalação")
    if records:
        failures = sum(1 for r in records if r["kind"] == "eventos" and r["data"].get("tipo") in FAILURE_KINDS)
        observed["Histórico de Falhas"] = min(failures / FAILURE_SATURATION, 1.0)
        notes["Histórico de Falhas"] = f"{failures} falha(s) em {len(records)} registro(s)"
    else:
        # Sem registros não comprova ausência de falhas (mocks/net3-complementar/README.md).
        absent.append("Histórico de Falhas")
    pressure = mean_pressure.get(pipe_id)
    if pressure is not None:
        observed["Pressão média"] = min(max((pressure - low) / span, 0.0), 1.0)
        notes["Pressão média"] = f"{pressure:.1f} mca (média das amostras liberadas)"
    else:
        absent.append("Pressão média")
    return pipe_id, observed, absent, notes


def _assessment(pipe_id, score, factors, category, absent, uncertainty, evaluated_at, dataset_id):
    if uncertainty in ("alta", "indeterminada"):
        recommendation = ("Incerteza Alta — Dados Insuficientes: realizar cadastro em campo ou inspeção "
                          "exploratória (faltam " + ", ".join(absent) + "). Ausência de histórico não "
                          "equivale a ausência de risco.")
    elif category in ("critica", "alta"):
        recommendation = "Priorizar inspeção preventiva no próximo ciclo."
    elif category == "media":
        recommendation = "Manter sob observação e completar fatores ausentes."
    else:
        recommendation = "Inspeção de rotina."
    return AvaliacaoPrioridade(
        id=f"prioridade-{pipe_id}-{evaluated_at:%Y%m%dT%H%M}", trecho_id=pipe_id,
        score_prioridade=round(score, 4), fatores=factors, categoria=category, recomendacao=recommendation,
        data_avaliacao=evaluated_at, validade_ate=evaluated_at + timedelta(days=1), fonte=SOURCE,
        modelo_id=MODEL_ID, dataset_id=dataset_id, horizonte_meses=12,
        propensao_falha_12m=round(score, 4), fatores_ausentes=absent, incerteza_cadastral=uncertainty,
    )


def prioritize(snapshot: dict, layout: dict, dataset_id: str) -> list[AvaliacaoPrioridade]:
    """Ranking do setor a partir do snapshot liberado (registros + pressure_stats); não lê o banco."""
    records = [r for r in snapshot.get("records") or [] if not r["sem_vinculo"] and not r["conflito"]]
    assets = {r["trecho_id"]: r["data"] for r in records if r["kind"] == "atributos"}
    history = {}
    for record in records:
        if record["kind"] in ("eventos", "inspecoes", "intervencoes"):
            history.setdefault(record["trecho_id"], []).append(record)
    stats = {item["node_id"]: item["mean_pressure_mca"] for item in snapshot.get("pressure_stats") or []}
    mean_pressure = {}
    for pipe_id, item in layout.items():
        ends = [stats.get(item["start_node_id"]), stats.get(item["end_node_id"])]
        known = [value for value in ends if value is not None]
        mean_pressure[pipe_id] = sum(known) / len(known) if len(known) == 2 else None
    pipe_ids = sorted(set(layout) | set(assets))
    evaluated_at = datetime.fromisoformat(snapshot["sample"]["simulated_at"])
    return evaluate(pipe_ids, assets, history, mean_pressure, evaluated_at=evaluated_at, dataset_id=dataset_id)
