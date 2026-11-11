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
MODE_KEY = "assistant_mode"  # "conversar" (padrão, só responde) ou "agir" (também muda a tela)
DEFAULT_MODE = "conversar"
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
OPENED_AT_KEY = "_aq_assistant_opened_at"
BRIEF_PENDING_KEY = "_aq_assistant_brief_pending"
CLOSE_GUARD_S = 2.5  # 2º clique no botão logo após abrir (página ainda recarregando) não fecha o painel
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


def _open():
    if not st.session_state.get(OPEN_KEY):
        st.session_state[OPENED_AT_KEY] = time.monotonic()
    st.session_state[OPEN_KEY] = True


def _dock_close():
    """Botão do canto com o painel aberto: fecha, salvo clique repetido logo após abrir."""
    if time.monotonic() - st.session_state.get(OPENED_AT_KEY, 0.0) >= CLOSE_GUARD_S:
        _close()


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
        # O briefing (chamada à IA) é feito dentro do painel, já desenhado, com indicador de espera.
        st.session_state[BRIEF_PENDING_KEY] = (notes, context)
        briefed.add(key)
    elif not just_opened and st.session_state.get(BRIEF_PENDING_KEY) is not None:
        # Briefing ainda não feito (aberto antes da página): passa a cobrir a amostra recém-exibida, com as
        # notificações que a abertura já cobria mais as que chegaram com ela.
        covered = st.session_state[BRIEF_PENDING_KEY][0]
        ids = {note["id"] for note in covered}
        st.session_state[BRIEF_PENDING_KEY] = (covered + [note for note in notes if note["id"] not in ids], context)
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


def _mode() -> str:
    mode = st.session_state.get(MODE_KEY)
    return mode if mode in help_texts.ASSISTANT_MODES else DEFAULT_MODE


def _answer(service, text: str, section: str, data):
    """Uma pergunta: chama o serviço (nunca deixa exceção chegar à tela) e agenda as ações para o próximo run.

    No modo Conversar o serviço só oferece leitura; ainda assim, nenhuma ação de tela é aplicada aqui."""
    mode = _mode()
    history = [{"role": item["role"], "content": item["content"]} for item in _messages()][-HISTORY_TURNS:]
    _messages().append({"role": "user", "content": text})
    context = assistant_data.build_context(section, data)
    result = None
    if service is not None and not st.session_state.get(FAILED_KEY):
        st.session_state[BUSY_KEY] = True  # o `_poll` ao vivo adia a recarga enquanto responde
        try:
            with st.spinner(help_texts.ASSISTANT_THINKING):
                result = service.process_query(text, context, history, mode=mode)
        except Exception:  # noqa: BLE001
            LOGGER.warning("Falha na resposta do assistente", exc_info=True)
            _failed()
        finally:
            st.session_state[BUSY_KEY] = False
    if not isinstance(result, dict):
        result = {"texto": help_texts.ASSISTANT_UNAVAILABLE_REPLY, "acoes": [], "modo": "indisponivel"}
    actions = [action for action in (result.get("acoes") or []) if isinstance(action, dict)
               and (mode == "agir" or action.get("ferramenta") not in assistant_actions.UI_TOOLS)]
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
    if _mode() == "conversar":  # perguntas de leitura; nada que mude a tela
        items = [labels["now"]] + ([labels["why"].format(node=node)] if node else [])
        return items + [labels["f07"], labels["trend"]]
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
    """Botão do canto e selo; devolve o lugar do selo para ser atualizado depois da página."""
    with st.container(key="aq-assistant-dock"):
        st.button(help_texts.assistant_toggle_label(is_open, unread), key="aq-assistant-toggle",
                  on_click=_dock_close if is_open else _open,
                  icon=":material/close:" if is_open else ":material/forum:", help=help_texts.ASSISTANT_TOGGLE_HELP)
        badge = st.empty()
        badge.markdown(theme.assistant_count(unread), unsafe_allow_html=True)
    return badge


def _refresh(data) -> list[dict]:
    try:
        return assistant_data.refresh_notifications(data)
    except Exception:  # noqa: BLE001 — notificação é complemento: falha não derruba a seção
        LOGGER.warning("Notificações do assistente indisponíveis", exc_info=True)
        return []


def _show(message: dict):
    assistant = message["role"] == "assistant"
    with st.chat_message(message["role"], avatar=":material/forum:" if assistant else ":material/person:"):
        st.markdown(message["content"])
        for effect in message.get("efeitos") or []:
            st.caption("↳ " + effect)


def _brief(service):
    """Briefing pendente da abertura: chamada à IA dentro do painel já desenhado, com indicador de espera."""
    pending = st.session_state.pop(BRIEF_PENDING_KEY, None)
    if not pending:
        return
    with st.chat_message("assistant", avatar=":material/forum:"):
        st.session_state[BUSY_KEY] = True  # o `_poll` ao vivo adia a recarga enquanto a IA resume
        try:
            with st.spinner(help_texts.ASSISTANT_BRIEFING):
                text = _briefing(service, *pending)
        finally:
            st.session_state[BUSY_KEY] = False
        _say(text)
        st.markdown(text)


def _head(status: dict) -> str:
    return theme.assistant_head(help_texts.ASSISTANT_TITLE, status.get("modo"), status["rotulo"])


def _panel(service, section: str, data, early: bool = False) -> dict:
    """Painel. Com `early` (antes da página) desenha só moldura e histórico, sem chamar a IA, e devolve onde
    completar depois da página (`_complete`): assim abre logo após o clique mesmo com a página recarregando."""
    with st.container(key="aq-assistant-panel"):
        with st.container(key="aq-assistant-head", horizontal=True, vertical_alignment="top", gap="small"):
            head = st.empty()
            head.markdown(_head(_status(service)), unsafe_allow_html=True, width="stretch")
            st.button(help_texts.ASSISTANT_CLOSE, key="aq-assistant-close", on_click=_close, icon=":material/close:",
                      type="tertiary")
        if not early:
            queued = st.session_state.pop(QUEUED_KEY, None)
            if queued:
                _answer(service, queued, section, data)
                head.markdown(_head(_status(service)), unsafe_allow_html=True, width="stretch")
        preview = st.session_state.get(QUEUED_KEY) if early else None
        history = st.container(key="aq-assistant-history", height="stretch", autoscroll=True)
        with history:
            for message in _messages():
                _show(message)
            if preview:  # a pergunta aparece já; a resposta chega depois da página
                _show({"role": "user", "content": preview})
            if not early:
                _brief(service)
        context = assistant_data.build_context(section, data)
        with st.container(key="aq-assistant-suggestions", horizontal=True, gap="small"):
            for number, label in enumerate(_suggestions(context, data)):
                st.button(label, key=f"aq-assistant-suggestion-{number}", on_click=_queue, args=(label,))
        st.session_state.setdefault(MODE_KEY, DEFAULT_MODE)
        st.segmented_control(help_texts.ASSISTANT_MODE_LABEL, list(help_texts.ASSISTANT_MODES), key=MODE_KEY,
                             format_func=help_texts.ASSISTANT_MODES.get, required=True, width="stretch",
                             label_visibility="collapsed", help=help_texts.ASSISTANT_MODE_HELP)
        st.chat_input(help_texts.ASSISTANT_PLACEHOLDER, key=INPUT_KEY, on_submit=_queue_input, max_chars=500)
        st.markdown(theme.assistant_note(help_texts.ASSISTANT_NOTE), unsafe_allow_html=True)
    return {"head": head, "history": history, "shown": len(_messages()), "preview": preview}


def _complete(service, section: str, data, shell: dict):
    """Depois da página: mensagens novas, briefing e resposta à pergunta, no histórico desenhado antes."""
    with shell["history"]:
        for message in _messages()[shell["shown"]:]:
            _show(message)
        _brief(service)
        queued = st.session_state.pop(QUEUED_KEY, None)
        if queued:
            if not shell["preview"]:
                _show({"role": "user", "content": queued})
            _answer(service, queued, section, data)
            _show(_messages()[-1])
    shell["head"].markdown(_head(_status(service)), unsafe_allow_html=True, width="stretch")


def _early(section: str) -> dict:
    """Antes da página, com a amostra já exibida: notificações, botão com selo e, se aberto, a moldura do painel."""
    st.session_state.setdefault(OPEN_KEY, False)
    data = assistant_data.SessionData()
    fresh = _refresh(data)
    is_open = bool(st.session_state[OPEN_KEY])
    service = _service() if is_open or st.session_state.get(QUEUED_KEY) else st.session_state.get(SERVICE_KEY)
    if is_open:
        _updates(service, section, data, fresh)
    else:
        _toast(fresh)
    badge = _dock(len(assistant_data.unread()), is_open)
    shell = _panel(service, section, data, early=True) if is_open else None
    return {"badge": badge, "shell": shell}


def slot(section: str):
    """Contêiner do assistente criado no topo de `app.main()`, antes da página; botão e painel já saem aqui.

    Posição fixa na árvore de elementos: sem isso, o botão e o painel mudavam de posição conforme o tamanho da
    página e, durante a recarga, a cópia antiga e a nova apareciam juntas. Fora do fluxo pelo CSS do tema.
    Desenhar antes da página deixa o botão clicável e o painel aberto enquanto ela carrega (com a página
    pesada, o clique só aparecia dezenas de segundos depois); `render` completa o resto depois dela.
    """
    root = st.container(key="aq-assistant-root")
    early = None
    try:
        with root:
            early = _early(section)
    except Exception:  # noqa: BLE001
        LOGGER.warning("Falha ao desenhar o assistente antes da página", exc_info=True)
    return {"root": root, "early": early}


def render(section: str, root=None):
    """Depois da página (`app.main`): notificações da amostra recém-exibida, selo e o que o painel aguardava.

    Sem `slot` antes (`root` None ou contêiner), desenha tudo aqui. Falha inesperada do assistente fica restrita
    a ele (a seção já foi desenhada); rerun e troca de página (`BaseException` do Streamlit) seguem normalmente.
    """
    try:
        if isinstance(root, dict):
            if root["early"] is None:  # `slot` falhou (já registrado): não redesenhar o que ele deixou
                return
            with root["root"]:
                _render(section, root["early"])
        elif root is None:
            _render(section)
        else:
            with root:
                _render(section)
    except Exception:  # noqa: BLE001
        LOGGER.warning("Falha ao desenhar o assistente", exc_info=True)
        st.session_state[BUSY_KEY] = False


def _render(section: str, early: dict | None = None):
    st.session_state.setdefault(OPEN_KEY, False)
    data = assistant_data.SessionData()
    fresh = _refresh(data)  # amostra que a página acabou de exibir
    is_open = bool(st.session_state[OPEN_KEY])
    service = _service() if is_open or st.session_state.get(QUEUED_KEY) else st.session_state.get(SERVICE_KEY)
    if is_open:
        _updates(service, section, data, fresh)
    else:
        _toast(fresh)
    unread = len(assistant_data.unread())
    if early is None:
        _dock(unread, is_open)
        if is_open:
            _panel(service, section, data)
        return
    early["badge"].markdown(theme.assistant_count(unread), unsafe_allow_html=True)
    if is_open and early["shell"]:
        _complete(service, section, data, early["shell"])
