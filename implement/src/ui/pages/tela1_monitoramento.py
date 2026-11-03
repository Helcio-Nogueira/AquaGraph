"""TUI-02 (cap. 4 §4.6.2; DEC-015, DEC-028, DEC-051): Tela 1 — Monitoramento Operacional, casca e faixa mínima.

Cabeçalho (título da tela, sem a pergunta, e o setor único), a faixa de reprodução viva (fragmento de 1 s sobre
`ReplayService.estado_operacional()`), o aviso honesto do que ainda não existe e o rodapé "Fontes de dados". A página
só consulta: recarregá-la (F5) não altera o cursor nem libera amostras (DEC-015). Mapa, KPIs, banner, abas e painel
de detalhes entram no M5 (T02-04..06, TUI-03, TUI-04).
"""

import streamlit as st

from src.ui import state
from src.ui.components import badges, replay_bar, states, textos


with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
    st.header(textos.TELA_1, anchor=False, width="content")
    st.caption(textos.SETOR, width="content")

replay_bar.observar_reproducao(state.consultar_reproducao)

states.aviso_em_construcao(textos.TELA_1_EM_CONSTRUCAO, textos.TELA_1_EM_CONSTRUCAO_DETALHE, key="tela1")

badges.rodape_fontes(key="ag-fontes-tela1")
