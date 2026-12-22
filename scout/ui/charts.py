"""Plotly figures. Every value comes from the database or from the inputs on screen."""

from __future__ import annotations

import textwrap
from typing import Any

import plotly.graph_objects as go
import streamlit as st

from .theme import GRID, INK, MUTED, SERIES

CONFIG = {"displayModeBar": False, "responsive": True}


def _style(fig: go.Figure, height: int, **margins: int) -> go.Figure:
    fig.update_layout(
        height=height,
        margin={"l": 8, "r": 16, "t": 12, "b": 8, **margins},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Inter, system-ui, sans-serif", "size": 12, "color": INK},
        hoverlabel={"bgcolor": "#ffffff", "bordercolor": "#cfd6de", "font": {"color": INK, "size": 12}, "align": "left"},
        legend={"orientation": "h", "y": 1.02, "yanchor": "bottom", "x": 0, "title": None},
        showlegend=False,
    )
    fig.update_xaxes(
        gridcolor=GRID,
        zeroline=False,
        linecolor="#cfd6de",
        tickfont={"color": MUTED},
        title_font={"color": MUTED, "size": 12},
        automargin=True,
    )
    fig.update_yaxes(gridcolor=GRID, zeroline=False, tickfont={"color": MUTED}, title_font={"color": MUTED, "size": 12}, automargin=True)
    return fig


def show(fig: go.Figure, key: str, alt: str) -> None:
    st.plotly_chart(fig, key=key, config=CONFIG, theme=None, width="stretch", alt=alt)


def economics_points(metrics: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """One point per company: the latest period with revenue, materials and marketing all reported."""
    periods: dict[tuple[int, str], dict[str, Any]] = {}
    for m in metrics:
        row = periods.setdefault(
            (m["company_id"], m["period"]),
            {
                "company_id": m["company_id"],
                "name": m["name"],
                "category": m["category"],
                "period": m["period"],
                "url": m["source_url"],
                "publisher": m["publisher"],
                "values": {},
            },
        )
        row["values"][m["metric"]] = m["value_cr"]
    best: dict[int, dict[str, Any]] = {}
    for (cid, _), row in sorted(periods.items(), key=lambda x: x[0][1]):
        v = row["values"]
        if v.get("revenue") and v.get("materials") is not None and v.get("marketing") is not None:
            best[cid] = {
                **row,
                "materials_margin": (1 - v["materials"] / v["revenue"]) * 100,
                "marketing_share": v["marketing"] / v["revenue"] * 100,
                "revenue": v["revenue"],
            }
    return sorted(best.values(), key=lambda p: -p["materials_margin"])


# Hand-tuned label sides, used only where two points sit close together.
def _label_positions(points: list[dict[str, Any]]) -> list[str]:
    placed: list[str] = []
    for i, p in enumerate(points):
        near = [
            q
            for j, q in enumerate(points)
            if j != i and abs(q["materials_margin"] - p["materials_margin"]) < 9 and abs(q["marketing_share"] - p["marketing_share"]) < 5
        ]
        if not near or all(p["marketing_share"] >= q["marketing_share"] for q in near):
            placed.append("top center")
        elif all(p["marketing_share"] <= q["marketing_share"] for q in near):
            placed.append("bottom center")
        else:
            placed.append("middle right" if all(p["materials_margin"] >= q["materials_margin"] for q in near) else "middle left")
    return placed


def economics_map(points: list[dict[str, Any]]) -> go.Figure:
    """Reported materials margin against marketing intensity. Position is the message; colour is not needed."""
    fig = go.Figure()
    top = max([p["marketing_share"] for p in points] + [30]) + 8
    low = min([p["materials_margin"] for p in points] + [0]) - 8
    fig.add_trace(go.Scatter(x=[0, 100], y=[0, 100], mode="lines", line={"color": "#aab4c0", "width": 1, "dash": "dot"}, hoverinfo="skip"))
    fig.add_annotation(
        x=26,
        y=26,
        text="Marketing equals materials margin",
        showarrow=False,
        textangle=0,
        xanchor="right",
        yanchor="bottom",
        xshift=-6,
        font={"size": 11, "color": MUTED},
    )
    fig.add_trace(
        go.Scatter(
            x=[p["materials_margin"] for p in points],
            y=[p["marketing_share"] for p in points],
            mode="markers+text",
            text=[p["name"] for p in points],
            textposition=_label_positions(points),
            textfont={"size": 11.5, "color": INK},
            marker={"size": 11, "color": SERIES[0], "line": {"color": "#ffffff", "width": 2}},
            customdata=[[p["name"], p["period"], p["revenue"], p["publisher"]] for p in points],
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>Materials margin %{x:.0f}%<br>Marketing %{y:.0f}% of "
            "revenue<br>Revenue Rs %{customdata[2]:,.0f} crore<br>Source: %{customdata[3]}<extra></extra>",
        )
    )
    _style(fig, 430)
    fig.update_xaxes(title="Revenue left after materials (%)", range=[low, 100], ticksuffix="%")
    fig.update_yaxes(title="Marketing as a share of revenue (%)", range=[-3, top], ticksuffix="%")
    return fig


def dimension_comparison(companies: list[dict[str, Any]]) -> go.Figure:
    """Grouped bars for up to three companies, in fixed colour order."""
    from ..scoring import DIMENSIONS

    fig = go.Figure()
    names = [v[0] for v in DIMENSIONS.values()]
    for i, c in enumerate(companies[:3]):
        scores = [c["dimensions"][k]["score"] for k in DIMENSIONS]
        fig.add_trace(
            go.Bar(
                y=names,
                x=scores,
                name=c["name"],
                orientation="h",
                marker={"color": SERIES[i], "cornerradius": 2},
                text=[f"{s:g}" for s in scores],
                textposition="outside",
                textfont={"size": 10.5, "color": MUTED},
                cliponaxis=False,
                hovertemplate=f"<b>{textwrap.shorten(c['name'], 40)}</b><br>%{{y}}: %{{x:g}} out of 10<extra></extra>",
            )
        )
    _style(fig, 90 + 105 * 1 + 34 * len(names), t=36)
    fig.update_layout(barmode="group", bargap=0.32, bargroupgap=0.12, showlegend=len(companies) > 1)
    fig.update_xaxes(range=[0, 10.6], dtick=2)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"color": INK})
    return fig


def sensitivity_heatmap(grid: list[list[float | None]], cacs: list[float], orders: list[float], current: tuple[int, int]) -> go.Figure:
    """LTV:CAC by acquisition cost and orders. One hue, light to dark; every cell is labelled."""
    shown = [[min(v, 6) if v is not None else None for v in row] for row in grid]
    fig = go.Figure(
        go.Heatmap(
            z=shown,
            x=[f"{o:g}" for o in orders],
            y=[f"₹{c:,.0f}" for c in cacs],
            zmin=0,
            zmax=6,
            xgap=2,
            ygap=2,
            colorscale=[[0, "#eef3fb"], [0.5, "#8db4ec"], [1, "#1d4fa8"]],
            showscale=False,
            customdata=grid,
            hovertemplate="%{x} orders, CAC %{y}<br>LTV:CAC %{customdata:.1f}×<extra></extra>",
        )
    )
    for r, row in enumerate(grid):
        for c, v in enumerate(row):
            if v is None:
                continue
            here = (r, c) == current
            fig.add_annotation(
                x=c,
                y=r,
                text=f"<b>{v:.1f}×</b>" if here else f"{v:.1f}×",
                showarrow=False,
                font={"size": 12, "color": "#ffffff" if v >= 4 else INK},
            )
            if here:
                fig.add_shape(type="rect", x0=c - 0.5, x1=c + 0.5, y0=r - 0.5, y1=r + 0.5, line={"color": INK, "width": 2})
    _style(fig, 270)
    fig.update_xaxes(title="Orders per customer in the period", showgrid=False, type="category")
    fig.update_yaxes(title="Acquisition cost", showgrid=False, type="category", autorange="reversed")
    return fig


def signals_by_trend(rows: list[dict[str, Any]]) -> go.Figure:
    """Supporting and challenging evidence per trend."""
    rows = [r for r in rows if r["supporting"] or r["challenging"]]
    names = ["<br>".join(textwrap.wrap(r["name"], 34)) for r in rows]
    fig = go.Figure()
    for i, (field, title) in enumerate((("supporting", "Supports"), ("challenging", "Challenges"))):
        fig.add_trace(
            go.Bar(
                y=names,
                x=[r[field] for r in rows],
                name=title,
                orientation="h",
                marker={"color": SERIES[i], "line": {"color": "#ffffff", "width": 2}},
                text=[r[field] or "" for r in rows],
                textposition="inside",
                insidetextanchor="middle",
                textfont={"color": "#ffffff" if i == 0 else INK, "size": 11},
                hovertemplate=f"%{{y}}<br>{title}: %{{x}} item(s)<extra></extra>",
            )
        )
    _style(fig, 70 + 44 * len(rows), t=34)
    fig.update_layout(barmode="stack", bargap=0.45, showlegend=True, legend_traceorder="normal")
    fig.update_xaxes(title="Evidence items in the ledger", dtick=2, tickangle=0)
    fig.update_yaxes(autorange="reversed", showgrid=False, tickfont={"color": INK})
    return fig
