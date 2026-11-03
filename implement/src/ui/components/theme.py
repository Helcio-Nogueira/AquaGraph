"""TUI-02 / DF-02 (cap. 4 §4.2, §4.3 e §4.9; DEC-052): tokens do tema escuro, pares de contraste verificados e injeção
única do CSS próprio.

Fonte única das cores: `TOKENS` (cap. 4 §4.2.1–§4.2.4), espelhado nas variáveis `--ag-*` de `theme.css`
(`VARIAVEIS_CSS`) e nas cores de `implement/.streamlit/config.toml` (`CONFIG_TEMA`). O `test_ui_shell` confere os
três. Só o tema escuro existe no MVP (cap. 4 §4.2.6).

`PARES_CONTRASTE` (DF-02; cap. 4 §4.2 e §4.9): os pares (frente, fundo, mínimo) que a UI usa — texto ≥ 4,5:1, contornos
e marcas ≥ 3:1 (WCAG 2.x, 1.4.3 e 1.4.11). `contraste()` aplica a fórmula da WCAG e o `test_ui_components` recalcula
todos a cada mudança de token.

`aplicar_tema()` chama `st.html(Path(theme.css))` uma vez, em `app.py`: um `Path` `.css` vira `<style>` sem ocupar
espaço (uma *string* com o caminho não seria lida). O CSS não pode conter o sinal de menor, nem em comentário: o
sanitizador do `st.html` descartaria o bloco inteiro (cap. 4 §4.3.3, regra 2).

`idioma_do_documento()` (DF-02, achado B5; WCAG 3.1.1): o Streamlit 1.66.1 serve a página com `<html lang="en">` e
não tem opção para mudar; um `st.html` com um script constante (API pública `unsafe_allow_javascript`, sem dado
nenhum) ajusta `document.documentElement.lang` para `pt-BR`, dentro de um contêiner oculto (`.st-key-ag-idioma`) que
não ocupa espaço. O conteúdo do `st.html` não fica em iframe: o script atua no documento da página.
"""

from pathlib import Path
from types import MappingProxyType

import streamlit as st


ARQUIVO_CSS = Path(__file__).resolve().with_name("theme.css")

IDIOMA = "pt-BR"
SCRIPT_IDIOMA = f'<script>document.documentElement.lang="{IDIOMA}";</script>'
CHAVE_IDIOMA = "ag-idioma"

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
    # severidade — chip: texto e fundo (§4.2.2; `st.badge`, cores do config.toml)
    "chip.critico.texto": "#FCA5A5", "chip.critico.fundo": "#382332",
    "chip.alto.texto": "#FDBA74", "chip.alto.fundo": "#3A2C2A",
    "chip.atencao.texto": "#FDE047", "chip.atencao.fundo": "#373727",
    "chip.normal.texto": "#86EFAC", "chip.normal.fundo": "#133A37",
    "chip.informativo.texto": "#CBD5E1", "chip.informativo.fundo": "#1F2C3F",
    # proveniência e natureza (§4.2.3) e valor desconhecido
    "selo.simulado": "#38BDF8",
    "selo.modelo": "#CBD5E1",
    "selo.sintetico": "#A78BFA",
    "selo.ilustrativo": "#F472B6",
    "selo.estimado": "#2DD4BF",
    "desconhecido": "#94A3B8",
    # qualidade do dado — exceções (§4.2.4)
    "q.desatualizada": "#FDE047",
    "q.invalida": "#FCA5A5",
    "ilustrativo.texto": "#FBCFE8",
    # mapa (§4.2.5; DF-03): escala sequencial (pressão e vazão), fora da escala, rede neutra, cadastro, sensores.
    # Desvio declarado do cap. 4 §4.2.5 (revisão da DF-03): a escala do plano (#3B82F6 #38BDF8 #67E8F9 #A5F3FC
    # #ECFEFF) deixava 20–40 e 40–60 mca — 85 dos 92 nós em todos os cursores — quase iguais em nós de 3 px. Esta
    # gira a matiz (azul → céu → menta → lima → creme) com passos de luminosidade de OKLCH L 0,60/0,70/0,79/0,87/0,95:
    # vizinhas com razão ≥ 1,2:1 entre si (20–40 × 40–60: 1,43:1, eram 1,16:1) e todas ≥ 4,4:1 sobre o fundo do mapa; nenhuma é cor de severidade.
    "mapa.seq.1": "#447BE4", "mapa.seq.2": "#2EABE1", "mapa.seq.3": "#54D5AB", "mapa.seq.4": "#B8E777",
    "mapa.seq.5": "#F7F3AC",
    "mapa.fora": "#F8FAFC",
    "mapa.rede": "#4A6F8F",
    "mapa.no": "#6B8AA8",
    "mapa.cad.completo": "#CBD5E1", "mapa.cad.parcial": "#8797AB", "mapa.cad.estimado": "#2DD4BF",
    "mapa.cad.desconhecido": "#64748B",
    "mapa.sensor.sem": "#94A3B8", "mapa.sensor.x": "#FCA5A5", "mapa.sensor.desativado": "#64748B",
    "mapa.rotulo": "#CBD5E1",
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
    "--ag-q-desat": "q.desatualizada", "--ag-q-inv": "q.invalida", "--ag-ilus-texto": "ilustrativo.texto",
    "--ag-chip-critico": "chip.critico.texto", "--ag-chip-alto": "chip.alto.texto",
    "--ag-chip-atencao": "chip.atencao.texto", "--ag-chip-normal": "chip.normal.texto",
    "--ag-chip-info": "chip.informativo.texto",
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
    "theme.redTextColor": "chip.critico.texto", "theme.redBackgroundColor": "chip.critico.fundo",
    "theme.redColor": "sev.critico",
    "theme.orangeTextColor": "chip.alto.texto", "theme.orangeBackgroundColor": "chip.alto.fundo",
    "theme.orangeColor": "sev.alto",
    "theme.yellowTextColor": "chip.atencao.texto", "theme.yellowBackgroundColor": "chip.atencao.fundo",
    "theme.yellowColor": "sev.atencao",
    "theme.greenTextColor": "chip.normal.texto", "theme.greenBackgroundColor": "chip.normal.fundo",
    "theme.greenColor": "sev.normal",
    "theme.grayTextColor": "chip.informativo.texto", "theme.grayBackgroundColor": "chip.informativo.fundo",
    "theme.grayColor": "sev.informativo",
})
"""Chave do `config.toml` → token (as cores do `st.badge` são as dos chips de severidade)."""

TEXTO, GRAFICO = 4.5, 3.0
"""Mínimos da WCAG 2.x AA: texto normal (1.4.3) e contornos, marcas e componentes de interface (1.4.11)."""

_SUPERFICIES_TEXTO = ("bg.app", "surface.1", "surface.2")
PARES_CONTRASTE: tuple[tuple[str, str, float], ...] = (
    # texto sobre as superfícies (§4.2.1)
    *((frente, fundo, TEXTO) for frente in ("text.primary", "text.secondary", "text.muted", "link")
      for fundo in _SUPERFICIES_TEXTO),
    ("text.primary", "bg.sidebar", TEXTO), ("text.secondary", "bg.sidebar", TEXTO),
    ("accent", "bg.app", TEXTO), ("accent", "surface.map", TEXTO), ("accent", "surface.1", TEXTO),
    ("on.accent", "accent", TEXTO),
    # contorno de campos e cartões (WCAG 1.4.11)
    ("border.strong", "bg.app", GRAFICO), ("border.strong", "surface.1", GRAFICO),
    # chips de severidade: texto sobre o próprio fundo (§4.2.2)
    *((f"chip.{nivel}.texto", f"chip.{nivel}.fundo", TEXTO)
      for nivel in ("critico", "alto", "atencao", "normal", "informativo")),
    # marcas sólidas de severidade no mapa e bordas esquerdas de cartão
    *((f"sev.{nivel}", fundo, GRAFICO) for nivel in ("critico", "alto", "atencao", "normal", "informativo")
      for fundo in ("surface.map", "surface.1")),
    # rótulos de severidade em texto (banner) sobre o cartão
    *((f"chip.{nivel}.texto", "surface.1", TEXTO) for nivel in ("critico", "alto", "atencao", "normal", "informativo")),
    # selos de proveniência (texto e contorno) nas superfícies em que aparecem (§4.2.3)
    *((f"selo.{tipo}", fundo, TEXTO) for tipo in ("simulado", "modelo", "sintetico", "ilustrativo", "estimado")
      for fundo in ("surface.1", "surface.2", "bg.app")),
    # qualidade do dado: chips fantasma e valor desconhecido (§4.2.4)
    ("q.desatualizada", "surface.1", TEXTO), ("q.invalida", "surface.1", TEXTO),
    ("desconhecido", "surface.1", TEXTO), ("desconhecido", "bg.app", TEXTO),
    ("ilustrativo.texto", "surface.1", TEXTO),
    # faixa de reprodução: trilha liberada sobre a parte ainda não liberada (borda inferior); marcador de falha
    ("accent", "border", GRAFICO),
    # mapa (§4.2.5; DF-03): marcas sobre o fundo do mapa (≥ 3:1) e rótulos (texto) — escala, rede, cadastro, sensores
    *((f"mapa.seq.{classe}", "surface.map", GRAFICO) for classe in range(1, 6)),
    *((token, "surface.map", GRAFICO) for token in (
        "mapa.fora", "mapa.rede", "mapa.no", "mapa.cad.completo", "mapa.cad.parcial", "mapa.cad.estimado",
        "mapa.cad.desconhecido", "mapa.sensor.sem", "mapa.sensor.x", "mapa.sensor.desativado", "accent")),
    ("mapa.rotulo", "surface.map", TEXTO),
    *((f"chip.{nivel}.texto", "surface.map", TEXTO) for nivel in ("critico", "alto", "atencao")),
)
"""(frente, fundo, mínimo) — todos verificados pelo `test_ui_components` com `contraste()`."""


def _luminancia(hexadecimal: str) -> float:
    texto = hexadecimal.lstrip("#")
    if len(texto) != 6:
        raise ValueError(f"cor deve ser #RRGGBB: {hexadecimal!r}")
    canais = []
    for i in (0, 2, 4):
        canal = int(texto[i:i + 2], 16) / 255
        canais.append(canal / 12.92 if canal <= 0.04045 else ((canal + 0.055) / 1.055) ** 2.4)
    vermelho, verde, azul = canais
    return 0.2126 * vermelho + 0.7152 * verde + 0.0722 * azul


def contraste(frente: str, fundo: str) -> float:
    """Razão de contraste WCAG 2.x entre duas cores `#RRGGBB` (1 a 21)."""
    clara, escura = sorted((_luminancia(frente), _luminancia(fundo)), reverse=True)
    return (clara + 0.05) / (escura + 0.05)


def aplicar_tema() -> None:
    """Injeta `theme.css` uma vez por execução da página (chamada única, em `app.py`)."""
    st.html(ARQUIVO_CSS)


def idioma_do_documento() -> None:
    """Marca o documento como pt-BR (achado B5): script constante num contêiner oculto, sem ocupar espaço."""
    with st.container(key=CHAVE_IDIOMA):
        st.html(SCRIPT_IDIOMA, unsafe_allow_javascript=True)
