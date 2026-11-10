"""TAV-04 (DEC-028/DEC-029): demonstração da Tela 1 ao vivo em um comando, só no PostgreSQL local.

Importa a preparação Net3 e os mocks complementares (idempotente), cria uma reprodução
nova, inicia o relógio e roda o serviço agendado (liberação + avaliação de riscos) até
Ctrl+C. Ao sair, pausa a reprodução criada para congelar o relógio. Hidráulica simulada
e cadastro mock: não é telemetria real nem validação operacional.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.replay.importer import import_preparation
from src.replay.postgres import ReplayReader, ReplayWorker
from src.replay.service import serve
from src.services.integration_service import import_complementary, prepare_complementary
from src.services.network_query import NetworkQueryService
from src.services.risk_monitor import RiskMonitor, truncated

PREPARED = ROOT / "data/prepared/net3/reference-v1"
UI_COMMAND = (r".\.venv\Scripts\python.exe -m streamlit run implement/src/ui/app.py --server.headless=true "
              "--server.address=127.0.0.1 --server.port=8501 --browser.gatherUsageStats=false")


def default_replay_id(now: datetime | None = None) -> str:
    """ID novo por execução, no horário local: net3-ao-vivo-AAAAMMDD-HHMMSS."""
    return "net3-ao-vivo-" + (now or datetime.now()).strftime("%Y%m%d-%H%M%S")


def print_assessment(payload: dict, _result: dict) -> None:
    point, drop = payload["pressure_point"], payload["pressure_point"].get("drop_mca")
    # Truncado em 2 casas, como o motivo gravado: 9,996 aparece 9,99 (monitorar), nunca "10,0".
    where = "" if drop is None else (f" · nó {point['node_id']} · " +
                                     ("sem queda abaixo da média" if drop <= 0 else f"queda {truncated(drop):.2f} mca"))
    print(f"[avaliação] amostra {payload['sample_index']} · {payload['simulated_at']} · {payload['level_label']}{where}",
          flush=True)


def pause(worker, replay_id: str) -> dict:
    """Pausa ao sair; se o banco não responder, não mascara o erro original e indica o comando manual."""
    try:
        return worker.transition(replay_id, "pause")
    except (OSError, RuntimeError):
        pass
    try:
        return ReplayReader().status(replay_id)  # concluída ou já parada: estado persistido
    except (OSError, RuntimeError) as error:
        manual = f"tools/replay_db.py control {replay_id} pause"
        print(f"Não foi possível pausar nem consultar a reprodução ({type(error).__name__}). Pausar manualmente: "
              + manual, flush=True)
        return {"id": replay_id, "state": "desconhecido", "manual_pause": manual}


def main(argv=None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-id", help="ID novo; padrão net3-ao-vivo-<AAAAMMDD-HHMMSS> (horário local)")
    parser.add_argument("--segundos-por-hora", type=int, choices=(30, 60), default=30, dest="seconds_per_hour",
                        help="Segundos reais por hora simulada (padrão 30; 60 = DEC-017)")
    parser.add_argument("--sem-avaliacao", action="store_true", dest="no_assessment",
                        help="Somente libera amostras, sem avaliação agendada de riscos")
    parser.add_argument("--iteracoes", type=int, dest="iterations",
                        help="Encerra após N ciclos de 1 s (verificação); padrão: até Ctrl+C")
    args = parser.parse_args(argv)
    if args.iterations is not None and args.iterations < 1:
        parser.error("--iteracoes deve ser positivo")  # antes de criar/iniciar qualquer reprodução
    replay_id = args.replay_id or default_replay_id()
    preparation = import_preparation(PREPARED)
    dataset = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                         ROOT / "data/reference/net3", preparation["id"]))
    manifest = json.loads((PREPARED / "manifest.json").read_text(encoding="utf-8"))
    monitor = None
    if not args.no_assessment:
        query = NetworkQueryService()
        # Carrega o traçado antes do início: a primeira avaliação não atrasa a cadência de 1 s.
        query.schematic_layout(manifest["network_sha256"])
        query.network_summary(manifest["network_sha256"])
        monitor = RiskMonitor(replay_id, dataset["id"], query=query, on_recorded=print_assessment)
    worker = ReplayWorker()
    try:
        worker.create(replay_id, preparation["id"], args.seconds_per_hour)
    except RuntimeError as error:
        raise SystemExit("Não foi possível criar a reprodução (ID já usado ou migração 004 ausente; "
                         "executar tools/replay_db.py apply): " + str(error).splitlines()[0]) from None
    worker.transition(replay_id, "start")
    print(f"Reprodução {replay_id} executando: 1 hora simulada a cada {args.seconds_per_hour} s reais.", flush=True)
    print("Avaliação agendada de riscos: " + ("desligada (--sem-avaliacao)." if monitor is None else
          "ligada, heurística declarada; não é vazamento confirmado."), flush=True)
    print("Para abrir a Tela 1, em outro terminal na raiz do repositório:\n  " + UI_COMMAND, flush=True)
    print(f"Em http://127.0.0.1:8501 a Tela 1 abre na reprodução em execução mais recente ({replay_id}) com "
          "'Acompanhar ao vivo' ligado; para outra reprodução, usar 'Opções técnicas da demonstração'. "
          "Ctrl+C encerra e pausa a reprodução.", flush=True)
    stop = threading.Event()
    stats = {}  # preenchido pelo serve mesmo se Ctrl+C interromper o laço
    try:
        serve(stop=stop, iterations=args.iterations, replay_id=replay_id, risk_monitor=monitor, stats=stats)
    except KeyboardInterrupt:
        stop.set()
        stats["interrupted"] = True
    finally:
        # Também em erro inesperado: a reprodução do lançador não fica "executando" sem serviço.
        final = pause(worker, replay_id)
    result = {"replay_id": replay_id, "dataset_id": dataset["id"], "seconds_per_hour": args.seconds_per_hour,
              "risk_assessment": monitor is not None, "service_stats": stats, "final_state": final,
              "resume": f"tools/replay_db.py control {replay_id} resume; tools/replay_db.py serve --replay-id "
                        f"{replay_id}" + ("" if monitor is None else " --avaliar-riscos")}
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    return result


if __name__ == "__main__":
    main()
