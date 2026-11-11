"""Navegação de aplicativo (DEC-031): menu lateral com as três seções — apenas apresentação.

1. Centro Operacional (Tela 1 e a Tela 2 aberta pelo botão "Simular intervenção…"), página padrão;
2. Onde instalar sensores; 3. Envio de equipes. As seções 2 e 3 são arquivos em `secoes/` (o AppTest troca
de página por arquivo) e usam o mesmo contexto da seção 1 (`section_context`).
"""
from pathlib import Path

import streamlit as st

from src.ui import live_monitor, theme

SECTIONS_DIR = Path(__file__).resolve().parent / "secoes"
HOME, SENSORS, DISPATCH = "centro", "sensores", "equipes"
_PAGES: dict = {}


def build(home):
    """Logotipo e menu lateral; devolve a página escolhida (o chamador executa `.run()`)."""
    st.logo(theme.LOGO_SVG, size="large", icon_image=":material/water_drop:")
    pages = {
        HOME: st.Page(home, title="Centro Operacional", icon=":material/monitor_heart:", url_path=HOME, default=True),
        SENSORS: st.Page(SECTIONS_DIR / "sensores.py", title="Instalar sensores", icon=":material/sensors:",
                         url_path=SENSORS),
        DISPATCH: st.Page(SECTIONS_DIR / "equipes.py", title="Envio de equipes", icon=":material/engineering:",
                          url_path=DISPATCH),
    }
    _PAGES.clear()
    _PAGES.update(pages)
    return st.navigation(list(pages.values()), position="sidebar")


def section_key(page) -> str:
    """Chave da seção em execução (centro, sensores ou equipes); padrão: Centro Operacional."""
    for key, known in _PAGES.items():
        if known is page:
            return key
    path = getattr(page, "url_path", "") or HOME
    return path if path in (HOME, SENSORS, DISPATCH) else HOME


def focus_pipe(pipe_id: str, detail: bool = False):
    """Seleciona o trecho na Tela 1 (mapa ou consulta detalhada), fechando a Tela 2; não troca de seção."""
    st.session_state["selected_pipe"] = pipe_id
    st.session_state["pipe_choice"] = pipe_id
    st.session_state["detail_open"] = detail
    st.session_state["screen"] = "monitoramento"


def go(key: str):
    """Abre a seção pelo menu (`st.switch_page`)."""
    st.switch_page(_PAGES[key])


def open_home_at(pipe_id: str):
    """"Ver no Centro Operacional": seleciona o trecho na Tela 1 (mapa, fechando consulta detalhada e Tela 2)."""
    focus_pipe(pipe_id)
    go(HOME)


def render_footer():
    """Rodapé compacto do menu: estado da reprodução e amostra exibida (sem texto longo)."""
    snapshot = st.session_state.get("monitoring_snapshot")
    follow = st.session_state.get(live_monitor.FOLLOW_KEY)
    if follow is None:  # seção aberta direto: o mesmo padrão da chave da seção 1 (ligada se em execução)
        follow = ((snapshot or {}).get("status") or {}).get("state") == "executando"
    kind, text = live_monitor.sidebar_status(snapshot, bool(follow))
    st.sidebar.markdown(theme.nav_status(kind, text, "Dados sintéticos Net3"), unsafe_allow_html=True)
