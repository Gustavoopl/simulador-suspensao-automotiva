# Simulador de Suspensão Automotiva

**Como a mola e o amortecedor mudam a resposta de um carro ao passar por uma lombada?**

Painel interativo em Python que simula a dinâmica vertical de um quarto de veículo com dois graus de liberdade. Ele integra as equações de movimento, anima a suspensão, compara nove combinações de mola e amortecedor e exporta os resultados.

![Visão geral do painel](docs/img/visao-geral.png)

> © 2026 Gustavo Pinheiro de Lima. Todos os direitos reservados.
> O código está aberto **para visualização e download para uso pessoal**. Veja a [LICENÇA](LICENSE) antes de reutilizar.

## Recursos

- **Quatro pistas:** lombada, buraco, estrada irregular e pista senoidal.
- **Parâmetros ajustáveis:** massas, rigidez da mola e do pneu, amortecimento, velocidade e geometria da pista.
- **Indicadores:** aceleração RMS e de pico, curso da suspensão, deflexão do pneu, tempo de acomodação e frequências naturais.
- **Animação** com velocidade de reprodução ajustável, de 0,1× até o tempo real.
- **Estudo paramétrico:** 3 molas × 3 amortecimentos, com mapa de calor, ranking e sensibilidade à velocidade.
- **Exportação em CSV** da comparação e das séries temporais.

| Animação | Análise |
| --- | --- |
| ![Animação da suspensão](docs/img/animacao.png) | ![Comparação das nove configurações](docs/img/analise.png) |

## Como executar

Requer Python 3.11 ou mais recente.

**Atalho:** execute `./iniciar_mac_linux.sh` (macOS e Linux) ou abra `iniciar_windows.bat` (Windows). O script cria o ambiente virtual, instala as dependências e abre o painel.

**Manual (macOS e Linux):**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

O painel abre em `http://localhost:8501`.

### Sem instalar nada

Baixe o repositório e abra no navegador:

- [`web/simulador.html`](web/simulador.html): versão do simulador em JavaScript, com integração Runge-Kutta de 4ª ordem.
- [`web/comparativo.html`](web/comparativo.html): painel das nove configurações.

### Como biblioteca

```python
from suspensao import RoadParameters, SuspensionParameters, calculate_metrics, simulate

result = simulate(SuspensionParameters(damping_n_s_m=2250), RoadParameters("Buraco"))
print(calculate_metrics(result))
```

## O modelo

```math
\begin{aligned}
m_s\ddot z_s &= -k_s(z_s-z_u)-c_s(\dot z_s-\dot z_u)\\
m_u\ddot z_u &= k_s(z_s-z_u)+c_s(\dot z_s-\dot z_u)-k_t(z_u-z_r)
\end{aligned}
```

| Símbolo | Significado | Valor padrão |
| --- | --- | --- |
| $m_s$ | Massa suspensa (carroceria) | 320 kg |
| $m_u$ | Massa não suspensa (roda) | 40 kg |
| $k_s$ | Rigidez da mola | 18.000 N/m |
| $c_s$ | Amortecimento | 1.500 N·s/m |
| $k_t$ | Rigidez do pneu | 180.000 N/m |
| $z_s, z_u, z_r$ | Deslocamentos da carroceria, da roda e da pista | — |

A integração usa `scipy.integrate.solve_ivp` (RK45 adaptativo). A dedução completa está no [relatório técnico](docs/relatorio_tecnico.md).

## Resultados de referência

Lombada de 5 cm × 2 m a 30 km/h, com os valores padrão:

| Indicador | Valor |
| --- | --- |
| Frequências naturais (carroceria e roda) | 1,14 Hz e 11,20 Hz |
| Aceleração RMS da carroceria | 0,661 m/s² |
| Pico de aceleração da carroceria | 4,50 m/s² |
| Curso máximo da suspensão | 38,3 mm |
| Deflexão máxima do pneu | 9,04 mm |
| Tempo de acomodação | 1,90 s |

**Nenhuma configuração vence em tudo.** A mola macia com amortecimento baixo tem a menor aceleração RMS (0,468 m/s²), mas leva 3,67 s para se acomodar. A mola intermediária com amortecimento elevado se acomoda em 1,07 s, com RMS de 0,829 m/s².

## Testes

```bash
pip install -r requirements-dev.txt
pytest
ruff check .
```

Os testes conferem o modelo com os dados de referência e com a solução analítica em regime senoidal, e executam o painel nos quatro tipos de pista.

## Estrutura

```text
├── app.py               painel Streamlit
├── suspensao/           modelo físico, sem dependência da interface
│   ├── pista.py         perfis de pista
│   ├── modelo.py        parâmetros, matrizes e integração
│   ├── indicadores.py   métricas e séries para exportação
│   └── estudos.py       nove configurações, velocidade e amortecimento
├── interface/           gráficos, animação e estilo do painel
├── web/                 versões em HTML, sem instalação
├── notebooks/           experimento em Jupyter, com resultados
├── docs/                relatório técnico e imagens
├── data/                resultados de referência
└── tests/               testes automatizados
```

## Limitações

- Modelo linear e só com movimento vertical: sem batentes, atrito, arfagem ou rolagem.
- O pneu nunca perde contato com o solo. Em buracos profundos, o modelo pode prever uma força de tração que não existe na realidade.
- Os parâmetros são ilustrativos e não houve validação experimental.
- A aceleração RMS serve para comparar cenários. Não é uma avaliação normativa de conforto (a ISO 2631-1 usa ponderação em frequência).

## Autor

**Gustavo Pinheiro de Lima**

## Licença

Todos os direitos reservados. Você pode **ver e baixar** o código para estudo e uso pessoal. Redistribuir, publicar versões modificadas ou usar comercialmente exige autorização por escrito do autor. Detalhes em [LICENSE](LICENSE).
