"""Consultas do estado liberado e do traçado esquemático da referência.

pressure_stats agrega apenas amostras já liberadas até o instante do snapshot,
na mesma consulta; não lê amostras futuras nem avança o relógio. O snapshot pode
ser da última amostra liberada ou de uma amostra liberada específica (DEC-029).
"""

from copy import deepcopy
from datetime import datetime
from functools import lru_cache
import hashlib
from pathlib import Path

from src.adapters.net3_inventory import node_layout, pipe_details, pipe_layout
from src.persistence.postgres import Postgres, literal
from src.services.integration_service import dataset_identifier


REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference" / "net3"
# Serviço parado: reprodução `executando` sem atividade do worker há mais que isto. O worker
# atualiza `last_real_at` a cada tick (1–2 s) e no resume; a folga cobre o atraso do agendador
# (~2 s) e a avaliação agendada no mesmo laço (medida até ~2 s), com sobra. Não usa o tempo
# desde a última liberação, que inclui a pausa (pausar e retomar não é "serviço parado").
STALL_IDLE_S = 15
# Folga além de um período sem liberação antes de deixar de estimar a próxima amostra (atraso do agendador).
ESTIMATE_MARGIN_S = 5
VERSIONED_DATASET = Path(__file__).resolve().parents[3] / "mocks" / "net3-complementar" / "v1"


def versioned_dataset_id(preparation_id: str) -> str | None:
    """ID que o dataset versionado (mocks/net3-complementar/v1) recebe ao ser importado nesta preparação."""
    try:
        manifest_sha256 = hashlib.sha256((VERSIONED_DATASET / "manifest.json").read_bytes()).hexdigest()
    except OSError:
        return None
    return dataset_identifier(preparation_id, manifest_sha256)


@lru_cache(maxsize=8)
def _reference(kind: str, inp_sha256: str):
    # Leitura WNTR uma vez por processo e por hash real do arquivo; consumidores recebem cópias.
    reader = {"pipes": pipe_layout, "nodes": node_layout, "details": pipe_details}[kind]
    return reader(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json")


def _verified(kind: str, network_sha256: str, message: str):
    # Chave do cache = hash atual do INP: divergência não fica memorizada e troca de arquivo invalida.
    current = hashlib.sha256((REFERENCE_DIR / "Net3.inp").read_bytes()).hexdigest()
    if current != network_sha256:
        raise ValueError(message)
    value, actual_hash = _reference(kind, current)
    if actual_hash != network_sha256:
        raise ValueError(message)
    return deepcopy(value)


class NetworkQueryService:
    def __init__(self):
        self.database = Postgres("aquagraph_reader")

    def replays(self):
        return self.database.query("(SELECT coalesce(jsonb_agg(to_jsonb(r) ORDER BY replay_id),'[]'::jsonb) FROM aq_operational.runs r)")

    def snapshot(self, replay_id: str, dataset_id: str, sample_index: int | None = None) -> dict:
        """Última amostra liberada ou, com `sample_index`, a amostra liberada indicada.

        Índice ainda não liberado devolve sample null e listas vazias: as views só
        expõem índices <= cursor. Predicados constantes por reprodução/índice, numa
        única consulta, permitem ao PostgreSQL filtrar dentro das views security_barrier.
        """
        replay, dataset = literal(replay_id), literal(dataset_id)
        if sample_index is None:
            index = f"(SELECT max(sample_index) FROM aq_operational.samples WHERE replay_id={replay})"
        elif type(sample_index) is int and sample_index >= 0:
            index = str(sample_index)
        else:
            raise ValueError("Índice de amostra inválido")
        return self.database.query(f"""(WITH state AS (
          SELECT * FROM aq_operational.runs WHERE replay_id={replay}
        ), chosen AS (
          SELECT * FROM aq_operational.samples WHERE replay_id={replay} AND sample_index={index}
        ) SELECT jsonb_build_object(
          'status',(SELECT to_jsonb(s) FROM state s),
          'sample',(SELECT to_jsonb(chosen) FROM chosen),
          'records',(SELECT coalesce(jsonb_agg(to_jsonb(c) ORDER BY c.kind,c.record_id,c.ordinal),'[]'::jsonb)
           FROM aq_operational.complementary_records c WHERE c.replay_id={replay} AND c.sample_index={index} AND c.dataset_id={dataset}),
          'nodes',(SELECT coalesce(jsonb_agg(to_jsonb(n) ORDER BY n.node_id),'[]'::jsonb) FROM aq_operational.nodes n
           WHERE n.replay_id={replay} AND n.sample_index={index}),
          'links',(SELECT coalesce(jsonb_agg(to_jsonb(k) ORDER BY k.link_id),'[]'::jsonb) FROM aq_operational.links k
           WHERE k.replay_id={replay} AND k.sample_index={index}),
          'pressure_stats',(SELECT coalesce(jsonb_agg(to_jsonb(p) ORDER BY p.node_id),'[]'::jsonb) FROM (
            SELECT n.node_id,n.node_type,avg(n.pressure_mca) AS mean_pressure_mca,count(*) AS samples
            FROM aq_operational.nodes n WHERE n.replay_id={replay} AND n.sample_index<={index} AND EXISTS(SELECT 1 FROM chosen)
            GROUP BY n.node_id,n.node_type) p)
        ))""")

    def risk_pending(self, replay_id: str, limit: int, exclude=()) -> list[int]:
        """Amostras liberadas ainda sem avaliação de risco registrada, em ordem temporal."""
        if type(limit) is not int or limit < 1 or any(type(index) is not int for index in exclude):
            raise ValueError("Limite ou exclusões inválidos")
        skipped = "ARRAY[" + ",".join(str(index) for index in exclude) + "]::integer[]"
        return self.database.query(f"""(SELECT coalesce(jsonb_agg(sample_index ORDER BY sample_index),'[]'::jsonb) FROM (
          SELECT sample_index FROM aq_operational.risk_pending WHERE replay_id={literal(replay_id)}
          AND sample_index <> ALL({skipped}) ORDER BY sample_index LIMIT {limit}) p)""")

    def risk_assessments(self, replay_id: str) -> list[dict]:
        """Avaliações agendadas gravadas (DEC-029), somente de amostras liberadas."""
        return self.database.query(f"""(SELECT coalesce(jsonb_agg(to_jsonb(a) ORDER BY a.sample_index,a.model_id),'[]'::jsonb)
          FROM aq_operational.risk_assessments a WHERE a.replay_id={literal(replay_id)})""")

    def run_status(self, replay_id: str, model_id: str | None = None) -> dict | None:
        """Consulta leve para o acompanhamento ao vivo: estado/cursor, última liberação e última avaliação.

        Só lê views do leitor; não avança o relógio. `next_release_in_s` é estimativa
        (última liberação + segundos por hora); o agendador pode atrasar cerca de 2 s.
        `stalled`: em execução, mas sem atividade do worker (`last_real_at`) há mais que
        `STALL_IDLE_S` — p.ex. serviço `serve`/lançador interrompido sem pausar. `worker_idle_s`
        é essa idade. `latest_assessed`: maior amostra com avaliação gravada (do `model_id`, se dado).
        """
        replay = literal(replay_id)
        model = "" if model_id is None else f" AND model_id={literal(model_id)}"
        # Sem a migração 005 a view de avaliações não existe: o acompanhamento ao vivo continua, sem `latest_assessed`.
        assessed = (f"(SELECT max(sample_index) FROM aq_operational.risk_assessments WHERE replay_id={replay}{model})"
                    if self._assessments_view() else "NULL")
        found = self.database.query(f"""(SELECT jsonb_build_object('status',to_jsonb(r),'now',clock_timestamp(),
          'latest_available_at',(SELECT available_at FROM aq_operational.samples WHERE replay_id={replay}
           ORDER BY sample_index DESC LIMIT 1),
          'latest_assessed',{assessed})
          FROM aq_operational.runs r WHERE r.replay_id={replay})""")
        if found is None:
            return None
        status = found["status"]
        now = datetime.fromisoformat(found["now"])
        since = idle = None
        if found["latest_available_at"]:
            since = max((now - datetime.fromisoformat(found["latest_available_at"])).total_seconds(), 0.0)
        if status.get("last_real_at"):
            idle = max((now - datetime.fromisoformat(status["last_real_at"])).total_seconds(), 0.0)
        running = status["state"] == "executando"
        period = status.get("seconds_per_hour")
        # A próxima liberação depende do tempo ATIVO (sem pausas), que a view não expõe. Se já passou mais que um
        # período desde a última liberação (houve pausa ou atraso), não há estimativa honesta: devolve None.
        waiting = running and since is not None and period and since <= period + ESTIMATE_MARGIN_S
        return {**status, "latest_available_at": found["latest_available_at"], "latest_assessed": found["latest_assessed"],
                "since_release_s": since, "worker_idle_s": idle,
                "next_release_in_s": max(period - since, 0.0) if waiting else None,
                "stalled": bool(running and idle is not None and idle > STALL_IDLE_S)}

    _assessments_known = False

    def _assessments_view(self) -> bool:
        """Se a view de avaliações (migração 005) existe; lembra só o 'sim' (schema não regride)."""
        if NetworkQueryService._assessments_known:
            return True
        exists = bool(self.database.query("(SELECT to_regclass('aq_operational.risk_assessments') IS NOT NULL)"))
        NetworkQueryService._assessments_known = exists
        return exists

    def pipe_history(self, replay_id: str, pipe_id: str, node_ids, through_sample: int, limit: int = 24) -> dict:
        """Vazão do trecho e pressões dos nós nas últimas `limit` amostras liberadas até `through_sample`.

        As views só expõem índices <= cursor: índice futuro não acrescenta amostra.
        """
        if type(through_sample) is not int or through_sample < 0 or type(limit) is not int or limit < 1:
            raise ValueError("Amostra ou limite inválidos")
        nodes = [literal(node) for node in node_ids]
        replay, first = literal(replay_id), max(through_sample - limit + 1, 0)
        window = f"replay_id={replay} AND sample_index BETWEEN {first} AND {through_sample}"
        node_sql = ("(SELECT coalesce(jsonb_agg(jsonb_build_object('sample_index',sample_index,'node_id',node_id,"
                    f"'pressure_mca',pressure_mca)),'[]'::jsonb) FROM aq_operational.nodes WHERE {window} "
                    f"AND node_id IN ({','.join(nodes)}))") if nodes else "'[]'::jsonb"
        found = self.database.query(f"""jsonb_build_object(
          'samples',(SELECT coalesce(jsonb_agg(jsonb_build_object('sample_index',sample_index,'simulated_at',simulated_at)
            ORDER BY sample_index),'[]'::jsonb) FROM aq_operational.samples WHERE {window}),
          'links',(SELECT coalesce(jsonb_agg(jsonb_build_object('sample_index',sample_index,'flow_ls',flow_ls,
            'velocity_ms',velocity_ms)),'[]'::jsonb) FROM aq_operational.links WHERE {window} AND link_id={literal(pipe_id)}),
          'nodes',{node_sql})""")
        links = {row["sample_index"]: row for row in found["links"]}
        pressures = {}
        for row in found["nodes"]:
            pressures.setdefault(row["sample_index"], {})[row["node_id"]] = row["pressure_mca"]
        points = [{"sample_index": item["sample_index"], "simulated_at": item["simulated_at"],
                   "flow_ls": links.get(item["sample_index"], {}).get("flow_ls"),
                   "velocity_ms": links.get(item["sample_index"], {}).get("velocity_ms"),
                   "pressures": {node: pressures.get(item["sample_index"], {}).get(node) for node in node_ids}}
                  for item in found["samples"]]
        return {"pipe_id": pipe_id, "node_ids": list(node_ids), "through_sample": through_sample, "points": points}

    def risk_overview(self, replay_id: str, model_id: str, through_sample: int, history: int = 24) -> dict:
        """Avaliação gravada da amostra exibida (ou a mais recente até ela) e histórico compacto dos níveis."""
        if type(through_sample) is not int or through_sample < 0 or type(history) is not int or history < 1:
            raise ValueError("Amostra ou histórico inválidos")
        scope = (f"replay_id={literal(replay_id)} AND model_id={literal(model_id)} AND sample_index<={through_sample}")
        return self.database.query(f"""jsonb_build_object(
          'current',(SELECT to_jsonb(a) FROM aq_operational.risk_assessments a WHERE {scope} ORDER BY sample_index DESC LIMIT 1),
          'history',(SELECT coalesce(jsonb_agg(h ORDER BY h.sample_index),'[]'::jsonb) FROM (
            SELECT sample_index,simulated_at,level,assessed_at,payload->>'level_label' AS level_label,
              payload->'pressure_point'->>'node_id' AS node_id,(payload->'pressure_point'->>'drop_mca')::float AS drop_mca
            FROM aq_operational.risk_assessments WHERE {scope} ORDER BY sample_index DESC LIMIT {history}) h))""")

    def datasets(self, replay_id: str) -> list[str]:
        found = self.database.query(f"(SELECT coalesce(jsonb_agg(dataset_id ORDER BY has_assets DESC,dataset_id),'[]'::jsonb) FROM (SELECT dataset_id,bool_or(kind='atributos') AS has_assets FROM aq_operational.complementary_records WHERE replay_id={literal(replay_id)} GROUP BY dataset_id) d)")
        run = self.database.query(f"(SELECT to_jsonb(r) FROM aq_operational.runs r WHERE replay_id={literal(replay_id)})")
        # Dataset versionado primeiro (padrão do seletor); outros importados no mesmo banco, p.ex. por testes, depois.
        preferred = versioned_dataset_id(run["preparation_id"]) if run else None
        return sorted(found, key=lambda ident: ident != preferred)

    def schematic_layout(self, network_sha256: str) -> dict:
        return _verified("pipes", network_sha256, "Traçado não pertence à rede do snapshot liberado")

    def schematic_nodes(self, network_sha256: str) -> dict:
        return _verified("nodes", network_sha256, "Nós não pertencem à rede do snapshot liberado")

    def network_summary(self, network_sha256: str) -> dict:
        """Contagem e extensão das tubulações do modelo Net3 (cadastro do modelo, não medição)."""
        details = _verified("details", network_sha256, "Resumo não pertence à rede do snapshot liberado")
        return {"pipes": len(details), "length_km": sum(item["extensao_m"] for item in details.values()) / 1000,
                "lengths_m": {ident: item["extensao_m"] for ident, item in details.items()}}


def pipe_detail(snapshot: dict, pipe_id: str, layout: dict | None = None) -> dict:
    records = snapshot["records"]
    assets = [r for r in records if r["kind"] == "atributos" and r["trecho_id"] == pipe_id and not r["sem_vinculo"] and not r["conflito"]]
    asset = assets[0]["data"] if len(assets) == 1 else None
    link = next((r for r in snapshot["links"] if r["link_id"] == pipe_id and r["link_type"] == "Pipe"), None)
    model = (asset or {}).get("modelo_hidraulico", {})
    geometry = (layout or {}).get(pipe_id, {})
    node_ids = (link["start_node_id"], link["end_node_id"]) if link else (
        geometry.get("start_node_id", model.get("no_montante_id")), geometry.get("end_node_id", model.get("no_jusante_id")))
    node_ids = [ident for ident in node_ids if ident is not None]
    endpoints = {r["node_id"]: r for r in snapshot["nodes"] if r["node_id"] in node_ids}
    return {"pipe_id": pipe_id, "asset": asset, "link": link, "endpoints": endpoints, "node_ids": node_ids,
            "history": [r for r in records if r["trecho_id"] == pipe_id and r["kind"] != "atributos" and not r["sem_vinculo"] and not r["conflito"]]}
