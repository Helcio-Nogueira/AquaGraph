"""TAV-02/TAV-03 (DEC-029): avaliação agendada de riscos operacionais nas amostras liberadas.

HEURÍSTICA DECLARADA — não é modelo treinado, detector F10 nem confirmação de
vazamento. O nível operacional aplica limiares fixos, não calibrados, à maior queda
de pressão de junção em relação à média das amostras já liberadas: o mesmo cálculo
do ponto de atenção da Tela 1 (`attention_service.pressure_attention`), reutilizado.
A série Net3 de referência não contém vazamento injetado; os níveis refletem demanda
e manobras de bombas e reservatórios. As 5 primeiras prioridades preventivas F07
(heurística v2) e a fila do experimento RF sintético acompanham o resultado em
listas separadas: prioridade preventiva não se soma à prioridade de ocorrência.

`assess` é pura: recebe o snapshot liberado e devolve o payload, sem banco ou relógio.
`RiskMonitor` lê pelo papel leitor (amostras pendentes e snapshot da amostra exata) e
grava pela função `aq_api.record_risk_assessment` do papel worker. Não lê amostra
futura, não avança o relógio e não executa simulação hidráulica.
"""

from decimal import ROUND_FLOOR, Decimal
import logging

from src.replay.postgres import ReplayWorker
from src.services import priority_service
from src.services.attention_service import pressure_attention
from src.services.network_query import NetworkQueryService
from src.services.priority_experiment_service import rank_experiment

MODEL_ID = "risco-operacional-limiar-v1"
METHOD = "limiar_maior_queda_pressao_vs_media_liberada"
CLASSIFICATION = "heuristica_declarada_nao_treinada"
SCHEMA_VERSION = 1
# Limiares heurísticos declarados (DEC-029), não calibrados: queda em mca.
ATTENTION_MCA = 10.0
TEAM_MCA = 20.0
TOP = 5
LEVEL_LABELS = {
    "monitorar": "Monitorar",
    "atencao": "Atenção do operador",
    "acionar_equipe": "Acionar equipe técnica",
    "indisponivel": "Avaliação indisponível",
}
RECOMMENDATIONS = {
    "monitorar": "Manter o acompanhamento de rotina. Nenhuma ação de campo é indicada por este limiar.",
    "atencao": ("Operador: conferir a área de busca (trechos candidatos) e o estado de bombas e reservatórios, "
                "e acompanhar as próximas amostras antes de acionar campo."),
    "acionar_equipe": ("Acionar a equipe técnica para verificação em campo na área de busca e informar a "
                       "supervisão. Queda grave de pressão não é vazamento confirmado."),
    "indisponivel": "Aguardar a próxima amostra liberada: a comparação com a média exige ao menos 2 amostras.",
}
LIMITATIONS = (
    "Série Net3 de referência sem vazamento injetado: os níveis refletem variações de demanda e manobras de "
    "bombas e reservatórios, não falhas detectadas.",
    f"Limiares de {ATTENTION_MCA:.0f} e {TEAM_MCA:.0f} mca heurísticos e não calibrados (DEC-029): demonstram o "
    "mecanismo e não servem para operar.",
    "Não é detecção F10 nem vazamento confirmado: o nível descreve a maior queda de pressão de junção em relação "
    "à média das amostras já liberadas.",
    "Prioridade de ocorrência (este nível) não é prioridade preventiva (F07, horizonte de 12 meses); as listas "
    "são separadas e não se somam.",
    "Hidráulica simulada (WNTR/EPANET) e cadastro mock: não é telemetria real de concessionária.",
)
F07_LABEL = "Heurística transparente, não modelo treinado (DEC-025)"
RF_LABEL = ("Experimento RF treinado só com dados sintéticos; não validado operacionalmente nem calibrado "
            "(DEC-026/DEC-027)")


def level_for(drop_mca: float) -> str:
    """Nível pela maior queda (mca): < 10 monitorar; 10 a < 20 atenção; >= 20 acionar equipe."""
    if drop_mca >= TEAM_MCA:
        return "acionar_equipe"
    if drop_mca >= ATTENTION_MCA:
        return "atencao"
    return "monitorar"


def truncated(value: float, digits: int = 2) -> float:
    """Trunca (não arredonda): o valor exibido nunca cruza o limiar do nível, p.ex. 9,996 vira 9,99.

    Usa a representação decimal mais curta do float: `value * 100` em binário perderia um centésimo
    (0,29 viraria 0,28; 1,15 viraria 1,14).
    """
    return float(Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_FLOOR))


def _number(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def _describe(error: Exception) -> str:
    return f"{type(error).__name__}: {str(error)[:200]}"


def _reason(level: str, attention: dict, drop: float) -> str:
    samples = attention["released_samples"]
    if drop <= 0:
        return (f"Nenhuma junção abaixo da média das {samples} amostras liberadas (menor diferença: nó "
                f"{attention['node_id']}, {_number(truncated(attention['deviation_mca']))} mca acima da média).")
    band = {"monitorar": f"abaixo de {_number(ATTENTION_MCA, 0)} mca",
            "atencao": f"entre {_number(ATTENTION_MCA, 0)} e {_number(TEAM_MCA, 0)} mca",
            "acionar_equipe": f"igual ou acima de {_number(TEAM_MCA, 0)} mca"}[level]
    return (f"Maior queda de pressão: nó {attention['node_id']}, {_number(truncated(drop))} mca abaixo da média das "
            f"{samples} amostras liberadas ({band}).")


def _cadastre_gap(snapshot: dict, dataset_id: str | None) -> str | None:
    """Motivo para não calcular listas preventivas: sem dataset ou sem cadastro visível até a amostra."""
    if dataset_id is None:
        return "Sem dataset complementar visível nesta reprodução."
    visible = sum(1 for r in snapshot.get("records") or []
                  if r["kind"] == "atributos" and not r["sem_vinculo"] and not r["conflito"])
    if not visible:
        # Evita gravar, de forma permanente, ranking de 117 trechos sem cadastro (p.ex. ID digitado errado).
        return (f"Sem registros cadastrais visíveis do dataset {dataset_id} até esta amostra (ID inexistente ou "
                "cadastro ainda não disponível); a lista preventiva não é calculada sem cadastro.")
    return None


def _priorities(snapshot: dict, layout: dict, dataset_id: str | None, gap: str | None) -> dict:
    if gap:
        return {"status": "indisponivel", "label": F07_LABEL, "reason": gap}
    try:
        evaluations = priority_service.prioritize(snapshot, layout, dataset_id)
    except Exception as error:  # lista complementar: falha não impede registrar o nível operacional
        return {"status": "indisponivel", "label": F07_LABEL, "reason": _describe(error)}
    return {"status": "disponivel", "label": F07_LABEL, "model_id": priority_service.MODEL_ID,
            "source": priority_service.SOURCE, "horizon_months": 12, "evaluated_pipes": len(evaluations),
            "items": [{"position": position, "pipe_id": item.trecho_id, "score": item.score_prioridade,
                       "category": item.categoria, "uncertainty": item.incerteza_cadastral,
                       "missing_factors": list(item.fatores_ausentes), "recommendation": item.recomendacao}
                      for position, item in enumerate(evaluations[:TOP], 1)]}


def _experiment(snapshot: dict, layout: dict, experiment, gap: str | None) -> dict:
    if gap:
        return {"status": "indisponivel", "label": RF_LABEL, "reason": gap}
    try:
        ranked = experiment(snapshot, layout)
        items = [{"position": position, "pipe_id": row["pipe_id"], "raw_score": row["raw_score"],
                  "priority_score": row["priority_score"], "candidate": row["candidate"],
                  "missing": list(row["missing"]), "action": row["action"]}
                 for position, row in enumerate(ranked["rows"][:TOP], 1)]
        identity = {"model_id": ranked["model_id"], "dataset_id": ranked["dataset_id"], "threshold": ranked["threshold"]}
    except Exception as error:  # artefato ausente/inválido: registra indisponível, sem derrubar a avaliação
        return {"status": "indisponivel", "label": RF_LABEL, "reason": _describe(error)}
    return {"status": "disponivel", "label": RF_LABEL, **identity, "operational_validation": False,
            "calibrated": False, "items": items}


def assess(snapshot: dict, layout: dict, lengths_m: dict | None = None, dataset_id: str | None = None, *,
           experiment=rank_experiment) -> dict:
    """Payload da avaliação de uma amostra liberada; não altera o snapshot recebido."""
    sample = snapshot.get("sample")
    if sample is None:
        raise ValueError("Snapshot sem amostra liberada")
    attention = pressure_attention(snapshot, layout, lengths_m)
    if attention["status"] == "indisponivel":
        level, drop = "indisponivel", None
        reason = "Avaliação indisponível: " + attention["reason"]
    else:
        drop = max(-attention["deviation_mca"], 0.0)
        level = level_for(drop)
        reason = _reason(level, attention, drop)
    gap = _cadastre_gap(snapshot, dataset_id)  # mesmo motivo para as duas listas preventivas
    return {
        "schema_version": SCHEMA_VERSION, "model_id": MODEL_ID, "method": METHOD, "classification": CLASSIFICATION,
        "sample_index": sample["sample_index"], "simulated_at": sample["simulated_at"],
        "network_sha256": sample.get("network_sha256"), "dataset_id": dataset_id,
        "level": level, "level_label": LEVEL_LABELS[level], "reason": reason,
        "recommendation": RECOMMENDATIONS[level],
        "thresholds_mca": {"atencao": ATTENTION_MCA, "acionar_equipe": TEAM_MCA},
        "pressure_point": {**attention, "drop_mca": drop},
        "priorities_f07": _priorities(snapshot, layout, dataset_id, gap),
        "experiment_rf": _experiment(snapshot, layout, experiment, gap),
        "limitations": list(LIMITATIONS),
    }


def check_dataset(query, replay_id: str, dataset_id: str) -> str:
    """Recusa dataset explícito que não está visível na reprodução (p.ex. erro de digitação)."""
    visible = query.datasets(replay_id)
    if dataset_id not in visible:
        raise ValueError(f"Dataset {dataset_id} não está visível na reprodução {replay_id}. Visíveis: "
                         + (", ".join(visible) or "nenhum (a reprodução já liberou alguma amostra?)"))
    return dataset_id


class RiskMonitor:
    """Processa, por ciclo, um lote pequeno de amostras liberadas ainda sem avaliação.

    Lote padrão de 1 amostra: a avaliação roda no mesmo laço do serviço e levou 0,53 a
    0,87 s por amostra no banco de desenvolvimento (até 1,28 a 2 s sob carga, na revisão).
    Esse tempo pode atrasar a liberação seguinte nessa medida, nunca adiantá-la. Com 30 s
    por hora simulada há uma amostra nova a cada 30 s, então o lote 1 acompanha o ritmo.
    """

    def __init__(self, replay_id: str, dataset_id: str | None = None, *, query=None, writer=None,
                 batch_size: int = 1, max_attempts: int = 3, experiment=rank_experiment, on_recorded=None):
        if not isinstance(replay_id, str) or not replay_id.strip():
            raise ValueError("ID de reprodução obrigatório")
        if type(batch_size) is not int or batch_size < 1 or type(max_attempts) is not int or max_attempts < 1:
            raise ValueError("Lote e tentativas devem ser inteiros positivos")
        self.replay_id, self.dataset_id = replay_id, dataset_id
        self.query = query or NetworkQueryService()
        self.writer = writer or ReplayWorker()
        self.experiment = experiment
        self.batch_size, self.max_attempts, self.on_recorded = batch_size, max_attempts, on_recorded
        self.failures: dict[int, int] = {}
        self.abandoned: set[int] = set()

    def _dataset(self) -> str | None:
        if self.dataset_id is None:
            found = self.query.datasets(self.replay_id)
            self.dataset_id = found[0] if found else None
        return self.dataset_id

    def assess_sample(self, sample_index: int) -> dict:
        dataset_id = self._dataset()
        snapshot = self.query.snapshot(self.replay_id, dataset_id or "", sample_index=sample_index)
        sample = snapshot["sample"]
        if sample is None:
            raise ValueError("Amostra não liberada para avaliação")
        layout = self.query.schematic_layout(sample["network_sha256"])
        lengths = self.query.network_summary(sample["network_sha256"])["lengths_m"]
        payload = assess(snapshot, layout, lengths, dataset_id, experiment=self.experiment)
        result = self.writer.record_assessment(self.replay_id, sample_index, payload["model_id"], payload["level"], payload)
        if result.get("divergent"):
            logging.warning("Avaliação já registrada difere da recalculada na amostra %s; a primeira prevalece.", sample_index)
        if self.on_recorded is not None and not result.get("already_present"):
            try:
                self.on_recorded(payload, result)
            except Exception as error:  # exibição não desfaz nem invalida a avaliação já gravada
                logging.warning("Aviso de avaliação não exibido na amostra %s: %s", sample_index, _describe(error))
        return result

    def run_once(self) -> dict:
        pending = self.query.risk_pending(self.replay_id, self.batch_size, sorted(self.abandoned))
        summary = {"pending": len(pending), "recorded": 0, "already_present": 0, "failed": 0}
        for index in pending:
            try:
                result = self.assess_sample(index)
            except Exception as error:  # isola a amostra; liberação e demais amostras seguem
                summary["failed"] += 1
                self.failures[index] = self.failures.get(index, 0) + 1
                logging.warning("Avaliação de risco falhou na amostra %s (tentativa %s): %s",
                                index, self.failures[index], _describe(error))
                if self.failures[index] >= self.max_attempts:
                    self.abandoned.add(index)
                    logging.warning("Amostra %s fica sem avaliação neste processo após %s tentativas.",
                                    index, self.max_attempts)
                continue
            self.failures.pop(index, None)
            summary["already_present" if result.get("already_present") else "recorded"] += 1
        return summary
