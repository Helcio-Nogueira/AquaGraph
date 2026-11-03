"""TUI-02 (cap. 4 §4.6.1; cap. 2 §2.7.1; DEC-015, DEC-024, DEC-051, DEC-052): entrada do Web App do AquaGraph.

Executado só a partir de `implement/`, sem shim de `sys.path`:
    python -B -m streamlit run src/ui/app.py --server.address 127.0.0.1
(ou `tools/aquagraph_dev.ps1 -Componente app`, com o login `aquagraph_app_login`). Fora de `implement/`, ou no perfil
`dev` sem loopback, a página para com uma mensagem clara (`state.exigir_execucao_local`).

Casca: configuração da página, tema (CSS único), marca na barra lateral e navegação com as duas telas da DEC-015 —
"Monitoramento Operacional" (padrão, `/` e `/monitoramento`) e "Simulação e Testes" (`/simulacao`). Para avaliadores
não há controle algum da reprodução (DEC-042); o painel do operador entra na TUI-04, só com `AQUAGRAPH_MODO_OPERADOR=1`.
"""

from pathlib import Path

import streamlit as st

from src.ui import state
from src.ui.components import textos, theme


ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(page_title="AquaGraph", page_icon=":material/water_drop:", layout="wide",
                   initial_sidebar_state="expanded")
state.exigir_execucao_local()
theme.aplicar_tema()
st.logo(str(ASSETS / "aquagraph.svg"), size="large")

PAGINAS = [
    st.Page("pages/tela1_monitoramento.py", title=textos.TELA_1, icon=":material/monitor_heart:",
            url_path="monitoramento", default=True),
    st.Page("pages/tela2_simulacao.py", title=textos.TELA_2, icon=":material/science:", url_path="simulacao"),
]

st.navigation(PAGINAS, position="sidebar").run()
