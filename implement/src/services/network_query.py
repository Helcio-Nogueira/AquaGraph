"""Uma consulta consistente ao estado já liberado, sempre com papel leitor."""

from src.persistence.postgres import Postgres, literal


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
        return self.database.query(f"(SELECT coalesce(jsonb_agg(dataset_id ORDER BY dataset_id),'[]'::jsonb) FROM (SELECT DISTINCT dataset_id FROM aq_operational.complementary_records WHERE replay_id={literal(replay_id)}) d)")


def pipe_detail(snapshot: dict, pipe_id: str) -> dict:
    records = snapshot["records"]
    assets = [r for r in records if r["kind"] == "atributos" and r["trecho_id"] == pipe_id and not r["sem_vinculo"] and not r["conflito"]]
    asset = assets[0]["data"] if len(assets) == 1 else None
    link = next((r for r in snapshot["links"] if r["link_id"] == pipe_id and r["link_type"] == "Pipe"), None)
    endpoints = {} if link is None else {r["node_id"]: r for r in snapshot["nodes"] if r["node_id"] in (link["start_node_id"], link["end_node_id"])}
    return {"asset": asset, "link": link, "endpoints": endpoints,
            "history": [r for r in records if r["trecho_id"] == pipe_id and r["kind"] != "atributos" and not r["sem_vinculo"] and not r["conflito"]]}
