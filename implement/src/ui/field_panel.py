"""Seção 3 · envio ao celular da equipe (demonstração mobile) — apenas apresentação.

Cada destino da seção 3 ganha "Enviar equipe": grava um chamado em `src/services/field_dispatch.py`, que o
servidor do celular (`tools/demo_celular.py`) mostra como "Chamado ativo". A etapa informada no celular
(recebido, a caminho, no local, concluído) volta para o cartão. Sem cadastro de equipes nem despacho real.
"""
import json
import os
from urllib.error import URLError
from urllib.request import urlopen

import streamlit as st
import streamlit.components.v1 as components

from src.mobile.server import DEFAULT_PORT, lan_address
from src.services import field_dispatch
from src.ui import theme

PORT = int(os.environ.get("AQUAGRAPH_MOBILE_PORT") or DEFAULT_PORT)
QR_SCRIPT = "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js"
START_HINT = r"Em implement: ..\.venv\Scripts\python.exe -B tools/demo_celular.py"
NOTICE_KEY = "_aq_field_notice"  # aviso do último envio/cancelamento, mostrado no corpo do fragmento


def server_online() -> bool:
    try:
        with urlopen(f"http://127.0.0.1:{PORT}/saude", timeout=0.4) as response:  # noqa: S310 — endereço fixo local
            return response.status == 200
    except (URLError, OSError, ValueError):
        return False


def phone_url() -> str:
    return f"http://{lan_address()}:{PORT}/"


def now_payload(order: dict, sample: dict, place: str, reason: str, style: str) -> dict:
    return {"origem": "agora", "alvo": order["node_id"], "prioridade": style, "rotulo": order["priority_label"],
            "titulo": "Verificação na área de busca", "local": place, "motivo": reason, "acao": order["action"],
            "nota": order["notice"], "trechos": order["candidate_pipes"], "no": order["node_id"],
            "amostra": sample["sample_index"], "instante": sample.get("simulated_at")}


def planned_payload(item: dict, sample: dict, place: str, reason: str) -> dict:
    category = theme.F07_LABEL.get(item["category"], item["category"])
    return {"origem": "planejado", "alvo": item["pipe_id"], "prioridade": "neutral",
            "cor": theme.F07.get(item["category"]), "rotulo": f"{item['position']}º · {category}",
            "titulo": f"Manutenção planejada · trecho {item['pipe_id']}", "local": place, "motivo": reason,
            "acao": item["action"], "nota": "Prioridade preventiva (índice F07), não é ocorrência.",
            "trechos": [item["pipe_id"]], "amostra": sample["sample_index"], "instante": sample.get("simulated_at")}


def _latest(origin: str, target: str, calls: list[dict]) -> dict | None:
    key = field_dispatch.target_key(origin, str(target))
    mine = [call for call in calls if call["destino"] == key]
    opened = [call for call in mine if call["status"] in field_dispatch.OPEN]
    return (opened or mine or [None])[-1]


def _notice(text: str, icon: str):
    st.session_state[NOTICE_KEY] = (text, icon)


def _send(payload: dict, network: dict):
    try:
        call, new = field_dispatch.send(payload, network)
    except (OSError, TimeoutError, field_dispatch.DispatchError) as error:
        _notice(f"Não foi possível enviar: {error}", ":material/error:")
        return
    if new:
        _notice(f"{call['id']} enviado ao celular da equipe", ":material/send:")
    else:
        _notice(f"{call['id']} já está em aberto para este destino", ":material/info:")


def _cancel(call_id: str):
    try:
        field_dispatch.advance(call_id, "cancelado")
        _notice(f"{call_id} cancelado", ":material/cancel:")
    except (OSError, TimeoutError, field_dispatch.DispatchError) as error:
        _notice(f"Não foi possível cancelar: {error}", ":material/error:")


def action_bar(ident: str, kind: str, payload: dict, network: dict, calls: list[dict]):
    """Faixa sob o cartão: etapa do chamado no celular e "Enviar equipe" (ou "Cancelar" com chamado aberto)."""
    call = _latest(payload["origem"], payload["alvo"], calls)
    with st.container(key=f"aq-ordbar-{kind}-{ident}", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(theme.field_chip(call), unsafe_allow_html=True, width="stretch")
        if call and call["status"] in field_dispatch.OPEN:
            st.button("Cancelar", key=f"field-cancel-{ident}", on_click=_cancel, args=(call["id"],), type="tertiary",
                      icon=":material/close:", help="Cancela o chamado; o celular mostra que a central cancelou.")
        else:
            st.button("Enviar equipe", key=f"field-send-{ident}", on_click=_send, args=(payload, network),
                      type="primary", icon=":material/send:",
                      help="Envia este destino ao celular da equipe como chamado ativo (demonstração).")


def _qr(url: str):
    components.html(
        f'<div id="qr" style="display:flex;justify-content:center;padding:10px;background:#fff;border-radius:12px;'
        f'width:max-content;margin:0 auto"></div><script src="{QR_SCRIPT}"></script><script>'
        f'new QRCode(document.getElementById("qr"),{{text:{json.dumps(url)},width:168,height:168,'
        f'colorDark:"#0b1015",colorLight:"#ffffff",correctLevel:QRCode.CorrectLevel.M}});</script>',
        height=200)


def phone_box(calls: list[dict]):
    """Linha do celular da equipe: servidor ligado ou não, chamados em aberto e QR code para abrir."""
    notice = st.session_state.pop(NOTICE_KEY, None)
    if notice:
        st.toast(notice[0], icon=notice[1])
    online = server_online()
    opened = sum(1 for call in calls if call["status"] in field_dispatch.OPEN)
    url = phone_url()
    with st.container(key="aq-field-phone", horizontal=True, vertical_alignment="center", gap="small"):
        st.markdown(theme.field_phone(online, opened, url), unsafe_allow_html=True, width="stretch")
        with st.popover("Abrir no celular", icon=":material/smartphone:"):
            st.markdown("**Celular da equipe** · mesmo Wi-Fi deste computador")
            if online:
                _qr(url)
                st.code(url, language=None)
                st.caption("Aponte a câmera para o QR code. Se não abrir, confira o Wi-Fi e se o Windows permitiu "
                           "o Python em redes privadas.")
            else:
                st.warning("Servidor do celular desligado.")
                st.code(START_HINT, language=None)
