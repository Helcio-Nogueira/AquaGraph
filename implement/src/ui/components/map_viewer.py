"""DF-03 (cap. 4 §4.4.4, §4.5.1–§4.5.8 e §4.5.10; DEC-029): `mapa_rede` — o mapa esquemático da Net3 em pydeck
`OrthographicView(flip_y=False)`, **sem mapa-base**, sem escala métrica e sem norte, em coordenadas de desenho.

- `deck(vm)` (pura): `MapaVM` → `pydeck.Deck` com as camadas do cap. 4 §4.5.3 (especificação de cada `id` em
  `ESPECIFICACOES`), a vista ortográfica e o tooltip de template único (`{titulo}`, `{linha1}`, `{linha2}`, `{prov}`;
  textos já formatados e escapados na `vm_mapa`). Armadilhas tratadas (cap. 4 §4.5.8): unidades e conjunto de
  caracteres como literais `pydeck.types.String` (A2), contorno do nó em pixels (A3), anéis e destaques só com
  `get_line_color` (A4, nítidos com o esmaecimento nativo da seleção).
- `mapa_rede(vm, key=…, altura=…, on_selecionar=…)`: `st.pydeck_chart` com `selection_mode="single-object"` e o
  callback de seleção; o mapa não lê `.inp`, não importa `wntr`, não converte para lon/lat, não usa mapa-base nem
  calcula cor por regra (tudo chega no view-model).

A mesma `key` e o mesmo `initial_view_state` entre execuções preservam zoom e pan (S-UI-01); a seleção externa troca
a `key` (`sector_sync.selecionar_externamente`) e o deck remonta centralizado no elemento.
"""

from collections.abc import Callable
import json

import pydeck as pdk
from pydeck.types import String
import streamlit as st

from src.ui.components.map_layers import rgba
from src.ui.components.theme import TOKENS
from src.ui.components.vm import MapaVM


ALTURA_PX = 520
"""Cap. 4 §4.5.7: altura do mapa."""
ZOOM_MIN, ZOOM_MAX = 2, 8
LIMITE_JSON_BYTES = 150 * 1024
"""Orçamento por amostra (cap. 4 §4.5.7): JSON do deck ≤ 150 KiB (asserção do `test_ui_map_viewer`)."""

PX = String("pixels")                                     # A2: string crua viraria o acessor "@@=pixels"
FONTE = String("'Source Sans Pro', 'Source Sans 3', sans-serif")
ACENTO = rgba(TOKENS["accent"])
DESTAQUE_SOBREVOO = rgba(TOKENS["accent"], 200)
CONTORNO_NO = rgba(TOKENS["bg.app"])

ESPECIFICACOES = {
    "destaque-lig": dict(tipo="LineLayer", get_source_position="s", get_target_position="t", get_color=ACENTO,
                         get_width=9, width_units=PX, pickable=False),
    "alerta-lig": dict(tipo="LineLayer", get_source_position="s", get_target_position="t", get_color="c",
                       get_width="w", width_units=PX, pickable=False),
    "ligacoes": dict(tipo="LineLayer", get_source_position="s", get_target_position="t", get_color="c",
                     get_width="w", width_units=PX, pickable=True, auto_highlight=True,
                     highlight_color=DESTAQUE_SOBREVOO),
    "sensores": dict(tipo="ScatterplotLayer", get_position="p", get_fill_color="f", get_line_color="c",
                     get_radius="r", radius_units=PX, stroked=True, filled=True, get_line_width="lw",
                     line_width_units=PX, pickable=True, auto_highlight=True, highlight_color=DESTAQUE_SOBREVOO),
    "sensores-glifo": dict(tipo="TextLayer", get_position="p", get_text="texto", get_color="c", get_size=13,
                           font_weight=700, character_set=String("auto"), font_family=FONTE, pickable=False),
    "nos": dict(tipo="ScatterplotLayer", get_position="p", get_fill_color="c", get_radius="r", radius_units=PX,
                stroked=True, get_line_color=CONTORNO_NO, line_width_units=PX, get_line_width="lw", pickable=True,
                auto_highlight=True, highlight_color=DESTAQUE_SOBREVOO),
    "aneis": dict(tipo="ScatterplotLayer", get_position="p", filled=False, stroked=True, get_line_color="c",
                  get_radius="r", radius_units=PX, get_line_width="lw", line_width_units=PX, pickable=False),
    "destaque-no": dict(tipo="ScatterplotLayer", get_position="p", filled=False, stroked=True, get_line_color=ACENTO,
                        get_radius=11, radius_units=PX, get_line_width=3, line_width_units=PX, pickable=False),
    "rotulos": dict(tipo="TextLayer", get_position="p", get_text="texto", get_size=12,
                    get_color=rgba(TOKENS["mapa.rotulo"]), get_pixel_offset=[0, -14], character_set=String("auto"),
                    font_weight=600, font_family=FONTE, pickable=False),
    "rotulos-alerta": dict(tipo="TextLayer", get_position="p", get_text="texto", get_size=12, get_color="c",
                           get_pixel_offset="o", get_text_anchor="a", character_set=String("auto"),
                           font_weight=600, font_family=FONTE, pickable=False),
}
"""`id` da camada (cap. 4 §4.5.3) → tipo deck.gl e acessores (nomes curtos: o JSON do deck vai inteiro ao navegador)."""

LIGACOES_TRACEJADAS = dict(tipo="PathLayer", get_path="path", get_color="c", get_width="w", width_units=PX,
                           get_dash_array="d", dash_justified=True, pickable=True, auto_highlight=True,
                           highlight_color=DESTAQUE_SOBREVOO,
                           extensions=[{"@@type": "PathStyleExtension", "dash": True}])
"""Camada `ligacoes` quando há cadastro desconhecido (tracejado; `PathStyleExtension`, verificado no S-UI-05)."""

TOOLTIP = {
    "html": ("<div style='font-weight:700'>{titulo}</div><div>{linha1}</div>"
             f"<div style='color:{TOKENS['text.secondary']}'>{{linha2}}</div>"
             "<div style='margin-top:6px;font-size:11px;letter-spacing:.06em;text-transform:uppercase;"
             f"color:{TOKENS['text.muted']}'>{{prov}}</div>"),
    "style": {"backgroundColor": TOKENS["surface.2"], "color": TOKENS["text.primary"], "fontSize": "12px",
              "border": f"1px solid {TOKENS['border.strong']}", "borderRadius": "8px", "padding": "8px 10px",
              "maxWidth": "340px"},
}
"""Tooltip (cap. 4 §4.5.5): no máximo 4 linhas — título, valor com instante, alerta e proveniência. Nunca é o único
lugar de uma informação (o painel de detalhes repete tudo)."""


def _camada(id_: str, dados: tuple[dict, ...]) -> pdk.Layer:
    especificacao = dict(ESPECIFICACOES[id_])
    if id_ == "ligacoes" and dados and "path" in dados[0]:
        especificacao = dict(LIGACOES_TRACEJADAS)
    tipo = especificacao.pop("tipo")
    return pdk.Layer(tipo, id=id_, data=list(dados), **especificacao)


def deck(vm: MapaVM) -> pdk.Deck:
    """O deck da Tela 1: `OrthographicView` com Y para cima (`flip_y=False`), sem `mapStyle`/`mapProvider`."""
    return pdk.Deck(
        layers=[_camada(camada.id, camada.dados) for camada in vm.camadas],
        views=[pdk.View(type="OrthographicView", controller=True, flip_y=False)],
        initial_view_state=pdk.ViewState(target=[vm.centro[0], vm.centro[1], 0], zoom=vm.zoom, min_zoom=ZOOM_MIN,
                                         max_zoom=ZOOM_MAX),
        map_provider=None, map_style=None, tooltip=TOOLTIP,
    )


def especificacao_json(vm: MapaVM) -> dict:
    """O JSON do deck como o navegador o recebe (para conferência nos testes)."""
    return json.loads(deck(vm).to_json())


def mapa_rede(vm: MapaVM, *, key: str, altura: int = ALTURA_PX,
              on_selecionar: Callable[[], None] | None = None) -> None:
    """Desenha o mapa (`st.pydeck_chart`, seleção de um objeto). `on_selecionar` é o callback do Streamlit, que lê
    a seleção em `st.session_state[key]` (`sector_sync.ao_clicar_no_mapa`)."""
    st.pydeck_chart(deck(vm), height=altura, key=key, selection_mode="single-object",
                    on_select=on_selecionar if on_selecionar is not None else "ignore", alt=vm.alt)
