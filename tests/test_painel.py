"""Testes de ponta a ponta do painel, sem navegador."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from suspensao import ROAD_TYPES

APP = str(Path(__file__).parents[1] / "app.py")


def widget(collection, label):
    return next(item for item in collection if item.label == label)


@pytest.fixture
def app():
    return AppTest.from_file(APP, default_timeout=120).run()


@pytest.mark.parametrize("road_type", ROAD_TYPES)
def test_abre_sem_erro_em_todas_as_pistas(app, road_type):
    widget(app.selectbox, "Tipo de pista").set_value(road_type).run()
    assert not app.exception


def test_cenario_padrao_confere_com_a_referencia(app):
    assert not app.exception
    assert len(app.success) == 1
    assert not app.error


def test_outra_duracao_nao_e_comparada_com_a_referencia(app):
    widget(app.slider, "Duração (s)").set_value(15.0).run()
    assert not app.exception
    assert not app.success


def test_avisa_quando_a_roda_nao_chega_ao_obstaculo(app):
    widget(app.slider, "Velocidade (km/h)").set_value(5)
    widget(app.number_input, "Distância até o obstáculo (m)").set_value(20.0).run()
    assert not app.exception
    assert any("não chega ao obstáculo" in warning.value for warning in app.warning)
