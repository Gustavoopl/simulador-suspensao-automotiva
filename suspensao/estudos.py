"""Estudos paramétricos: nove configurações, velocidade e amortecimento."""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from .indicadores import calculate_metrics
from .modelo import SuspensionParameters, simulate
from .pista import RoadParameters

SPRING_LEVELS = {"Macia": 14_000.0, "Intermediária": 18_000.0, "Rígida": 24_000.0}
DAMPING_LEVELS = {"Baixo": 750.0, "Intermediário": 1_500.0, "Elevado": 2_250.0}
SPEED_LEVELS_KMH = (15.0, 30.0, 60.0)

SCORE_COLUMN = "Score de compromisso didático"
SCORE_METRICS = [
    "body_acceleration_rms_m_s2",
    "body_acceleration_peak_m_s2",
    "suspension_travel_peak_m",
    "tire_deflection_peak_m",
]


def _min_max(column: pd.Series) -> pd.Series:
    """Normaliza para 0–1. Uma coluna constante não diferencia ninguém e vale zero."""
    span = column.max() - column.min()
    return (column - column.min()) / span if span > 0 else column * 0.0


def comparison_table(base: SuspensionParameters, road: RoadParameters) -> pd.DataFrame:
    """Simula 3 molas × 3 amortecimentos e ordena pelo score (menor é melhor).

    O score é a média, com pesos iguais, de quatro indicadores normalizados. É um resumo
    didático, não um critério de projeto.
    """
    records = []
    for spring, stiffness in SPRING_LEVELS.items():
        for level, damping in DAMPING_LEVELS.items():
            params = replace(base, suspension_stiffness_n_m=stiffness, damping_n_s_m=damping)
            records.append(
                {
                    "Mola": spring,
                    "Amortecimento": level,
                    "Rigidez da mola (N/m)": stiffness,
                    "Amortecimento (N·s/m)": damping,
                    **calculate_metrics(simulate(params, road)),
                }
            )
    frame = pd.DataFrame(records)
    frame[SCORE_COLUMN] = frame[SCORE_METRICS].apply(_min_max).mean(axis=1)
    frame = frame.sort_values(SCORE_COLUMN, kind="stable").reset_index(drop=True)
    frame["Posição"] = np.arange(1, len(frame) + 1)
    return frame


def speed_sweep(base: SuspensionParameters, road: RoadParameters) -> pd.DataFrame:
    """Efeito da velocidade, mantendo os demais parâmetros de ``base``."""
    return pd.DataFrame(
        {"Velocidade (km/h)": speed, **calculate_metrics(simulate(replace(base, speed_kmh=speed), road))}
        for speed in SPEED_LEVELS_KMH
    )


def damping_sweep(base: SuspensionParameters, road: RoadParameters) -> pd.DataFrame:
    """Efeito do amortecimento, mantendo os demais parâmetros de ``base``."""
    return pd.DataFrame(
        {
            "Amortecimento (N·s/m)": damping,
            **calculate_metrics(simulate(replace(base, damping_n_s_m=damping), road)),
        }
        for damping in DAMPING_LEVELS.values()
    )
