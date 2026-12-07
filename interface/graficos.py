"""Gráficos Plotly do painel."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from suspensao import SimulationResult
from suspensao.estudos import DAMPING_LEVELS, SCORE_COLUMN, SPRING_LEVELS

CYAN, ORANGE, BLUE, AMBER = "#38d5e8", "#ff9855", "#5b91ff", "#ffb84d"
MM_PER_M = 1000


def _style(fig: go.Figure, title: str, height: int) -> go.Figure:
    fig.update_layout(
        template="plotly_dark",
        height=height,
        title=dict(text=title, font=dict(size=15), y=0.97, yanchor="top"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8,17,27,0.55)",
        font=dict(family="Manrope, sans-serif", color="#dce8f2", size=12),
        margin=dict(l=50, r=20, t=80, b=45),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0),
        separators=",.",
    )
    fig.update_xaxes(gridcolor="#203346", zerolinecolor="#35506a", linecolor="#30485e")
    fig.update_yaxes(gridcolor="#203346", zerolinecolor="#35506a", linecolor="#30485e")
    return fig


def time_response(result: SimulationResult) -> go.Figure:
    fig = go.Figure()
    for name, series, line in (
        ("Pista", result.road_displacement_m, dict(color=AMBER, width=2, dash="dot")),
        ("Roda", result.wheel_displacement_m, dict(color=ORANGE, width=2.5)),
        ("Carroceria", result.body_displacement_m, dict(color=CYAN, width=2.5)),
    ):
        fig.add_scatter(x=result.time_s, y=series * MM_PER_M, name=name, line=line)
    fig.update_layout(xaxis_title="Tempo (s)", yaxis_title="Deslocamento vertical (mm)", hovermode="x unified")
    return _style(fig, "Resposta vertical: pista, roda e carroceria", 400)


def body_acceleration(result: SimulationResult) -> go.Figure:
    fig = go.Figure(
        go.Scatter(
            x=result.time_s,
            y=result.body_acceleration_m_s2,
            line=dict(color=BLUE, width=2),
            fill="tozeroy",
            fillcolor="rgba(91,145,255,.12)",
        )
    )
    fig.update_layout(xaxis_title="Tempo (s)", yaxis_title="Aceleração (m/s²)")
    return _style(fig, "Aceleração vertical da carroceria", 340)


def relative_motion(result: SimulationResult) -> go.Figure:
    fig = make_subplots(
        rows=1, cols=2, subplot_titles=("Curso da suspensão (zs − zu)", "Deflexão do pneu (zu − zr)")
    )
    for column, series, color in (
        (1, result.suspension_travel_m, CYAN),
        (2, result.tire_deflection_m, ORANGE),
    ):
        fig.add_scatter(
            x=result.time_s,
            y=series * MM_PER_M,
            line=dict(color=color, width=2),
            showlegend=False,
            row=1,
            col=column,
        )
    fig.update_xaxes(title_text="Tempo (s)")
    fig.update_yaxes(title_text="mm", col=1)
    return _style(fig, "Movimentos relativos", 340)


def heatmap(frame: pd.DataFrame, values: pd.Series, label: str) -> go.Figure:
    grid = (
        frame.assign(valor=values)
        .pivot(index="Mola", columns="Amortecimento", values="valor")
        .reindex(index=list(SPRING_LEVELS), columns=list(DAMPING_LEVELS))
    )
    fig = go.Figure(
        go.Heatmap(
            z=grid.to_numpy(),
            x=list(grid.columns),
            y=list(grid.index),
            colorscale="Tealgrn",
            texttemplate="%{z:.3f}",
            textfont=dict(color="#06121c", size=13),
            hovertemplate="Mola: %{y}<br>Amortecimento: %{x}<br>Valor: %{z:.4f}<extra></extra>",
        )
    )
    fig.update_layout(xaxis_title="Amortecimento", yaxis_title="Mola")
    return _style(fig, f"{label} nas nove configurações", 360)


def ranking(frame: pd.DataFrame) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=frame[SCORE_COLUMN],
            y=frame["Mola"] + " / " + frame["Amortecimento"],
            orientation="h",
            marker_color=CYAN,
            texttemplate="%{x:.3f}",
            textposition="outside",
            cliponaxis=False,
        )
    )
    fig.update_layout(xaxis_title="Score (menor é melhor)")
    fig.update_yaxes(autorange="reversed", automargin=True)
    return _style(fig, "Ranking pelo score didático (mola / amortecimento)", 400)


def sweep(frame: pd.DataFrame, x_column: str, title: str, color: str) -> go.Figure:
    fig = go.Figure(
        go.Scatter(
            x=frame[x_column],
            y=frame["body_acceleration_rms_m_s2"],
            mode="lines+markers+text",
            texttemplate="%{y:.3f}",
            textposition="top center",
            cliponaxis=False,
            line=dict(color=color, width=3),
            marker=dict(size=10),
        )
    )
    fig.update_layout(xaxis_title=x_column, yaxis_title="Aceleração RMS (m/s²)")
    return _style(fig, title, 340)
