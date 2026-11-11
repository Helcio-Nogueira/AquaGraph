"""Contexto das seções 2 e 3 (DEC-031): a mesma reprodução, dataset e amostra exibida da seção 1.

Lê a escolha já feita na sessão (widgets da seção 1 com `persist_state="session"`). Se a pessoa abriu a seção
direto, usa os mesmos padrões da seção 1: `live_monitor.default_replay` e o primeiro dataset visível. O
snapshot exibido na sessão é reaproveitado; sem ele, é lido uma vez e guardado nas mesmas chaves que a seção 1
usaria ao abrir, para que "Ver no Centro Operacional" mostre o mesmo instante e preserve a seleção.
Somente leitura: não avança o relógio nem grava no banco.
"""
import streamlit as st

from src.services.network_query import NetworkQueryService
from src.services.risk_monitor import MODEL_ID as RISK_MODEL_ID
from src.ui import live_monitor, risk_panel, theme


def _replay(runs: list[dict]) -> str | None:
    ids = [run["replay_id"] for run in runs]
    chosen = st.session_state.get("replay_choice")
    if chosen in ids:
        return chosen
    if "replay_choice" in st.session_state:  # a pessoa limpou a escolha na seção 1
        return None
    return live_monitor.default_replay(runs)


def load(service: NetworkQueryService | None = None) -> dict:
    """{"ok": bool, "reason"?, "service", "replay", "dataset", "snapshot", "sample", "layout", "nodes",
    "summary", "overview"} para a amostra exibida."""
    service = service or NetworkQueryService()
    runs = service.replays()
    if not runs:
        return {"ok": False, "reason": "Nenhuma reprodução disponível. Prepare o replay pelo procedimento de integração."}
    replay = _replay(runs)
    if replay is None:
        return {"ok": False, "reason": "Selecione uma reprodução no Centro Operacional (Opções técnicas)."}
    datasets = service.datasets(replay)
    if not datasets:
        return {"ok": False, "reason": "Sem dataset visível: nenhuma amostra liberada ou cadastro não importado."}
    chosen = st.session_state.get("dataset_choice")
    dataset = chosen if chosen in datasets else datasets[0]
    context = (replay, dataset)
    if st.session_state.get("monitoring_context") != context or "monitoring_snapshot" not in st.session_state:
        st.session_state["monitoring_snapshot"] = service.snapshot(replay, dataset)
        st.session_state["monitoring_context"] = context
    snapshot = st.session_state["monitoring_snapshot"]
    sample = snapshot["sample"]
    if sample is None:
        return {"ok": False, "reason": "Nenhuma amostra liberada. A consulta não inicia nem avança o relógio."}
    sha = sample["network_sha256"]
    return {"ok": True, "service": service, "replay": replay, "dataset": dataset, "snapshot": snapshot,
            "sample": sample, "layout": service.schematic_layout(sha), "nodes": service.schematic_nodes(sha),
            "summary": service.network_summary(sha),
            "overview": risk_panel.load(service, replay, RISK_MODEL_ID, sample["sample_index"])}


def caption(context: dict) -> str:
    """Linha curta do instante usado pela seção (o mesmo do Centro Operacional)."""
    sample = context["sample"]
    return (f"Amostra exibida {sample['sample_index']} · {theme.instant(sample['simulated_at'])} · a mesma do "
            "Centro Operacional")
