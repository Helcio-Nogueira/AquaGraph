"""TUI-02 (cap. 4 §4.8): estados explícitos de um bloco — vazio, falha e indisponível (e o aviso "em construção" da
casca). Nenhum zero nem vazio no lugar do dado ausente; falha nunca vira "vazio" nem "Normal" (CA-042).

Versão mínima de `estado()`; a TUI-03 completa o módulo (carregando, executando, pendente, ilustrativo) e o
`test_ui_components`. O componente só desenha o `EstadoVM` pronto e devolve a chave da ação clicada.
"""

from collections.abc import Callable

import streamlit as st

from src.ui.components import textos
from src.ui.components.vm import EstadoVM


ICONES = {
    "vazio": ":material/inbox:",
    "falha": ":material/error:",
    "indisponivel": ":material/hourglass_empty:",
    "concluido": ":material/check_circle:",
}
ICONE_PADRAO = ":material/info:"

ROTULOS_ACAO = {"tentar_novamente": textos.TENTAR_NOVAMENTE}


def estado(vm: EstadoVM, *, key: str, on_acao: Callable[[str], None] | None = None) -> str | None:
    """Desenha o estado num contêiner com borda (`key` = `ag-estado-<key>`); devolve a chave da ação clicada."""
    clicada = None
    with st.container(border=True, key=f"ag-estado-{key}"):
        st.markdown(f"{ICONES.get(vm.tipo, ICONE_PADRAO)} **{vm.titulo}**")
        if vm.texto:
            st.caption(vm.texto)
        for acao in vm.acoes:
            if st.button(ROTULOS_ACAO[acao], key=f"ag-acao-{key}-{acao}", icon=":material/refresh:"):
                clicada = acao
    if clicada is not None and on_acao is not None:
        on_acao(clicada)
    return clicada


def aviso_em_construcao(titulo: str, texto: str, *, key: str) -> None:
    """Placeholder honesto da casca (TUI-02): diz o que ainda não existe, sem simular conteúdo."""
    with st.container(border=True, key=f"ag-construcao-{key}"):
        st.markdown(f":material/construction: **{titulo}**")
        st.caption(texto)
