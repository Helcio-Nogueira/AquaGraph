"""Consultas do estado liberado e do traçado esquemático da referência.

pressure_stats agrega apenas amostras já liberadas até o instante do snapshot,
na mesma consulta; não lê amostras futuras nem avança o relógio. O snapshot pode
ser da última amostra liberada ou de uma amostra liberada específica (DEC-029).
"""

from copy import deepcopy
from functools import lru_cache
import hashlib
from pathlib import Path

from src.adapters.net3_inventory import node_layout, pipe_details, pipe_layout
from src.persistence.postgres import Postgres, literal
from src.services.integration_service import dataset_identifier


REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference" / "net3"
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
