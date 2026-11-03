"""TUI-02 (cap. 4 §4.6.5; DEC-015, DEC-051; CA-020 §2): Tela 2 — Simulação e Testes, casca.

Placeholder honesto: o cabeçalho com a faixa "Ambiente de testes", a faixa de reprodução (a referência da Tela 2 é a
posição liberada; cap. 4 §4.6.1) e o aviso de que nada é simulado nesta versão. Os modos "Cenários operacionais"
(F05) e "Planejamento de sensores" (F06) entram no M10 e no M11.
"""

import streamlit as st

from src.ui import state
from src.ui.components import badges, replay_bar, states, textos


with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
    st.header(textos.TELA_2, anchor=False, width="content")
    st.badge(textos.CABECALHO_TELA_2, icon=":material/science:", color="gray")

replay_bar.observar_reproducao(state.consultar_reproducao)

states.aviso_em_construcao(textos.TELA_2_EM_CONSTRUCAO, textos.TELA_2_EM_CONSTRUCAO_DETALHE, key="tela2")

badges.rodape_fontes(key="ag-fontes-tela2")
