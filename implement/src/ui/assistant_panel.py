"""F09 (T09-05): copiloto lateral do Assistente AquaGraph — apenas apresentação.

Um botão pequeno fixo no canto inferior direito, nas três seções do menu, abre e fecha um painel ancorado à
direita (fechado por padrão). O selo do botão conta as notificações não lidas (cinza quando zero); com o painel
fechado, notificação nova vira um toast curto e o painel não abre sozinho. Aberto, o painel começa por um
briefing das notificações (uma vez por amostra) e conversa pelo `AssistantService`.

O assistente não é dependência das seções (AGENTS.md §3.6): se o pacote `src.assistant` não existir, o serviço
falhar ao iniciar ou levantar exceção, o painel mostra "IA indisponível" e as seções seguem iguais. Ações que
mudam widgets são aplicadas no run seguinte por `assistant_actions.apply_pending`.
"""
from datetime import datetime
import logging
import time

import streamlit as st

from src.ui import assistant_actions, assistant_data, help_texts, theme

LOGGER = logging.getLogger(__name__)
SERVICE_FACTORY = None  # None = src.assistant.service.AssistantService; os testes injetam um serviço falso
OPEN_KEY = "assistant_open"
BUSY_KEY = "assistant_busy"
MESSAGES_KEY = assistant_actions.MESSAGES_KEY
PENDING_KEY = assistant_actions.PENDING_KEY
INPUT_KEY = "aq-assistant-input"
SERVICE_KEY = "_aq_assistant_service"
STATUS_KEY = "_aq_assistant_status"
FAILED_KEY = "_aq_assistant_failed"
QUEUED_KEY = "_aq_assistant_queued"
BRIEFED_KEY = "_aq_assistant_briefed"
TOASTED_KEY = "_aq_assistant_toasted"
WAS_OPEN_KEY = "_aq_assistant_was_open"
STATUS_TTL_S = 30
HISTORY_TURNS = 12
UNAVAILABLE = {"modo": "indisponivel", "rotulo": help_texts.ASSISTANT_UNAVAILABLE, "modelo": None}


def _service():
    """Serviço da sessão, criado uma vez; None quando indisponível (import ausente ou falha ao iniciar)."""
    if SERVICE_KEY in st.session_state:
        return st.session_state[SERVICE_KEY]
    try:
        factory = SERVICE_FACTORY
        if factory is None:
            from src.assistant.service import AssistantService  # pacote opcional (F09, serviço)
            factory = AssistantService
        service = factory(data=assistant_data.SessionData())
    except Exception:  # noqa: BLE001 — qualquer falha do assistente vira "IA indisponível"
        LOGGER.warning("Assistente indisponível", exc_info=True)
        service = None
    st.session_state[SERVICE_KEY] = service
    return service


def _failed():
    st.session_state[FAILED_KEY] = True


def _status(service) -> dict:
    if service is None or st.session_state.get(FAILED_KEY):
        return UNAVAILABLE
    cached, now = st.session_state.get(STATUS_KEY), time.monotonic()
    if cached and now - cached[0] < STATUS_TTL_S:
        return cached[1]
    try:
        status = dict(service.status())
        status["rotulo"] = str(status.get("rotulo") or help_texts.ASSISTANT_UNAVAILABLE)
    except Exception:  # noqa: BLE001
        status = UNAVAILABLE
    st.session_state[STATUS_KEY] = (now, status)
    return status


def apply_pending(section: str):
    """Chamado em `app.main()` antes da página: aplica as ações que a última resposta deixou pendentes."""
    try:
        assistant_actions.apply_pending(section, refused_prefix=help_texts.ASSISTANT_REFUSED)
    except Exception:  # noqa: BLE001 — ação com defeito não impede a página de abrir
        LOGGER.warning("Falha ao aplicar ações do assistente", exc_info=True)


def _toggle():
    st.session_state[OPEN_KEY] = not st.session_state.get(OPEN_KEY, False)


def _close():
    st.session_state[OPEN_KEY] = False


def _queue(text: str):
    st.session_state[QUEUED_KEY] = text


def _queue_input():
    text = (st.session_state.get(INPUT_KEY) or "").strip()
    if text:
        st.session_state[QUEUED_KEY] = text


def _messages() -> list[dict]:
    return st.session_state.setdefault(MESSAGES_KEY, [])


def _say(text: str, effects=()):
    _messages().append({"role": "assistant", "content": text, "efeitos": list(effects)})


def _briefing(service, notes: list[dict], context: dict) -> str:
    hour = datetime.now().hour  # saudação pelo relógio real de quem usa
    if service is not None and not st.session_state.get(FAILED_KEY):
        try:
            text = service.briefing(notes, context, hour)
            if text:
                return str(text)
        except Exception:  # noqa: BLE001
            LOGGER.warning("Falha no briefing do assistente", exc_info=True)
            _failed()
    return help_texts.assistant_fallback_briefing(notes, context.get("amostra"), context.get("instante") or "—", hour)


def _sample_key(context: dict):
    return (context.get("replay_id"), context.get("amostra"))


def _updates(service, section: str, data, fresh: list[dict]):
    """Painel aberto: briefing ao abrir (uma vez por amostra) ou mensagem proativa quando chega notificação."""
    just_opened = not st.session_state.get(WAS_OPEN_KEY)
    st.session_state[WAS_OPEN_KEY] = True
    context = assistant_data.build_context(section, data)
    briefed = st.session_state.setdefault(BRIEFED_KEY, set())
    notes = assistant_data.unread()
    key = _sample_key(context)
    if just_opened and key not in briefed:
        _say(_briefing(service, notes, context))
        briefed.add(key)
    elif fresh and not just_opened:
        watched = sorted({note["alvo"] for note in fresh if assistant_data.watched(note)})
        _say(help_texts.assistant_proactive(context.get("amostra"), context.get("instante") or "—", fresh, watched))
        briefed.add(key)
    assistant_data.mark_read([note["id"] for note in notes])  # abrir conta como ler o que a abertura cobriu


def _toast(fresh: list[dict]):
    """Painel fechado: um toast curto por leva de notificações novas (fora as da primeira avaliação vista)."""
    st.session_state[WAS_OPEN_KEY] = False
    toasted = st.session_state.setdefault(TOASTED_KEY, set())
    initial = st.session_state.get(assistant_data.INITIAL_KEY) or set()
    new = [note for note in fresh if note["id"] not in toasted and note["id"] not in initial]
    toasted.update(note["id"] for note in fresh)
    if new:
        first = next((note for note in new if assistant_data.watched(note)), new[0])
        st.toast(help_texts.assistant_toast(first, len(new) - 1, assistant_data.watched(first)),
                 icon=":material/notifications:")


def _answer(service, text: str, section: str, data):
    """Uma pergunta: chama o serviço (nunca deixa exceção chegar à tela) e agenda as ações para o próximo run."""
    history = [{"role": item["role"], "content": item["content"]} for item in _messages()][-HISTORY_TURNS:]
    _messages().append({"role": "user", "content": text})
    context = assistant_data.build_context(section, data)
    result = None
    if service is not None and not st.session_state.get(FAILED_KEY):
        st.session_state[BUSY_KEY] = True  # o `_poll` ao vivo adia a recarga enquanto responde
        try:
            with st.spinner(help_texts.ASSISTANT_THINKING):
                result = service.process_query(text, context, history)
        except Exception:  # noqa: BLE001
            LOGGER.warning("Falha na resposta do assistente", exc_info=True)
            _failed()
        finally:
            st.session_state[BUSY_KEY] = False
    if not isinstance(result, dict):
        result = {"texto": help_texts.ASSISTANT_UNAVAILABLE_REPLY, "acoes": [], "modo": "indisponivel"}
    actions = [action for action in (result.get("acoes") or []) if isinstance(action, dict)]
    _say(str(result.get("texto") or ""), [str(action.get("efeito") or action.get("ferramenta")) for action in actions])
    index = len(_messages()) - 1
    pending = [{**action, "mensagem": index, "posicao": position} for position, action in enumerate(actions)
               if action.get("ferramenta") in assistant_actions.UI_TOOLS]
    if pending:
        st.session_state[PENDING_KEY] = pending
        st.rerun()


def _suggestions(context: dict, data) -> list[str]:
    labels = help_texts.ASSISTANT_SUGGESTIONS
    node = context.get("no_atencao")
    pumps = data.pump_ids()
    pump = "10" if "10" in pumps else (pumps[0] if pumps else None)
    items = [labels["area"]]
    if node:
        items.append(labels["why"].format(node=node))
    if pump:
        items.append(labels["pump"].format(pump=pump))
    if node:
        items.append(labels["watch"].format(node=node))
    items.append(labels["read"])
    return items[:5]


def _dock(unread: int, is_open: bool):
    with st.container(key="aq-assistant-dock"):
        st.button(help_texts.assistant_toggle_label(is_open, unread), key="aq-assistant-toggle", on_click=_toggle,
                  icon=":material/close:" if is_open else ":material/forum:", help=help_texts.ASSISTANT_TOGGLE_HELP)
        st.markdown(theme.assistant_count(unread), unsafe_allow_html=True)


def _panel(service, section: str, data):
    status = _status(service)
    with st.container(key="aq-assistant-panel"):
        with st.container(key="aq-assistant-head", horizontal=True, vertical_alignment="top", gap="small"):
            st.markdown(theme.assistant_head(help_texts.ASSISTANT_TITLE, status.get("modo"), status["rotulo"]),
                        unsafe_allow_html=True, width="stretch")
            st.button(help_texts.ASSISTANT_CLOSE, key="aq-assistant-close", on_click=_close, icon=":material/close:",
                      type="tertiary")
        queued = st.session_state.pop(QUEUED_KEY, None)
        if queued:
            _answer(service, queued, section, data)
            status = _status(service)
        with st.container(key="aq-assistant-history", height="stretch", autoscroll=True):
            for message in _messages():
                assistant = message["role"] == "assistant"
                with st.chat_message(message["role"], avatar=":material/forum:" if assistant else ":material/person:"):
                    st.markdown(message["content"])
                    for effect in message.get("efeitos") or []:
                        st.caption("↳ " + effect)
        context = assistant_data.build_context(section, data)
        with st.container(key="aq-assistant-suggestions", horizontal=True, gap="small"):
            for number, label in enumerate(_suggestions(context, data)):
                st.button(label, key=f"aq-assistant-suggestion-{number}", on_click=_queue, args=(label,))
        st.chat_input(help_texts.ASSISTANT_PLACEHOLDER, key=INPUT_KEY, on_submit=_queue_input, max_chars=500)
        st.markdown(theme.assistant_note(help_texts.ASSISTANT_NOTE), unsafe_allow_html=True)


def slot():
    """Contêiner do assistente criado no topo de `app.main()`, antes da página, e preenchido depois dela.

    Posição fixa na árvore de elementos: sem isso, o botão e o painel mudavam de posição conforme o tamanho da
    página e, durante a recarga, a cópia antiga e a nova apareciam juntas. Fora do fluxo pelo CSS do tema.
    """
    return st.container(key="aq-assistant-root")


def render(section: str, root=None):
    """Depois da página (`app.main`): notificações, toast, botão com selo e, se aberto, o painel.

    Falha inesperada do assistente fica restrita a ele (a seção já foi desenhada); rerun e troca de página
    (`BaseException` do Streamlit) seguem normalmente.
    """
    try:
        if root is None:
            _render(section)
        else:
            with root:
                _render(section)
    except Exception:  # noqa: BLE001
        LOGGER.warning("Falha ao desenhar o assistente", exc_info=True)
        st.session_state[BUSY_KEY] = False


def _render(section: str):
    st.session_state.setdefault(OPEN_KEY, False)
    data = assistant_data.SessionData()
    try:
        fresh = assistant_data.refresh_notifications(data)
    except Exception:  # noqa: BLE001 — notificação é complemento: falha não derruba a seção
        LOGGER.warning("Notificações do assistente indisponíveis", exc_info=True)
        fresh = []
    is_open = bool(st.session_state[OPEN_KEY])
    service = _service() if is_open or st.session_state.get(QUEUED_KEY) else st.session_state.get(SERVICE_KEY)
    if is_open:
        _updates(service, section, data, fresh)
    else:
        _toast(fresh)
    _dock(len(assistant_data.unread()), is_open)
    if is_open:
        _panel(service, section, data)
