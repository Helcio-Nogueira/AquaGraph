"""TUI-02 / DF-02 (cap. 4 §4.6.1; cap. 2 §2.7.1; DEC-015, DEC-024, DEC-042, DEC-051, DEC-052): entrada do Web App.

Executado só a partir de `implement/`, sem shim de `sys.path`:
    python -B -m streamlit run src/ui/app.py --server.address 127.0.0.1
(ou `tools/aquagraph_dev.ps1 -Componente app`, com o login `aquagraph_app_login`). Fora de `implement/`, ou no perfil
`dev` sem loopback, a página para com uma mensagem clara (`state.exigir_execucao_local`).

Casca: configuração da página, tema (CSS único), idioma do documento (`pt-BR`, achado B5), marca na barra lateral e
navegação com as duas telas da DEC-015 — "Monitoramento Operacional" (padrão, `/` e `/monitoramento`) e "Simulação e
Testes" (`/simulacao`). Para avaliadores não há controle algum da reprodução (DEC-042). O painel "Controle da
demonstração" só aparece na barra lateral com `AQUAGRAPH_MODO_OPERADOR=1` e o perfil `demo` (DF-02): pausa, retoma,
reinicia e muda a velocidade do relógio de demonstração **pelo serviço** `ControleDemonstracao`.
"""

from pathlib import Path

import streamlit as st

from src.ui import state
from src.ui.components import replay_bar, textos, theme


ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(page_title="AquaGraph", page_icon=":material/water_drop:", layout="wide",
                   initial_sidebar_state="expanded")
state.exigir_execucao_local()
theme.aplicar_tema()
theme.idioma_do_documento()
st.logo(str(ASSETS / "aquagraph.svg"), size="large")

PAGINAS = [
    st.Page("pages/tela1_monitoramento.py", title=textos.TELA_1, icon=":material/monitor_heart:",
            url_path="monitoramento", default=True),
    st.Page("pages/tela2_simulacao.py", title=textos.TELA_2, icon=":material/science:", url_path="simulacao"),
]
pagina = st.navigation(PAGINAS, position="sidebar")

controle = state.controle_demonstracao()
if controle is not None:                                   # só o operador (DEC-042), só o perfil demo (DF-02)
    with st.sidebar:
        replay_bar.painel_controle(state.consultar_controle(controle), on_acao=state.aplicar_controle,
                                   on_velocidade=state.ajustar_velocidade)

pagina.run()
