"""Testes do modelo, das pistas, dos indicadores e dos estudos paramétricos."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from suspensao import (
    ROAD_TYPES,
    RoadParameters,
    SuspensionParameters,
    calculate_metrics,
    comparison_table,
    natural_frequencies_hz,
    road_height,
    simulate,
    system_matrices,
)
from suspensao.estudos import SCORE_COLUMN

REFERENCE_CSV = Path(__file__).parents[1] / "data" / "referencia_nove_configuracoes.csv"
PARAMS = SuspensionParameters()
BUMP = RoadParameters()


def test_cenario_de_referencia_reproduz_o_relatorio():
    metrics = calculate_metrics(simulate(PARAMS, BUMP))
    assert metrics["body_acceleration_rms_m_s2"] == pytest.approx(0.66100679, abs=1e-6)
    assert metrics["body_acceleration_peak_m_s2"] == pytest.approx(4.49854145, abs=1e-6)
    assert metrics["suspension_travel_peak_m"] == pytest.approx(0.0383345, abs=1e-6)
    assert metrics["tire_deflection_peak_m"] == pytest.approx(0.0090396, abs=1e-6)
    assert metrics["settling_time_after_road_s"] == pytest.approx(1.904, abs=1e-6)


def test_nove_configuracoes_reproduzem_a_planilha():
    table = comparison_table(PARAMS, BUMP)
    merged = table.merge(pd.read_csv(REFERENCE_CSV), on=["Mola", "Amortecimento"], suffixes=("", "_ref"))
    assert len(merged) == 9
    pairs = {
        "body_acceleration_rms_m_s2": "Aceleração RMS da carroceria (m/s²)",
        "body_displacement_peak_m": "Deslocamento de pico da carroceria (m)",
        "wheel_displacement_peak_m": "Deslocamento de pico da roda (m)",
        "settling_time_after_road_s": "Tempo de acomodação após a pista (s)",
        SCORE_COLUMN: f"{SCORE_COLUMN}_ref",
        "Posição": "Posição no score",
    }
    for ours, reference in pairs.items():
        np.testing.assert_allclose(merged[ours], merged[reference], atol=1e-6)


def test_frequencias_naturais():
    assert natural_frequencies_hz(PARAMS) == pytest.approx((1.1375186, 11.2033854), abs=1e-5)


def test_aceleracoes_satisfazem_a_forma_matricial():
    r = simulate(PARAMS, BUMP)
    mass, damping, stiffness = system_matrices(PARAMS)
    q = np.vstack([r.body_displacement_m, r.wheel_displacement_m])
    dq = np.vstack([r.body_velocity_m_s, r.wheel_velocity_m_s])
    ddq = np.vstack([r.body_acceleration_m_s2, r.wheel_acceleration_m_s2])
    force = np.vstack([np.zeros_like(r.time_s), PARAMS.tire_stiffness_n_m * r.road_displacement_m])
    np.testing.assert_allclose(mass @ ddq + damping @ dq + stiffness @ q, force, atol=1e-8)


def test_resposta_senoidal_coincide_com_a_solucao_analitica():
    road = RoadParameters("Pista senoidal", height_m=0.01, wavelength_m=5.0)
    r = simulate(replace(PARAMS, duration_s=15.0), road)
    omega = 2 * np.pi * PARAMS.speed_m_s / road.wavelength_m
    mass, damping, stiffness = system_matrices(PARAMS)
    force = np.array([0, PARAMS.tire_stiffness_n_m * road.height_m])
    body, _ = np.abs(np.linalg.solve(stiffness - omega**2 * mass + 1j * omega * damping, force))
    steady = r.body_displacement_m[r.time_s > 10]
    assert np.max(np.abs(steady)) == pytest.approx(body, rel=1e-3)


def test_resposta_converge_com_a_amostragem():
    coarse, fine = (
        calculate_metrics(simulate(replace(PARAMS, sample_rate_hz=rate), BUMP)) for rate in (500.0, 1000.0)
    )
    key = "body_displacement_peak_m"
    assert coarse[key] == pytest.approx(fine[key], rel=1e-4)


def test_buraco_e_o_espelho_da_lombada():
    bump, hole = simulate(PARAMS, BUMP), simulate(PARAMS, replace(BUMP, road_type="Buraco"))
    np.testing.assert_allclose(hole.body_displacement_m, -bump.body_displacement_m, atol=1e-9)


def test_perfil_da_lombada():
    heights = [road_height(x, BUMP) for x in (0.0, 2.0, 3.0, 4.0, 10.0)]
    assert heights == pytest.approx([0, 0, 0.05, 0, 0])


def test_obstaculo_fora_da_janela_nao_quebra_a_comparacao():
    params = replace(PARAMS, speed_kmh=5.0)
    table = comparison_table(params, replace(BUMP, start_distance_m=20.0))
    assert len(table) == 9
    assert (table[SCORE_COLUMN] == 0).all()
    assert table["settling_time_after_road_s"].isna().all()


def test_acomodacao_indefinida_em_pista_continua_ou_janela_curta():
    continuous = simulate(PARAMS, RoadParameters("Pista senoidal"))
    short = simulate(replace(PARAMS, duration_s=1.0), BUMP)
    for result in (continuous, short):
        assert np.isnan(calculate_metrics(result)["settling_time_after_road_s"])


@pytest.mark.parametrize("road_type", ROAD_TYPES)
def test_condicoes_iniciais_nulas(road_type):
    r = simulate(replace(PARAMS, duration_s=1.0), RoadParameters(road_type))
    assert r.body_displacement_m[0] == r.wheel_displacement_m[0] == 0
    assert r.body_velocity_m_s[0] == r.wheel_velocity_m_s[0] == 0


@pytest.mark.parametrize(
    "params, road",
    [
        (replace(PARAMS, sprung_mass_kg=0), BUMP),
        (replace(PARAMS, damping_n_s_m=float("nan")), BUMP),
        (replace(PARAMS, duration_s=31), BUMP),
        (PARAMS, replace(BUMP, road_type="Desconhecida")),
        (PARAMS, replace(BUMP, length_m=0)),
    ],
)
def test_parametros_invalidos_sao_recusados(params, road):
    with pytest.raises(ValueError):
        simulate(params, road)
