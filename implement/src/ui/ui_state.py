"""Estado de apresentação da Tela 1 que precisa sobreviver a recargas e à ida à Tela 2.

Widgets comuns usam `persist_state="session"` (sobrevive também à troca de seção do menu, DEC-031).
O expander não tem essa opção: com `key` e
`on_change` o estado aberto/fechado fica no servidor (não fecha na recarga ao vivo), e uma
cópia-sombra restaura o valor quando o expander deixou de ser desenhado (Tela 2, consulta
detalhada) e o Streamlit descartou o estado do widget.
"""
import streamlit as st


def _remember(key: str):
    st.session_state["_" + key] = st.session_state[key]


def tracked_expander(label: str, key: str, **options):
    """`options` (ex.: `icon`) seguem para `st.expander`; começa fechado."""
    if key not in st.session_state and "_" + key in st.session_state:
        st.session_state[key] = st.session_state["_" + key]
    return st.expander(label, key=key, on_change=_remember, args=(key,), **options)
