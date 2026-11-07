"""Cliente psql isolado, sem novo driver; credenciais somente via pgpass privado.

Escopo desta entrega: PostgreSQL local aquagraph_dev. Não se conecta a produção.
"""

import json
import os
from pathlib import Path
import subprocess


def literal(value: str) -> str:
    if not isinstance(value, str) or "\x00" in value:
        raise ValueError("Literal SQL exige texto sem NUL")
    return "'" + value.replace("'", "''") + "'"


class Postgres:
    def __init__(self, role: str, runtime: Path | None = None):
        if role not in {"aquagraph_admin", "aquagraph_preparer", "aquagraph_worker", "aquagraph_scheduler", "aquagraph_reader"}:
            raise ValueError("Papel PostgreSQL não permitido")
        runtime = runtime or Path(os.environ["LOCALAPPDATA"]) / "AquaGraph/PostgreSQL-17.11-5/runtime.json"
        self.runtime_path = Path(runtime)
        self.config = json.loads(self.runtime_path.read_text(encoding="utf-8-sig"))
        if self.config["host"] != "127.0.0.1" or self.config["port"] != 55432 or self.config["database"] != "aquagraph_dev":
            raise ValueError("Somente instância local de desenvolvimento autorizada")
        self.role = role

    def execute(self, sql: str) -> str:
        environment = os.environ.copy()
        environment.pop("PGPASSWORD", None)
        environment.update(PGPASSFILE=self.config["passfile"], PGCLIENTENCODING="UTF8", PGCONNECT_TIMEOUT="5")
        try:
            process = subprocess.run([
                str(Path(self.config["binaries"]) / "bin/psql.exe"), "-X", "-q", "-t", "-A", "-w",
                "-h", self.config["host"] , "-p", str(self.config["port"]), "-U", self.role,
                "-d", self.config["database"], "-v", "ON_ERROR_STOP=1",
            ], input="SET standard_conforming_strings=on;\n" + sql,
                text=True, encoding="utf-8", capture_output=True, env=environment, timeout=120)
        except subprocess.TimeoutExpired:
            raise RuntimeError("Tempo limite psql; reconsultar estado persistido antes da retentativa idempotente") from None
        if process.returncode:
            # Não registrar SQL/variáveis de ambiente, que podem conter bootstrap de senha.
            raise RuntimeError(process.stderr.strip())
        return process.stdout.strip()

    def query(self, expression: str):
        return json.loads(self.execute("SELECT coalesce(to_jsonb(" + expression + "),'null'::jsonb);"))
