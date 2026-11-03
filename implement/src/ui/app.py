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

Assistente F09 (cap. 4 §4.6.8; DEC-050; DF-08). Escolha registrada: o botão "Assistente AquaGraph" na barra lateral
só aparece com o **interruptor único** da DEC-050 ligado, `config.assistente.habilitado` (`[f09] habilitado` das
regras, sobreposto por `AQUAGRAPH_ASSISTENTE_HABILITADO=1`). O perfil `demo` sozinho **não** liga o assistente
("nenhum outro nome liga o assistente"); ele só decide o que o diálogo mostra:
- desligado: nada aparece;
- ligado no perfil `demo`: `st.dialog` com chat de respostas pré-definidas (`src/ui/vitrine/tela2.py`), rotulado
  "Demonstração — respostas pré-definidas" e com o selo `ILUSTRATIVO` (DEC-054);
- ligado fora do perfil `demo` (ainda sem cliente do modelo, que entra no M16): `Assistente indisponível no momento`
  (CA-011/CA-046), sem exceção e sem bloquear o resto.
O diálogo fica aberto pela chave `ag_dialogo` (mesmo padrão do §4.6.4): enquanto aberto, a faixa não refaz a página.
"""

from pathlib import Path

import streamlit as st

from src.ui import state
from src.ui.components import badges, replay_bar, states, textos, theme
from src.ui.components.vm import SeloVM
from src.ui.vitrine import tela2 as vitrine


ASSETS = Path(__file__).resolve().parent / "assets"

ASSISTENTE = "assistente"                                   # `ag_dialogo = {"tipo": "assistente"}` (padrão da Tela 1)
CHAVE_HISTORICO = "ag_assistente_historico"
CHAVE_SUGESTAO = "ag_assistente_sugestao"
CHAVE_PERGUNTA = "ag_assistente_pergunta"
ROTULO_DEMO_ASSISTENTE = "Demonstração — respostas pré-definidas"
AVISO_ASSISTENTE = "O assistente com o modelo local entra no M16 (F09)."
PERGUNTAS_SUGERIDAS = "Perguntas sugeridas"
CAMPO_PERGUNTA = "Pergunte sobre a demonstração"
SEM_CONVERSA = "Escolha uma pergunta sugerida."


def _assistente() -> tuple[bool, bool]:
    """(habilitado pelo interruptor único da DEC-050, perfil demo); configuração ilegível = desligado."""
    try:
        config = state.contexto().config
    except Exception:                                       # noqa: BLE001 — a faixa mostra a falha
        return False, False
    return bool(config.assistente.habilitado), config.persistencia == "demo"


def _assistente_aberto() -> bool:
    dialogo = st.session_state.get(replay_bar.CHAVE_DIALOGO)
    return isinstance(dialogo, dict) and dialogo.get("tipo") == ASSISTENTE


def _abrir_assistente() -> None:
    st.session_state[replay_bar.CHAVE_DIALOGO] = {"tipo": ASSISTENTE}


def _fechar_assistente() -> None:
    if _assistente_aberto():
        del st.session_state[replay_bar.CHAVE_DIALOGO]


def _responder(pergunta: str) -> None:
    respostas = dict(vitrine.PERGUNTAS_ASSISTENTE)
    st.session_state.setdefault(CHAVE_HISTORICO, []).extend(
        [("user", pergunta), ("assistant", respostas.get(pergunta.strip(), vitrine.RESPOSTA_FORA_DO_ROTEIRO))])


def _ao_sugerir() -> None:
    pergunta = st.session_state.get(CHAVE_SUGESTAO)
    if pergunta:
        _responder(pergunta)
    st.session_state[CHAVE_SUGESTAO] = None


def _ao_perguntar() -> None:
    pergunta = st.session_state.get(CHAVE_PERGUNTA)
    if pergunta:
        _responder(str(pergunta))


@st.dialog(textos.ACOES["assistente"], width="large", on_dismiss=_fechar_assistente)
def dialogo_assistente(demo: bool) -> None:
    if not demo:
        states.estado(states.vm_indisponivel(), key="assistente")
        return
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        badges.chip_neutro(ROTULO_DEMO_ASSISTENTE, icone=":material/smart_toy:")
        st.html(badges.html_selo(SeloVM("ilustrativo", "ILUSTRATIVO")), width="content")
    st.caption(AVISO_ASSISTENTE)
    st.pills(PERGUNTAS_SUGERIDAS, [pergunta for pergunta, _ in vitrine.PERGUNTAS_ASSISTENTE], key=CHAVE_SUGESTAO,
             on_change=_ao_sugerir)
    historico = st.session_state.get(CHAVE_HISTORICO, [])
    with st.container(height=300, border=True, key="ag-assistente-conversa"):
        if not historico:
            st.caption(SEM_CONVERSA)
        for papel, texto in historico:
            with st.chat_message(papel):
                if papel == "user":
                    st.text(texto)
                else:
                    st.markdown(texto)
    st.chat_input(CAMPO_PERGUNTA, key=CHAVE_PERGUNTA, on_submit=_ao_perguntar)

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

assistente_habilitado, perfil_demo = _assistente()
if assistente_habilitado:                                  # interruptor único (DEC-050); desligado = nada aparece
    with st.sidebar:
        st.button(textos.ACOES["assistente"], icon=":material/forum:", key="ag-assistente", width="stretch",
                  on_click=_abrir_assistente)
    if _assistente_aberto():
        dialogo_assistente(perfil_demo)

pagina.run()
