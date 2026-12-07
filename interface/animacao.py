"""Animação em canvas alimentada pelas séries calculadas em Python."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from suspensao import SimulationResult
from suspensao.pista import road_pulses

TEMPLATE = Path(__file__).with_name("animacao.html")
MAX_FRAMES = 1500


def animation_html(result: SimulationResult) -> str:
    """Página HTML autônoma com a animação da simulação."""
    count = min(len(result.time_s), MAX_FRAMES)
    frames = np.linspace(0, len(result.time_s) - 1, count).round().astype(int)
    p, road = result.parameters, result.road
    payload = {
        "t": result.time_s[frames].round(5).tolist(),
        "body": result.body_displacement_m[frames].round(7).tolist(),
        "wheel": result.wheel_displacement_m[frames].round(7).tolist(),
        "road": result.road_displacement_m[frames].round(7).tolist(),
        "pulses": [pulse._asdict() for pulse in road_pulses(road)],
        "roadType": road.road_type,
        "heightM": road.height_m,
        "wavelengthM": road.wavelength_m,
        "speedMS": p.speed_m_s,
        "speedKmh": p.speed_kmh,
        "sprungMassKg": p.sprung_mass_kg,
        "unsprungMassKg": p.unsprung_mass_kg,
    }
    return TEMPLATE.read_text(encoding="utf-8").replace("__DADOS__", json.dumps(payload))
