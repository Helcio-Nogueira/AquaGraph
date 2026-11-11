"""F09 (T09-05): ações do assistente aplicadas na interface — apenas apresentação.

O Streamlit não deixa mudar a chave de um widget depois que ele foi desenhado no mesmo run. Por isso as
ferramentas que mexem na tela chegam como ações pendentes (`assistant_pending_actions`) e são aplicadas aqui,
no início do run seguinte, antes de qualquer widget. Cada ação usa as chaves e callbacks que a tela já tem
(`navigation.focus_pipe`, `priority_layer`, `live_monitor.FOLLOW_KEY`, `scenario_entry.open_scenario`).
Nenhuma ação executa simulação nem grava no banco: o rascunho de cenário só abre a Tela 2 preenchida e o
operador clica em "Executar simulação". Ids que não existem na rede exibida são recusados.
"""
import streamlit as st

from src.services import field_dispatch
from src.ui import assistant_data, dispatch_panel, live_monitor, navigation, scenario_entry

PENDING_KEY = "assistant_pending_actions"
MESSAGES_KEY = "assistant_messages"
UI_TOOLS = ("selecionar_trecho", "abrir_consulta_detalhada", "camada_prioridade", "acompanhar_ao_vivo",
            "rascunho_cenario", "ir_para_secao", "criar_aviso", "marcar_notificacoes_lidas", "enviar_equipe")
SECTIONS = {"centro": navigation.HOME, "centro_operacional": navigation.HOME, "sensores": navigation.SENSORS,
            "instalar_sensores": navigation.SENSORS, "equipes": navigation.DISPATCH,
            "envio_de_equipes": navigation.DISPATCH}
LEAK, PUMP = "Vazamento hipotético no trecho", "Manobra de bomba"
KINDS = {"vazamento": LEAK, "vazamento_hipotetico": LEAK, "bomba": PUMP, "manobra_bomba": PUMP,
         "manobra_de_bomba": PUMP}
PUMP_STATES = ("ligada", "desligada")
LEAK_RANGE_LS = (1.0, 100.0)  # mesmos limites do campo da Tela 2


class Refused(Exception):
    """Ação inválida para a tela exibida (id inexistente ou argumento fora do contrato)."""


def _key(value) -> str:
    return str(value or "").strip().lower().replace(" ", "_").replace("-", "_")


def _pipe(data, value) -> str:
    pipe = str(value or "").strip()
    if pipe not in data.pipe_ids():
        raise Refused(f"trecho {pipe or '?'} não existe nesta rede")
    return pipe


def _flag(value) -> bool:
    if isinstance(value, bool):
        return value
    if _key(value) in ("true", "sim", "ligar", "ligada", "1"):
        return True
    if _key(value) in ("false", "nao", "não", "desligar", "desligada", "0"):
        return False
    raise Refused("valor de ligar/desligar inválido")


def _draft(data, args: dict) -> None:
    """Rascunho de cenário: pré-preenche a Tela 2 pela mesma lógica do botão da ficha; nunca executa."""
    kind = KINDS.get(_key(args.get("tipo")))
    if kind is None:
        raise Refused("tipo de cenário inválido")
    target = str(args.get("alvo") or "").strip()
    pipes = data.pipe_ids()
    state = args.get("estado")
    if state is not None and state not in PUMP_STATES:
        raise Refused("estado da bomba inválido")
    leak = None if args.get("vazao_ls") is None else float(args["vazao_ls"])
    horizon = None if args.get("horizonte_h") is None else int(args["horizonte_h"])
    if kind == LEAK:
        origin_pipe = _pipe(data, target)
    elif target not in data.pump_ids():
        raise Refused(f"bomba {target or '?'} não existe nesta rede")
    elif st.session_state.get("selected_pipe") in pipes:
        origin_pipe = st.session_state["selected_pipe"]
    elif pipes:
        origin_pipe = pipes[0]
    else:
        raise Refused("sem trecho de origem na tela")
    navigation.focus_pipe(origin_pipe)  # trecho de origem da Tela 2 (o mesmo do botão da ficha)
    scenario_entry.open_scenario()  # fixa a origem na amostra exibida e limpa resultado anterior
    origin = st.session_state.get("scenario_origin") or {}
    st.session_state["scenario_kind"] = kind
    if kind == PUMP:
        st.session_state["scenario_pump"] = target
        if state is not None:
            st.session_state["scenario_pump_status"] = state
            st.session_state["scenario_pump_for"] = (origin.get("origin_id"), target)  # a Tela 2 não troca o estado
    elif leak is not None:
        low, high = LEAK_RANGE_LS
        st.session_state["scenario_leak_ls"] = min(max(leak, low), high)
    if horizon in scenario_entry.HORIZONS:
        st.session_state["scenario_horizon"] = horizon


def _apply(action: dict, data) -> str | None:
    """Aplica uma ação; devolve a seção para onde ir (ou None). Levanta `Refused` se for inválida."""
    tool, args = action.get("ferramenta"), action.get("argumentos") or {}
    if not isinstance(args, dict):
        raise Refused("argumentos inválidos")
    if tool in ("selecionar_trecho", "abrir_consulta_detalhada"):
        navigation.focus_pipe(_pipe(data, args.get("pipe_id")), detail=tool == "abrir_consulta_detalhada")
        return navigation.HOME
    if tool == "camada_prioridade":
        st.session_state["priority_layer"] = _flag(args.get("ligar", True))
        st.session_state["detail_open"] = False
        st.session_state["screen"] = "monitoramento"
        return navigation.HOME
    if tool == "acompanhar_ao_vivo":
        st.session_state[live_monitor.FOLLOW_KEY] = _flag(args.get("ligar", True))
        context = st.session_state.get("monitoring_context")
        if context:  # a chave da seção 1 não volta ao padrão ao abrir o Centro Operacional
            st.session_state["live_follow_for"] = context[0]
        return None
    if tool == "rascunho_cenario":
        _draft(data, args)
        return navigation.HOME
    if tool == "ir_para_secao":
        section = SECTIONS.get(_key(args.get("secao")))
        if section is None:
            raise Refused("seção inexistente")
        return section
    if tool == "criar_aviso":
        target = str(args.get("alvo") or "").strip()
        if target not in set(data.node_ids()) | set(data.pump_ids()) | set(data.pipe_ids()):
            raise Refused(f"{target or '?'} não existe nesta rede")
        watches = st.session_state.setdefault(assistant_data.WATCHES_KEY, [])
        watch = {"alvo": target, "condicao": str(args.get("condicao") or "piorar")}
        if watch not in watches:
            watches.append(watch)
        return None
    if tool == "enviar_equipe":
        try:
            call, new = dispatch_panel.send_to_field(args.get("destino"))
        except LookupError as error:
            raise Refused(str(error)) from None
        except (OSError, field_dispatch.DispatchError):
            raise Refused("não foi possível gravar o chamado do celular") from None
        _note_effect(action, (f"enviou equipe: {call['id']} · {call['titulo']}" if new else
                              f"{call['id']} já estava em aberto para este destino"))
        return None
    if tool == "marcar_notificacoes_lidas":
        ids = args.get("ids")
        if ids is None:
            ids = [note["id"] for note in assistant_data.unread()]
        elif not isinstance(ids, list):
            raise Refused("lista de notificações inválida")
        if not assistant_data.mark_read(ids) and ids:
            raise Refused("notificação inexistente")
        return None
    return None  # ferramenta de leitura: nada a aplicar na tela


def _note_effect(action: dict, text: str):
    """Troca a linha "↳ …" da ação na resposta correspondente (ex.: recusada pela interface)."""
    messages = st.session_state.get(MESSAGES_KEY) or []
    index, position = action.get("mensagem"), action.get("posicao")
    if isinstance(index, int) and 0 <= index < len(messages):
        effects = messages[index].setdefault("efeitos", [])
        if isinstance(position, int) and 0 <= position < len(effects):
            effects[position] = text
        else:
            effects.append(text)


def apply_pending(section: str, data=None, refused_prefix: str = "recusado: "):
    """No início do run, antes de qualquer widget: aplica as ações pendentes e, no fim, troca de seção se preciso."""
    pending = st.session_state.pop(PENDING_KEY, None)
    if not pending:
        return
    data = data or assistant_data.SessionData()
    target = None
    for action in pending:
        try:
            target = _apply(action, data) or target
        except (Refused, TypeError, ValueError) as error:
            _note_effect(action, refused_prefix + (str(error) if isinstance(error, Refused) else "argumento inválido"))
    if target is not None and target != section:
        navigation.go(target)  # interrompe o run e abre a seção com o estado já aplicado
