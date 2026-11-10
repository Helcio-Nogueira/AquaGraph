"""Agendador leve e worker explícitos, independentes de navegador e LLM.

Com `risk_monitor` (DEC-029), cada ciclo também avalia um lote pequeno de amostras
já liberadas, depois da liberação. Falha na avaliação é contada e registrada em log,
sem interromper o laço nem impedir as liberações seguintes.
"""

import logging
import threading
import time

from src.replay.postgres import ReplayScheduler, ReplayWorker


def serve(*, stop: threading.Event, iterations: int | None = None,
          replay_id: str | None = None, scheduler=None, worker=None, risk_monitor=None, stats: dict | None = None) -> dict:
    """`stats` opcional é preenchido no próprio dicionário: o chamador o conserva se Ctrl+C interromper o laço."""
    if iterations is not None and (type(iterations) is not int or iterations < 1):
        raise ValueError("iterations deve ser positivo")
    scheduler, worker = scheduler or ReplayScheduler(), worker or ReplayWorker()
    stats = {} if stats is None else stats
    stats.update(polls=0, scheduled=0, processed=0, failed_jobs=0, transient_errors=0)
    if risk_monitor is not None:
        stats.update(assessed=0, assessment_errors=0)
    next_poll = time.monotonic()
    while not stop.is_set() and (iterations is None or stats["polls"] < iterations):
        try:
            stats["scheduled"] += scheduler.schedule(replay_id)
            # Lote limitado; evita bloquear indefinidamente agendamento e sinal de parada.
            for _ in range(100):
                if stop.is_set():
                    break
                result = worker.work_once(replay_id)
                if not result["processed"]:
                    break
                stats["processed"] += 1
                stats["failed_jobs"] += int(result.get("state") == "falhou")
        except (RuntimeError, OSError) as error:
            # Transação interrompida não confirma cursor/liberação; reconsulta no próximo poll.
            logging.warning("Replay temporariamente indisponível: %s", type(error).__name__)
            stats["transient_errors"] += 1
        if risk_monitor is not None and not stop.is_set():
            _assess(risk_monitor, stats)
        stats["polls"] += 1
        if iterations is None or stats["polls"] < iterations:
            # Cadência alvo de 1 s: o custo de SQL não se soma ao intervalo.
            now = time.monotonic()
            next_poll = max(next_poll + 1, now)
            stop.wait(next_poll - now)
    return stats


def _assess(risk_monitor, stats: dict) -> None:
    try:
        result = risk_monitor.run_once()
    except Exception as error:  # DEC-029: a avaliação nunca bloqueia o relógio nem a liberação
        logging.warning("Avaliação de riscos indisponível neste ciclo: %s", type(error).__name__)
        stats["assessment_errors"] += 1
        return
    stats["assessed"] += result.get("recorded", 0)
    stats["assessment_errors"] += result.get("failed", 0)
