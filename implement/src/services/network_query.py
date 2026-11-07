"""Consultas do estado liberado e do traçado esquemático da referência."""

from pathlib import Path

from src.adapters.net3_inventory import pipe_layout
from src.persistence.postgres import Postgres, literal


REFERENCE_DIR = Path(__file__).resolve().parents[2] / "data" / "reference" / "net3"


class NetworkQueryService:
    def __init__(self):
        self.database = Postgres("aquagraph_reader")

    def replays(self):
        return self.database.query("(SELECT coalesce(jsonb_agg(to_jsonb(r) ORDER BY replay_id),'[]'::jsonb) FROM aq_operational.runs r)")

    def snapshot(self, replay_id: str, dataset_id: str) -> dict:
        replay, dataset = literal(replay_id), literal(dataset_id)
        return self.database.query(f"""(WITH state AS (
          SELECT * FROM aq_operational.runs WHERE replay_id={replay}
        ), latest AS (
          SELECT * FROM aq_operational.samples WHERE replay_id={replay} ORDER BY sample_index DESC LIMIT 1
        ) SELECT jsonb_build_object(
          'status',(SELECT to_jsonb(s) FROM state s),
          'sample',(SELECT to_jsonb(latest) FROM latest),
          'records',(SELECT coalesce(jsonb_agg(to_jsonb(c) ORDER BY c.kind,c.record_id,c.ordinal),'[]'::jsonb)
           FROM aq_operational.complementary_records c JOIN latest l USING(replay_id,sample_index) WHERE c.dataset_id={dataset}),
          'nodes',(SELECT coalesce(jsonb_agg(to_jsonb(n) ORDER BY n.node_id),'[]'::jsonb) FROM aq_operational.nodes n JOIN latest l USING(replay_id,sample_index)),
          'links',(SELECT coalesce(jsonb_agg(to_jsonb(k) ORDER BY k.link_id),'[]'::jsonb) FROM aq_operational.links k JOIN latest l USING(replay_id,sample_index))
        ))""")

    def datasets(self, replay_id: str) -> list[str]:
        return self.database.query(f"(SELECT coalesce(jsonb_agg(dataset_id ORDER BY has_assets DESC,dataset_id),'[]'::jsonb) FROM (SELECT dataset_id,bool_or(kind='atributos') AS has_assets FROM aq_operational.complementary_records WHERE replay_id={literal(replay_id)} GROUP BY dataset_id) d)")

    def schematic_layout(self, network_sha256: str) -> dict:
        layout, actual_hash = pipe_layout(REFERENCE_DIR / "Net3.inp", REFERENCE_DIR / "provenance.json")
        if actual_hash != network_sha256:
            raise ValueError("Traçado não pertence à rede do snapshot liberado")
        return layout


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
