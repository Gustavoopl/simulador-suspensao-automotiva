"""Perfis de pista: altura do solo em função da distância percorrida."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from typing import NamedTuple

import numpy as np

ROAD_TYPES = ["Lombada", "Buraco", "Estrada irregular", "Pista senoidal"]
IRREGULAR_PULSE_COUNT = 8


@dataclass(frozen=True)
class RoadParameters:
    """Geometria da pista, em metros."""

    road_type: str = "Lombada"
    height_m: float = 0.05
    length_m: float = 2.0
    wavelength_m: float = 2.0
    start_distance_m: float = 2.0
    seed: int = 42

    def validate(self) -> None:
        if self.road_type not in ROAD_TYPES:
            raise ValueError(f"Tipo de pista inválido: {self.road_type}")
        if not math.isfinite(self.height_m) or self.height_m < 0:
            raise ValueError("A altura/profundidade deve ser finita e não negativa.")
        for value in (self.length_m, self.wavelength_m):
            if not math.isfinite(value) or value <= 0:
                raise ValueError("Comprimento e comprimento de onda devem ser positivos e finitos.")
        if not math.isfinite(self.start_distance_m) or self.start_distance_m < 0:
            raise ValueError("A distância inicial deve ser finita e não negativa.")


class Pulse(NamedTuple):
    """Elevação (ou depressão) cossenoidal isolada."""

    start_m: float
    length_m: float
    amplitude_m: float

    def height_at(self, x_m: float) -> float:
        local = x_m - self.start_m
        if 0.0 <= local <= self.length_m:
            return self.amplitude_m * 0.5 * (1.0 - math.cos(2.0 * math.pi * local / self.length_m))
        return 0.0


@lru_cache(maxsize=64)
def irregular_pulses(road: RoadParameters) -> tuple[Pulse, ...]:
    """Pulsos da estrada irregular: pseudoaleatórios, mas reproduzíveis pela semente."""
    rng = np.random.default_rng(road.seed)
    pulses = []
    cursor = road.start_distance_m
    for _ in range(IRREGULAR_PULSE_COUNT):
        length = float(rng.uniform(0.65, 1.35) * road.length_m)
        amplitude = float(road.height_m * rng.uniform(0.35, 1.0) * rng.choice([-1.0, 1.0]))
        gap = float(rng.uniform(0.25, 0.65) * road.length_m)
        pulses.append(Pulse(cursor, length, amplitude))
        cursor += length + gap
    return tuple(pulses)


def road_pulses(road: RoadParameters) -> tuple[Pulse, ...]:
    """Pulsos que formam a pista (vazio para a pista senoidal, que é contínua)."""
    if road.road_type == "Lombada":
        return (Pulse(road.start_distance_m, road.length_m, road.height_m),)
    if road.road_type == "Buraco":
        return (Pulse(road.start_distance_m, road.length_m, -road.height_m),)
    if road.road_type == "Estrada irregular":
        return irregular_pulses(road)
    return ()


def road_height(x_m: float, road: RoadParameters) -> float:
    """Altura do solo ``zr`` (m) na posição longitudinal ``x_m`` (m)."""
    if road.road_type == "Pista senoidal":
        return road.height_m * math.sin(2.0 * math.pi * x_m / road.wavelength_m) if x_m >= 0 else 0.0
    return sum(pulse.height_at(x_m) for pulse in road_pulses(road))


def road_end_distance(road: RoadParameters) -> float | None:
    """Posição em que o último obstáculo termina, ou ``None`` se a pista é contínua."""
    pulses = road_pulses(road)
    if not pulses:
        return None
    return pulses[-1].start_m + pulses[-1].length_m
