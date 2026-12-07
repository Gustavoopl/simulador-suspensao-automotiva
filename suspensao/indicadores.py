"""Indicadores calculados a partir das séries temporais."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .modelo import SimulationResult

SETTLING_BAND = 0.02


def settling_time_s(result: SimulationResult) -> float:
    """Tempo, após o fim da pista, até ``|zs|`` ficar dentro de 2% do seu pico.

    Retorna ``nan`` se a pista é contínua, se não há movimento ou se a resposta não se
    acomoda dentro da janela simulada.
    """
    end_time = result.road_end_time_s
    displacement = np.abs(result.body_displacement_m)
    peak = float(displacement.max())
    if end_time is None or peak == 0:
        return math.nan

    outside_band = np.flatnonzero(displacement > SETTLING_BAND * peak)
    first_settled = int(outside_band[-1]) + 1
    first_after_road = int(np.searchsorted(result.time_s, end_time))
    index = max(first_settled, first_after_road)
    if index >= len(result.time_s):
        return math.nan
    return float(result.time_s[index] - end_time)


def calculate_metrics(result: SimulationResult) -> dict[str, float]:
    """Resumo da simulação em unidades do SI. Os picos são valores absolutos."""

    def peak(series: np.ndarray) -> float:
        return float(np.max(np.abs(series)))

    acceleration = result.body_acceleration_m_s2
    return {
        "body_acceleration_rms_m_s2": float(np.sqrt(np.mean(np.square(acceleration)))),
        "body_acceleration_peak_m_s2": peak(acceleration),
        "body_displacement_peak_m": peak(result.body_displacement_m),
        "wheel_displacement_peak_m": peak(result.wheel_displacement_m),
        "suspension_travel_peak_m": peak(result.suspension_travel_m),
        "tire_deflection_peak_m": peak(result.tire_deflection_m),
        "settling_time_after_road_s": settling_time_s(result),
    }


def history_frame(result: SimulationResult) -> pd.DataFrame:
    """Séries temporais em formato de tabela, para exportação."""
    return pd.DataFrame(
        {
            "tempo_s": result.time_s,
            "distancia_m": result.distance_m,
            "pista_zr_m": result.road_displacement_m,
            "carroceria_zs_m": result.body_displacement_m,
            "velocidade_carroceria_m_s": result.body_velocity_m_s,
            "aceleracao_carroceria_m_s2": result.body_acceleration_m_s2,
            "roda_zu_m": result.wheel_displacement_m,
            "velocidade_roda_m_s": result.wheel_velocity_m_s,
            "aceleracao_roda_m_s2": result.wheel_acceleration_m_s2,
            "curso_suspensao_m": result.suspension_travel_m,
            "deflexao_pneu_m": result.tire_deflection_m,
        }
    )
