"""CLI explícita do replay PostgreSQL local; não inicia por consultas de interface."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import secrets
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.persistence.postgres import Postgres, literal
from src.persistence.migrations import MIGRATIONS
from src.replay.importer import import_preparation
from src.replay.postgres import ReplayReader, ReplayScheduler, ReplayWorker
from src.replay.service import serve
from src.services.network_query import NetworkQueryService
from src.services.risk_monitor import RiskMonitor, check_dataset


def bootstrap() -> dict:
    admin = Postgres("aquagraph_admin")
    roles = {"aquagraph_replay_owner": False, "aquagraph_preparer": True,
             "aquagraph_worker": True, "aquagraph_scheduler": True, "aquagraph_reader": True}
    passfile = Path(admin.config["passfile"])
    for role, login in roles.items():
        existing = admin.query(f"(SELECT to_jsonb(r) FROM (SELECT rolcanlogin,rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname={literal(role)}) r)")
        if existing:
            if existing != {"rolcanlogin":login,"rolsuper":False,"rolcreatedb":False,"rolcreaterole":False}:
                raise ValueError("Papel existente tem privilégios divergentes: " + role)
            if login and f":{role}:" not in passfile.read_text(encoding="utf-8"):
                raise ValueError("Papel existente sem credencial local conhecida; não alterar senha silenciosamente")
            continue
        password = secrets.token_urlsafe(32) if login else None
        login_sql = "LOGIN PASSWORD " + literal(password) if login else "NOLOGIN"
        admin.execute(f"CREATE ROLE {role} {login_sql} NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;")
        if login:
            # Herdado do diretório com ACL privada; senha nunca entra em argv, Git ou logs.
            with passfile.open("a", encoding="utf-8", newline="") as stream:
                stream.write(f"127.0.0.1:55432:aquagraph_dev:{role}:{password}\n")
        password = None
    admin.execute("GRANT CREATE ON DATABASE aquagraph_dev TO aquagraph_replay_owner;")
    existing = admin.query("to_regclass('aq_private.schema_migrations')::text")
    migrations = []
    for version, name in MIGRATIONS:
        sql = (ROOT / "src/persistence/sql" / name).read_text(encoding="utf-8")
        migration_hash = hashlib.sha256(sql.encode("utf-8")).hexdigest()
        recorded = admin.query(f"(SELECT to_jsonb(sha256) FROM aq_private.schema_migrations WHERE version={version})") if existing else None
        if recorded is not None and recorded != migration_hash:
            raise ValueError("Migração aplicada diverge; criar migração nova, sem sobrescrever schema/dados")
        migrations.append((version, sql, migration_hash, recorded is not None))
    # Confere todos os hashes antes de aplicar qualquer migração pendente.
    for version, sql, migration_hash, applied in migrations:
        if not applied:
            admin.execute("BEGIN; SET LOCAL ROLE aquagraph_replay_owner;\n" + sql +
                f"\nINSERT INTO aq_private.schema_migrations(version,sha256) VALUES ({version}," + literal(migration_hash) + "); COMMIT;")
    return {"schema_version":MIGRATIONS[-1][0],"already_applied":all(item[3] for item in migrations),"sha256":migrations[-1][2]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("apply")
    importer = commands.add_parser("import")
    importer.add_argument("directory", type=Path)
    creator = commands.add_parser("create")
    creator.add_argument("replay_id")
    creator.add_argument("preparation_id")
    creator.add_argument("--segundos-por-hora", type=int, choices=(30, 60), dest="seconds_per_hour",
                         help="Segundos reais por hora simulada (DEC-028); omitido = 60 (DEC-017)")
    control = commands.add_parser("control")
    control.add_argument("replay_id")
    control.add_argument("action", choices=("start","pause","resume","fail"))
    reader = commands.add_parser("read")
    reader.add_argument("replay_id")
    reader.add_argument("--sample", type=int)
    runner = commands.add_parser("serve")
    runner.add_argument("--replay-id")
    runner.add_argument("--iterations", type=int)
    runner.add_argument("--avaliar-riscos", action="store_true", dest="assess_risks",
                        help="Avalia riscos das amostras liberadas a cada ciclo (DEC-029); exige --replay-id")
    runner.add_argument("--dataset-id", help="Dataset complementar da avaliação; padrão: o versionado, se visível")
    for command in ("schedule", "work"):
        command_parser = commands.add_parser(command)
        command_parser.add_argument("--replay-id")
    args = parser.parse_args()
    if args.command == "serve" and args.assess_risks and not args.replay_id:
        parser.error("--avaliar-riscos exige --replay-id")
    if args.command == "apply":
        result = bootstrap()
    elif args.command == "import":
        result = import_preparation(args.directory)
    elif args.command == "create":
        result = ReplayWorker().create(args.replay_id,args.preparation_id,args.seconds_per_hour)
    elif args.command == "control":
        result = ReplayWorker().transition(args.replay_id,args.action)
    elif args.command == "read":
        reader = ReplayReader()
        result = reader.status(args.replay_id) if args.sample is None else reader.sample(args.replay_id,args.sample)
    elif args.command == "schedule":
        result = ReplayScheduler().schedule(args.replay_id)
    elif args.command == "work":
        result = ReplayWorker().work_once(args.replay_id)
    else:
        stop = threading.Event()
        monitor = None
        if args.assess_risks:
            if args.dataset_id is not None:
                try:  # ID digitado errado gravaria listas preventivas sem cadastro: recusar antes do serviço
                    check_dataset(NetworkQueryService(),args.replay_id,args.dataset_id)
                except ValueError as error:
                    parser.error(str(error))
            monitor = RiskMonitor(args.replay_id,args.dataset_id)
        stats = {}
        try:
            result = serve(stop=stop,iterations=args.iterations,replay_id=args.replay_id,risk_monitor=monitor,stats=stats)
        except KeyboardInterrupt:
            stop.set()
            result = {"stopped":True,"stats":stats,"note":"Cursor e tarefas permanecem no PostgreSQL; reiniciar serve não reinicia a reprodução."}
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == "__main__":
    main()
