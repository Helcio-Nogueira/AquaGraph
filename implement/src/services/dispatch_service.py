"""Seção "Envio de equipes" (DEC-031, provisória): composição de dados que já existem, sem regra nova de risco.

Duas listas separadas (prioridade de ocorrência ≠ prioridade preventiva; não se somam):
- **Agora**: a avaliação agendada gravada até a amostra exibida (`risk_monitor`, DEC-029). Nível "acionar
  equipe técnica" ou "atenção do operador" vira uma ordem de verificação na área de busca (nó, trechos
  candidatos, km, queda e a recomendação gravada). "Monitorar" ou indisponível: sem envio urgente.
  Avaliação de amostra posterior à exibida nunca é usada.
- **Planejado**: as primeiras tubulações do ranking F07 (heurística v2) do snapshot exibido, com a ação curta
  correspondente à recomendação do próprio `priority_service`.

Não há cadastro de equipes: nenhuma equipe, tempo de deslocamento ou recurso é inventado. Nada é gravado.
"""

from src.services.priority_service import MODEL_ID as F07_MODEL_ID
from src.services.risk_monitor import truncated

VERSION = "secao-envio-composicao-v1"
PLANNED_TOP = 5
FIELD_LEVELS = ("acionar_equipe", "atencao")
ELEVATED = ("alta", "indeterminada")
NOTICE = "Verificação em campo, não vazamento confirmado."
RULE = ("Agora vem da avaliação agendada (ocorrência); Planejado vem do ranking F07 (preventiva, 12 meses). "
        "As listas são separadas e não se somam.")
# Ação curta: espelha as condições de `priority_service._assessment` (o texto completo segue na recomendação).
ACTIONS = {"elevated": "Cadastro ou inspeção exploratória em campo", "high": "Inspeção preventiva no próximo ciclo",
           "media": "Observação e completar o cadastro", "low": "Inspeção de rotina"}

__all__ = ["PLANNED_TOP", "dispatch", "now_orders", "planned_orders"]


def _action(category: str, uncertainty: str) -> str:
    if uncertainty in ELEVATED:
        return ACTIONS["elevated"]
    if category in ("critica", "alta"):
        return ACTIONS["high"]
    return ACTIONS["media"] if category == "media" else ACTIONS["low"]


def now_orders(overview: dict | None, shown_sample: int) -> dict:
    """Ordem de verificação a partir da avaliação gravada até `shown_sample` (nunca de amostra futura)."""
    if overview is None:
        return {"status": "indisponivel", "orders": [], "message": "Avaliações agendadas indisponíveis nesta consulta."}
    current = overview.get("current")
    if current is None:
        return {"status": "sem_avaliacao", "orders": [],
                "message": "Sem avaliação agendada gravada até a amostra exibida."}
    if current["sample_index"] > shown_sample:
        return {"status": "sem_avaliacao", "orders": [],
                "message": f"Avaliação da amostra {current['sample_index']} é posterior à exibida ({shown_sample}); não usada."}
    payload = current.get("payload") or {}
    level = current["level"]
    base = {"sample_index": current["sample_index"], "simulated_at": current.get("simulated_at"), "level": level,
            "level_label": payload.get("level_label", level), "reason": payload.get("reason", ""),
            "recommendation": payload.get("recommendation", "")}
    point = payload.get("pressure_point") or {}
    if level in FIELD_LEVELS and point.get("node_id"):
        drop = point.get("drop_mca")
        order = {"kind": "verificacao_area_busca", "priority": level, "priority_label": base["level_label"],
                 "node_id": point["node_id"], "candidate_pipes": list(point.get("candidate_pipes") or []),
                 "search_km": point.get("search_km"), "total_km": point.get("total_km"),
                 "drop_mca": None if drop is None else truncated(drop), "action": base["recommendation"],
                 "notice": NOTICE}
        return {**base, "status": "envio", "orders": [order]}
    if level == "monitorar":
        message = "Sem envio urgente: a avaliação gravada está em monitorar."
    elif level in FIELD_LEVELS:
        message = "Nível gravado sem ponto de pressão identificado; sem ordem de verificação."
    else:
        message = "Avaliação indisponível nesta amostra; sem envio urgente."
    return {**base, "status": "sem_envio", "orders": [], "message": message}


def planned_orders(evaluations, top: int = PLANNED_TOP, search_pipes=()) -> list[dict]:
    """Primeiras posições do ranking F07, na ordem do serviço; `search_pipes` só marca coincidência."""
    search = set(search_pipes or ())
    return [{"position": position, "pipe_id": item.trecho_id, "score": item.score_prioridade,
             "category": item.categoria, "uncertainty": item.incerteza_cadastral,
             "elevated": item.incerteza_cadastral in ELEVATED, "action": _action(item.categoria, item.incerteza_cadastral),
             "recommendation": item.recomendacao, "missing": list(item.fatores_ausentes),
             "in_search_area": item.trecho_id in search}
            for position, item in enumerate(list(evaluations)[:top], start=1)]


def dispatch(overview: dict | None, shown_sample: int, evaluations, top: int = PLANNED_TOP) -> dict:
    now = now_orders(overview, shown_sample)
    search = [pipe for order in now["orders"] for pipe in order["candidate_pipes"]]
    return {"version": VERSION, "shown_sample": shown_sample, "rule": RULE, "now": now,
            "planned": {"model_id": F07_MODEL_ID, "horizon_months": 12,
                        "items": planned_orders(evaluations, top, search)}}
