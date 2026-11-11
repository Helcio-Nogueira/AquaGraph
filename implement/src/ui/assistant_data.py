"""F09 (T09-05): leitura para o Assistente AquaGraph — adaptador de dados, contexto e notificações.

Somente leitura e apresentação. Tudo vem do que a seção exibida já guardou na sessão
(`monitoring_snapshot`, `monitoring_context`, gravados pela seção 1 ou por `section_context`) e das
avaliações gravadas pelo serviço agendado (`risk_overview`, DEC-029). Nenhum nível, limiar ou regra de
risco é calculado aqui; as notificações só comparam o que já foi gravado entre amostras. A avaliação e o
traçado são lidos uma vez por (reprodução, amostra) e guardados na sessão. Nada é gravado no banco:
"lida" vive só em `st.session_state["assistant_read_ids"]` (persistência por operador é pendência).
"""
import streamlit as st

from src.services.network_query import NetworkQueryService, pipe_detail as query_pipe_detail
from src.services.risk_monitor import MODEL_ID as RISK_MODEL_ID, truncated
from src.ui import theme

QUERY_FACTORY = NetworkQueryService  # serviço de leitura (papel leitor); os testes trocam por um falso
CACHE_KEY = "_aq_assistant_cache"
MEMORY_KEY = "_aq_assistant_memory"
NOTES_KEY = "assistant_notifications"  # id → notificação, em ordem de chegada
READ_KEY = "assistant_read_ids"
WATCHES_KEY = "assistant_watches"
INITIAL_KEY = "_aq_assistant_initial"  # notificações da primeira avaliação vista: entram no selo, sem toast
ALERT_LEVELS = ("atencao", "acionar_equipe")
QUERY_ERRORS = (OSError, RuntimeError, ValueError, KeyError)


def _state(state=None):
    return st.session_state if state is None else state


def shown(state=None) -> dict | None:
    """Reprodução, dataset, snapshot e amostra exibidos na sessão (os mesmos das três seções)."""
    state = _state(state)
    snapshot, context = state.get("monitoring_snapshot"), state.get("monitoring_context")
    sample = (snapshot or {}).get("sample")
    if not sample or not context:
        return None
    return {"replay": context[0], "dataset": context[1], "snapshot": snapshot, "sample": sample}


class SessionData:
    """Adaptador de leitura entregue ao `AssistantService(data=...)`: só consultas, sempre da amostra exibida."""

    def __init__(self, state=None):
        self._given = state

    def _entry(self) -> dict | None:
        state = _state(self._given)
        view = shown(state)
        if view is None:
            return None
        key = (view["replay"], view["sample"]["sample_index"])
        cache = state.get(CACHE_KEY)
        if not cache or cache.get("key") != key:
            cache = {"key": key, "overview": None, "layout": {}}
            try:
                query = QUERY_FACTORY()
            except QUERY_ERRORS:
                query = None
            if query is not None:
                try:
                    cache["overview"] = query.risk_overview(view["replay"], RISK_MODEL_ID, key[1])
                except QUERY_ERRORS:
                    pass
                try:
                    cache["layout"] = query.schematic_layout(view["sample"]["network_sha256"]) or {}
                except QUERY_ERRORS:
                    pass
            state[CACHE_KEY] = cache
        return {**view, **cache}

    def risk_overview(self) -> dict | None:
        """Avaliação gravada da amostra exibida (ou a mais recente até ela) e histórico; None se indisponível."""
        entry = self._entry()
        return None if entry is None else entry["overview"]

    def pipe_ids(self) -> list[str]:
        entry = self._entry()
        if entry is None:
            return []
        assets = {r["trecho_id"] for r in entry["snapshot"].get("records", [])
                  if r.get("kind") == "atributos" and not r.get("sem_vinculo") and not r.get("conflito")}
        return sorted(set(entry["layout"]) | assets)

    def pump_ids(self) -> list[str]:
        return sorted(self.pump_states())

    def node_ids(self) -> list[str]:
        entry = self._entry()
        return [] if entry is None else sorted(r["node_id"] for r in entry["snapshot"].get("nodes", []))

    def pump_states(self) -> dict:
        """Estado de cada bomba no snapshot exibido ("ligada"/"desligada"; None se desconhecido)."""
        entry = self._entry()
        if entry is None:
            return {}
        return {r["link_id"]: (None if r.get("status_code") is None else
                               ("ligada" if r["status_code"] == 1 else "desligada"))
                for r in entry["snapshot"].get("links", []) if r.get("link_type") == "Pump"}

    def pipe_detail(self, pipe_id) -> dict | None:
        """Ficha do trecho no instante exibido; None se o trecho não existe nesta rede.

        `registros` traz notas de campo e laudos como dados brutos (o serviço os isola como dados, CA-013).
        """
        pipe_id = str(pipe_id)
        entry = self._entry()
        if entry is None or pipe_id not in self.pipe_ids():
            return None
        detail = query_pipe_detail(entry["snapshot"], pipe_id, entry["layout"])
        asset, link = detail["asset"] or {}, detail["link"] or {}
        f07 = next((item for item in top_f07(entry["overview"]) if item["trecho"] == pipe_id), None)
        return {"trecho": pipe_id, "amostra": entry["sample"]["sample_index"],
                "instante": theme.instant(entry["sample"].get("simulated_at")),
                "material": asset.get("material"), "ano_instalacao": asset.get("ano_instalacao"),
                "vazao_ls": link.get("flow_ls"), "velocidade_ms": link.get("velocity_ms"),
                "pressoes_mca": {node: detail["endpoints"].get(node, {}).get("pressure_mca")
                                 for node in detail["node_ids"]},
                "categoria_f07": None if f07 is None else f07["categoria"],
                "registros": [{"tipo": r.get("kind"), "id": r.get("record_id"), "dados": r.get("data")}
                              for r in detail["history"]]}


def _current(overview: dict | None) -> dict | None:
    return (overview or {}).get("current")


def top_f07(overview: dict | None) -> list[dict]:
    """Top 5 F07 gravado na avaliação atual (lista preventiva; não soma ao nível)."""
    section = (_current(overview) or {}).get("payload", {}).get("priorities_f07") or {}
    if section.get("status") != "disponivel":
        return []
    return [{"trecho": item["pipe_id"], "categoria": item["category"], "indice": item["score"],
             "incerteza": item["uncertainty"]} for item in section.get("items", [])]


def build_context(section: str, data: SessionData, state=None) -> dict:
    """Contexto da tela para o serviço (contrato F09): o que a pessoa vê agora, sem números novos."""
    state = _state(state)
    view = shown(state) or {}
    sample = view.get("sample") or {}
    overview = data.risk_overview() if view else None
    current = _current(overview) or {}
    payload = current.get("payload") or {}
    point = payload.get("pressure_point") or {}
    drop = point.get("drop_mca")
    return {"secao": section, "replay_id": view.get("replay"), "amostra": sample.get("sample_index"),
            "instante": theme.instant(sample["simulated_at"]) if sample.get("simulated_at") else None,
            "nivel": current.get("level"), "nivel_rotulo": payload.get("level_label"),
            "motivo": payload.get("reason"), "recomendacao": payload.get("recommendation"),
            "no_atencao": point.get("node_id"), "queda_mca": None if drop is None else truncated(drop),
            "trechos_candidatos": list(point.get("candidate_pipes") or []), "area_km": point.get("search_km"),
            "top_f07": top_f07(overview), "trecho_selecionado": state.get("selected_pipe"),
            "camada_f07": bool(state.get("priority_layer")), "ao_vivo": bool(state.get("live_follow")),
            "notificacoes": unread(state), "avisos": list(state.get(WATCHES_KEY) or [])}


# ---------- Notificações derivadas das avaliações gravadas (sem tabela nova) ----------

def _note(replay, sample, kind, target, title, text) -> dict:
    return {"id": f"{replay}:{sample}:{kind}:{target}", "tipo": kind, "alvo": str(target), "amostra": sample,
            "titulo": title, "texto": text}


def _level_note(replay, item, point, first: bool) -> dict:
    sample, label = item["sample_index"], item.get("level_label") or item["level"]
    node = (point or {}).get("node_id")
    if point and node and point.get("drop_mca") is not None:
        text = (f"**{label}** no nó {node}: queda de {theme.number(truncated(point['drop_mca']), 2)} mca em relação "
                f"à média (atual {theme.number(point.get('pressure_mca'), 1)}, média "
                f"{theme.number(point.get('mean_pressure_mca'), 1)} mca).")
        candidates = point.get("candidate_pipes") or []
        if candidates and point.get("search_km") is not None:
            text += (f" Área de busca: {len(candidates)} trecho(s), {theme.number(point['search_km'], 2)} km.")
    else:
        text = f"**{label}** na amostra {sample} ({theme.instant(item.get('simulated_at'))} simulado)."
    if item["level"] == "monitorar":
        title = f"Nível voltou a {label}"
    elif node:
        title = f"Nó {node} {'em' if first else 'passou para'} {label}"
    else:
        title = f"Nível {'em' if first else 'passou para'} {label}"
    return _note(replay, sample, "nivel", node or "setor", title, text)


def refresh_notifications(data: SessionData, state=None) -> list[dict]:
    """Deriva as notificações novas da amostra exibida e as acrescenta à sessão; devolve só as novas.

    Nasce notificação quando: o nível gravado muda entre duas avaliações consecutivas; a primeira avaliação
    vista na sessão está em atenção ou acionar equipe; uma bomba muda de estado entre snapshots exibidos; um
    trecho entra na categoria Crítica do F07 gravado. Id estável `replay:amostra:tipo:alvo`.
    """
    state = _state(state)
    view = shown(state)
    if view is None:
        return []
    replay, sample = view["replay"], view["sample"]["sample_index"]
    memory = state.setdefault(MEMORY_KEY, {}).setdefault(replay, {"baseline": None, "levels": set(), "pumps": None,
                                                                  "f07": None})
    notes = state.setdefault(NOTES_KEY, {})
    found = []
    overview = data.risk_overview()
    current = _current(overview)
    if current is not None:
        if memory["baseline"] is None:
            memory["baseline"] = current["sample_index"]
        baseline = memory["baseline"]
        history = sorted(overview.get("history") or [], key=lambda item: item["sample_index"])
        if not any(item["sample_index"] == current["sample_index"] for item in history):
            history.append({key: current.get(key) for key in ("sample_index", "simulated_at", "level")} |
                           {"level_label": (current.get("payload") or {}).get("level_label")})
        point = (current.get("payload") or {}).get("pressure_point")
        previous = None
        for item in history:
            index = item["sample_index"]
            if index >= baseline and index not in memory["levels"]:
                memory["levels"].add(index)
                first = index == baseline
                changed = previous is not None and previous["level"] != item["level"]
                if (first and item["level"] in ALERT_LEVELS) or (not first and changed):
                    found.append(_level_note(replay, item, point if index == current["sample_index"] else None,
                                             first and not changed))
            previous = item
        crit = {item["trecho"]: item for item in top_f07(overview) if item["categoria"] == "critica"}
        seen = memory["f07"]
        if seen is not None and seen[0] < current["sample_index"]:
            for pipe, item in crit.items():
                if pipe not in seen[1]:
                    found.append(_note(replay, current["sample_index"], "f07", pipe, f"Trecho {pipe} em Crítica (F07)",
                                       f"O **trecho {pipe}** entrou na faixa Crítica do F07 (índice "
                                       f"{theme.number(item['indice'], 3)}, incerteza {item['incerteza']}). "
                                       "Prioridade preventiva, não ocorrência."))
        if seen is None or seen[0] < current["sample_index"]:
            memory["f07"] = (current["sample_index"], set(crit))
    pumps = data.pump_states()
    seen = memory["pumps"]
    if seen is not None and seen[0] < sample:
        for pump, status in pumps.items():
            before = seen[1].get(pump)
            if status and before and status != before:
                found.append(_note(replay, sample, "bomba", pump, f"Bomba {pump} {status}",
                                   f"A **bomba {pump}** passou a {status} na amostra {sample} "
                                   f"({theme.instant(view['sample'].get('simulated_at'))} simulado)."))
    if seen is None or seen[0] < sample:
        memory["pumps"] = (sample, pumps)
    fresh = [note for note in found if note["id"] not in notes]
    initial = state.setdefault(INITIAL_KEY, set())
    for note in fresh:
        notes[note["id"]] = note
        if memory["baseline"] is not None and note["amostra"] == memory["baseline"] and note["tipo"] == "nivel":
            initial.add(note["id"])
    return fresh


def unread(state=None) -> list[dict]:
    state = _state(state)
    read = state.get(READ_KEY) or set()
    return [note for note in (state.get(NOTES_KEY) or {}).values() if note["id"] not in read]


def mark_read(ids, state=None) -> list[str]:
    """Marca como lidas (só ids conhecidos); devolve os ids marcados."""
    state = _state(state)
    known = state.get(NOTES_KEY) or {}
    chosen = [ident for ident in ids if ident in known]
    state[READ_KEY] = set(state.get(READ_KEY) or set()) | set(chosen)
    return chosen


def watched(note: dict, state=None) -> bool:
    """A notificação é sobre um alvo com aviso pessoal (`assistant_watches`)?"""
    return any(str(watch.get("alvo")) == note["alvo"] for watch in (_state(state).get(WATCHES_KEY) or []))
