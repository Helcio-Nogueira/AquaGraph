"""Representação visual de polilinhas Net3, sem georreferenciamento ou hidráulica."""
import math

import plotly.graph_objects as go

from src.ui.theme import ALERT, CANDIDATE, MAP_BACKGROUND, PIPE, SELECTED

NODE_STYLE = {
    "Junction": ("Junções", "circle", 5, "rgba(127,212,255,0.55)"),
    "Tank": ("Tanques", "square", 12, "#7fd4ff"),
    "Reservoir": ("Reservatórios", "triangle-up", 13, "#9ad17c"),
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
    figure.update_layout(
        height=height, margin={"l": 12, "r": 12, "t": 12, "b": 12},
        paper_bgcolor=MAP_BACKGROUND, plot_bgcolor=MAP_BACKGROUND,
        xaxis={"visible": False}, yaxis={"visible": False, "scaleanchor": "x", "scaleratio": 1},
        dragmode="pan", clickmode="event+select", uirevision="net3-schematic",
        legend={"x": 0.01, "y": 0.01, "yanchor": "bottom", "bgcolor": "rgba(11,32,48,0.85)", "bordercolor": "#15344a", "borderwidth": 1,
                "font": {"color": "#cfe6f3", "size": 11}},
        hoverlabel={"bgcolor": "#0b2030", "bordercolor": "#27c7e8", "font": {"color": "#e9f3fa"}},
    )
    return figure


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
            marker={"size": 20, "color": "rgba(255,90,95,0.25)", "line": {"color": ALERT, "width": 2}},
            line={"color": "rgba(0,0,0,0)", "width": 0}, hoverinfo="skip", showlegend=True,
            unselected={"marker": {"opacity": 1}},
        ))


def map_figure(layout: dict, selected_pipe: str | None, *, nodes: dict | None = None,
               candidates: tuple | list = (), attention_node: str | None = None) -> go.Figure:
    figure = go.Figure()
    step = _step(layout)
    if step is None:
        return figure
    candidates = set(candidates)
    for ident, item in sorted(layout.items()):
        points = _pipe_points(item["coordinates"], step)
        if ident == selected_pipe:
            color, width = SELECTED, 6
        elif ident in candidates:
            color, width = CANDIDATE, 4
        else:
            color, width = PIPE, 2
        figure.add_trace(go.Scatter(
            x=[p[0] for p in points], y=[p[1] for p in points], mode="lines+markers",
            name=ident, customdata=[ident] * len(points),
            line={"color": color, "width": width},
            marker={"size": 10, "color": "rgba(39,199,232,0.01)"},
            selected={"marker": {"opacity": 0.01}}, unselected={"marker": {"opacity": 0.01}},
            hovertemplate="Tubulação %{customdata}<extra></extra>", showlegend=False,
        ))
    if nodes:
        _node_traces(figure, nodes, attention_node)
    return _layout(figure)
