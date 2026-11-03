"""TUI-02 / DF-06 / DF-07 (cap. 4 §4.6.5 e §4.6.6; DEC-015, DEC-043, DEC-045, DEC-046, DEC-054; CA-006, CA-007,
CA-008, CA-020 §2): Tela 2 — Simulação e Testes.

Cabeçalho com a faixa "Ambiente de testes" (os resultados não alteram a Tela 1) e a faixa de reprodução. No perfil
`demo`, a tela mostra a demonstração visual: o conteúdo vem de `src/ui/vitrine/tela2.py` (estático, sempre com o selo
`ILUSTRATIVO` e o aviso de que o cálculo oficial entra no M8, motor WNTR) até os serviços reais (cap. 6 §6.4). Nos
perfis `memoria` e `postgres`, mantém o aviso honesto da casca: nenhum cenário é executado.

- Referência até o cursor do snapshot (DEC-043); antes da primeira amostra, só a mensagem do horizonte.
- Contexto vindo da Tela 1 (§4.6.6), lido com `.get` de `ag_contexto_simulador` (ou `contexto_investigacao`) e de
  `?ocorrencia=`: cartão "Contexto: OCO-2026-001" com os cenários das hipóteses e os candidatos; `Limpar Contexto`.
- `st.segmented_control` troca os modos:
  - **Cenários operacionais (F05):** lista com estado (pendente / executado), formulário de cenário (demanda,
    vazamento por emissor, fechar tubulação, bomba), `Executar Simulação` e `Carregar Resultado Ilustrativo` (CA-006),
    ΔP/ΔQ em gráfico Altair (referência contínua × cenário tracejado, até o cursor) e tabela dos maiores Δ, parecer
    técnico (append-only com versão, na sessão);
  - **Planejamento de sensores (F06):** ≥ 2 cenários executados, sensor virtual num nó (pressão) ou trecho (vazão),
    "Ganho" ou "Sem ganho" contados em pares (nunca percentual) e a tabela dos pares.
"""

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import html

import altair as alt
import pandas as pd
import streamlit as st

from src.ui import state
from src.ui.components import badges, formatting, reading_timeline, replay_bar, states, tabela, textos
from src.ui.components.theme import TOKENS
from src.ui.components.vm import ReproducaoVM, SeloVM
from src.ui.vitrine import tela2 as vitrine


# -- Textos da página (demonstração visual) -----------------------------------------------------------------------

MODOS = {"cenarios": "Cenários operacionais", "sensores": "Planejamento de sensores"}
ROTULO_MODO = "Modo"
REFERENCIA_ATE = "Referência até {instante} ({amostra})"
SELO_ILUSTRATIVO = SeloVM("ilustrativo", "ILUSTRATIVO")
AVISO_OFICIAL = "Cálculo oficial no motor WNTR (M8)."
CONTEXTO = "Contexto: {ocorrencia}"
CONTEXTO_CENARIOS = "cenários {lista}"
CONTEXTO_CANDIDATOS = "candidatos {lista}"

TITULO_CENARIOS = "Cenários"
REFERENCIA_LINHA = "Referência · net3-reference-v1"
ROTULO_CENARIO = "Cenário em análise"
ESTADO_EXECUTADO = "Executado · Ilustrativo"
ESTADO_PENDENTE = textos.ESTADOS_CENARIO["pendente_execucao"]
HIPOTESE = "Hipótese {hipotese} da {ocorrencia}"
ROTULO_ALTERACAO = "Alteração"
ROTULO_NO, ROTULO_TRECHO, ROTULO_BOMBA = "Nó", "Trecho", "Bomba"
ROTULO_FORMA = "Forma"
ROTULO_MULTIPLICADOR = "Multiplicador"
ROTULO_ACRESCIMO = "Acréscimo (L/s)"
ROTULO_EMISSOR = "Coeficiente do emissor"
ROTULO_ACAO_BOMBA = "Ação"
ROTULO_VELOCIDADE = "Velocidade relativa"
SEM_VALVULAS = "A Net3 não possui válvulas."
CENARIO_CRIADO = "{id} criado — pendente de execução"
EXECUCAO_DEMO = "{id}: resultado ilustrativo carregado"

TITULO_RESULTADO = "Resultado"
MAIOR_DELTA = "Maior {rotulo}: **{valor}** no {elemento} · {instante}"
SEM_DELTA = "Sem {rotulo} até o cursor"
ROTULOS_DELTA = {"pressao": "ΔP", "vazao": "ΔQ"}
GRANDEZAS_DELTA = {"pressao": "ΔP nos nós", "vazao": "ΔQ nas ligações"}
TITULO_DIFERENCAS = "Diferenças até o cursor"
ROTULO_GRANDEZA = "Grandeza"
ROTULO_ELEMENTO = "Elemento"
SERIE_REFERENCIA = "Referência"
GRAFICO_TITULO = "{grandeza} no {elemento} ({unidade}) · referência × {cenario}"
GRAFICO_RESUMO = "{grandeza} no {elemento}: referência e {cenario} até {instante}."
COLUNAS_DELTAS = ("Elemento", "Maior Δ", "Referência", "Cenário", "Instante")
TITULO_PARECER = "Parecer técnico"
ROTULO_CONCLUSOES = "Conclusões"
ROTULO_LIMITACOES = "Limitações"
PARECER_NOTA = "Registro append-only: cada versão substitui a anterior sem apagá-la."
PARECER_SALVO = "Parecer de {cenario} salvo · versão {versao}"
PARECER_ULTIMA = "{cenario}: versão {versao} registrada"

TITULO_A_DISTINGUIR = "Cenários a distinguir"
ROTULO_A_DISTINGUIR = "Cenários executados (ao menos 2)"
TITULO_SENSOR = "Sensor virtual"
ROTULO_LOCAL = "Local"
NOTA_SENSOR = "O sensor virtual altera a observação, não a física."
TITULO_AVALIACAO = "Avaliação"
SENSOR_EM = "Sensor virtual de {grandeza} no {local}"
GANHO, SEM_GANHO = "Ganho", "Sem ganho"
PARES = "{k} de {n} {par} ainda não {discriminado}"
TODOS_DISCRIMINADOS = "Todos os pares já são discriminados pela instrumentação atual."
SEM_GANHO_TRECHO = ("A instalação de sensor neste trecho não melhora a discriminação entre as hipóteses "
                    "investigadas")
POUCOS_CENARIOS = "Selecione ao menos 2 cenários executados"
POUCOS_CENARIOS_DETALHE = "Execute ou carregue o resultado ilustrativo de um cenário no modo Cenários operacionais."
COLUNAS_PARES = ("Par", "Situação")
SITUACOES = {
    "ja_discriminado": "Já discriminado pela instrumentação atual",
    "passa_a_discriminar": "Passa a ser discriminado",
    "segue_indistinguivel": "Segue indistinguível",
}
MODALIDADE = "Modalidade: Investigação · Objetivo: Discriminação"

# -- Chaves de sessão e de widget ---------------------------------------------------------------------------------

# contexto gravado pela Tela 1 ("Investigar no Simulador", §4.6.6); a Tela 2 só lê (com `.get`) e limpa
CHAVES_CONTEXTO = ("ag_contexto_simulador", "contexto_investigacao")
CHAVE_MODO = "ag_t2_modo"
CHAVE_CENARIOS = "ag_t2_cenarios"
CHAVE_SELECIONADO = "ag_t2_cenario"
CHAVE_PARECERES = "ag_t2_pareceres"
CHAVE_GRANDEZA = "ag_t2_grandeza"
INICIO = datetime(formatting.DIA_1.year, formatting.DIA_1.month, formatting.DIA_1.day, tzinfo=timezone.utc)


# -- Estado da sessão ---------------------------------------------------------------------------------------------


def _cenarios() -> dict[str, vitrine.Cenario]:
    if CHAVE_CENARIOS not in st.session_state:
        st.session_state[CHAVE_CENARIOS] = {c.id: c for c in vitrine.CENARIOS_INICIAIS}
    return st.session_state[CHAVE_CENARIOS]


def _executar(cenario_id: str) -> None:
    cenarios = _cenarios()
    cenarios[cenario_id] = vitrine.executar(cenarios[cenario_id])
    st.toast(EXECUCAO_DEMO.format(id=cenario_id), icon=":material/draft:")


def _criar_cenario() -> None:
    """Callback de "Criar Cenário Alternativo": lê o formulário e acrescenta um cenário pendente."""
    estado = st.session_state
    tipo = estado.get("ag_t2_tipo", "demanda")
    cenarios = _cenarios()
    numero = len(cenarios) + 1
    if tipo in ("demanda", "emissor"):
        alvo = estado.get("ag_t2_no", vitrine.NOS_RAMAL[-1])
    elif tipo == "fechar":
        alvo = estado.get("ag_t2_trecho", vitrine.TRECHOS_RAMAL[-1])
    else:
        alvo = estado.get("ag_t2_bomba", vitrine.BOMBAS[-1])
    modo = estado.get("ag_t2_forma", "acrescimo")
    if tipo == "demanda":
        valor = estado.get("ag_t2_multiplicador", 1.2) if modo == "multiplicador" else estado.get("ag_t2_acrescimo", 5.0)
    elif tipo == "emissor":
        valor = estado.get("ag_t2_emissor", 1.0)
    else:
        valor = estado.get("ag_t2_velocidade", 1.0)
    novo = vitrine.novo_cenario(numero, tipo, alvo, valor=float(valor), modo=modo,
                                acao=estado.get("ag_t2_acao_bomba", "desligar"))
    cenarios[novo.id] = novo
    estado[CHAVE_SELECIONADO] = novo.id
    st.toast(CENARIO_CRIADO.format(id=novo.id), icon=":material/add:")


def _salvar_parecer(cenario_id: str) -> None:
    pareceres = st.session_state.setdefault(CHAVE_PARECERES, [])
    versao = sum(1 for p in pareceres if p["cenario"] == cenario_id) + 1
    pareceres.append({"cenario": cenario_id, "versao": versao,
                      "conclusoes": st.session_state.get(f"ag_t2_conclusoes_{cenario_id}", ""),
                      "limitacoes": st.session_state.get(f"ag_t2_limitacoes_{cenario_id}", "")})
    st.toast(PARECER_SALVO.format(cenario=cenario_id, versao=versao), icon=":material/history_edu:")


def _limpar_contexto() -> None:
    for chave in CHAVES_CONTEXTO:
        st.session_state.pop(chave, None)
    st.query_params.pop("ocorrencia", None)


# -- Contexto vindo da Tela 1 (§4.6.6) ----------------------------------------------------------------------------


def _campo(bruto, *nomes):
    for nome in nomes:
        valor = bruto.get(nome) if isinstance(bruto, Mapping) else getattr(bruto, nome, None)
        if valor:
            return valor
    return None


def _ids(valores) -> tuple[str, ...]:
    if not valores:
        return ()
    if isinstance(valores, str):
        return (valores,)
    return tuple(str(_campo(v, "id", "trecho_id", "elemento_id") or v) if not isinstance(v, str) else v
                 for v in valores)


def _contexto() -> tuple[str, tuple[str, ...], tuple[str, ...]] | None:
    """(ocorrência, cenários das hipóteses, candidatos) ou None. Tolera dicionário, objeto ou só o ID."""
    bruto = next((st.session_state.get(chave) for chave in CHAVES_CONTEXTO if st.session_state.get(chave)), None)
    ocorrencia = bruto if isinstance(bruto, str) else _campo(bruto, "ocorrencia", "ocorrencia_id", "id") if bruto else None
    ocorrencia = ocorrencia or st.query_params.get("ocorrencia")
    if not ocorrencia:
        return None
    ocorrencia = str(_campo(ocorrencia, "id") or ocorrencia) if not isinstance(ocorrencia, str) else ocorrencia
    da_vitrine = ocorrencia == vitrine.OCORRENCIA
    candidatos = _ids(_campo(bruto, "candidatos", "trechos_candidatos") if bruto and not isinstance(bruto, str)
                      else None) or (vitrine.CANDIDATOS if da_vitrine else ())
    cenarios = tuple(f"{c} ({h})" for c, h in vitrine.CENARIOS_DA_OCORRENCIA) if da_vitrine else ()
    return ocorrencia, cenarios, candidatos


def cartao_contexto() -> None:
    contexto = _contexto()
    if contexto is None:
        return
    ocorrencia, cenarios, candidatos = contexto
    partes = [f"**{CONTEXTO.format(ocorrencia=ocorrencia)}**"]
    if cenarios:
        partes.append(CONTEXTO_CENARIOS.format(lista=", ".join(cenarios)))
    if candidatos:
        partes.append(CONTEXTO_CANDIDATOS.format(lista=", ".join(candidatos)))
    with st.container(border=True, horizontal=True, vertical_alignment="center", key="ag-t2-contexto"):
        st.markdown(":material/link: " + textos.SEPARADOR.join(partes))
        st.button(textos.ACOES["limpar_contexto"], icon=":material/close:", type="tertiary", width="content",
                  key="ag-t2-limpar-contexto", on_click=_limpar_contexto)


# -- Peças comuns -------------------------------------------------------------------------------------------------


def _overline(texto: str) -> None:
    st.html(f'<p class="ag-overline">{html.escape(texto)}</p>')


def _selo_ilustrativo() -> None:
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.html(badges.html_selo(SELO_ILUSTRATIVO), width="content")
        st.caption(AVISO_OFICIAL, width="content")


def _instante(k: int) -> str:
    return formatting.instante_simulado(INICIO + timedelta(hours=k))


def _rotulo_cenario(cenario: vitrine.Cenario) -> str:
    return f"{cenario.id} · {cenario.titulo}"


def _valor(valor: float, unidade: str) -> str:
    return formatting.com_unidade(valor, unidade, 1)


def _delta(valor: float, unidade: str) -> str:
    return formatting.delta(valor, unidade, 2 if unidade == "mca" else 1)


# -- Modo 1: cenários operacionais (F05) --------------------------------------------------------------------------


def formulario_cenario() -> None:
    with st.expander(textos.ACOES["criar_cenario"], icon=":material/add:"):
        tipo = st.selectbox(ROTULO_ALTERACAO, list(vitrine.TIPOS_ALTERACAO), key="ag_t2_tipo",
                            format_func=vitrine.TIPOS_ALTERACAO.get)
        if tipo in ("demanda", "emissor"):
            st.selectbox(ROTULO_NO, vitrine.NOS_RAMAL, index=len(vitrine.NOS_RAMAL) - 1, key="ag_t2_no")
        if tipo == "demanda":
            forma = st.segmented_control(ROTULO_FORMA, list(vitrine.MODOS_DEMANDA), default="acrescimo",
                                         required=True, format_func=vitrine.MODOS_DEMANDA.get, key="ag_t2_forma")
            if forma == "multiplicador":
                st.number_input(ROTULO_MULTIPLICADOR, 0.0, 3.0, 1.2, 0.05, format="%.2f", key="ag_t2_multiplicador")
            else:
                st.number_input(ROTULO_ACRESCIMO, 0.0, 50.0, 5.0, 0.5, format="%.1f", key="ag_t2_acrescimo")
        elif tipo == "emissor":
            st.number_input(ROTULO_EMISSOR, 0.1, 5.0, 1.0, 0.1, format="%.1f", key="ag_t2_emissor")
        elif tipo == "fechar":
            st.selectbox(ROTULO_TRECHO, vitrine.TRECHOS_RAMAL, index=1, key="ag_t2_trecho")
        else:
            st.selectbox(ROTULO_BOMBA, vitrine.BOMBAS, index=1, key="ag_t2_bomba")
            acao = st.segmented_control(ROTULO_ACAO_BOMBA, list(vitrine.ACOES_BOMBA), default="desligar",
                                        required=True, format_func=vitrine.ACOES_BOMBA.get, key="ag_t2_acao_bomba")
            if acao == "velocidade":
                st.slider(ROTULO_VELOCIDADE, vitrine.VELOCIDADE_MIN, vitrine.VELOCIDADE_MAX, 0.8, 0.05,
                          format="%.2f", key="ag_t2_velocidade")
        st.caption(SEM_VALVULAS)
        st.button(textos.ACOES["criar_cenario"], icon=":material/add:", key="ag-t2-criar", on_click=_criar_cenario)


def lista_cenarios(cenarios: dict[str, vitrine.Cenario]) -> str:
    with st.container(border=True, key="ag-t2-cenarios"):
        _overline(TITULO_CENARIOS)
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(f"**{REFERENCIA_LINHA}**", width="content")
            st.html(badges.html_selo(SeloVM("simulado", textos.SELO_SIMULADO)), width="content")
        ids = list(cenarios)
        if st.session_state.get(CHAVE_SELECIONADO) not in ids:
            st.session_state[CHAVE_SELECIONADO] = ids[0]
        selecionado = st.radio(ROTULO_CENARIO, ids, key=CHAVE_SELECIONADO,
                               format_func=lambda id_: _rotulo_cenario(cenarios[id_]),
                               captions=[ESTADO_EXECUTADO if cenarios[id_].executado else ESTADO_PENDENTE
                                         for id_ in ids])
        formulario_cenario()
    return selecionado


def painel_resultado(cenario: vitrine.Cenario, vm: ReproducaoVM | None) -> None:
    with st.container(border=True, key="ag-t2-resultado"):
        _overline(TITULO_RESULTADO)
        st.html(f'<p class="ag-detalhe__titulo">{html.escape(_rotulo_cenario(cenario))}</p>'
                f'<p class="ag-sub ag-detalhe__sub">{html.escape(cenario.alteracao)}</p>')
        if cenario.hipotese:
            st.caption(HIPOTESE.format(hipotese=cenario.hipotese, ocorrencia=vitrine.OCORRENCIA))
        if not cenario.executado:
            def acao(_chave: str) -> None:
                _executar(cenario.id)
                st.rerun()
            states.estado(states.vm_pendente(), key="t2-resultado", on_acao=acao)
            return
        _selo_ilustrativo()
        if vm is None or vm.cursor < 0:
            states.estado(states.vm_vazio(textos.HORIZONTE_TELA_2), key="t2-horizonte")
            return
        for grandeza, rotulo in ROTULOS_DELTA.items():
            linhas = vitrine.maiores_deltas(cenario, grandeza, vm.cursor)
            if linhas:
                topo = linhas[0]
                st.markdown(MAIOR_DELTA.format(rotulo=rotulo, valor=_delta(topo.delta, topo.unidade),
                                               elemento=topo.elemento, instante=_instante(topo.indice)))
            else:
                st.caption(SEM_DELTA.format(rotulo=rotulo))


def grafico_comparacao(cenario: vitrine.Cenario, elemento: str, cursor: int) -> alt.Chart:
    grandeza, unidade, _, _ = vitrine.REFERENCIA[elemento]
    ref, cen = vitrine.serie(cenario, elemento, cursor)
    instantes = [INICIO + timedelta(hours=k) for k in range(len(ref))]
    rotulos = [textos.SEPARADOR.join((formatting.instante_simulado(t), _valor(v, unidade)))
               for t, v in zip(instantes * 2, ref + cen)]
    dados = pd.DataFrame({
        "instante": pd.to_datetime(instantes * 2, utc=True),
        "valor": list(ref + cen),
        "serie": [SERIE_REFERENCIA] * len(ref) + [cenario.id] * len(cen),
        "rotulo": rotulos,
    })
    series = [SERIE_REFERENCIA, cenario.id]
    eixo_y = f"{vitrine.GRANDEZAS[grandeza]} ({unidade})"
    return alt.Chart(dados).mark_line(strokeWidth=1.6).encode(
        x=alt.X("instante:T", title=None, scale=alt.Scale(type="utc"),
                axis=alt.Axis(labelExpr=reading_timeline.ROTULO_EIXO_X, tickCount=4, labelAngle=0,
                              labelOverlap=True, grid=False)),
        y=alt.Y("valor:Q", title=eixo_y, scale=alt.Scale(zero=False),
                axis=alt.Axis(labelExpr=reading_timeline.ROTULO_EIXO_Y, tickCount=4)),
        color=alt.Color("serie:N", scale=alt.Scale(domain=series,
                                                   range=[TOKENS["selo.simulado"], TOKENS["selo.ilustrativo"]]),
                        legend=alt.Legend(title=None, orient="top")),
        strokeDash=alt.StrokeDash("serie:N", scale=alt.Scale(domain=series, range=[[1, 0], [6, 4]]), legend=None),
        tooltip=[alt.Tooltip("serie:N", title="Série"), alt.Tooltip("rotulo:N", title=eixo_y)],
    ).properties(height=220)


def diferencas(cenario: vitrine.Cenario, cursor: int) -> None:
    with st.container(border=True, key="ag-t2-diferencas"):
        _overline(TITULO_DIFERENCAS)
        grandeza = st.segmented_control(ROTULO_GRANDEZA, list(GRANDEZAS_DELTA), default="pressao", required=True,
                                        format_func=GRANDEZAS_DELTA.get, key=CHAVE_GRANDEZA,
                                        label_visibility="collapsed")
        linhas = vitrine.maiores_deltas(cenario, grandeza, cursor)
        if not linhas:
            states.estado(states.vm_vazio(SEM_DELTA.format(rotulo=ROTULOS_DELTA[grandeza])), key="t2-sem-delta")
            return
        coluna_grafico, coluna_tabela = st.columns([0.58, 0.42], gap="medium")
        with coluna_grafico:
            elementos = [linha.elemento for linha in linhas]
            elemento = st.selectbox(ROTULO_ELEMENTO, elementos, key=f"ag_t2_elemento_{cenario.id}_{grandeza}")
            unidade = vitrine.REFERENCIA[elemento][1]
            nome = vitrine.GRANDEZAS[grandeza]
            st.altair_chart(grafico_comparacao(cenario, elemento, cursor), key=f"ag-t2-grafico-{grandeza}",
                            width="stretch",
                            alt=GRAFICO_RESUMO.format(grandeza=nome, elemento=elemento, cenario=cenario.id,
                                                      instante=_instante(cursor)))
            st.caption(GRAFICO_TITULO.format(grandeza=nome, elemento=elemento, unidade=unidade, cenario=cenario.id))
        with coluna_tabela:
            vm = tabela.vm_tabela(COLUNAS_DELTAS, [
                (linha.elemento, _delta(linha.delta, linha.unidade), _valor(linha.referencia, linha.unidade),
                 _valor(linha.cenario, linha.unidade), _instante(linha.indice)) for linha in linhas[:6]],
                chaves=[linha.elemento for linha in linhas[:6]])
            tabela.tabela(vm, key=f"ag-t2-deltas-{grandeza}")


def parecer(cenario: vitrine.Cenario) -> None:
    with st.container(border=True, key="ag-t2-parecer"):
        _overline(TITULO_PARECER)
        coluna_conclusoes, coluna_limitacoes = st.columns(2, gap="medium")
        with coluna_conclusoes:
            st.text_area(ROTULO_CONCLUSOES, key=f"ag_t2_conclusoes_{cenario.id}", height=90)
        with coluna_limitacoes:
            st.text_area(ROTULO_LIMITACOES, key=f"ag_t2_limitacoes_{cenario.id}", height=90)
        with st.container(horizontal=True, vertical_alignment="center", gap="medium"):
            st.button(textos.ACOES["salvar_parecer"], icon=":material/save:", key="ag-t2-salvar-parecer",
                      on_click=_salvar_parecer, args=(cenario.id,))
            versoes = [p for p in st.session_state.get(CHAVE_PARECERES, []) if p["cenario"] == cenario.id]
            st.caption(PARECER_ULTIMA.format(cenario=cenario.id, versao=versoes[-1]["versao"]) if versoes
                       else PARECER_NOTA)


def modo_cenarios(vm: ReproducaoVM | None) -> None:
    cenarios = _cenarios()
    coluna_lista, coluna_resultado = st.columns([0.4, 0.6], gap="medium")
    with coluna_lista:
        selecionado = lista_cenarios(cenarios)
    cenario = cenarios[selecionado]
    with coluna_resultado:
        painel_resultado(cenario, vm)
    if cenario.executado and vm is not None and vm.cursor >= 0:
        diferencas(cenario, vm.cursor)
        parecer(cenario)


# -- Modo 2: planejamento de sensores (F06) -----------------------------------------------------------------------


def _rotulo_local(local: str) -> str:
    grandeza = vitrine.REFERENCIA[local][0]
    tipo = ROTULO_NO if local in vitrine.NOS_RAMAL else ROTULO_TRECHO
    return f"{local} · {vitrine.GRANDEZAS[grandeza].lower()} ({tipo.lower()})"


def _texto_pares(k: int, n: int) -> str:
    plural = n != 1
    return PARES.format(k=k, n=n, par="pares" if plural else "par",
                        discriminado="discriminados" if plural else "discriminado")


def modo_sensores(vm: ReproducaoVM | None) -> None:
    cenarios = _cenarios()
    executados = [id_ for id_, c in cenarios.items() if c.executado]
    coluna_config, coluna_avaliacao = st.columns([0.4, 0.6], gap="medium")
    with coluna_config:
        with st.container(border=True, key="ag-t2-sensor-config"):
            _overline(TITULO_A_DISTINGUIR)
            escolhidos = st.multiselect(ROTULO_A_DISTINGUIR, executados, key="ag_t2_distinguir",
                                        default=[id_ for id_, _ in vitrine.CENARIOS_DA_OCORRENCIA if id_ in executados],
                                        format_func=lambda id_: _rotulo_cenario(cenarios[id_]))
            _overline(TITULO_SENSOR)
            local = st.selectbox(ROTULO_LOCAL, vitrine.LOCAIS_SENSOR, key="ag_t2_local",
                                 index=vitrine.LOCAIS_SENSOR.index(vitrine.SENSOR_PADRAO), format_func=_rotulo_local)
            st.caption(NOTA_SENSOR)
    with coluna_avaliacao:
        with st.container(border=True, key="ag-t2-avaliacao"):
            _overline(TITULO_AVALIACAO)
            if vm is None or vm.cursor < 0:
                states.estado(states.vm_vazio(textos.HORIZONTE_TELA_2), key="t2-sensor-horizonte")
                return
            if len(escolhidos) < 2:
                states.estado(states.vm_vazio(POUCOS_CENARIOS, POUCOS_CENARIOS_DETALHE), key="t2-poucos")
                return
            _selo_ilustrativo()
            pares = vitrine.avaliar_sensor(local, tuple(cenarios[id_] for id_ in escolhidos), vm.cursor)
            abertos = [p for p in pares if p.situacao != "ja_discriminado"]
            k = sum(1 for p in abertos if p.situacao == "passa_a_discriminar")
            grandeza = vitrine.GRANDEZAS[vitrine.REFERENCIA[local][0]].lower()
            st.html(f'<p class="ag-detalhe__titulo">{html.escape(SENSOR_EM.format(grandeza=grandeza, local=local))}'
                    f'</p>')
            with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                if k:
                    badges.chip_neutro(GANHO, icone=":material/check_circle:")
                else:
                    badges.chip_neutro(SEM_GANHO, icone=":material/remove_circle_outline:")
                st.markdown(_texto_pares(k, len(abertos)) if abertos else TODOS_DISCRIMINADOS, width="content")
            if not k and abertos:
                st.caption(textos.CA_008_SEM_GANHO if local in vitrine.NOS_RAMAL else SEM_GANHO_TRECHO)
            tabela.tabela(tabela.vm_tabela(COLUNAS_PARES, [(f"{p.a} × {p.b}", SITUACOES[p.situacao]) for p in pares],
                                           chaves=[f"{p.a}|{p.b}" for p in pares]), key="ag-t2-pares")
            st.caption(MODALIDADE)


# -- Página -------------------------------------------------------------------------------------------------------


def _perfil_demo() -> bool:
    try:
        return state.contexto().config.persistencia == "demo"
    except Exception:                                       # noqa: BLE001 — sem configuração, fica a casca
        return False


def _reproducao() -> ReproducaoVM | None:
    try:
        return state.consultar_reproducao()
    except Exception:                                       # noqa: BLE001 — a faixa mostra a falha (CA-042)
        return None


with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
    st.header(textos.TELA_2, anchor=False, width="content")
    st.badge(textos.CABECALHO_TELA_2, icon=":material/science:", color="gray")

if not _perfil_demo():
    replay_bar.observar_reproducao(state.consultar_reproducao)
    states.aviso_em_construcao(textos.TELA_2_EM_CONSTRUCAO, textos.TELA_2_EM_CONSTRUCAO_DETALHE, key="tela2")
else:
    renderizado = state.registrar_renderizado()            # antes da consulta: a página nunca fica atrás da faixa
    replay_bar.observar_reproducao(state.consultar_reproducao, renderizado=renderizado)
    reproducao = _reproducao()
    if reproducao is not None and reproducao.cursor >= 0:
        st.caption(REFERENCIA_ATE.format(instante=reproducao.instante_rotulo, amostra=reproducao.amostra_rotulo))
    cartao_contexto()
    modo = st.segmented_control(ROTULO_MODO, list(MODOS), default="cenarios", required=True,
                                format_func=MODOS.get, key=CHAVE_MODO, label_visibility="collapsed")
    if modo == "sensores":
        modo_sensores(reproducao)
    else:
        modo_cenarios(reproducao)

badges.rodape_fontes(key="ag-fontes-tela2")
