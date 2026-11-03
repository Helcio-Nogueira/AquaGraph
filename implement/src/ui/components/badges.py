"""TUI-02 (cap. 4 §4.2.3 e §4.4.4; DEC-033, DEC-051): selo de proveniência — contorno com ponto colorido e texto
sempre presente; um selo por bloco de dados, nunca por número.

Versão mínima: `html_selo` (o selo como HTML, para compor blocos próprios como a faixa) e `selo_proveniencia`
(selo + popover "Proveniência" com os detalhes). A TUI-03 completa o módulo (`chip_status`, `chip_neutro`,
`linha_qualidade`, `valor_ausente`). O componente não infere a proveniência: recebe o `SeloVM` pronto.
"""

import html

import streamlit as st

from src.ui.components import textos
from src.ui.components.vm import SeloVM


def html_selo(vm: SeloVM) -> str:
    """O selo como HTML (classes `.ag-selo--<tipo>` de `theme.css`); o texto passa por `html.escape`."""
    return f'<span class="ag-selo ag-selo--{html.escape(vm.tipo)}">{html.escape(vm.texto)}</span>'


def detalhes_proveniencia(vm: SeloVM) -> None:
    """Conteúdo do popover "Proveniência": o selo e os pares (rótulo, valor), IDs técnicos só aqui (cap. 4 §4.2.3)."""
    linhas = "".join(
        f'<p class="ag-overline">{html.escape(rotulo)}</p><p class="ag-sub ag-num">{html.escape(valor)}</p>'
        for rotulo, valor in vm.detalhes)
    st.html(f'<div class="ag-detalhes">{html_selo(vm)}{linhas}</div>')


def selo_proveniencia(vm: SeloVM, *, key: str) -> None:
    """Selo do bloco seguido do popover "Proveniência" (só quando há detalhes)."""
    st.html(html_selo(vm))
    if vm.detalhes:
        with st.popover(textos.PROVENIENCIA, icon=":material/info:", key=key):
            detalhes_proveniencia(vm)


def rodape_fontes(*, key: str) -> None:
    """Rodapé de cada tela: o popover único "Fontes de dados", com o texto exato da DEC-052 (não se repete na barra
    lateral nem no corpo), e o sentinela `.ag-fim-pagina` que a ferramenta de capturas espera (TUI-08)."""
    with st.popover(textos.FONTES_DE_DADOS, icon=":material/database:", key=key):
        st.caption(textos.FONTES_TEXTO)
    st.html('<div class="ag-fim-pagina">fim</div>')
