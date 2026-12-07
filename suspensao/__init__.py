"""Simulação de suspensão automotiva pelo modelo linear de quarto de veículo (2 GDL)."""

from .estudos import comparison_table, damping_sweep, speed_sweep
from .indicadores import calculate_metrics, history_frame
from .modelo import (
    SimulationResult,
    SuspensionParameters,
    natural_frequencies_hz,
    simulate,
    system_matrices,
)
from .pista import ROAD_TYPES, RoadParameters, irregular_pulses, road_end_distance, road_height

__all__ = [
    "ROAD_TYPES",
    "RoadParameters",
    "SimulationResult",
    "SuspensionParameters",
    "calculate_metrics",
    "comparison_table",
    "damping_sweep",
    "history_frame",
    "irregular_pulses",
    "natural_frequencies_hz",
    "road_end_distance",
    "road_height",
    "simulate",
    "speed_sweep",
    "system_matrices",
]
