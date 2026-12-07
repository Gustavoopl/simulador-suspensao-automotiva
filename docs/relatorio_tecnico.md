# Simulador de suspensão automotiva

## Análise da resposta de um quarto de veículo sobre irregularidades de pista

**Relatório técnico acadêmico — versão didática**\
Autoria: Gustavo Pinheiro de Lima

> **Nota sobre resultados:** a tabela abaixo registra uma execução real do código incluído neste projeto, com os parâmetros de referência. São resultados numéricos de simulação, não medições experimentais; eles podem variar se parâmetros, resolução ou versão do solver forem alterados.

## Resumo

Este projeto desenvolve um simulador didático da dinâmica vertical de uma suspensão automotiva. O sistema é representado pelo modelo linear de um quarto de veículo, com massa suspensa e massa não suspensa conectadas por uma mola e um amortecedor, e com o pneu representado por uma rigidez vertical. O deslocamento da pista é aplicado como excitação cinemática. As equações diferenciais são integradas numericamente em Python com `scipy.integrate.solve_ivp`. A interface Streamlit permite alterar massas, rigidezes, amortecimento, velocidade, geometria da pista, duração e amostragem. O programa calcula aceleração RMS e de pico da carroceria, deslocamentos, curso da suspensão, deflexão do pneu e tempo de acomodação conforme uma regra explícita. Quatro perfis de pista e uma comparação de nove combinações de mola e amortecedor são oferecidos. O RMS é usado somente como indicador comparativo simplificado, sem equivaler à avaliação normativa da exposição humana à vibração.

**Palavras-chave:** suspensão automotiva; quarto de veículo; vibração; amortecimento; Python; integração numérica.

## 1. Introdução

A suspensão liga as rodas à carroceria e participa do controle das oscilações verticais, da manutenção do contato do pneu com a pista e da limitação do movimento relativo entre roda e carroceria. Esses objetivos podem competir: alterar mola e amortecimento pode reduzir uma métrica e piorar outra. Um modelo concentrado de um quarto de veículo oferece um primeiro estudo dos modos de carroceria e de roda, sem exigir uma representação tridimensional completa.

O sistema estudado tem dois graus de liberdade: deslocamento vertical da carroceria `zs` e deslocamento vertical do conjunto roda/pneu `zu`. A pista fornece a entrada `zr`. O modelo é linear, passivo e assume contato contínuo do pneu.

## 2. Justificativa

Uma simulação reproduzível permite ligar parâmetros físicos às equações e às respostas temporais. O projeto também exercita programação científica, análise dimensional, integração de EDOs, visualização e interpretação de compromissos de projeto. A ferramenta serve para ensino e exploração; não substitui ensaios, identificação de parâmetros ou validação de um veículo real.

## 3. Objetivos

### 3.1 Objetivo geral

Construir um simulador interativo do modelo linear de quarto de veículo para comparar respostas de suspensão sob excitações verticais distintas.

### 3.2 Objetivos específicos

- Formular as equações de movimento a partir das forças elásticas, viscosas e do pneu.
- Implementar quatro perfis de pista em função da distância percorrida.
- Resolver as equações e calcular deslocamentos, velocidades e acelerações.
- Comparar nove combinações de rigidez da mola e coeficiente de amortecimento.
- Visualizar métricas e respostas e exportar tabelas para CSV.
- Verificar condições iniciais, unidades, matrizes, sensibilidade e convergência numérica.

## 4. Fundamentação teórica

### 4.1 Elementos do sistema

- **Massa suspensa (`ms`, kg):** parcela da carroceria e da carga atribuída a uma roda. No modelo, move-se como um bloco rígido vertical.
- **Massa não suspensa (`mu`, kg):** parcela da roda, pneu, cubo e componentes associados à roda.
- **Mola (`ks`, N/m):** armazena energia elástica. Para uma mola linear, a força varia proporcionalmente à deformação relativa.
- **Amortecedor (`cs`, N·s/m):** dissipa energia. No modelo viscoso linear, a força é proporcional à velocidade relativa.
- **Pneu (`kt`, N/m):** rigidez vertical equivalente entre o centro da roda e o perfil do solo.
- **Frequência natural:** frequência de oscilação livre do sistema após uma perturbação, sem força externa e, na definição não amortecida, sem dissipação.
- **Ressonância:** aumento de resposta quando a frequência dominante da excitação se aproxima de uma frequência modal. A amplitude depende do amortecimento e do acoplamento.
- **Vibração livre e forçada:** a primeira ocorre após condições iniciais sem entrada sustentada; a segunda é mantida por uma excitação, como o perfil da pista.
- **Resposta transitória:** evolução após início ou mudança da entrada. O tempo de acomodação depende dos polos/modos e da definição de faixa adotada.
- **Aderência:** capacidade de transmitir forças no contato pneu-solo. O modelo linear não resolve atrito longitudinal/lateral nem a perda de contato vertical.
- **Curso da suspensão:** deslocamento relativo `zs − zu`, associado às deformações de mola e amortecedor. A comparação com um curso físico disponível exigiria uma especificação de geometria e batentes.

### 4.2 Hipóteses

1. Movimento apenas vertical, com pequenas perturbações ao redor do equilíbrio estático.
2. `ms`, `mu`, `ks`, `cs` e `kt` são constantes e positivos.
3. Mola, amortecedor e pneu são lineares; não há atrito, folga, batente ou assimetria entre compressão e retorno.
4. O pneu mantém contato contínuo com o solo.
5. A pista é conhecida e a velocidade longitudinal é constante.
6. Condições iniciais de deslocamento e velocidade são nulas nas coordenadas relativas ao equilíbrio.

Os parâmetros padrão (`ms = 320 kg`, `mu = 40 kg`, `ks = 18.000 N/m`, `cs = 1.500 N·s/m` e `kt = 180.000 N/m`) são referências para aprendizado, não especificações universais de um automóvel.

## 5. Sistema mecânico e diagramas de corpo livre

Considere o eixo vertical positivo para cima. A mola e o amortecedor atuam sobre a diferença de deslocamento e velocidade entre carroceria e roda. O pneu atua sobre a roda em função de `zu − zr`.

### 5.1 Corpo livre da carroceria

Força da mola e do amortecedor sobre `ms`:


```math
F_{s\to m_s}=-k_s(z_s-z_u)-c_s(\dot z_s-\dot z_u).
```


Aplicando a segunda lei de Newton no eixo vertical e trabalhando com deslocamentos relativos ao equilíbrio, o peso e a carga estática se cancelam. Logo:


```math
m_s\ddot z_s=-k_s(z_s-z_u)-c_s(\dot z_s-\dot z_u).
```


### 5.2 Corpo livre da roda

A mola e o amortecedor exercem forças iguais e opostas às aplicadas na carroceria. A força vertical do pneu no modelo linear é `−kt(zu − zr)`. Portanto:


```math
m_u\ddot z_u=k_s(z_s-z_u)+c_s(\dot z_s-\dot z_u)-k_t(z_u-z_r).
```


### 5.3 Instruções para desenhar no caderno

**Desenho 1 — suspensão automotiva simplificada:** comece com uma linha horizontal para o solo. Desenhe a roda como círculo, o pneu ao redor, um braço entre cubo e carroceria, e a carroceria como bloco acima. Entre roda e carroceria desenhe a mola helicoidal e o amortecedor telescópico em paralelo. Identifique cubo, pneu, solo e elementos; indique que a figura é esquemática e não está em escala.

**Desenho 2 — modelo de quarto de veículo:** empilhe o bloco `ms` sobre o bloco `mu`. Entre eles desenhe `ks` e `cs` em paralelo; ligue `mu` ao perfil de pista `zr` por `kt`. Use setas para cima `zs`, `zu` e `zr`. Ao lado, escreva as duas equações da Seção 5. Não desenhe rodas adicionais: o modelo representa um canto do veículo.

**Desenho 3 — diagramas de corpo livre:** isole primeiro `ms`, desenhe `−ks(zs−zu)` e `−cs(żs−żu)` apontando conforme o sinal instantâneo das deformações/velocidades. Em outro quadro, isole `mu` e desenhe as forças opostas da suspensão e `−kt(zu−zr)` do pneu. Escreva `ΣF = m a` para cada massa. As setas são forças algébricas; seus sentidos podem inverter conforme o estado.

**Desenho 4 — fluxograma do programa:** desenhe caixas ligadas por setas nesta ordem: parâmetros e unidades → perfil da pista `zr(x)` → conversão de velocidade e `x(t)` → integração das EDOs → cálculo das métricas → gráficos e tabela → interpretação/exportação. Anote sob a integração: `solve_ivp` e condições iniciais nulas.

## 6. Modelo matemático

### 6.1 Equações em coordenadas


```math
\begin{aligned} m_s\ddot z_s + c_s(\dot z_s-\dot z_u)+k_s(z_s-z_u)&=0,\\ m_u\ddot z_u + c_s(\dot z_u-\dot z_s)+k_s(z_u-z_s)+k_t(z_u-z_r)&=0. \end{aligned}
```


O termo `ks(zs − zu)` é a força elástica da suspensão; `cs(żs − żu)` é a força viscosa relativa; `kt(zu − zr)` é a deformação vertical dinâmica do pneu. Os sinais garantem forças restauradoras e ação-reação entre as duas massas.

### 6.2 Forma matricial

Para `q = [zs, zu]ᵀ`:


```math
\mathbf M\ddot{\mathbf q}+\mathbf C\dot{\mathbf q}+\mathbf K\mathbf q=\mathbf f_r,
```



```math
\mathbf M=\begin{bmatrix}m_s&0\\0&m_u\end{bmatrix},\quad \mathbf C=\begin{bmatrix}c_s&-c_s\\-c_s&c_s\end{bmatrix},\quad \mathbf K=\begin{bmatrix}k_s&-k_s\\-k_s&k_s+k_t\end{bmatrix},\quad \mathbf f_r=\begin{bmatrix}0\\k_tz_r\end{bmatrix}.
```


`M` tem unidade kg, `C` N·s/m, `K` N/m e `fr` N. A formulação resulta de reunir os coeficientes de deslocamento, velocidade e aceleração nas duas equações de Newton.

### 6.3 Frequências naturais e rigidez

Sem amortecimento e sem excitação, procure uma solução harmônica `q = φ exp(iωt)`. Obtém-se:


```math
\det(\mathbf K-\omega^2\mathbf M)=0.
```


O código calcula os autovalores de `M⁻¹K` e converte `ω` para `f = ω/(2π)`. As estimativas desacopladas ajudam a interpretar os modos:


```math
f_{s,aprox}\approx\frac{1}{2\pi}\sqrt{\frac{k_s}{m_s}},\qquad f_{u,aprox}\approx\frac{1}{2\pi}\sqrt{\frac{k_s+k_t}{m_u}}.
```


Com os parâmetros de referência, as estimativas desacopladas são aproximadamente `1,19 Hz` e `11,20 Hz`. O cálculo acoplado exibido pelo programa é o resultado a preferir. Em geral, maior rigidez eleva a frequência natural associada, embora o acoplamento altere ambos os modos.

### 6.4 Amortecimento e acomodação

Para um oscilador de um grau de liberdade, a razão de amortecimento é `ζ = c/(2√(km))`. Em um sistema subamortecido, uma estimativa comum para o tempo de acomodação a 2% é `Ts ≈ 4/(ζωn)`. É uma aproximação de modo único; a suspensão tem dois modos acoplados. No simulador, o tempo é calculado diretamente: após o final da pista, encontra-se o primeiro instante em que `|zs|` entra e permanece até o final dentro de 2% do pico absoluto de `zs`. Se a pista for contínua ou a simulação terminar antes disso, o valor é indefinido.

## 7. Modelagem da pista

A distância percorrida é `x(t) = v t`, com `v = v_km/h / 3,6` em m/s. Para 30 km/h, `v ≈ 8,33 m/s`; uma lombada de 2 m é atravessada em aproximadamente `0,24 s`. Duplicar a velocidade reduz pela metade a duração espacial do encontro e aumenta a frequência temporal aparente das irregularidades.

- **Lombada:** pulso cossenoidal suave `zr = h[1−cos(2πξ/L)]/2`, para `0 ≤ ξ ≤ L`, zero fora do obstáculo. Início e fim têm deslocamento e inclinação nulos.
- **Buraco:** mesmo perfil com amplitude negativa. Se a roda deveria perder contato, o modelo continua calculando uma força elástica fictícia; interpretar o resultado nessa condição exige cautela.
- **Estrada irregular:** sequência determinística de oito pulsos cossenoidais com sinais e amplitudes pseudoaleatórios definidos por uma semente reproduzível. Isso é um perfil didático, não uma realização estatística de uma classe de rugosidade normalizada.
- **Pista senoidal:** `zr = h sen(2πξ/λ)`, para `ξ ≥ 0`, com comprimento de onda `λ`. Como a entrada permanece ativa, não se define acomodação pós-evento.

No app, a primeira irregularidade começa a 2 m à frente, para que as condições iniciais ocorram antes da entrada da pista. O início da senoide é abrupto e pode gerar transitório de partida; a região posterior representa o regime periódico.

## 8. Metodologia computacional

O estado integrado é `[zs, żs, zu, żu]`. As equações são reescritas como quatro EDOs de primeira ordem e integradas pelo método `RK45` adaptativo de `scipy.integrate.solve_ivp`. A tolerância relativa é `10⁻⁷`, a absoluta `10⁻⁹`, e o passo máximo é limitado pelo inverso da frequência de amostragem escolhida. A amostragem define os instantes de saída; tolerâncias e passo máximo também influenciam a integração interna.

O código está separado no pacote `suspensao` — `pista.py` (entrada), `modelo.py` (parâmetros, matrizes e integração), `indicadores.py` (métricas) e `estudos.py` (comparações) —, no pacote `interface` (gráficos e animação) e em `app.py` (painel). O notebook `notebooks/experimento_suspensao.ipynb` oferece uma sequência para exploração programática.

### 8.1 Indicadores

- `a_RMS = sqrt(mean(as²))`, em m/s²: intensidade quadrática média da aceleração vertical na janela simulada.
- `max |as|`, em m/s²: pico absoluto de aceleração.
- `max |zs|` e `max |zu|`, em m: picos de deslocamento em relação ao equilíbrio.
- `max |zs − zu|`, em m: maior curso relativo solicitado pelo modelo.
- `max |zu − zr|`, em m: maior deflexão dinâmica do pneu.
- Tempo de acomodação: regra de 2% explicada na Seção 6.4, em segundos após a excitação terminar.

A aceleração RMS simples não contém ponderação em frequência, localização do assento, orientação, duração/exposição nem outras condições requeridas em avaliações de vibração de corpo inteiro. Portanto, não a classifique como nota normativa de conforto humano.

### 8.2 Comparação de configurações

São usadas três rigidezes (14, 18 e 24 kN/m) e três amortecimentos (0,75, 1,50 e 2,25 kN·s/m), formando nove combinações. Massa, pista, velocidade e condições iniciais permanecem iguais. O CSV lista os indicadores calculados para cada simulação.

O painel mostra cada indicador separadamente em um mapa de calor. Para oferecer um resumo, também calcula um score exploratório: normaliza por min–max a RMS, o pico, o curso e a deflexão do pneu e combina as quatro parcelas com pesos iguais. A escolha de pesos é uma convenção pedagógica; não representa um padrão da indústria. Interprete primeiro cada métrica, depois o score.

## 9. Resultados e discussão

Execute `streamlit run app.py` para alterar os cenários. A execução de referência registrada abaixo usa `ms=320 kg`, `mu=40 kg`, `ks=18.000 N/m`, `cs=1.500 N·s/m`, `kt=180.000 N/m`, `30 km/h`, lombada de `0,05 m × 2,0 m`, início da lombada a `2 m`, janela de `6 s` e `500 Hz`.

Para esse cenário, o programa calculou frequências naturais acopladas de **1,1375 Hz** e **11,2034 Hz**. A resposta base apresentou aceleração RMS **0,6610 m/s²**, pico de aceleração **4,4985 m/s²**, deslocamento máximo da carroceria **35,33 mm**, deslocamento máximo da roda **52,06 mm**, curso máximo **38,33 mm**, deflexão máxima do pneu **9,04 mm** e acomodação **1,904 s** após o fim da lombada.

| Mola / amortecimento | RMS carroceria (m/s²) | Pico aceleração (m/s²) | Curso máx. (mm) | Deflexão pneu máx. (mm) | Movimento roda máx. (mm) | Acomodação (s) | Score |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Macia / baixo | 0,4682 | 2,9894 | 43,27 | 7,61 | 51,27 | 3,672 | 0,250 |
| Intermediária / baixo | 0,5868 | 3,2872 | 41,80 | 7,67 | 50,36 | 4,066 | 0,296 |
| Macia / intermediário | 0,5996 | 4,2099 | 39,53 | 8,95 | 52,77 | 1,704 | 0,363 |
| Rígida / baixo | 0,7911 | 3,7298 | 39,75 | 7,78 | **49,11** | 4,324 | 0,386 |
| Intermediária / intermediário | 0,6610 | 4,4985 | 38,33 | 9,04 | 52,06 | 1,904 | 0,386 |
| Rígida / intermediário | 0,7758 | 5,0349 | 37,69 | 9,19 | 51,09 | 2,040 | 0,476 |
| Macia / elevado | 0,7909 | 6,0732 | 36,28 | 11,87 | 54,04 | 1,148 | 0,655 |
| Intermediária / elevado | 0,8287 | 6,2846 | **35,28** | 11,96 | 53,46 | **1,066** | 0,665 |
| Rígida / elevado | 0,9014 | 6,6776 | 37,00 | 12,27 | 52,67 | 1,268 | 0,804 |

Nesta lombada e com essa janela, a configuração **macia / amortecimento baixo** minimizou aceleração RMS, pico de aceleração, deflexão do pneu e score combinado. **Rígida / baixo** teve o menor deslocamento máximo da roda. **Intermediária / elevado** teve o menor curso e o menor tempo de acomodação. Esses resultados mostram que o melhor ajuste depende do critério: a resposta com menor aceleração demorou mais a acomodar do que os cenários com amortecimento elevado.

Na comparação de velocidade para a suspensão intermediária e amortecimento de referência, a RMS foi `0,6568`, `0,6610` e `0,9282 m/s²` a 15, 30 e 60 km/h; o pico foi `3,3717`, `4,4985` e `9,8415 m/s²`. A mudança não é apenas um fator de escala: a duração de encontro com a lombada muda e altera a excitação dinâmica.

Na comparação do amortecimento (mesma mola intermediária), elevar `cs` de 750 para 2.250 N·s/m reduziu o curso máximo de `41,80` para `35,28 mm` e o tempo de acomodação de `4,066` para `1,066 s`, enquanto RMS aumentou de `0,5868` para `0,8287 m/s²` e o pico aumentou de `3,2872` para `6,2846 m/s²` nesse caso específico.

Os números das nove configurações, com precisão completa, estão em [`data/referencia_nove_configuracoes.csv`](../data/referencia_nove_configuracoes.csv). As séries temporais podem ser exportadas em CSV na aba **Dados** do painel.

![Painel com a resposta da pista, da roda e da carroceria](img/visao-geral.png)

![Comparação das nove configurações](img/analise.png)

Ao discutir outros cenários, explique qual configuração minimizou cada métrica e se houve troca entre conforto simplificado, curso e resposta da roda. Não conclua que “mais rígido” ou “mais amortecido” é sempre melhor: o efeito depende da pista, velocidade, massa e critério observado.

## 10. Validação e testes

Os testes automatizados em `tests/` verificam: a reprodução dos valores deste relatório e das nove configurações de referência; as frequências naturais; o equilíbrio `Mq̈ + Cq̇ + Kq = f` em todos os instantes; a amplitude em regime senoidal contra a solução analítica; a convergência com a amostragem; a simetria entre lombada e buraco; as condições iniciais nulas; os casos em que a acomodação é indefinida; e a recusa de parâmetros inválidos. O painel também é executado de ponta a ponta nos quatro tipos de pista.

Essas verificações são testes de software e consistência do modelo, não validação contra um ensaio físico. Uma validação experimental futura exigiria veículo/bancada instrumentados, parâmetros identificados, sensores calibrados, condições de pista documentadas e comparação quantitativa entre séries simuladas e medidas.

## 11. Limitações e melhorias futuras

As hipóteses lineares deixam de representar corretamente amortecedores dependentes da velocidade, mola progressiva, batentes, atrito, histerese, variação da carga, geometria de suspensão, inclinação longitudinal, arfagem/rolagem, acoplamento das quatro rodas, frenagem, forças laterais e perda de contato do pneu. Também não há modelo de ocupante ou assento. Melhorias possíveis incluem contato unilateral com força do pneu truncada em zero, parâmetros não lineares, modelo de meio veículo com arfagem, perfis aleatórios ISO 8608 com PSD documentada, filtro de ponderação humana para uma análise específica, análise paramétrica e comparação com medições.

## 12. Conclusão

O projeto combina um modelo mecânico interpretável, integração numérica, visualização e comparação reproduzível. A principal aprendizagem é observar que a suspensão precisa ser avaliada por várias saídas ao mesmo tempo: aceleração da carroceria, curso e movimento/deflexão da roda podem favorecer configurações diferentes. As conclusões são válidas dentro das hipóteses declaradas e dos parâmetros utilizados; não devem ser transferidas diretamente a um veículo real sem identificação e validação.

## Referências

1. BALIKE, K. P.; RAKHEJA, S.; STIHARU, I. **Development of kineto-dynamic quarter-car model for synthesis of a double wishbone suspension.** *Vehicle System Dynamics*, v. 49, n. 1–2, p. 107–128, 2011. DOI: [10.1080/00423110903401905](https://doi.org/10.1080/00423110903401905).
2. SHELKE, G. D.; MITRA, A. C.; VARUDE, V. R. **Validation of Simulation and Analytical Model of Nonlinear Passive Vehicle Suspension System for Quarter Car.** *Materials Today: Proceedings*, v. 5, n. 9, p. 19294–19302, 2018. DOI: [10.1016/j.matpr.2018.06.288](https://doi.org/10.1016/j.matpr.2018.06.288).
3. INTERNATIONAL ORGANIZATION FOR STANDARDIZATION. **ISO 2631-1:1997: Mechanical vibration and shock — Evaluation of human exposure to whole-body vibration — Part 1: General requirements.** [Página oficial da ISO](https://www.iso.org/standard/7612.html).
4. SCIPY DEVELOPERS. **`scipy.integrate.solve_ivp`** **documentation.** [Documentação oficial](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html).
5. STREAMLIT, INC. **Streamlit documentation.** [Documentação oficial](https://docs.streamlit.io/).

## 13. O que anotar no caderno

1. Definições, símbolos e unidades de `ms`, `mu`, `ks`, `cs`, `kt`, `zs`, `zu` e `zr`.
2. As duas equações, com a convenção do eixo vertical positivo para cima.
3. As matrizes `M`, `C`, `K` e o vetor de entrada `fr`.
4. Conversão de 30 km/h para m/s e duração de travessia de 2 m.
5. Gráfico comparando pista, carroceria e roda; marque o instante do obstáculo.
6. Valores do CSV de cada cenário e qual métrica cada um minimizou.
7. Hipóteses e um exemplo em que contato contínuo do pneu deixa de ser plausível.
8. Uma proposta de melhoria do modelo e quais dados seriam necessários para validá-la.
