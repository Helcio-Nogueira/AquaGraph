"""TUI-01: textos de ajuda das Telas 1 e 2 num só lugar — apenas apresentação.

Cada texto diz o que o elemento mostra e o que ele não é (docs/produto.md §6).
Limiares e valores citados são lidos das constantes dos serviços no momento da
chamada: se um limiar mudar no serviço, a ajuda acompanha. Nada é calculado aqui.
Valores sem constante no código são citados com a decisão de origem: velocidade de
30 ou 60 s por hora simulada (DEC-028) e horizonte de 12 meses do F07 (DEC-025).
"""
import streamlit as st

from src.services import attention_service, priority_service, risk_monitor, scenario_diff, scenario_service
from src.services import sensor_evaluation as sensors
from src.simulation import scenario_runner
from src.ui import theme, ui_state

GUIDE_LABEL = "Como ler esta tela"
GLOSSARY_LABEL = "Glossário"
EXPLAINER_PREFIX = "O que significa? · "
CATEGORY_NAMES = {"critica": "crítica", "alta": "alta", "media": "média", "baixa": "baixa",
                  "insignificante": "insignificante"}


def _n(value) -> str:
    """Número em pt-BR sem zeros supérfluos: 10, 0,5, 0,001."""
    return f"{value:g}".replace(".", ",")


def _one(value) -> str:
    """Uma casa decimal, como nos campos da tela: 0,5 e 1,0."""
    return theme.number(value, 1)


def _hours(seconds: int) -> int:
    return seconds // 3600


# ------------------------------------------------------------------ topo das telas

def monitoring_guide() -> str:
    return f"""**Para que serve.** Acompanhar a rede Net3 hora a hora: onde a pressão caiu, o que pede atenção \
agora e quais trechos merecem manutenção preventiva.

**Como ler, passo a passo**
1. Cabeçalho: confira se a reprodução está ao vivo e qual amostra (hora simulada) está na tela.
2. Situações mais críticas: leia o nível da avaliação agendada e a faixa das últimas amostras avaliadas.
3. Mapa e área de busca (ao lado do mapa): veja o nó com a maior queda de pressão e os trechos candidatos. \
Ligue a camada F07 para ver a prioridade preventiva; as listas Top 5 gravadas ficam logo abaixo do mapa.
4. Clique numa tubulação do mapa, ou escolha na lista, para abrir a ficha rápida e a evolução do trecho.
5. Para testar uma hipótese, use **Simular intervenção a partir deste instante**. A Tela 2 abre com esse \
trecho e essa amostra.

**O que é sintético ou simulado**
- Rede Net3: modelo de exemplo do EPANET, usado como setor único.
- Pressões e vazões: simulação WNTR/EPANET entregue hora a hora por uma reprodução (replay). Não é \
telemetria real.
- Material, ano de instalação e histórico dos trechos: cadastro mock.

**O que não é**
- Ponto de atenção, queda de pressão e nível agendado são anomalias para investigar. Nenhum deles confirma \
vazamento: a série Net3 não tem vazamento injetado, e as quedas vêm de demanda e de bombas.
- Os limiares de {_n(risk_monitor.ATTENTION_MCA)} e {_n(risk_monitor.TEAM_MCA)} mca dos níveis são \
declarados, sem calibração.
- O índice F07 ordena trechos para manutenção preventiva. Não é probabilidade de falha.
- Prioridade de ocorrência (agora) e prioridade preventiva (12 meses) ficam em listas separadas e não se \
somam."""


def simulation_guide() -> str:
    return f"""**Para que serve.** Testar uma hipótese "e se" a partir do instante fixado na Tela 1: manobra de \
bomba, vazamento hipotético num trecho ou sensores novos (virtuais).

**Como ler, passo a passo**
1. Origem fixada: confira o trecho, a amostra e o instante copiados da Tela 1.
2. Escolha o tipo de intervenção e o horizonte comparado (0 a {scenario_runner.MAX_HORIZON_H} h depois da \
origem).
3. Leia a revisão da hipótese e clique em executar. Nada é calculado antes disso.
4. Leia as verificações, os cartões referência × alternativa, ΔP e ΔQ, o mapa de ΔP, as tabelas e as curvas.
5. Mude o instante comparado para ver outra hora. Para outra origem, volte ao monitoramento e simule de novo.

**O que é simulado**
- Tudo nesta tela: duas simulações WNTR/EPANET 2.2 da rede Net3, a partir da amostra liberada.
- Nada é medido e nada é gravado no banco. O resultado fica só nesta sessão.

**O que não é**
- O cenário não altera a Tela 1: reprodução, amostras e mapa do monitoramento seguem iguais.
- O resultado não treina nem alimenta o F07.
- Um sensor virtual não muda a rede: só lê a pressão ou a vazão já simuladas.
- Pressão negativa mostra hipótese fora da validade do modelo, não falta d'água comprovada.
- Os limiares do instrumento ({_one(sensors.DEFAULT_PRESSURE_THRESHOLD_MCA)} mca e \
{_one(sensors.DEFAULT_FLOW_THRESHOLD_LS)} L/s, padrão) são assumidos, não medidos."""


def glossary() -> list[tuple[str, str]]:
    """(termo, explicação) na ordem de leitura: unidades, rede, dados, análises e Tela 2."""
    return [
        ("mca (metro de coluna d'água)", "Unidade de pressão: a pressão de uma coluna de água de 1 m de altura. "
         "10 mca ≈ 1 bar (1 mca ≈ 0,1 bar)."),
        ("L/s", "Litros por segundo: vazão, a quantidade de água que passa num trecho. Vazão negativa = água "
         "correndo do nó final para o nó inicial do trecho."),
        ("m/s", "Metros por segundo: velocidade da água dentro do tubo."),
        ("ΔP", "Diferença de pressão em mca: alternativa − referência. Negativo = a pressão caiu na alternativa."),
        ("ΔQ", "Diferença de vazão em L/s: alternativa − referência. Negativo = valor menor na alternativa."),
        ("Net3", "Rede de exemplo distribuída com o EPANET. No MVP é o setor único de demonstração (DEC-016)."),
        ("EPANET / WNTR", "EPANET é o motor que calcula pressões e vazões da rede. WNTR é a biblioteca Python "
         "que roda o EPANET 2.2 no AquaGraph."),
        ("Junção / nó", "Ponto onde tubos se encontram ou há consumo. A pressão é lida nos nós. Tanques e "
         "reservatórios também são nós."),
        ("Trecho / ligação", "Elemento entre dois nós. Trecho = tubulação. Ligação inclui tubulações, bombas e "
         "válvulas. A vazão é lida nas ligações."),
        ("Reprodução (replay) / amostra liberada", "A reprodução entrega a série simulada da Net3 uma hora por "
         "vez, como se fosse ao vivo: 1 hora simulada a cada 30 ou 60 s reais (DEC-028). Cada hora entregue é "
         "uma amostra liberada; as futuras ficam ocultas."),
        ("Snapshot", "A foto que a Tela 1 mostra: uma amostra liberada com o cadastro e o histórico até ela. "
         "Mapa, ficha e painéis usam o mesmo snapshot."),
        ("Mock", "Dado inventado para teste e identificado como tal, como material, ano e histórico dos trechos. "
         "Não é cadastro real."),
        ("Avaliação agendada", "Cálculo que o serviço da demonstração roda sozinho a cada amostra liberada e "
         "grava no banco. A Tela 1 só lê o resultado."),
        ("Heurística", "Regra declarada à mão, com pesos e limiares escolhidos, não aprendidos de dados. Serve "
         "para demonstrar e ordenar; não é modelo treinado nem calibrado."),
        ("F07", "Priorização preventiva: ordena trechos para manutenção nos próximos 12 meses."),
        ("Incerteza cadastral", "Quanto o cadastro do trecho é confiável: baixa, média, alta ou indeterminada "
         "(DEC-014). Cadastro incompleto não reduz a prioridade."),
        ("Imputação conservadora", f"Quando falta um fator, o F07 usa o pior valor "
         f"({theme.number(priority_service.CONSERVATIVE, 1)}) e soma {_n(priority_service.UNCERTAINTY_STEP)} "
         "por fator crítico ausente, para não esconder risco."),
        ("Fila RF experimental", "Ordem dada por um modelo Random Forest treinado só com dados sintéticos. "
         "É experimento: não foi validado em operação nem calibrado."),
        ("Referência × alternativa", "Referência = a rede sem mudança. Alternativa = a mesma rede com a "
         "intervenção. As duas são simuladas desde o início da série e só diferem a partir da origem."),
        ("Horizonte", f"Período coberto pela comparação, em horas depois da origem: 0 a "
         f"{scenario_runner.MAX_HORIZON_H} h, de {_hours(scenario_runner.STEP_S)} em "
         f"{_hours(scenario_runner.STEP_S)} h. No F07, 12 meses."),
        ("Demand-driven", "Modo de cálculo em que o modelo entrega toda a demanda pedida, mesmo sem pressão "
         "suficiente. Por isso pode aparecer pressão negativa."),
        ("Sensor virtual", "Ponto onde se imagina instalar um medidor: pressão num nó ou vazão num trecho. Só lê "
         "valores simulados; não muda a rede."),
        ("H1 × H2", "As duas hipóteses simuladas na avaliação de sensores. O sensor tem ganho quando a diferença "
         "entre elas passa do limiar do instrumento."),
        ("Limiar do instrumento", f"Menor diferença que o medidor distingue do ruído. Assumido: "
         f"{_one(sensors.DEFAULT_PRESSURE_THRESHOLD_MCA)} mca para pressão e "
         f"{_one(sensors.DEFAULT_FLOW_THRESHOLD_LS)} L/s para vazão, ajustável na tela até o piso de "
         f"{_n(sensors.MIN_PRESSURE_THRESHOLD_MCA)} mca / {_n(sensors.MIN_FLOW_THRESHOLD_LS)} L/s (DEC-030)."),
    ]


def glossary_markdown() -> str:
    return "\n".join(f"- **{term}** — {text}" for term, text in glossary())


def render_screen_help(screen: str, columns=None) -> None:
    """Topo das telas: “Como ler esta tela” e “Glossário”, fechados por padrão.

    `columns`: duas colunas já criadas (a Tela 1 põe as opções técnicas na mesma linha); sem elas, cria duas.
    Expanders com estado no servidor (`ui_state`): abertos, não fecham na recarga ao vivo da Tela 1.
    """
    guide, terms = columns or st.columns(2, gap="small")
    with guide:
        with ui_state.tracked_expander(GUIDE_LABEL, "exp_guide_" + screen, icon=":material/help:"):
            st.markdown(monitoring_guide() if screen == "monitoramento" else simulation_guide())
    with terms:
        with ui_state.tracked_expander(GLOSSARY_LABEL, "exp_glossary_" + screen, icon=":material/menu_book:"):
            st.markdown(glossary_markdown())


def render_explainer(topic: str, body: str, key: str = "exp_explainer_f07") -> None:
    """“O que significa?” só para textos longos; o curto vai em help= ou st.caption."""
    with ui_state.tracked_expander(EXPLAINER_PREFIX + topic, key):
        st.markdown(body)


def column_help(helps: dict[str, str], numeric: tuple[str, ...] = ()) -> dict:
    """column_config com dica no cabeçalho; colunas em `numeric` ficam numéricas (ordenação por valor)
    com formato do idioma do navegador (vírgula decimal em pt-BR)."""
    return {name: (st.column_config.NumberColumn(help=text, format="localized") if name in numeric
                   else st.column_config.Column(help=text)) for name, text in helps.items()}


# ------------------------------------------------------------------ Tela 1

KPI_PIPES = "Tubulações (Pipes) do modelo Net3."
KPI_LENGTH = "Soma das extensões do modelo Net3; não é cadastro real."
KPI_INSTANT = ("Data e hora simuladas da amostra exibida, não o relógio real. A consulta não avança o relógio "
               "da demonstração.")
REPLAY_CHOICE = ("Reprodução (replay): a série simulada da Net3 entregue uma hora por vez. Padrão: a reprodução "
                 "em execução com o serviço de reprodução ativo, a iniciada por último.")
DATASET_CHOICE = "Cadastro mock complementar (material, ano, histórico) ligado aos trechos da Net3."
REFRESH = "Carrega a última amostra liberada. Não avança o relógio."
OPEN_DETAIL = "Abre o cadastro completo, o modelo hidráulico e o histórico deste trecho."
OPEN_SCENARIO = "Abre a Tela 2 com este trecho e esta amostra fixados; a Tela 1 não é alterada."


def kpi_sample(status: dict) -> str:
    return (f"Número da hora simulada já entregue pela reprodução (0 = primeira hora). Cursor da reprodução: "
            f"{status['cursor']} · estado {status['state']}.")


def instant_line(status: dict) -> str:
    """Ajuda da linha curta "Instante exibido … · amostra N" (antes nas métricas do topo)."""
    return KPI_INSTANT + " Amostra: " + kpi_sample(status)


def follow(poll_seconds: int) -> str:
    return (f"Liga a atualização automática: a cada ~{poll_seconds} s a tela confere o cursor da reprodução e, "
            "quando sai amostra nova, recarrega mapa, ficha e painéis. Velocidade: 1 hora simulada a cada 30 ou "
            "60 s reais, escolhida ao criar a reprodução (DEC-028) e mostrada no selo do cabeçalho. Não avança "
            "o relógio. Desligado, o instante fica fixo até “Atualizar consulta”.")


def risk_panel() -> str:
    labels = risk_monitor.LEVEL_LABELS
    attention, team = _n(risk_monitor.ATTENTION_MCA), _n(risk_monitor.TEAM_MCA)
    return ("Avaliação agendada: o serviço da demonstração avalia cada amostra liberada e grava o resultado; "
            "esta tela só lê. O nível vem da maior queda de pressão de um nó em relação à média das amostras "
            f"liberadas: “{labels['monitorar']}” abaixo de {attention} mca · “{labels['atencao']}” de {attention} "
            f"a menos de {team} mca · “{labels['acionar_equipe']}” com {team} mca ou mais. Limiares sem "
            "calibração (DEC-029).")


RISK_OPERATIONAL = "Onde olhar agora: o nó da maior queda e os trechos ligados a ele (área de busca)."


def risk_preventive() -> str:
    return (f"Onde planejar manutenção: as {risk_monitor.TOP} primeiras do ranking F07 e da fila RF "
            "experimental. Não mudam o nível acima.")


def attention() -> str:
    return ("Ponto de atenção: o nó com a maior queda de pressão em relação à média das amostras já liberadas, "
            f"quando a queda chega a {_n(attention_service.DISPLAY_THRESHOLD_MCA)} mca (exige "
            f"{attention_service.MIN_RELEASED_SAMPLES} amostras ou mais). Níveis de localização: A = setor (a Net3 "
            "inteira) · B = trechos ligados a esse nó, a área de busca · C = ponto exato na tubulação, fora do "
            "escopo do MVP.")


PRIORITY_LAYER = ("Pinta cada tubulação pela categoria do índice de prioridade preventiva F07 (manutenção nos "
                  "próximos 12 meses). Não indica vazamento. Tracejado = incerteza cadastral elevada. Ligada, os "
                  "trechos candidatos da área de busca ganham um halo laranja por baixo da cor F07.")
# A legenda de cores do mapa é desenhada em chips, só do modo ativo (schematic_map.legend_items).
MAP_HINT = ("Clique na linha de uma tubulação para abrir a ficha. Cores do modo ativo nos chips acima; tipos de "
            "nó na legenda do próprio mapa.")
QUICK_CARD = ("Vazão (L/s): água que passa no trecho; negativa = do nó final para o inicial. Velocidade (m/s): "
              "rapidez da água no tubo. Pressão (mca) em cada ponta do trecho; 10 mca ≈ 1 bar. Valores do "
              "instante exibido.")
HISTORY = ("Linha cheia azul: vazão no trecho (L/s, eixo esquerdo). Pontilhada clara e tracejada cinza: pressão "
           "em cada ponta (mca, eixo direito). Eixo horizontal: dia e hora simulados.")

PRIORITY_SUMMARY = ("Índice heurístico de 0 a 1: quanto maior, mais cedo vale planejar a manutenção preventiva do "
                    "trecho. Não é probabilidade de falha nem alerta de vazamento.")
PRIORITY_EXPLAINER_TOPIC = "índice, categoria e incerteza do F07"


def _categories() -> str:
    parts, previous = [], None
    for threshold, name in priority_service.CATEGORIES:
        label = CATEGORY_NAMES.get(name, name)
        parts.append(f"{label} ≥ {_n(threshold)}" if threshold > 0 else f"{label} abaixo de {_n(previous)}")
        previous = threshold
    return " · ".join(parts)


def _weights() -> str:
    return " · ".join(f"{name} {theme.number(weight, 2)}" for name, weight in priority_service.WEIGHTS.items())


def priority_metric(name: str) -> str:
    high = next(threshold for threshold, category in priority_service.CATEGORIES if category == "alta")
    return {
        "evaluated": "Tubulações com índice F07 calculado neste snapshot.",
        "high": f"Trechos nas categorias crítica ou alta (índice ≥ {_n(high)}).",
        "elevated": (f"{priority_service.ELEVATED_BADGE}: incerteza cadastral alta ou indeterminada. Esses trechos "
                     "nunca ficam abaixo da categoria média."),
        "only_elevated": "Mostra só os trechos com incerteza cadastral alta ou indeterminada.",
        "detail": "Escolha um trecho para ver cada fator, seu valor normalizado e seu peso.",
    }[name]


def priority_explainer() -> str:
    critical = ", ".join(priority_service.CRITICAL)
    return f"""- **Índice heurístico (0 a 1):** soma ponderada de quatro fatores normalizados de 0 a 1 — \
{_weights()}. Pesos declarados, não aprendidos. Ordena os trechos; não é probabilidade de falha.
- **Categoria:** faixa do índice — {_categories()}. Incerteza alta ou indeterminada nunca fica abaixo de média.
- **Incerteza cadastral:** baixa, média, alta ou indeterminada, conforme o cadastro do trecho está completo e \
rastreável (DEC-014).
- **Fatores ausentes:** fatores sem dado no cadastro mock. Sem evento de vazamento ou rompimento registrado, o \
histórico conta como ausente: falta de registro não prova que não houve falha.
- **Imputação conservadora:** fator ausente vale {theme.number(priority_service.CONSERVATIVE, 1)}, o pior valor, \
e cada fator crítico ausente ({critical}) soma {_n(priority_service.UNCERTAINTY_STEP)}. Assim, cadastro \
incompleto nunca reduz a prioridade.
- **Horizonte de 12 meses:** período a que a prioridade se refere. O ranking não prevê data de falha."""


def priority_columns() -> dict[str, str]:
    return {
        "Índice heurístico": "0 a 1; maior = mais prioridade preventiva. Não é probabilidade de falha.",
        "Categoria": "Faixa do índice: " + _categories() + ".",
        "Incerteza cadastral": "baixa, média, alta ou indeterminada (DEC-014). Alta ou indeterminada recebe o selo.",
        "Fatores ausentes": "Fatores sem dado; recebem imputação conservadora, que nunca reduz o índice.",
        "Recomendação": "Ação sugerida pela heurística. A decisão fica com a equipe.",
    }


FACTOR_COLUMNS = {
    "Valor normalizado": "Valor do fator de 0 a 1 (1 = pior). “ausente” = sem dado; entra a imputação conservadora.",
    "Peso": "Peso declarado do fator na soma do índice.",
}

RF_QUEUE = ("Fila RF experimental: ordena trechos pelo escore de um Random Forest treinado só com dados de um "
            "gerador sintético. Trecho com fator ausente vai para o topo (atenção por ausência = 1,0), para pedir "
            "cadastro ou inspeção antes.")
RF_BUDGET = "Quantos trechos da fila mostrar, como uma capacidade de inspeção do período. Valor ilustrativo."
RF_COLUMNS = {
    "Escore RF": "Saída do modelo experimental, de 0 a 1. Não é probabilidade calibrada.",
    "Atenção por ausência": "1,0 quando falta algum fator; senão, igual ao escore RF. Define a ordem da fila.",
    "Acima do corte RF": "Escore RF maior ou igual ao corte experimental validado.",
    "Fatores ausentes": "Fatores sem dado no cadastro mock deste trecho.",
    "Ação": "Cadastro ou inspeção exploratória quando falta fator; senão, conforme o corte RF.",
}


# ------------------------------------------------------------------ Tela 2

ORIGIN = ("Origem congelada: é uma cópia do instante que a Tela 1 mostrava ao clicar em simular. A Tela 1 pode "
          "seguir liberando amostras; a simulação continua partindo daqui, para que referência e alternativa "
          "comparem a mesma situação. Para outra origem, volte ao monitoramento e simule de novo.")
ORIGIN_METRICS = {
    "pipe": "Tubulação selecionada na Tela 1. O vazamento hipotético é aplicado nela.",
    "sample": "Hora simulada liberada que serve de ponto de partida.",
    "instant": "Dia e hora simulados da amostra de origem.",
    "flow": "Vazão (L/s) lida na amostra de origem para este trecho.",
}
KIND = ("Manobra de bomba: liga ou desliga uma bomba a partir da origem. Vazamento hipotético: retira água no "
        "meio do trecho de origem. Sensores novos (virtuais): compara duas hipóteses para ver onde um medidor "
        "novo ajudaria.")
PUMP = ("Bombas do modelo Net3. “Não suportada” = bomba com controle automático que a simulação não consegue "
        "suspender só depois da origem.")
PUMP_STATUS = "Estado da bomba a partir da origem. O padrão é o oposto do estado na origem."


def leak() -> str:
    return (f"Vazão extra retirada no ponto médio do trecho a partir da origem, até "
            f"{_n(scenario_runner.MAX_LEAK_LS)} L/s. Demanda fixa (modelo demand-driven).")


def horizon(limit_h: int) -> str:
    step = _hours(scenario_runner.STEP_S)
    return (f"Quantas horas depois da origem a referência e a alternativa são comparadas, de {step} em {step} h "
            f"(0 = só o instante da origem). Vai até {scenario_runner.MAX_HORIZON_H} h, dentro da duração do "
            f"modelo Net3 ({_hours(scenario_service.MODEL_DURATION_S)} h): até {limit_h} h a partir desta origem.")


HORIZON_CAPTION = ("Horizonte comparado: por quantas horas, depois da origem, a referência e a alternativa são "
                   "simuladas e comparadas.")
REVIEW = ("Revisão da hipótese: resumo do que será simulado. Confira antes de executar; mudar qualquer escolha "
          "descarta o resultado anterior.")


def verification() -> str:
    return ("Verificações: a simulação de referência precisa reproduzir a amostra liberada (diferença de até "
            f"{_n(scenario_service.TOLERANCE_PRESSURE_MCA)} mca e {_n(scenario_service.TOLERANCE_FLOW_LS)} L/s), e as "
            "duas simulações precisam ser iguais antes da origem (até "
            f"{_n(scenario_service.PRE_ORIGIN_PRESSURE_MCA)} mca e {_n(scenario_service.PRE_ORIGIN_FLOW_LS)} L/s). Se "
            "uma falhar, o resultado é bloqueado.")


STEP = "Hora do horizonte usada nos cartões, nas métricas, no mapa e nas tabelas. +0 h = instante da origem."
REFERENCE_ALTERNATIVE = ("Referência: a rede sem intervenção. Alternativa: a mesma rede com a intervenção desde a "
                         "origem. Os cartões mostram, no instante comparado, a vazão no trecho e a pressão nas suas "
                         "pontas.")


def delta_metric(name: str) -> str:
    return {
        "flow": ("Vazão da alternativa menos a da referência no trecho de origem, no instante comparado (L/s). "
                 "Negativo = valor menor na alternativa; o sinal da vazão indica o sentido."),
        "drop": "Nó onde a pressão mais caiu com a intervenção (ΔP mais negativo), em mca.",
        "rise": "Nó onde a pressão mais subiu com a intervenção (ΔP mais positivo), em mca.",
        "nodes": (f"Quantos nós mudaram pelo menos {_n(scenario_diff.SIGNIFICANT_MCA)} mca, para mais ou para "
                  "menos."),
        "links": (f"Quantas ligações (tubulações, bombas, válvulas) mudaram pelo menos "
                  f"{_n(scenario_diff.SIGNIFICANT_LS)} L/s, para mais ou para menos."),
    }[name]


DELTAS = ("ΔP = P alternativa − P referência (mca) · ΔQ = Q alternativa − Q referência (L/s). Negativo = o valor "
          "caiu na alternativa; positivo = subiu.")
NEGATIVE_PRESSURE = ("Demand-driven: o modelo entrega toda a demanda pedida mesmo sem pressão suficiente, por isso "
                     "a pressão pode ficar negativa. Leia como sinal de que a hipótese passa do que a rede suporta.")
DELTA_MAP = ("Cada círculo é um nó. Cor: vermelho = pressão caiu na alternativa; cinza = quase sem mudança; azul = "
             "pressão subiu. Círculo maior = mudança maior. A escala é relativa: vai até o maior |ΔP| do instante "
             "(±, no título do mapa), então a mesma cor pode valer números diferentes em outro instante. Dourado: "
             "trecho de origem.")
PRESSURE_TABLE = ("Nós com as maiores mudanças de pressão no instante comparado. P ref = sem intervenção · P alt = "
                  "com intervenção · ΔP = P alt − P ref (mca). Negativo = queda.")
FLOW_TABLE = ("Ligações (tubulações, bombas, válvulas) com as maiores mudanças de vazão. ΔQ = Q alt − Q ref (L/s). "
              "Negativo = valor menor na alternativa; o sinal da vazão indica o sentido.")
PRESSURE_COLUMNS = {"P ref (mca)": "Pressão na referência, sem intervenção.",
                    "P alt (mca)": "Pressão na alternativa, com intervenção.",
                    "ΔP (mca)": "P alt − P ref. Negativo = a pressão caiu."}
FLOW_COLUMNS = {"Ligação": "Tubulação, bomba ou válvula.",
                "Q ref (L/s)": "Vazão na referência, sem intervenção.",
                "Q alt (L/s)": "Vazão na alternativa, com intervenção.",
                "ΔQ (L/s)": "Q alt − Q ref. Negativo = valor menor na alternativa."}
CURVES = ("Vazão no trecho de origem, hora a hora, da origem ao fim do horizonte. Linha cheia azul = referência; "
          "tracejada dourada = alternativa. Eixo vertical: vazão (L/s); horizontal: dia e hora simulados. Onde as "
          "linhas se afastam, a intervenção mudou a vazão.")


def exclusive(ids: list[str]) -> str:
    return ("Elementos exclusivos da alternativa (sem referência para Δ): " + ", ".join(ids) + ". São nós ou trechos "
            "criados só para simular a intervenção, como o nó do ponto médio e a metade nova do trecho no vazamento. "
            "No vazamento, o ID original é a metade de montante.")


# ------------------------------------------------------------------ Tela 2 · sensores virtuais

MODALITY = ("H1 e H2 são as duas situações simuladas. Detecção: sem evento × vazamento no trecho de origem; o "
            "sensor ajuda a perceber o vazamento. Discriminação: vazamento aqui × vazamento em outro trecho; o "
            "sensor ajuda a dizer em qual dos dois ele está.")


def sensor_leak() -> str:
    return f"Vazão do vazamento usada nas hipóteses, até {_n(scenario_runner.MAX_LEAK_LS)} L/s."


OTHER_PIPE = ("Mesma vazão nos dois trechos; trechos com controle automático, retenção ou fechados não aparecem.")
SENSOR_NODES = "Nós onde imaginar um medidor de pressão (mca). Padrão: pontas do trecho de origem."
SENSOR_PIPES = "Trechos onde imaginar um medidor de vazão (L/s). Padrão: o próprio trecho de origem."


def threshold(kind: str) -> str:
    """Padrão e piso lidos das constantes do serviço (DEC-030; piso de pressão = CA-008)."""
    if kind == "pressure":
        return (f"Menor diferença de pressão que o instrumento distingue do ruído. Padrão "
                f"{_one(sensors.DEFAULT_PRESSURE_THRESHOLD_MCA)} mca, assumido, não medido (DEC-030). Piso "
                f"{_n(sensors.MIN_PRESSURE_THRESHOLD_MCA)} mca: abaixo disso a diferença é desprezível (CA-008).")
    return (f"Menor diferença de vazão que o instrumento distingue do ruído. Padrão "
            f"{_one(sensors.DEFAULT_FLOW_THRESHOLD_LS)} L/s, assumido, não medido (DEC-030). Piso "
            f"{_n(sensors.MIN_FLOW_THRESHOLD_LS)} L/s: abaixo disso a diferença se confunde com o ruído de "
            "convergência da simulação.")


SENSOR_REVIEW = ("H1 e H2 são simuladas sem sensores, só ao executar. Os sensores só escolhem onde ler os valores; "
                 "trocá-los depois não roda nova simulação.")
NO_GAIN = "Sensores cujo maior |Δ| fica abaixo do limiar do instrumento: não ajudam a separar H1 de H2."


def gain() -> str:
    return (f"|Δ| máx. = maior diferença |H2 − H1| no horizonte. Sem ganho quando ele fica abaixo do limiar. "
            f"Ganho = |Δ| máx. ÷ ({sensors.GAIN_SATURATION_MULTIPLE} × limiar), no máximo 1. Prioridade alta com "
            f"ganho ≥ {_n(sensors.HIGH_GAIN)}, média com ganho ≥ {_n(sensors.MEDIUM_GAIN)}, baixa nos demais casos.")


SENSOR_COLUMNS = {"|Δ| máx.": "Maior diferença |H2 − H1| no horizonte, na unidade do sensor.",
                  "Limiar": "Limiar do instrumento usado nesta avaliação.",
                  "Ganho": "0 a 1. Zero quando |Δ| máx. fica abaixo do limiar.",
                  "Sem ganho": "“sim” = o sensor não distingue H1 de H2.",
                  "Prioridade": "Faixa do ganho: alta, média ou baixa."}
SENSOR_CURVES = "Linha cheia = H1; tracejada = H2. A distância vertical entre elas é o Δ que o sensor veria."


def suggestions() -> str:
    return (f"Ponto a ponto: cada junção e cada trecho da rede é avaliado sozinho, com a mesma regra de ganho; "
            f"aparecem os {sensors.SUGGESTIONS} de maior |Δ| em relação ao limiar.")
