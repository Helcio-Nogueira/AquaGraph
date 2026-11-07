"""PND-019: enriquecimento sintético determinístico, sem hidráulica ou UI.

Formato auxiliar de preparação; não substitui entidades canônicas completas.
Nenhuma coordenada, resultado hidráulico ou medição acústica é inventada.
"""

from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path

from src.domain.models import Inspecao, Intervencao


VERSION = "1.0.0"
DEFAULT_SEED = 19019
REFERENCE = datetime(2026, 11, 1, tzinfo=timezone.utc)
RULES = {
    "assignment": "SHA-256(version|seed|pipe_id|field) modulo faixa; IDs ordenados",
    "materials": ["ferro fundido", "PVC", "PEAD", "ferro ductil"],
    "installation_year": [1960, 2015],
    "installation_month": [1, 12],
    "installation_day": 1,
    "depth_m": [0.6, 2.0],
    "depth_step_m": 0.1,
    "missing_material": "índice ordenado múltiplo de 10",
    "missing_installation": "índice ordenado múltiplo de 13; idade também null",
    "missing_depth": "índice ordenado múltiplo de 9",
    "history": "índice múltiplo de 7 com instalação conhecida; um evento por ativo",
    "history_days_before_reference": [30, 3650],
    "history_duration_hours": 4,
    "acoustic_inventory": "índice múltiplo de 20; sem leituras ou posição geográfica",
    "availability": "atualizado_em é o instante em que o registro fica conhecido",
}
LIMITS = [
    "Dados sintéticos; não são cadastro, telemetria ou histórico real.",
    "Faixas ilustrativas sem ajuste a concessionária; não usar para calibrar F07/F10.",
    "Sem GIS: Net3 possui coordenadas de desenho sem CRS geográfico comprovado.",
    "Sensores acústicos são inventário mock; não há simulação ou sinal acústico.",
    "Idade corresponde à instalação inicial; substituições não redefinem o ativo.",
    "Ausência de evento gerado não comprova ausência de falha nem tempo sob observação.",
    "Adaptadores F01, importação no banco e UI não implementados nesta entrega.",
]


def encoded(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")


def records_as_of(records: list[dict], instant: datetime) -> list[dict]:
    """Filtra conhecimento disponível; não recalcula snapshots ou idades passadas."""
    if instant.utcoffset() is None:
        raise ValueError("Instante de consulta exige timezone")
    return [r for r in records if datetime.fromisoformat(r["atualizado_em"]) <= instant]


def build_dataset(pipe_ids: list[str], network_hash: str, *, seed: int = DEFAULT_SEED,
                  reference: datetime = REFERENCE) -> dict[str, object]:
    if type(seed) is not int or reference.utcoffset() is None:
        raise ValueError("Semente inteira e data de referência com timezone obrigatórias")
    reference = reference.astimezone(timezone.utc)
    if reference.year < 2026:
        raise ValueError("Versão 1 exige referência a partir de 2026")
    if not pipe_ids or any(not isinstance(p, str) or not p for p in pipe_ids) or len(set(pipe_ids)) != len(pipe_ids):
        raise ValueError("IDs de tubulação devem ser únicos e não vazios")
    if len(network_hash) != 64 or any(c not in "0123456789abcdef" for c in network_hash):
        raise ValueError("Hash da rede inválido")
    stamp = reference.isoformat()
    assets, events, inspections, interventions, sensors = [], [], [], [], []
    for index, pipe_id in enumerate(sorted(pipe_ids)):
        def pick(field, size):
            key = f"{VERSION}|{seed}|{pipe_id}|{field}".encode("utf-8")
            return int(hashlib.sha256(key).hexdigest(), 16) % size

        installed = None if index % 13 == 0 else datetime(1960 + pick("year", 56), 1 + pick("month", 12), 1, tzinfo=timezone.utc)
        material = None if index % 10 == 0 else RULES["materials"][pick("material", 4)]
        depth = None if index % 9 == 0 else (6 + pick("depth", 15)) / 10
        age = None if installed is None else reference.year - installed.year - ((reference.month, reference.day) < (installed.month, installed.day))
        assets.append({"trecho_id": pipe_id, "setor_id": "net3", "fonte": "mock",
                       "material": material, "material_origem": "desconhecido" if material is None else "estimativa",
                       "material_hipotese": None if material is None else "Atribuição sintética determinística; não inferida da hidráulica.",
                       "ano_instalacao": installed.year if installed else None,
                       "data_instalacao": installed.isoformat() if installed else None,
                       "idade_anos": age, "profundidade_m": depth,
                       "qualidade_cadastro": "parcial" if None in (material, installed, depth) else "estimado",
                       "atualizado_em": stamp})
        if index % 20 == 0:
            sensors.append({"id": "MOCK-AC-" + pipe_id, "trecho_id": pipe_id, "setor_id": "net3",
                            "tipo": "acustico", "fonte": "mock", "status_comunicacao": "desativado",
                            "coordenadas": None, "ultima_comunicacao": None, "atualizado_em": stamp})
        if index % 7 or installed is None:
            continue
        at = reference - timedelta(days=30 + pick("history_days", 3621))
        end = at + timedelta(hours=4)
        event_type = ("rompimento", "vazamento", "manutencao_preventiva")[pick("event_type", 3)]
        result = {"rompimento": "ruptura_confirmada", "vazamento": "vazamento_confirmado",
                  "manutencao_preventiva": "inconclusivo"}[event_type]
        inspection_id, intervention_id = "MOCK-INSP-" + pipe_id, "MOCK-INT-" + pipe_id
        kind = "substituicao_trecho" if event_type == "rompimento" else "reparo_pontual" if event_type == "vazamento" else "manutencao_preventiva"
        inspection = {"id": inspection_id, "trecho_id": pipe_id, "data_inspecao": at.isoformat(),
                      "tipo_inspecao": "acustica", "resultado": result, "descricao": "Inspeção sintética: " + event_type,
                      "responsavel": "Equipe demonstrativa mock", "fonte": "mock", "atualizado_em": at.isoformat()}
        intervention = {"id": intervention_id, "trecho_id": pipe_id, "inspecao_id": inspection_id,
                        "tipo": kind, "descricao": "Intervenção sintética; identidade do ativo preservada.",
                        "data_inicio": at.isoformat(), "data_fim": end.isoformat(), "status": "concluida",
                        "responsavel": "Equipe demonstrativa mock", "fonte": "mock", "atualizado_em": end.isoformat()}
        # Validação pelos contratos executáveis existentes, sem alterá-los.
        Inspecao(**{k: datetime.fromisoformat(v) if k in ("data_inspecao", "atualizado_em") else v for k, v in inspection.items()})
        Intervencao(**{k: datetime.fromisoformat(v) if k in ("data_inicio", "data_fim", "atualizado_em") else v for k, v in intervention.items()})
        events.append({"id": "MOCK-EVT-" + pipe_id, "trecho_id": pipe_id, "tipo": event_type,
                       "ocorrido_em": at.isoformat(), "inspecao_id": inspection_id, "intervencao_id": intervention_id,
                       "fonte": "mock", "atualizado_em": end.isoformat()})
        inspections.append(inspection)
        interventions.append(intervention)
    files = {"atributos.json": assets, "eventos.json": events, "inspecoes.json": inspections,
             "intervencoes.json": interventions, "sensores_acusticos.json": sensors}
    manifest = {"dataset_version": 1, "generator_version": VERSION, "fonte": "mock", "classification": "sintetico",
                "seed": seed, "reference_time": stamp, "sector_id": "net3", "network_sha256": network_hash,
                "rules": RULES, "limits": LIMITS,
                "counts": {name: len(rows) for name, rows in files.items()},
                "files": {name: hashlib.sha256(encoded(rows)).hexdigest() for name, rows in files.items()}}
    return {**files, "manifest.json": manifest}


def write_dataset(dataset: dict[str, object], output: Path) -> None:
    """Diretório novo obrigatório; não sobrescreve dataset publicado ou referência."""
    payloads = {name: encoded(value) for name, value in dataset.items()}
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    for name, payload in payloads.items():
        (output / name).write_bytes(payload)
