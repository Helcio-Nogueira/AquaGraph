"""Representação visual de polilinhas Net3, sem georreferenciamento ou hidráulica."""
import math

import plotly.graph_objects as go


def map_figure(layout: dict, selected_pipe: str | None) -> go.Figure:
    coordinates = [p for item in layout.values() for p in item["coordinates"]]
    figure = go.Figure()
    if not coordinates:
        return figure
    extent = max(max(p[i] for p in coordinates) - min(p[i] for p in coordinates) for i in (0, 1))
    step = max(extent / 220, 1e-9)
    for ident, item in sorted(layout.items()):
        # Pontos de seleção também no interior: o operador clica na linha,
        # não precisa encontrar um nó. Interpolação apenas visual, no traçado.
        points = []
        for start, end in zip(item["coordinates"], item["coordinates"][1:]):
            count = max(1, min(256, math.ceil(math.dist(start, end) / step)))
            points.extend([[start[axis] + (end[axis] - start[axis]) * n / count for axis in (0, 1)] for n in range(count)])
        points.append(item["coordinates"][-1])
        figure.add_trace(go.Scatter(
            x=[p[0] for p in points], y=[p[1] for p in points], mode="lines+markers",
            name=ident, customdata=[ident] * len(points),
            line={"color": "#f5b83d" if ident == selected_pipe else "#27c7e8", "width": 6 if ident == selected_pipe else 2},
            marker={"size": 10, "color": "rgba(39,199,232,0.01)"},
            selected={"marker": {"opacity": 0.01}}, unselected={"marker": {"opacity": 0.01}},
            hovertemplate="Tubulação %{customdata}<extra></extra>", showlegend=False,
        ))
    figure.update_layout(
        height=570, margin={"l": 12, "r": 12, "t": 12, "b": 12},
        paper_bgcolor="#071b2c", plot_bgcolor="#071b2c",
        xaxis={"visible": False}, yaxis={"visible": False, "scaleanchor": "x", "scaleratio": 1},
        dragmode="pan", clickmode="event+select", uirevision="net3-schematic",
    )
    return figure
