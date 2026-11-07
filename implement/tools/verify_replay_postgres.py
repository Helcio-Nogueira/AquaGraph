"""Evidência reproduzível: suite real + um minuto real de replay local."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import threading
import time
import traceback
import unittest
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.persistence.postgres import Postgres, literal
from src.persistence.migrations import MIGRATIONS
from src.replay.postgres import ReplayReader, ReplayWorker
from src.replay.service import serve
from src.services.network_query import NetworkQueryService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=ROOT / "data/environment/replay-postgres-validation.json")
    parser.add_argument("--test-log",type=Path,default=ROOT / "reports/replay-postgres-tests.log")
    args = parser.parse_args()
    output, logfile = args.output.resolve(), args.test_log.resolve()
    if not output.is_relative_to(ROOT) or not logfile.is_relative_to(ROOT):
        raise ValueError("Evidências devem ficar dentro de implement")
    if output.exists() or logfile.exists():
        raise FileExistsError("Evidências já existem; preservar antes de nova execução")
    output.parent.mkdir(parents=True,exist_ok=True)
    logfile.parent.mkdir(parents=True,exist_ok=True)
    evidence = {"created_at_utc":datetime.now(timezone.utc).isoformat(),"status":"running",
                "environment":"local PostgreSQL aquagraph_dev only","failures":[]}
    proof_id = None
    previous_opt_in = os.environ.get("AQUAGRAPH_POSTGRES_TESTS")
    try:
        os.environ["AQUAGRAPH_POSTGRES_TESTS"] = "1"
        suite = unittest.defaultTestLoader.discover(str(ROOT / "tests"),top_level_dir=str(ROOT / "tests"))
        with logfile.open("w",encoding="utf-8") as stream:
            result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
        evidence["tests"] = {"run":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped)}
        print("Testes:",evidence["tests"],flush=True)
        if not result.wasSuccessful() or result.skipped:
            raise ValueError("Suite incompleta ou falha; consultar log")
        manifest_path = ROOT / "data/prepared/net3/reference-v1/manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        worker, reader = ReplayWorker(), ReplayReader()
        proof_id = "proof-real-minute-" + uuid.uuid4().hex
        worker.create(proof_id,manifest["id"])
        started = worker.transition(proof_id,"start")
        if started["released"] != [0] or reader.sample(proof_id,1)["sample"] is not None:
            raise ValueError("Falha no início/isolamento futuro")
        zero = reader.sample(proof_id,0)["sample"]
        stop = threading.Event()
        thread_result, thread_errors = {}, []
        def run():
            try:
                thread_result.update(serve(stop=stop,replay_id=proof_id))
            except Exception:
                thread_errors.append(traceback.format_exc())
        thread = threading.Thread(target=run,name="aquagraph-proof-worker",daemon=True)
        thread.start()
        origin = time.monotonic()
        progress = False
        try:
            while time.monotonic()-origin<64:
                stop.wait(1)
                if not progress and time.monotonic()-origin>=30:
                    print("Prova real: 30 s, cursor",reader.status(proof_id)["cursor"],flush=True)
                    progress=True
        finally:
            stop.set()
            thread.join(timeout=15)
        if thread.is_alive() or thread_errors:
            raise ValueError("Worker não encerrou corretamente: " + str(thread_errors))
        one = reader.sample(proof_id,1)
        if one["sample"] is None:
            raise ValueError("Amostra horária não liberada após um minuto real")
        elapsed_real = (datetime.fromisoformat(one["sample"]["available_at"]) - datetime.fromisoformat(zero["available_at"])).total_seconds()
        elapsed_simulated = (datetime.fromisoformat(one["sample"]["simulated_at"]) - datetime.fromisoformat(zero["simulated_at"])).total_seconds()
        if not 60<=elapsed_real<120 or elapsed_simulated!=3600:
            raise ValueError("Fator de reprodução divergente ou liberação antecipada")
        if len(one["nodes"])!=97 or len(one["links"])!=119 or reader.sample(proof_id,2)["sample"] is not None:
            raise ValueError("Associação/isolamento futuro divergente")
        if thread_result["failed_jobs"] or thread_result["transient_errors"]:
            raise ValueError("Worker reportou falhas na prova")
        paused = worker.transition(proof_id,"pause")
        evidence["real_minute_proof"] = {"replay_id":proof_id,"real_seconds_between_releases":elapsed_real,
            "simulated_seconds_between_samples":elapsed_simulated,"future_sample_2_hidden":True,
            "nodes":len(one["nodes"]),"links":len(one["links"]),"final_state":paused,
            "worker_scheduler_stats":thread_result,"note":"Relógio de servidor real, sem instante injetado; reprodução de prova pausada após verificação."}
        admin = Postgres("aquagraph_admin")
        p = literal(manifest["id"])
        evidence["database_counts"] = admin.query(f"jsonb_build_object('samples',(SELECT count(*) FROM aq_private.hydraulic_samples WHERE preparation_id={p}),"
            f"'node_rows',(SELECT count(*) FROM aq_private.hydraulic_node_results WHERE preparation_id={p}),"
            f"'link_rows',(SELECT count(*) FROM aq_private.hydraulic_link_results WHERE preparation_id={p}),"
            f"'negative_pressures',(SELECT count(*) FROM aq_private.hydraulic_node_results WHERE preparation_id={p} AND pressure_mca<0))")
        evidence["migrations"] = admin.query("(SELECT jsonb_agg(to_jsonb(m) ORDER BY version) FROM aq_private.schema_migrations m)")
        expected_migrations = []
        for version, name in MIGRATIONS:
            sql = (ROOT / "src/persistence/sql" / name).read_text(encoding="utf-8")
            expected_migrations.append((version, hashlib.sha256(sql.encode("utf-8")).hexdigest()))
        if [(m["version"], m["sha256"]) for m in evidence["migrations"] or []] != expected_migrations:
            raise ValueError("Versões/hashes das migrações aplicadas divergem dos arquivos atuais")
        evidence["schema"] = evidence["migrations"][-1]
        evidence["velocity_constraint"] = admin.query("(SELECT jsonb_build_object('name',conname,'validated',convalidated,'definition',pg_get_constraintdef(oid)) FROM pg_constraint WHERE conrelid='aq_private.hydraulic_link_results'::regclass AND conname='hydraulic_link_velocity_required')")
        if not evidence["velocity_constraint"] or not evidence["velocity_constraint"]["validated"]:
            raise ValueError("Constraint de velocidade ausente ou não validada")
        evidence["roles"] = admin.query("(SELECT jsonb_agg(jsonb_build_object('role',rolname,'superuser',rolsuper,'createdb',rolcreatedb,'createrole',rolcreaterole)) FROM pg_roles WHERE rolname IN ('aquagraph_preparer','aquagraph_worker','aquagraph_scheduler','aquagraph_reader'))")
        evidence["source_manifest_sha256"] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        evidence["network_sha256"] = manifest["network_sha256"]
        mock_manifest_path = ROOT.parent / "mocks/net3-complementar/v1/manifest.json"
        mock_hash = hashlib.sha256(mock_manifest_path.read_bytes()).hexdigest()
        integrated = admin.query(f"(SELECT jsonb_build_object('id',id,'manifest_sha256',manifest_sha256,'imported_at',imported_at,'source',manifest->>'fonte','generator_version',manifest->>'generator_version','seed',manifest->'seed','reference_time',manifest->>'reference_time','report_counts',report->'contagens') FROM aq_private.complementary_datasets WHERE preparation_id={p} AND manifest_sha256={literal(mock_hash)})")
        if not integrated:
            raise ValueError("Dataset complementar padrão não importado")
        snapshot = NetworkQueryService().snapshot(proof_id, integrated["id"])
        integrated["visible_records"] = len(snapshot["records"])
        integrated["visible_assets"] = sum(r["kind"] == "atributos" for r in snapshot["records"])
        if integrated["visible_records"] != 168 or integrated["visible_assets"] != 117:
            raise ValueError("Snapshot complementar incompleto")
        evidence["complementary_integration"] = integrated
        if hashlib.sha256((ROOT / "data/reference/net3/Net3.inp").read_bytes()).hexdigest()!=manifest["network_sha256"]:
            raise ValueError("Referência alterada")
        evidence["status"] = "passed"
        evidence["limits"] = ["Backend local e UI de consulta complementar (AppTest); sem implantação externa ou telemetria real.",
            "Tempo de consulta alvo 1 s; tempo de processo/SQL pode acrescentar atraso, nunca autoriza amostra antecipada.",
            "Análises F07/F10 não executadas; analyzed_at permanece NULL.",
            "Worker/agendador de prova encerrados; reprodução pausada, dados persistidos."]
    except Exception:
        evidence["status"]="failed"
        evidence["failures"].append(traceback.format_exc())
        traceback.print_exc()
        if proof_id:
            try:
                worker.transition(proof_id,"fail")
            except Exception:
                pass
    finally:
        if previous_opt_in is None:
            os.environ.pop("AQUAGRAPH_POSTGRES_TESTS",None)
        else:
            os.environ["AQUAGRAPH_POSTGRES_TESTS"]=previous_opt_in
        evidence["finished_at_utc"]=datetime.now(timezone.utc).isoformat()
        evidence["test_log_sha256"]=hashlib.sha256(logfile.read_bytes()).hexdigest() if logfile.exists() else None
        output.write_text(json.dumps(evidence,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("Validação replay:",evidence["status"],"|",output,flush=True)
    return 0 if evidence["status"]=="passed" else 1


if __name__=="__main__":
    raise SystemExit(main())
