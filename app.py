"""Painel Streamlit do simulador de suspensão automotiva."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from interface import graficos
from interface.animacao import animation_html
from interface.formato import number
from suspensao import (
    ROAD_TYPES,
    RoadParameters,
    SuspensionParameters,
    calculate_metrics,
    comparison_table,
    damping_sweep,
    history_frame,
    natural_frequencies_hz,
    simulate,
    speed_sweep,
)
from suspensao.estudos import SCORE_COLUMN

BASE_DIR = Path(__file__).resolve().parent
REFERENCE_CSV = BASE_DIR / "data" / "referencia_nove_configuracoes.csv"
REFERENCE_TOLERANCE = 1e-6

# coluna interna: (rótulo, fator de conversão para a unidade exibida)
METRICS = {
    "body_acceleration_rms_m_s2": ("Aceleração RMS (m/s²)", 1),
    "body_acceleration_peak_m_s2": ("Pico de aceleração (m/s²)", 1),
    "suspension_travel_peak_m": ("Curso máximo (mm)", 1000),
    "tire_deflection_peak_m": ("Deflexão do pneu (mm)", 1000),
    "body_displacement_peak_m": ("Desloc. da carroceria (mm)", 1000),
    "wheel_displacement_peak_m": ("Desloc. da roda (mm)", 1000),
    "settling_time_after_road_s": ("Tempo de acomodação (s)", 1),
}

REFERENCE_COLUMNS = {
    "body_acceleration_rms_m_s2": "Aceleração RMS da carroceria (m/s²)",
    "body_acceleration_peak_m_s2": "Aceleração de pico da carroceria (m/s²)",
    "suspension_travel_peak_m": "Curso de pico da suspensão (m)",
    "tire_deflection_peak_m": "Deflexão de pico do pneu (m)",
    "settling_time_after_road_s": "Tempo de acomodação após a pista (s)",
}


@st.cache_data(show_spinner="Integrando as equações e comparando as configurações...", max_entries=20)
def run_study(params: SuspensionParameters, road: RoadParameters):
    result = simulate(params, road)
    return (
        result,
        calculate_metrics(result),
        comparison_table(params, road),
        speed_sweep(params, road),
        damping_sweep(params, road),
    )


def to_csv(frame: pd.DataFrame) -> bytes:
    # utf-8-sig: o Excel reconhece os acentos.
    return frame.to_csv(index=False).encode("utf-8-sig")


def chart(figure, key: str) -> None:
    st.plotly_chart(figure, width="stretch", config={"displaylogo": False}, key=key)


def kpi(column, label: str, value: str, unit: str, color: str) -> None:
    column.markdown(
        f'<div class="kpi"><div class="label">{label}</div>'
        f'<div class="value" style="color:{color}">{value}</div>'
        f'<div class="unit">{unit}</div></div>',
        unsafe_allow_html=True,
    )


def sidebar_inputs() -> tuple[SuspensionParameters, RoadParameters]:
    with st.sidebar:
        st.markdown("### Parâmetros físicos")
        ms = st.number_input("Massa suspensa (kg)", 10.0, 2000.0, 320.0, 10.0, format="%.0f")
        mu = st.number_input("Massa não suspensa (kg)", 5.0, 300.0, 40.0, 5.0, format="%.0f")
        ks = st.number_input("Rigidez da mola (N/m)", 1000.0, 100000.0, 18000.0, 1000.0, format="%.0f")
        cs = st.number_input("Amortecimento (N·s/m)", 100.0, 10000.0, 1500.0, 100.0, format="%.0f")
        kt = st.number_input("Rigidez do pneu (N/m)", 10000.0, 500000.0, 180000.0, 5000.0, format="%.0f")

        st.markdown("### Operação")
        speed = st.slider("Velocidade (km/h)", 5, 120, 30)
        duration = st.slider("Duração (s)", 2.0, 15.0, 6.0, 0.5)
        sample_rate = st.select_slider("Amostragem (Hz)", [100, 200, 500, 750, 1000], 500)

        st.markdown("### Pista")
        road_type = st.selectbox("Tipo de pista", ROAD_TYPES)
        height = st.number_input("Altura ou profundidade (m)", 0.005, 0.30, 0.05, 0.005, format="%.3f")
        sinusoidal = road_type == "Pista senoidal"
        length = st.number_input("Comprimento do obstáculo (m)", 0.2, 10.0, 2.0, 0.2, disabled=sinusoidal)
        start = st.number_input("Distância até o obstáculo (m)", 0.0, 20.0, 2.0, 0.5, disabled=sinusoidal)
        wavelength = st.number_input("Comprimento de onda (m)", 0.2, 30.0, 2.0, 0.2, disabled=not sinusoidal)

    params = SuspensionParameters(ms, mu, ks, cs, kt, float(speed), duration, float(sample_rate))
    return params, RoadParameters(road_type, height, length, wavelength, start)


def overview_tab(params, road, result, metrics) -> None:
    columns = st.columns(4)
    rms, peak = metrics["body_acceleration_rms_m_s2"], metrics["body_acceleration_peak_m_s2"]
    travel, tire = metrics["suspension_travel_peak_m"] * 1000, metrics["tire_deflection_peak_m"] * 1000
    kpi(columns[0], "Aceleração RMS", number(rms, 3), "m/s², carroceria", "#38d5e8")
    kpi(columns[1], "Pico de aceleração", number(peak, 3), "m/s², carroceria", "#ff9855")
    kpi(columns[2], "Curso máximo da suspensão", number(travel), "mm, |zs − zu|", "#8fb4ff")
    kpi(columns[3], "Deflexão máxima do pneu", number(tire), "mm, |zu − zr|", "#47d7a2")

    settling = metrics["settling_time_after_road_s"]
    body_hz, wheel_hz = natural_frequencies_hz(params)
    columns = st.columns(3)
    columns[0].metric(
        "Tempo de acomodação",
        f"{number(settling, 3)} s" if np.isfinite(settling) else "Não definido",
        help="Após o fim da pista, até a carroceria ficar dentro de 2% do pico. "
        "Não é definido em pista contínua ou se a simulação termina antes.",
    )
    columns[1].metric("Frequência natural da carroceria", f"{number(body_hz)} Hz")
    columns[2].metric("Frequência natural da roda", f"{number(wheel_hz)} Hz")

    left, right = st.columns([2, 1])
    with left:
        chart(graficos.time_response(result), "overview_time")
    if road.road_type == "Pista senoidal":
        excitation = f"Frequência da excitação: <b>{number(params.speed_m_s / road.wavelength_m)} Hz</b>"
    else:
        passage = number(road.length_m / params.speed_m_s, 3)
        excitation = f"Tempo para percorrer {number(road.length_m)} m: <b>{passage} s</b>"
    items = {
        "Massa suspensa": f"{number(params.sprung_mass_kg, 0)} kg",
        "Massa não suspensa": f"{number(params.unsprung_mass_kg, 0)} kg",
        "Rigidez da mola": f"{number(params.suspension_stiffness_n_m, 0)} N/m",
        "Amortecimento": f"{number(params.damping_n_s_m, 0)} N·s/m",
        "Rigidez do pneu": f"{number(params.tire_stiffness_n_m, 0)} N/m",
        "Velocidade": f"{number(params.speed_m_s)} m/s",
    }
    grid = "".join(f'<div><div class="note">{k}</div><b>{v}</b></div>' for k, v in items.items())
    right.markdown(
        f'<div class="panel"><div class="panel-title">Condições do ensaio virtual</div>'
        f'<div class="panel-grid">{grid}</div><hr><div class="note">{excitation}</div></div>',
        unsafe_allow_html=True,
    )
    chart(graficos.body_acceleration(result), "overview_acceleration")
    chart(graficos.relative_motion(result), "overview_relative")
    st.caption(
        "A aceleração RMS é um indicador simples para comparar cenários simulados. "
        "Não é uma avaliação normativa de conforto humano."
    )


def animation_tab(result) -> None:
    st.iframe(animation_html(result), alt="Animação da suspensão")
    with st.expander("O que observar"):
        st.markdown(
            """
- **Mola:** armazena energia e reage ao deslocamento relativo `zs − zu`.
- **Amortecedor:** gera força proporcional à velocidade relativa `żs − żu` e dissipa energia.
- **Carroceria e roda:** são as duas massas do modelo, cada uma com seu modo de vibração.
- **Pista:** é o deslocamento imposto; a roda responde a ele pela rigidez do pneu.
            """
        )


def reference_check(params, road, comparison) -> None:
    """Confere as nove configurações com a planilha, só quando o cenário é o mesmo."""
    st.markdown("### Conferência com os dados de referência")
    # A grade fixa mola e amortecimento, então esses dois parâmetros não interferem aqui.
    defaults = SuspensionParameters(
        suspension_stiffness_n_m=params.suspension_stiffness_n_m, damping_n_s_m=params.damping_n_s_m
    )
    if params != defaults or road != RoadParameters(wavelength_m=road.wavelength_m):
        st.info(
            "Disponível apenas no cenário de referência: 320/40 kg, pneu de 180.000 N/m, 30 km/h, 6 s, "
            "500 Hz e lombada de 5 cm × 2 m a 2 m de distância."
        )
        return
    merged = comparison.merge(pd.read_csv(REFERENCE_CSV), on=["Mola", "Amortecimento"])
    difference = max((merged[a] - merged[b]).abs().max() for a, b in REFERENCE_COLUMNS.items())
    if len(merged) == len(comparison) and difference < REFERENCE_TOLERANCE:
        st.success(f"As nove configurações reproduzem a referência. Maior diferença absoluta: {difference:.1e}.")
    else:
        st.error(f"Os resultados divergem da referência. Maior diferença absoluta: {difference:.1e}.")


def analysis_tab(params, road, comparison, speeds, dampings) -> None:
    st.markdown("### Nove configurações: 3 molas × 3 amortecimentos")
    st.caption("Massas, pneu, pista e velocidade são os da barra lateral, iguais em toda a grade.")
    metric = st.selectbox("Indicador do mapa de calor", list(METRICS), format_func=lambda key: METRICS[key][0])
    label, factor = METRICS[metric]
    left, right = st.columns(2)
    with left:
        chart(graficos.heatmap(comparison, comparison[metric] * factor, label), "analysis_heatmap")
    with right:
        chart(graficos.ranking(comparison), "analysis_ranking")
    with st.expander("Como o score é calculado"):
        st.write(
            "Média, com pesos iguais, de quatro indicadores normalizados entre 0 e 1: aceleração RMS, pico de "
            "aceleração, curso e deflexão do pneu. É um resumo didático; analise cada indicador separadamente."
        )

    st.markdown("### Sensibilidade")
    left, right = st.columns(2)
    with left:
        chart(
            graficos.sweep(speeds, "Velocidade (km/h)", "Efeito da velocidade", graficos.CYAN),
            "analysis_speed",
        )
    with right:
        chart(
            graficos.sweep(dampings, "Amortecimento (N·s/m)", "Efeito do amortecimento", graficos.ORANGE),
            "analysis_damping",
        )
    reference_check(params, road, comparison)


def display_table(comparison: pd.DataFrame) -> pd.DataFrame:
    """Tabela das nove configurações com rótulos e unidades de leitura."""
    table = comparison[
        ["Posição", "Mola", "Amortecimento", "Rigidez da mola (N/m)", "Amortecimento (N·s/m)"]
    ].copy()
    for column, (label, factor) in METRICS.items():
        table[label] = comparison[column] * factor
    table[SCORE_COLUMN] = comparison[SCORE_COLUMN]
    return table


def data_tab(result, comparison) -> None:
    table, history = display_table(comparison), history_frame(result)
    st.markdown("### Nove configurações")
    st.dataframe(table, width="stretch", hide_index=True)
    st.download_button("Baixar comparação (CSV)", to_csv(table), "comparacao_configuracoes.csv", "text/csv")
    st.markdown("### Séries temporais do cenário atual")
    st.dataframe(history, width="stretch", hide_index=True, height=320)
    st.download_button("Baixar séries temporais (CSV)", to_csv(history), "series_temporais.csv", "text/csv")


def model_tab() -> None:
    st.markdown("### Quarto de veículo com 2 graus de liberdade")
    st.latex(r"m_s\ddot z_s=-k_s(z_s-z_u)-c_s(\dot z_s-\dot z_u)")
    st.latex(r"m_u\ddot z_u=k_s(z_s-z_u)+c_s(\dot z_s-\dot z_u)-k_t(z_u-z_r)")
    st.markdown(
        """
| Símbolo | Descrição | Unidade |
| --- | --- | --- |
| ms | Massa suspensa (carroceria) | kg |
| mu | Massa não suspensa (roda e cubo) | kg |
| ks | Rigidez da mola | N/m |
| cs | Coeficiente de amortecimento | N·s/m |
| kt | Rigidez vertical do pneu | N/m |
| zs, zu, zr | Deslocamentos da carroceria, da roda e da pista | m |
        """
    )
    st.markdown("### Forma matricial")
    st.latex(r"M\ddot q+C\dot q+Kq=f_r,\quad q=\begin{bmatrix}z_s\\z_u\end{bmatrix}")
    st.latex(
        r"M=\begin{bmatrix}m_s&0\\0&m_u\end{bmatrix},\;"
        r"C=\begin{bmatrix}c_s&-c_s\\-c_s&c_s\end{bmatrix},\;"
        r"K=\begin{bmatrix}k_s&-k_s\\-k_s&k_s+k_t\end{bmatrix},\;"
        r"f_r=\begin{bmatrix}0\\k_tz_r\end{bmatrix}"
    )
    st.markdown("### Método numérico")
    st.write(
        "As equações viram quatro EDOs de primeira ordem, integradas com `scipy.integrate.solve_ivp` (RK45), "
        "tolerância relativa 10⁻⁷ e absoluta 10⁻⁹. O passo máximo é o inverso da amostragem."
    )
    st.warning(
        "Limitações: modelo linear, só movimento vertical e contato contínuo do pneu. Não inclui batentes, "
        "atrito, arfagem, rolagem nem validação experimental. Em buracos profundos, o modelo pode prever uma "
        "força de tração entre pneu e solo que não existe na realidade."
    )


def main() -> None:
    st.set_page_config(page_title="Simulador de Suspensão Automotiva", page_icon="🚘", layout="wide")
    css = (BASE_DIR / "interface" / "estilo.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div class="eyebrow">Dinâmica veicular</div>'
        "<h1>Simulador de Suspensão Automotiva</h1>"
        "<p>Modelo de quarto de veículo com dois graus de liberdade. Ajuste massas, mola, amortecedor, pneu e "
        "pista na barra lateral; os resultados são recalculados a cada mudança.</p></div>",
        unsafe_allow_html=True,
    )

    params, road = sidebar_inputs()
    result, metrics, comparison, speeds, dampings = run_study(params, road)
    if not result.road_displacement_m.any():
        st.warning(
            "A roda não chega ao obstáculo dentro da duração simulada. Aumente a duração ou a velocidade, "
            "ou reduza a distância até o obstáculo."
        )

    overview, animation, analysis, data, model = st.tabs(["Visão geral", "Animação", "Análise", "Dados", "Modelo"])
    with overview:
        overview_tab(params, road, result, metrics)
    with animation:
        animation_tab(result)
    with analysis:
        analysis_tab(params, road, comparison, speeds, dampings)
    with data:
        data_tab(result, comparison)
    with model:
        model_tab()
    st.markdown(
        '<div class="footer">Projeto didático de Gustavo Pinheiro de Lima. Os parâmetros padrão são ilustrativos '
        "e não representam um veículo específico.</div>",
        unsafe_allow_html=True,
    )


main()
