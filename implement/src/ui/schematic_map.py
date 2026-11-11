"""Representação visual de polilinhas Net3, sem georreferenciamento ou hidráulica."""
import math

import plotly.graph_objects as go

from src.ui import theme
from src.ui.theme import CANDIDATE, PIPE, PIPE_BASE, SELECTED

PRIORITY_COLORS = theme.F07  # tokens do tema: nenhuma categoria F07 usa o dourado de seleção

NODE_STYLE = {
    "Junction": ("Junções", "circle", 5, theme.NODES["Junction"]),
    "Tank": ("Tanques", "square", 12, theme.NODES["Tank"]),
    "Reservoir": ("Reservatórios", "triangle-up", 13, theme.NODES["Reservoir"]),
}


def _pipe_points(coordinates: list, step: float) -> list:
    # Pontos de seleção também no interior: o operador clica na linha,
    # não precisa encontrar um nó. Interpolação apenas visual, no traçado.
    points = []
    for start, end in zip(coordinates, coordinates[1:]):
        count = max(1, min(256, math.ceil(math.dist(start, end) / step)))
        points.extend([[start[axis] + (end[axis] - start[axis]) * n / count for axis in (0, 1)] for n in range(count)])
    points.append(coordinates[-1])
    return points


def _layout(figure: go.Figure, height: int = 570) -> go.Figure:
    return theme.chart_layout(
        figure, height, axes=False, margin={"l": 12, "r": 12, "t": 12, "b": 12},
        xaxis={"visible": False}, yaxis={"visible": False, "scaleanchor": "x", "scaleratio": 1},
        dragmode="pan", clickmode="event+select", uirevision="net3-schematic",
        legend={"x": 0.01, "y": 0.01, "yanchor": "bottom", "bgcolor": "rgba(11,32,48,0.85)",
                "bordercolor": theme.TOKENS["border-subtle"], "borderwidth": 1},
    )


def _step(layout: dict) -> float | None:
    coordinates = [p for item in layout.values() for p in item["coordinates"]]
    if not coordinates:
        return None
    extent = max(max(p[i] for p in coordinates) - min(p[i] for p in coordinates) for i in (0, 1))
    return max(extent / 220, 1e-9)


def _node_traces(figure: go.Figure, nodes: dict, attention_node: str | None) -> None:
    for node_type, (label, symbol, size, color) in NODE_STYLE.items():
        members = sorted(ident for ident, item in nodes.items() if item["node_type"] == node_type)
        if not members:
            continue
        # hoverinfo="skip": o clique perto de um nó continua selecionando a tubulação.
        figure.add_trace(go.Scatter(
            x=[nodes[i]["coordinates"][0] for i in members], y=[nodes[i]["coordinates"][1] for i in members],
            mode="markers", name=label, text=members, marker={"symbol": symbol, "size": size, "color": color},
            line={"color": "rgba(0,0,0,0)", "width": 0}, hoverinfo="skip", showlegend=True,
            unselected={"marker": {"opacity": 1}},
        ))
    if attention_node in nodes:
        point = nodes[attention_node]["coordinates"]
        figure.add_trace(go.Scatter(
            x=[point[0]], y=[point[1]], mode="markers", name="Ponto de atenção", text=[attention_node],
            # Mesma cor da área de busca (trechos candidatos e banner F04): um conceito, uma cor.
            marker={"size": 20, "color": theme.SEARCH_RING, "line": {"color": CANDIDATE, "width": 2}},
            line={"color": "rgba(0,0,0,0)", "width": 0}, hoverinfo="skip", showlegend=True,
            unselected={"marker": {"opacity": 1}},
        ))


def map_figure(layout: dict, selected_pipe: str | None, *, nodes: dict | None = None,
               candidates: tuple | list = (), attention_node: str | None = None,
               priority: dict | None = None, height: int = 570) -> go.Figure:
    """priority: {trecho: (categoria, incerteza_elevada)} colore a camada F07 (tracejado = incerteza elevada)."""
    figure = go.Figure()
    step = _step(layout)
    if step is None:
        return figure
    candidates = set(candidates)
    if priority is not None:
        # Camada F07 ligada: a cor F07 cobre o laranja dos candidatos; um halo laranja largo por baixo
        # mantém a área de busca visível. Desenhado antes (fica sob as linhas) e sem hover/clique.
        for ident in sorted(candidates - {selected_pipe}):
            if ident in layout:
                coordinates = layout[ident]["coordinates"]
                figure.add_trace(go.Scatter(
                    x=[p[0] for p in coordinates], y=[p[1] for p in coordinates], mode="lines",
                    name="Área de busca · " + ident, line={"color": theme.SEARCH_HALO, "width": 9},
                    hoverinfo="skip", showlegend=False))
    for ident, item in sorted(layout.items()):
        points = _pipe_points(item["coordinates"], step)
        dash = "solid"
        if ident == selected_pipe:
            color, width = SELECTED, 6
        elif priority is not None and ident in priority:
            category, elevated = priority[ident]
            color, width, dash = PRIORITY_COLORS[category], 3, "dot" if elevated else "solid"
        elif ident in candidates:
            color, width = CANDIDATE, 4
        else:
            color, width = PIPE, 2
        figure.add_trace(go.Scatter(
            x=[p[0] for p in points], y=[p[1] for p in points], mode="lines+markers",
            name=ident, customdata=[ident] * len(points),
            line={"color": color, "width": width, "dash": dash},
            marker={"size": 10, "color": "rgba(39,199,232,0.01)"},
            selected={"marker": {"opacity": 0.01}}, unselected={"marker": {"opacity": 0.01}},
            hovertemplate="Tubulação %{customdata}<extra></extra>", showlegend=False,
        ))
    if nodes:
        _node_traces(figure, nodes, attention_node)
    return _layout(figure, height)


def legend_items(priority: bool, search: bool) -> list[tuple[str, str, str]]:
    """Legenda do modo ativo do mapa (as mesmas cores do desenho); tipos de nó ficam na legenda do gráfico."""
    items = [(SELECTED, "Trecho selecionado", "line")]
    if priority:
        items += [(PRIORITY_COLORS[key], "F07 " + label.lower(), "line") for key, label in theme.F07_LABEL.items()]
        items.append(("", "Tracejado: incerteza cadastral elevada", "dash"))
        if search:
            items.append((theme.SEARCH_HALO, "Halo laranja: área de busca (trechos candidatos e anel no nó)", "halo"))
    else:
        items.append((PIPE, "Demais tubulações", "line"))
        if search:
            items.append((CANDIDATE, "Área de busca: trechos candidatos e anel no nó", "line"))
    return items


SENSOR_CLASSES = [  # (chave, legenda, cor) — classe vem do serviço (sem_ganho/prioridade), não é recalculada aqui
    ("alta", "Ganho alto (prioridade alta)", theme.SENSOR_GAIN["alta"]),
    ("media", "Ganho médio (prioridade média)", theme.SENSOR_GAIN["media"]),
    ("baixa", "Ganho baixo (marginal)", theme.SENSOR_GAIN["baixa"]),
    ("sem_ganho", "Sem ganho (abaixo do limiar) · vazado", theme.SENSOR_GAIN["sem_ganho"]),
]
SUGGESTION_COLOR = theme.SUGGESTION
# Rótulos S1–S5 alternam de lado para não se sobrepor quando os pontos ficam próximos.
SUGGESTION_TEXT_POSITIONS = ["top center", "bottom center", "middle right", "middle left", "top right"]


def _midpoint(coordinates: list) -> list:
    """Ponto a meia extensão da polilinha de desenho (posição visual do sensor de vazão)."""
    segments = list(zip(coordinates, coordinates[1:]))
    remaining = sum(math.dist(a, b) for a, b in segments) / 2
    for start, end in segments:
        length = math.dist(start, end)
        if length and remaining <= length:
            return [start[axis] + (end[axis] - start[axis]) * remaining / length for axis in (0, 1)]
        remaining -= length
    return list(coordinates[-1])


def sensor_map_figure(layout: dict, nodes: dict, sensors: list[dict], suggestions: list[dict],
                      event_pipes: list | tuple = ()) -> go.Figure:
    """Tela 2 / F06: sensores virtuais coloridos pela classe de ganho e sugestões S1–S5 destacadas.

    sensors/suggestions: dicts com grandeza ("pressão" | "vazão"), elemento_id, classe e hover já
    formatado (ganho e |Δ| calculados no serviço). Hit-points das tubulações ("trecho:<id>") e
    junções ("no:<id>") permitem acrescentar sensores por clique; posições de desenho, sem CRS.
    """
    figure = go.Figure()
    step = _step(layout)
    if step is None:
        return figure
    events = set(event_pipes)
    flow_class = {item["elemento_id"]: item["classe"] for item in sensors if item["grandeza"] == "vazão"}
    colors = {key: color for key, _, color in SENSOR_CLASSES}
    for ident, item in sorted(layout.items()):
        points = _pipe_points(item["coordinates"], step)
        if ident in events:
            color, width = SELECTED, 5
        elif ident in flow_class:
            color, width = colors[flow_class[ident]], 4
        else:
            color, width = PIPE_BASE, 1.5
        figure.add_trace(go.Scatter(
            x=[p[0] for p in points], y=[p[1] for p in points], mode="lines+markers", name=ident,
            customdata=["trecho:" + ident] * len(points), line={"color": color, "width": width},
            marker={"size": 9, "color": "rgba(39,199,232,0.01)"},
            selected={"marker": {"opacity": 0.01}}, unselected={"marker": {"opacity": 0.01}},
            hovertemplate="Trecho " + ident + " · clique: sensor de vazão<extra></extra>", showlegend=False,
        ))
    for node_type, (label, symbol, size, color) in NODE_STYLE.items():
        members = sorted(ident for ident, item in nodes.items() if item["node_type"] == node_type)
        if not members:
            continue
        clickable = node_type == "Junction"
        figure.add_trace(go.Scatter(
            x=[nodes[i]["coordinates"][0] for i in members], y=[nodes[i]["coordinates"][1] for i in members],
            mode="markers", name=label, text=members, marker={"symbol": symbol, "size": size, "color": color},
            customdata=["no:" + i for i in members] if clickable else None,
            hovertemplate="Nó %{text} · clique: sensor de pressão<extra></extra>" if clickable else None,
            hoverinfo=None if clickable else "skip", showlegend=True,
            selected={"marker": {"opacity": 1}}, unselected={"marker": {"opacity": 1}},
        ))

    def position(item: dict):
        if item["grandeza"] == "pressão":
            node = nodes.get(item["elemento_id"])
            return node["coordinates"] if node else None
        pipe = layout.get(item["elemento_id"])
        return _midpoint(pipe["coordinates"]) if pipe else None

    for key, label, color in SENSOR_CLASSES:
        members = [(item, position(item)) for item in sensors if item["classe"] == key]
        members = [(item, point) for item, point in members if point is not None]
        if not members:
            continue
        # Sem ganho: símbolo vazado (pista de forma, além da cor); demais classes cheias com contorno escuro.
        hollow = key == "sem_ganho"
        suffix = "-open" if hollow else ""
        figure.add_trace(go.Scatter(
            x=[p[0] for _, p in members], y=[p[1] for _, p in members], mode="markers", name=label,
            customdata=[("no:" if i["grandeza"] == "pressão" else "trecho:") + i["elemento_id"] for i, _ in members],
            text=[i["hover"] for i, _ in members], hovertemplate="%{text}<extra></extra>",
            marker={"symbol": [("circle" if i["grandeza"] == "pressão" else "diamond") + suffix for i, _ in members],
                    "size": 15, "color": color,
                    "line": {"color": color, "width": 2} if hollow else {"color": theme.MAP_BACKGROUND, "width": 1.5}},
            selected={"marker": {"opacity": 1}}, unselected={"marker": {"opacity": 1}},
        ))
    marked = [(item, position(item)) for item in suggestions]
    marked = [(item, point) for item, point in marked if point is not None]
    if marked:
        figure.add_trace(go.Scatter(
            x=[p[0] for _, p in marked], y=[p[1] for _, p in marked], mode="markers+text",
            name="Sugestões S1–S5 (ponto a ponto)", text=[f"S{i['posicao']}" for i, _ in marked],
            textposition=[SUGGESTION_TEXT_POSITIONS[n % len(SUGGESTION_TEXT_POSITIONS)] for n in range(len(marked))],
            textfont={"color": SUGGESTION_COLOR, "size": 12},
            customdata=[("no:" if i["grandeza"] == "pressão" else "trecho:") + i["elemento_id"] for i, _ in marked],
            hovertext=[i["hover"] for i, _ in marked], hovertemplate="%{hovertext}<extra></extra>",
            marker={"symbol": "circle-open", "size": 26, "color": SUGGESTION_COLOR, "line": {"width": 2.5}},
            selected={"marker": {"opacity": 1}}, unselected={"marker": {"opacity": 1}},
        ))
    return _layout(figure, height=540)


DELTA_SCALE = [[0, theme.DELTA_P["negative"]], [0.5, theme.DELTA_P["zero"]], [1, theme.DELTA_P["positive"]]]


def delta_scale_bound(delta_by_node: dict, nodes: dict) -> float | None:
    """Limite simétrico da escala de cor (maior |ΔP| desenhado, mínimo 0,1 mca): escala visual relativa ao instante."""
    values = [abs(value) for ident, value in delta_by_node.items() if ident in nodes]
    return max(max(values), 0.1) if values else None


def delta_map_figure(layout: dict, nodes: dict, delta_by_node: dict, selected_pipe: str | None,
                     bound: float | None = None) -> go.Figure:
    """Tela 2: traçado neutro e nós coloridos por ΔP (mca); valores calculados fora da UI.

    Escala divergente vermelho (queda) → cinza (≈ 0) → azul (elevação), sem âmbar nem verde:
    não colide com o dourado do trecho selecionado nem com o verde/vermelho dos níveis.
    """
    figure = go.Figure()
    step = _step(layout)
    if step is None:
        return figure
    for ident, item in sorted(layout.items()):
        selected = ident == selected_pipe
        figure.add_trace(go.Scatter(
            x=[p[0] for p in item["coordinates"]], y=[p[1] for p in item["coordinates"]], mode="lines", name=ident,
            line={"color": SELECTED if selected else PIPE_BASE, "width": 5 if selected else 1.5},
            hovertemplate="Tubulação " + ident + "<extra></extra>", showlegend=False,
        ))
    members = sorted(ident for ident in delta_by_node if ident in nodes)
    if members:
        values = [delta_by_node[ident] for ident in members]
        # O chamador pode passar o limite que já calculou para a legenda da seção.
        bound = bound if bound is not None else delta_scale_bound(delta_by_node, nodes)
        figure.add_trace(go.Scatter(
            x=[nodes[i]["coordinates"][0] for i in members], y=[nodes[i]["coordinates"][1] for i in members],
            mode="markers", name="ΔP por nó", text=members, customdata=values,
            marker={"size": [8 + min(abs(v) / bound, 1) * 12 for v in values], "color": values,
                    "colorscale": DELTA_SCALE, "cmin": -bound, "cmax": bound,
                    "line": {"color": theme.MAP_BACKGROUND, "width": 1},
                    "colorbar": {"title": {"text": "ΔP (mca)", "font": {"color": theme.TOKENS["text-soft"], "size": 12}},
                                 "tickfont": {"color": theme.TOKENS["text-soft"], "size": theme.MIN_FONT_PX},
                                 "thickness": 12, "len": 0.75}},
            hovertemplate="Nó %{text}<br>ΔP %{customdata:+.2f} mca<extra></extra>", showlegend=False,
        ))
    return _layout(figure, height=520)


def siting_map_figure(layout: dict, nodes: dict, points: list[dict], hypothesis_pipes: list | tuple = ()) -> go.Figure:
    """Seção "Onde instalar sensores": melhores pontos (lilás, numerados) e trechos das hipóteses (dourado).

    points: dicts com grandeza ("pressão" | "vazão"), elemento_id, posicao e hover já formatado (cobertura
    calculada no serviço). Posições de desenho, sem CRS; sem clique (só leitura).
    """
    figure = go.Figure()
    step = _step(layout)
    if step is None:
        return figure
    events = set(hypothesis_pipes)
    for ident, item in sorted(layout.items()):
        event = ident in events
        figure.add_trace(go.Scatter(
            x=[p[0] for p in item["coordinates"]], y=[p[1] for p in item["coordinates"]], mode="lines", name=ident,
            line={"color": SELECTED if event else PIPE_BASE, "width": 4 if event else 1.5},
            hovertemplate=("Trecho " + ident + (" · vazamento hipotético" if event else "") + "<extra></extra>"),
            showlegend=False))
    for node_type, (label, symbol, size, color) in NODE_STYLE.items():
        members = sorted(ident for ident, item in nodes.items() if item["node_type"] == node_type)
        if members:
            figure.add_trace(go.Scatter(
                x=[nodes[i]["coordinates"][0] for i in members], y=[nodes[i]["coordinates"][1] for i in members],
                mode="markers", name=label, marker={"symbol": symbol, "size": size, "color": color},
                hoverinfo="skip", showlegend=True))
    if events & set(layout):
        figure.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="Trechos das hipóteses de vazamento",
                                    line={"color": SELECTED, "width": 4}, hoverinfo="skip"))

    def position(item: dict):
        if item["grandeza"] == "pressão":
            node = nodes.get(item["elemento_id"])
            return node["coordinates"] if node else None
        pipe = layout.get(item["elemento_id"])
        return _midpoint(pipe["coordinates"]) if pipe else None

    marked = [(item, position(item)) for item in points]
    marked = [(item, point) for item, point in marked if point is not None]
    if marked:
        figure.add_trace(go.Scatter(
            x=[p[0] for _, p in marked], y=[p[1] for _, p in marked], mode="markers+text",
            name="Melhores pontos (● pressão · ◆ vazão)", text=[str(i["posicao"]) for i, _ in marked],
            textposition=[SUGGESTION_TEXT_POSITIONS[n % len(SUGGESTION_TEXT_POSITIONS)] for n in range(len(marked))],
            textfont={"color": SUGGESTION_COLOR, "size": 12}, hovertext=[i["hover"] for i, _ in marked],
            hovertemplate="%{hovertext}<extra></extra>",
            marker={"symbol": ["circle" if i["grandeza"] == "pressão" else "diamond" for i, _ in marked], "size": 14,
                    "color": SUGGESTION_COLOR, "line": {"color": theme.MAP_BACKGROUND, "width": 1.5}}))
    return _layout(figure, height=520)


def dispatch_legend(search: bool, categories: list[str], elevated: bool) -> list[tuple[str, str, str]]:
    """Legenda do mapa da seção "Envio de equipes" (as mesmas cores do desenho)."""
    items = [(CANDIDATE, "Agora: área de busca (trechos e anel no nó)", "line")] if search else []
    items += [(PRIORITY_COLORS[key], "Planejado F07 " + theme.F07_LABEL[key].lower(), "line")
              for key in theme.F07_LABEL if key in categories]
    if elevated:
        items.append(("", "Tracejado: incerteza cadastral elevada", "dash"))
    return items
