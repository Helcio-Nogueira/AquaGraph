"""TUI-02 (cap. 4 §4.2 e §4.3; DEC-052): tokens do tema escuro e injeção única do CSS próprio.

Fonte única das cores: `TOKENS` (cap. 4 §4.2.1–§4.2.3), espelhado nas variáveis `--ag-*` de `theme.css`
(`VARIAVEIS_CSS`) e nas cores de `implement/.streamlit/config.toml` (`CONFIG_TEMA`). O `test_ui_shell` confere os
três. Só o tema escuro existe no MVP (cap. 4 §4.2.6).

`aplicar_tema()` chama `st.html(Path(theme.css))` uma vez, em `app.py`: um `Path` `.css` vira `<style>` sem ocupar
espaço (uma *string* com o caminho não seria lida). O CSS não pode conter o sinal de menor, nem em comentário: o
sanitizador do `st.html` descartaria o bloco inteiro (cap. 4 §4.3.3, regra 2).
"""

from pathlib import Path
from types import MappingProxyType

import streamlit as st


ARQUIVO_CSS = Path(__file__).resolve().with_name("theme.css")

TOKENS = MappingProxyType({
    # superfícies, texto e interação (§4.2.1)
    "bg.app": "#0B1424",
    "bg.sidebar": "#08101D",
    "surface.1": "#101C2E",
    "surface.2": "#152438",
    "surface.map": "#0D1828",
    "border": "#1F3045",
    "border.strong": "#4A6A8A",
    "text.primary": "#E6EDF5",
    "text.secondary": "#A5B4C6",
    "text.muted": "#8797AB",
    "accent": "#22D3EE",
    "on.accent": "#04212B",
    "link": "#7DD3FC",
    # severidade — cor sólida (§4.2.2)
    "sev.critico": "#EF4444",
    "sev.alto": "#F97316",
    "sev.atencao": "#EAB308",
    "sev.normal": "#22C55E",
    "sev.informativo": "#64748B",
    # proveniência e natureza (§4.2.3) e valor desconhecido
    "selo.simulado": "#38BDF8",
    "selo.modelo": "#CBD5E1",
    "selo.sintetico": "#A78BFA",
    "selo.ilustrativo": "#F472B6",
    "selo.estimado": "#2DD4BF",
    "desconhecido": "#94A3B8",
})

VARIAVEIS_CSS = MappingProxyType({
    "--ag-bg": "bg.app", "--ag-s1": "surface.1", "--ag-s2": "surface.2", "--ag-mapa": "surface.map",
    "--ag-borda": "border", "--ag-borda-forte": "border.strong",
    "--ag-t1": "text.primary", "--ag-t2": "text.secondary", "--ag-t3": "text.muted",
    "--ag-acento": "accent", "--ag-sobre-acento": "on.accent",
    "--ag-critico": "sev.critico", "--ag-alto": "sev.alto", "--ag-atencao": "sev.atencao",
    "--ag-normal": "sev.normal", "--ag-info": "sev.informativo",
    "--ag-sim": "selo.simulado", "--ag-mod": "selo.modelo", "--ag-sint": "selo.sintetico",
    "--ag-ilus": "selo.ilustrativo", "--ag-est": "selo.estimado", "--ag-desc": "desconhecido",
})
"""Variável de `:root` em `theme.css` → token."""

CONFIG_TEMA = MappingProxyType({
    "theme.primaryColor": "accent",
    "theme.backgroundColor": "bg.app",
    "theme.secondaryBackgroundColor": "surface.1",
    "theme.textColor": "text.primary",
    "theme.linkColor": "link",
    "theme.borderColor": "border.strong",
    "theme.dataframeBorderColor": "border",
    "theme.dataframeHeaderBackgroundColor": "surface.2",
    "theme.sidebar.backgroundColor": "bg.sidebar",
    "theme.sidebar.secondaryBackgroundColor": "surface.1",
})
"""Chave do `config.toml` → token."""


def aplicar_tema() -> None:
    """Injeta `theme.css` uma vez por execução da página (chamada única, em `app.py`)."""
    st.html(ARQUIVO_CSS)
