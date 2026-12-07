"""Modelo linear de quarto de veículo com dois graus de liberdade.

Convenções: eixo vertical positivo para cima e deslocamentos medidos em torno do
equilíbrio estático, portanto o peso não aparece nas equações::

    ms·z̈s = −ks(zs − zu) − cs(żs − żu)
    mu·z̈u = +ks(zs − zu) + cs(żs − żu) − kt(zu − zr)
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy.integrate import solve_ivp

from .pista import RoadParameters, road_end_distance, road_height

MAX_SAMPLE_RATE_HZ = 2_000
MAX_DURATION_S = 30


@dataclass(frozen=True)
class SuspensionParameters:
    """Parâmetros físicos e de simulação. Os padrões são didáticos, não de um carro real."""

    sprung_mass_kg: float = 320.0
    unsprung_mass_kg: float = 40.0
    suspension_stiffness_n_m: float = 18_000.0
    damping_n_s_m: float = 1_500.0
    tire_stiffness_n_m: float = 180_000.0
    speed_kmh: float = 30.0
    duration_s: float = 6.0
    sample_rate_hz: float = 500.0

    @property
    def speed_m_s(self) -> float:
        return self.speed_kmh / 3.6

    def validate(self) -> None:
        positive = {
            "massa suspensa": self.sprung_mass_kg,
            "massa não suspensa": self.unsprung_mass_kg,
            "rigidez da mola": self.suspension_stiffness_n_m,
            "amortecimento": self.damping_n_s_m,
            "rigidez do pneu": self.tire_stiffness_n_m,
            "velocidade": self.speed_kmh,
            "duração": self.duration_s,
            "amostragem": self.sample_rate_hz,
        }
        for label, value in positive.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"O parâmetro '{label}' deve ser positivo e finito.")
        if self.sample_rate_hz > MAX_SAMPLE_RATE_HZ:
            raise ValueError(f"A amostragem máxima é {MAX_SAMPLE_RATE_HZ} Hz.")
        if self.duration_s > MAX_DURATION_S:
            raise ValueError(f"A duração máxima é {MAX_DURATION_S} segundos.")


@dataclass(frozen=True)
class SimulationResult:
    """Séries temporais calculadas, em unidades do SI."""

    time_s: np.ndarray
    distance_m: np.ndarray
    road_displacement_m: np.ndarray
    body_displacement_m: np.ndarray
    body_velocity_m_s: np.ndarray
    body_acceleration_m_s2: np.ndarray
    wheel_displacement_m: np.ndarray
    wheel_velocity_m_s: np.ndarray
    wheel_acceleration_m_s2: np.ndarray
    parameters: SuspensionParameters
    road: RoadParameters

    @property
    def suspension_travel_m(self) -> np.ndarray:
        """Curso da suspensão, ``zs − zu``."""
        return self.body_displacement_m - self.wheel_displacement_m

    @property
    def tire_deflection_m(self) -> np.ndarray:
        """Deflexão dinâmica do pneu, ``zu − zr``."""
        return self.wheel_displacement_m - self.road_displacement_m

    @property
    def road_end_time_s(self) -> float | None:
        """Instante em que a roda deixa o último obstáculo (``None`` em pista contínua)."""
        end = road_end_distance(self.road)
        return None if end is None else end / self.parameters.speed_m_s


def system_matrices(p: SuspensionParameters) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Matrizes de massa, amortecimento e rigidez para ``q = [zs, zu]``."""
    ks, cs, kt = p.suspension_stiffness_n_m, p.damping_n_s_m, p.tire_stiffness_n_m
    mass = np.diag([p.sprung_mass_kg, p.unsprung_mass_kg]).astype(float)
    damping = np.array([[cs, -cs], [-cs, cs]], dtype=float)
    stiffness = np.array([[ks, -ks], [-ks, ks + kt]], dtype=float)
    return mass, damping, stiffness


def natural_frequencies_hz(p: SuspensionParameters) -> tuple[float, float]:
    """Frequências naturais não amortecidas (carroceria, roda), em Hz."""
    mass, _, stiffness = system_matrices(p)
    eigenvalues = np.sort(np.linalg.eigvals(np.linalg.solve(mass, stiffness)).real)
    body, wheel = np.sqrt(eigenvalues) / (2.0 * np.pi)
    return float(body), float(wheel)


def simulate(p: SuspensionParameters, road: RoadParameters) -> SimulationResult:
    """Integra as equações de movimento com ``solve_ivp`` (RK45 adaptativo)."""
    p.validate()
    road.validate()

    def accelerations(zs, vs, zu, vu, zr):
        suspension_force = p.suspension_stiffness_n_m * (zs - zu) + p.damping_n_s_m * (vs - vu)
        tire_force = p.tire_stiffness_n_m * (zu - zr)
        return -suspension_force / p.sprung_mass_kg, (suspension_force - tire_force) / p.unsprung_mass_kg

    def derivative(t, state):
        zs, vs, zu, vu = state
        acc_body, acc_wheel = accelerations(zs, vs, zu, vu, road_height(p.speed_m_s * t, road))
        return vs, acc_body, vu, acc_wheel

    sample_count = round(p.duration_s * p.sample_rate_hz) + 1
    solution = solve_ivp(
        derivative,
        (0.0, p.duration_s),
        y0=np.zeros(4),
        method="RK45",
        t_eval=np.linspace(0.0, p.duration_s, sample_count),
        rtol=1e-7,
        atol=1e-9,
        max_step=1.0 / p.sample_rate_hz,
    )
    if not solution.success:
        raise RuntimeError(f"Falha na integração numérica: {solution.message}")

    zs, vs, zu, vu = solution.y
    distance = p.speed_m_s * solution.t
    zr = np.array([road_height(x, road) for x in distance])
    acc_body, acc_wheel = accelerations(zs, vs, zu, vu, zr)
    return SimulationResult(
        time_s=solution.t,
        distance_m=distance,
        road_displacement_m=zr,
        body_displacement_m=zs,
        body_velocity_m_s=vs,
        body_acceleration_m_s2=acc_body,
        wheel_displacement_m=zu,
        wheel_velocity_m_s=vu,
        wheel_acceleration_m_s2=acc_wheel,
        parameters=p,
        road=road,
    )
