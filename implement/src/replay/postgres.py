"""Papéis separados: controle/worker e leitura operacional, sem acesso WNTR."""

from datetime import datetime
import json

from src.persistence.postgres import Postgres, literal


class ReplayWorker:
    def __init__(self, database: Postgres | None = None):
        self.database = database or Postgres("aquagraph_worker")

    def create(self, replay_id: str, preparation_id: str, seconds_per_hour: int | None = None):
        """Sem velocidade: assinatura original, 60 s por hora simulada (DEC-017).

        Com velocidade (DEC-028), o banco aceita somente 30 ou 60 s reais por hora simulada.
        """
        if seconds_per_hour is None:
            return self.database.query(f"aq_api.create_replay({literal(replay_id)},{literal(preparation_id)})")
        if type(seconds_per_hour) is not int:
            raise ValueError("Segundos por hora simulada exige inteiro")
        return self.database.query(
            f"aq_api.create_replay({literal(replay_id)},{literal(preparation_id)},{seconds_per_hour})")

    def record_assessment(self, replay_id: str, sample_index: int, model_id: str, level: str, payload: dict):
        """Grava avaliação de risco (DEC-029); o banco recusa amostra não liberada e não duplica."""
        if type(sample_index) is not int or sample_index < 0:
            raise ValueError("Índice de amostra inválido")
        body = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        return self.database.query(
            f"aq_api.record_risk_assessment({literal(replay_id)},{sample_index},{literal(model_id)},"
            f"{literal(level)},{literal(body)}::jsonb)")

    def transition(self, replay_id: str, action: str, *, at: datetime | None = None, revision: int | None = None):
        if at is not None and at.utcoffset() is None:
            raise ValueError("at exige timezone")
        if revision is not None and (type(revision) is not int or revision < 0):
            raise ValueError("Revisão inválida")
        time_sql = "NULL" if at is None else literal(at.isoformat()) + "::timestamptz"
        revision_sql = "NULL" if revision is None else str(revision)
        return self.database.query(f"aq_api.transition({literal(replay_id)},{literal(action)},{time_sql},{revision_sql})")

    def work_once(self, replay_id: str | None = None):
        argument = "NULL" if replay_id is None else literal(replay_id)
        return self.database.query(f"aq_api.work_once({argument})")


class ReplayReader:
    def __init__(self, database: Postgres | None = None):
        self.database = database or Postgres("aquagraph_reader")

    def status(self, replay_id: str):
        return self.database.query(f"(SELECT to_jsonb(r) FROM aq_operational.runs r WHERE replay_id={literal(replay_id)})")

    def sample(self, replay_id: str, sample_index: int):
        if type(sample_index) is not int or sample_index < 0:
            raise ValueError("Índice de amostra inválido")
        predicate = f"replay_id={literal(replay_id)} AND sample_index={sample_index}"
        # Um único snapshot de leitura: não muda cursor, relógio ou dados.
        return self.database.query("jsonb_build_object(" +
            f"'sample',(SELECT to_jsonb(s) FROM aq_operational.samples s WHERE {predicate})," +
            f"'nodes',(SELECT coalesce(jsonb_agg(to_jsonb(n) ORDER BY node_id),'[]'::jsonb) FROM aq_operational.nodes n WHERE {predicate})," +
            f"'links',(SELECT coalesce(jsonb_agg(to_jsonb(l) ORDER BY link_id),'[]'::jsonb) FROM aq_operational.links l WHERE {predicate}))")


class ReplayScheduler:
    def __init__(self, database: Postgres | None = None):
        self.database = database or Postgres("aquagraph_scheduler")

    def schedule(self, replay_id: str | None = None) -> int:
        argument = "NULL" if replay_id is None else literal(replay_id)
        return self.database.query(f"aq_api.schedule({argument})")
