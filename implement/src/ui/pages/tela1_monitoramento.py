"""TUI-02 / DF-03 (cap. 4 §4.5, §4.6.2 e §4.6.7; DEC-015, DEC-028, DEC-029, DEC-042, DEC-051, DEC-054): Tela 1 —
Monitoramento Operacional.

De cima para baixo (layout compacto do cap. 4 §4.6.2, para o mapa ficar acima da dobra): título e setor único; a
faixa de reprodução (fragmento de 1 s); banner e os 3 KPIs **na mesma linha**; os controles do mapa (uma camada
temática por vez em `st.segmented_control` e as sobreposições em `st.pills`) com o rótulo do esquema; o mapa pydeck
(`OrthographicView`, coordenadas de desenho, sem mapa-base) com a legenda e a lista de sensores, e, à direita, "Buscar
elemento" e o painel de detalhes por tipo (trecho, nó, sensor, ocorrência); abaixo, as abas do ciclo (cap. 4 §4.6.3:
Detecta, Localiza e investiga, Prioriza, Aprende e Pendências de integração) com o diálogo "Registrar Resultado de
Campo" (§4.6.4, aberto pela chave `ag_dialogo`); o rodapé "Fontes de dados". Nas abas, só os alertas vêm do serviço:
o resto é a demonstração visual de `src/ui/vitrine/tela1.py` (DEC-054), com selo, e o registro fica só na sessão.

A página só consulta (F5 não avança nada): chama os serviços do contexto (`ctx.consulta`, `ctx.alertas`,
`ctx.hidraulica`; no perfil `demo`, os de `src/demo/`), passa os DTOs às funções `vm_*` dos componentes e desenha. A
seleção é única e sincronizada (`sector_sync`): clique no mapa, busca, lista, banner e `?elemento=<tipo>:<id>`. No
início, grava a chave `(cursor, estado, processamento)` do que vai desenhar; a faixa refaz a página **uma vez por
amostra** (`replay_bar.deve_reexecutar`), com a mesma `key` e a mesma vista do mapa.

Nos perfis sem os serviços da Tela 1 (`memoria` e `postgres`, até as fatias do back-end que os implementam), a página
mantém o aviso honesto da casca. Cada consulta que falha vira o estado de falha do seu bloco (nunca "vazio" nem
"Normal"; CA-042), sem derrubar a tela: sem topologia, o mapa dá lugar a "Mapa indisponível…" e a lista segue.
"""

from collections.abc import Callable
import dataclasses
import html
import logging

import streamlit as st

from src.ui import state
from src.ui.components import (
    badges, cards, formatting, legend, map_layers, map_viewer, pipe_inspector, replay_bar, sector_dashboard,
    sector_sync, states, tabela, textos,
)
from src.ui.components.vm import AtributoVM, EstadoVM, RefElemento, SeloVM
from src.ui.vitrine import tela1 as vitrine


log = logging.getLogger("aquagraph.ui")

CHAVE_MAPA = "ag-mapa"
CHAVE_CONTROLES = "ag-controles-mapa"

# -- Abas do ciclo (cap. 4 §4.6.3 e §4.6.4): demonstração visual; o conteúdo de F04/F07/F08/F10/F01 vem da vitrine --

CHAVE_ABAS = "ag_aba_ciclo"
CHAVE_FILA = "ag_vitrine_fila"
CHAVE_REGISTROS = "ag_vitrine_registros"
CHAVE_REGISTRADO = "ag_vitrine_registrado"
ABA_ALERTAS = "Detecta · Alertas"
ABA_OCORRENCIAS = "Localiza e investiga · Ocorrências"
ABA_FILA = "Prioriza · Fila preventiva"
ABA_REGISTROS = "Aprende · Registros de campo"
ABA_PENDENCIAS = textos.PENDENCIAS_INTEGRACAO
ABAS = (ABA_ALERTAS, ABA_OCORRENCIAS, ABA_FILA, ABA_REGISTROS, ABA_PENDENCIAS)
PAGINA_SIMULADOR = "pages/tela2_simulacao.py"

SELO_SINTETICO = SeloVM("sintetico", textos.SELO_SINTETICO)
SELO_ILUSTRATIVO = SeloVM("ilustrativo", "Ilustrativo — demonstração visual")
SELO_EXPERIMENTAL = SeloVM("experimental", textos.SELO_EXPERIMENTAL)
SELO_NAO_CALIBRADO = SeloVM("experimental", textos.SELO_NAO_CALIBRADO)
SELO_NAO_VALIDADO = SeloVM("experimental", "Não validado")
NATUREZA_EVIDENCIA = {"relato": "Relato", "inspecao": "Inspeção", "sensor": "Sensor", "ausente": "Ausente"}


def _consultar(nome: str, funcao: Callable, *argumentos, **nomeados):
    """(resultado, falhou): a falha de uma consulta é registrada e vira o estado de falha do bloco, sem exceção."""
    try:
        return funcao(*argumentos, **nomeados), False
    except Exception:                                       # noqa: BLE001 — o bloco mostra a falha (CA-042)
        log.exception("falha numa consulta da Tela 1", extra={"evento": "ui.falha_consulta", "consulta": nome})
        return None, True


def _cabecalho() -> None:
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="bottom"):
        st.header(textos.TELA_1, anchor=False, width="content")
        st.caption(textos.SETOR, width="content")


def _casca_sem_servicos() -> None:
    """Perfis `memoria`/`postgres`: a faixa e o aviso honesto (os serviços da Tela 1 entram com o back-end)."""
    replay_bar.observar_reproducao(state.consultar_reproducao)
    states.aviso_em_construcao(textos.TELA_1_EM_CONSTRUCAO, textos.TELA_1_EM_CONSTRUCAO_DETALHE, key="tela1")


def _com_investigacao(vm):
    """DEC-054: com as abas do ciclo na tela, "Abrir Investigação" do resumo da ocorrência deixa de ser o estado honesto
    "em breve" e abre a aba de investigação (o painel vem antes das abas, então a aba ainda pode ser trocada)."""
    if vm is None or vm.ref.tipo != "ocorrencia":
        return vm
    return dataclasses.replace(vm, acoes=tuple(
        dataclasses.replace(acao, motivo_desabilitada=None) if acao.chave == "abrir_investigacao" else acao
        for acao in vm.acoes))


def _acao_do_painel(chave: str) -> None:
    if chave == "abrir_investigacao":
        st.session_state[CHAVE_ABAS] = ABA_OCORRENCIAS


def _acao_do_banner(setor) -> Callable[[str], None]:
    def acao(chave: str) -> None:
        item = setor.banner if setor is not None else None
        if item is None:                                    # "Tentar Novamente": o clique já refaz a página
            return
        if chave == "abrir_investigacao":                   # o resumo abre no painel e a aba de investigação abaixo
            sector_sync.selecionar_externamente(RefElemento("ocorrencia", item.elemento_id))
            st.session_state[CHAVE_ABAS] = ABA_OCORRENCIAS  # o banner vem antes das abas: ainda pode ser escrita
        elif chave == "ver_no_mapa":
            tipo = cards.REF_DO_ELEMENTO.get(item.elemento_tipo)
            if tipo is not None:
                sector_sync.selecionar_externamente(RefElemento(tipo, item.elemento_id))
    return acao


def _controles_do_mapa() -> tuple[str, list[str]]:
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", gap="small",
                      key=CHAVE_CONTROLES):
        with st.container(horizontal=True, vertical_alignment="center", gap="small", width="content"):
            camada = st.segmented_control(textos.ROTULO_CAMADA, options=list(textos.CAMADAS),
                                          format_func=textos.CAMADAS.__getitem__, key=sector_sync.CHAVE_CAMADA,
                                          default=sector_sync.CAMADA_PADRAO, required=True,
                                          label_visibility="collapsed")
            sobrepor = st.pills(textos.ROTULO_SOBREPOR, options=list(textos.SOBREPOSICOES),
                                format_func=textos.SOBREPOSICOES.__getitem__, selection_mode="multi",
                                key=sector_sync.CHAVE_SOBREPOSICOES, default=list(sector_sync.SOBREPOSICOES_PADRAO),
                                label_visibility="collapsed")
        st.caption(textos.ROTULO_MAPA, width="content")
    return camada or sector_sync.CAMADA_PADRAO, list(sobrepor or [])


def _locais_das_ocorrencias(consulta, alertas, selecao: RefElemento | None) -> dict[str, tuple[str, ...]]:
    """Locais relatados das ocorrências abertas (e da selecionada), pelo serviço: onde o mapa marca e centraliza."""
    ids = {alerta.elemento_id for alerta in alertas if alerta.elemento_tipo == "ocorrencia"}
    if selecao is not None and selecao.tipo == "ocorrencia":
        ids.add(selecao.id)
    locais = {}
    for ocorrencia_id in sorted(ids):
        detalhe, _ = _consultar("ocorrencia", consulta.get_occurrence_detail, ocorrencia_id)
        if detalhe is not None:
            locais[ocorrencia_id] = tuple(detalhe.localizacao_ids)
    return locais


def _mapa(consulta, setor, alertas, locais, camada: str, sobrepor: list[str]) -> None:
    topologia, _ = _consultar("topologia", consulta.get_topology)
    if topologia is None:
        states.estado(EstadoVM("falha", textos.MAPA_INDISPONIVEL, textos.FALHA_NAO_INDICA, ("tentar_novamente",)),
                      key="mapa")
        return
    instantaneo, falhou = _consultar("mapa", consulta.get_map_snapshot, camada)
    sensores = setor.sensores if setor is not None else ()
    marcas = map_layers.marcas_de_alertas(alertas, locais)
    vm = map_layers.vm_mapa(topologia, instantaneo, camada=camada, sobreposicoes=sobrepor, marcas=marcas,
                            sensores=sensores, selecao=sector_sync.selecao_atual(), locais_ocorrencia=locais,
                            alvo=sector_sync.alvo_atual())
    with st.container(key=CHAVE_MAPA):
        map_viewer.mapa_rede(vm, key=sector_sync.chave_mapa(), on_selecionar=sector_sync.ao_clicar_no_mapa)
    instante = instantaneo.instante_simulado if instantaneo is not None else None
    if instante is None and setor is not None:
        instante = setor.instante_referencia
    legenda = legend.vm_legenda(instantaneo, camada, sobreposicoes=sobrepor,
                                severidades_alerta={marca.nivel for marca in marcas},
                                status_sensores={sensor.status_comunicacao for sensor in sensores
                                                 if sensor.status_comunicacao},
                                instante=instante, falha=falhou)
    legend.legenda_mapa(legenda, key="mapa")


def _lista_de_sensores(setor) -> None:
    if setor is None:
        return
    selecao = sector_sync.selecao_atual()
    marcado = selecao.id if selecao is not None and selecao.tipo == "sensor" else None
    st.html(f'<p class="ag-overline">{textos.LISTA_SENSORES}</p>')
    tabela.tabela(sector_dashboard.vm_lista_sensores(setor.sensores), key=f"ag-lista-sensores-{marcado or 'nenhum'}",
                  on_selecionar=lambda sensor_id: sector_sync.selecionar_externamente(RefElemento("sensor", sensor_id)),
                  selecionada=marcado)


def _opcoes_de_busca(consulta, setor, locais) -> dict[str, str]:
    """Elementos selecionáveis (sensores, ocorrências abertas, nós e ligações) → rótulo `ID · tipo`."""
    opcoes = {}
    for sensor in setor.sensores if setor is not None else ():
        opcoes[sector_sync.texto_de_ref(RefElemento("sensor", sensor.id))] = textos.OPCAO_ELEMENTO.format(
            id=sensor.id, tipo=f"{textos.ELEMENTOS['sensor']} ({sensor.grandeza_observada})")
    for ocorrencia_id in locais:
        opcoes[sector_sync.texto_de_ref(RefElemento("ocorrencia", ocorrencia_id))] = textos.OPCAO_ELEMENTO.format(
            id=ocorrencia_id, tipo=textos.ELEMENTOS["ocorrencia"])
    topologia, _ = _consultar("topologia", consulta.get_topology)
    if topologia is not None:
        for elemento in (*topologia.nos, *topologia.ligacoes):
            tipo = "no" if elemento.familia == "no" else "trecho"
            opcoes[sector_sync.texto_de_ref(RefElemento(tipo, elemento.id))] = textos.OPCAO_ELEMENTO.format(
                id=elemento.id, tipo=textos.ELEMENTOS.get(elemento.tipo, elemento.tipo))
    return opcoes


def _busca(opcoes: dict[str, str]) -> None:
    """"Buscar elemento" (cap. 4 §4.5.9, operável por teclado), sincronizado com a seleção corrente."""
    selecao = sector_sync.selecao_atual()
    atual = sector_sync.texto_de_ref(selecao) if selecao is not None else None
    st.session_state[sector_sync.CHAVE_BUSCA] = atual if atual in opcoes else None

    def _ao_buscar() -> None:
        ref = sector_sync.ref_de_texto(st.session_state.get(sector_sync.CHAVE_BUSCA))
        if ref is not None and ref != sector_sync.selecao_atual():
            sector_sync.selecionar_externamente(ref)

    st.selectbox(textos.BUSCAR_ELEMENTO, options=list(opcoes), index=None, format_func=opcoes.__getitem__,
                 key=sector_sync.CHAVE_BUSCA, placeholder=textos.BUSCAR_PLACEHOLDER, on_change=_ao_buscar,
                 label_visibility="collapsed")


def _detalhe(ctx, alertas, locais):
    """(view-model, estado) do painel para a seleção corrente; o serviço diz o que existe no instante simulado."""
    selecao = sector_sync.selecao_atual()
    if selecao is None:
        return None, None
    consulta = ctx.consulta
    alertas_do_elemento = pipe_inspector.alertas_do_elemento(selecao, alertas, locais)
    try:
        if selecao.tipo == "trecho":
            detalhe = consulta.get_pipe_detail(selecao.id)
            serie = None
            if detalhe.hidraulica is not None and ctx.hidraulica is not None:
                serie, _ = _consultar("serie", ctx.hidraulica.series, selecao.id, detalhe.hidraulica.replay_id,
                                      "vazao", ate_indice=detalhe.hidraulica.indice_amostra)
            return pipe_inspector.vm_detalhe_trecho(detalhe, alertas=alertas_do_elemento, serie=serie), None
        if selecao.tipo == "no":
            return pipe_inspector.vm_detalhe_no(consulta.get_node_detail(selecao.id), alertas=alertas_do_elemento), None
        if selecao.tipo == "sensor":
            return pipe_inspector.vm_detalhe_sensor(consulta.get_sensor_detail(selecao.id),
                                                    alertas=alertas_do_elemento), None
        return pipe_inspector.vm_detalhe_ocorrencia(consulta.get_occurrence_detail(selecao.id)), None
    except LookupError:                                     # ex.: ocorrência registrada depois do instante simulado
        return None, states.vm_vazio(textos.ELEMENTO_NAO_ENCONTRADO)
    except Exception:                                       # noqa: BLE001 — o painel mostra a falha (CA-042)
        log.exception("falha no detalhe da Tela 1", extra={"evento": "ui.falha_detalhe", "elemento": selecao.id})
        return None, states.vm_falha_dados()


# -- Abas do ciclo: Detecta → Localiza e investiga → Prioriza → Aprende + Pendências (cap. 4 §4.6.3) ----------------


def _esc(texto: str) -> str:
    return html.escape(texto)


def _overline(texto: str) -> None:
    st.html(f'<p class="ag-overline">{_esc(texto)}</p>')


def _selos(*selos: SeloVM) -> None:
    st.html(f'<p class="ag-selos">{"".join(badges.html_selo(selo) for selo in selos)}</p>', width="content")


def _atributos(pares) -> None:
    """Pares (rótulo, valor); valor None → ausência canônica em itálico (nunca vazio)."""
    st.html(pipe_inspector.html_atributos(tuple(
        AtributoVM(rotulo, valor, "cadastro") if valor is not None
        else AtributoVM(rotulo, formatting.ausente("nao_informado"), "nao_informado") for rotulo, valor in pares)))


def _sinal(valor: float) -> str:
    return formatting.delta(valor, "").strip()


def _aba_alertas(alertas, falhou: bool) -> None:
    coluna_lista, coluna_f10 = st.columns([0.6, 0.4], gap="medium")
    with coluna_lista:
        _overline(textos.SECAO_ALERTAS)
        if falhou:
            states.estado(states.vm_falha_dados(), key="ciclo-alertas")
        elif not alertas:
            states.estado(states.vm_vazio("Sem alertas ativos na janela liberada"), key="ciclo-alertas")
        else:
            with st.container(border=True, gap="small", key="ag-ciclo-alertas"):
                for indice, alerta in enumerate(alertas):
                    linha = cards.vm_linha_alerta(alerta)
                    with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False,
                                      key=f"ag-ciclo-alerta-{indice}"):
                        badges.chip_status(textos.SEVERIDADES[linha.severidade], linha.severidade)
                        selo = badges.html_selo(linha.selo) if linha.selo is not None else ""
                        st.html(f'<p class="ag-sub ag-selos"><strong>{_esc(linha.tipo_rotulo)}</strong>'
                                f'<span>{_esc(linha.texto)}</span>{selo}</p>')
                        if linha.ref is not None:
                            st.button(textos.ACOES["ver_no_mapa"], key=f"ag-acao-ciclo-mapa-{indice}",
                                      type="tertiary", icon=":material/my_location:",
                                      on_click=sector_sync.selecionar_externamente, args=(linha.ref,))
    with coluna_f10, st.container(border=True, key="ag-ciclo-f10"):
        _overline("Detector experimental (F10)")
        _selos(SELO_EXPERIMENTAL, SELO_NAO_CALIBRADO)
        st.markdown(f":material/radar: **{vitrine.F10_SEM_DETECCAO}**")
        st.caption(vitrine.F10_SEM_DETECCAO_DETALHE)
        with st.expander(textos.F10_PAINEL, icon=":material/science:"):
            st.caption(vitrine.F10_EVENTO_TESTE)
            linhas = [(janela, formatting.delta(residuo, "mca", 1), formatting.com_unidade(limiar, "mca"),
                       "Sim" if alarme else "Não") for janela, residuo, limiar, alarme in vitrine.F10_JANELAS]
            tabela.tabela(tabela.vm_tabela(vitrine.F10_COLUNAS, linhas), key="ag-ciclo-f10-janelas")
            st.caption(vitrine.F10_REGRA)
            _atributos((("Candidatos", " · ".join(vitrine.F10_CANDIDATOS)),))
            st.html(f'<p class="ag-nota">{_esc(textos.F10_INSUFICIENTE)}</p>')


def _aba_ocorrencias(instante: str | None) -> None:
    ocorrencia = vitrine.OCORRENCIA
    with st.container(horizontal=True, vertical_alignment="center", gap="small"):
        st.html(f'<p class="ag-detalhe__titulo">{_esc(textos.ELEMENTOS["ocorrencia"])} {_esc(ocorrencia["id"])}'
                f' · {_esc(textos.TIPOS_OCORRENCIA[ocorrencia["tipo"]])}</p>', width="content")
        badges.chip_neutro(textos.STATUS_OCORRENCIA[ocorrencia["status"]], icone=":material/travel_explore:")
        _selos(SELO_SINTETICO, SELO_ILUSTRATIVO)
    st.caption(textos.SEPARADOR.join((ocorrencia["origem"], ocorrencia["registrada"],
                                      f'{textos.LOCAL_RELATADO} {ocorrencia["local"]}',
                                      f'Ramal {ocorrencia["ramal"]}')))
    coluna_evidencias, coluna_candidatos = st.columns([0.6, 0.4], gap="medium")
    with coluna_evidencias, st.container(border=True, height="stretch", key="ag-ciclo-evidencias"):
        _overline("Evidências")
        st.html(pipe_inspector.html_atributos(tuple(        # ausente: em itálico, como toda ausência (DEC-051)
            AtributoVM(NATUREZA_EVIDENCIA[natureza], texto, "nao_informado" if natureza == "ausente" else "cadastro")
            for natureza, texto in vitrine.EVIDENCIAS)))
    with coluna_candidatos, st.container(border=True, height="stretch", key="ag-ciclo-candidatos"):
        _overline("Trechos candidatos (não confirmados)")
        _atributos(vitrine.CANDIDATOS)
        st.html(f'<p class="ag-nota">{_esc(textos.LISTA_NAO_ORDENADA)} (sem pontuação)</p>')
    _overline("Hipóteses concorrentes (em ordem de ID, sem pontuação)")
    for coluna, hipotese in zip(st.columns(len(vitrine.HIPOTESES), gap="medium"), vitrine.HIPOTESES):
        with coluna, st.container(border=True, key=f"ag-ciclo-hipotese-{hipotese['id']}"):
            st.html(f'<p class="ag-detalhe__titulo">{_esc(hipotese["id"])} · {_esc(hipotese["titulo"])}</p>'
                    f'<p class="ag-sub ag-detalhe__sub">Cenário {_esc(hipotese["cenario"])}</p>')
            _atributos((("A favor", hipotese["favor"]), ("Contra", hipotese["contra"] or "Nenhuma registrada"),
                        ("Ausente", hipotese["ausente"])))
    avaliado = f" · avaliado até {instante}" if instante else ""
    st.markdown(f":material/info: **{textos.HIPOTESES_INDISTINGUIVEIS}**{avaliado}")
    _overline("Recomendações")
    for indice, recomendacao in enumerate(vitrine.RECOMENDACOES):
        with st.expander(recomendacao["titulo"], icon=":material/lightbulb:", expanded=indice == 0):
            _atributos((("Evidências", recomendacao["evidencias"]), ("Limitações", recomendacao["limitacoes"]),
                        ("Informações ausentes", recomendacao["ausentes"])))
    with st.container(horizontal=True, gap="small"):
        if st.button(textos.ACOES["investigar_simulador"], type="primary", icon=":material/science:",
                     key="ag-cta-ciclo-investigar"):
            # passagem de contexto para a Tela 2 (cap. 4 §4.6.6); a Tela 2 só lê com `.get` e limpa
            st.session_state["ag_contexto_simulador"] = {
                "ocorrencia": vitrine.OCORRENCIA["id"],
                "candidatos": [trecho for trecho, _ in vitrine.CANDIDATOS],
            }
            st.switch_page(PAGINA_SIMULADOR)
        st.button(textos.ACOES["registrar_campo"], icon=":material/edit_note:", key="ag-acao-ciclo-registrar-oco",
                  on_click=_abrir_registro)


def _aba_fila() -> None:
    _selos(SELO_SINTETICO, SELO_NAO_VALIDADO, SELO_ILUSTRATIVO)
    st.caption(textos.SELO_F07)
    fila = {item["trecho"]: item for item in vitrine.FILA}
    escolhido = st.session_state.get(CHAVE_FILA)
    if escolhido not in fila:
        escolhido = vitrine.FILA[0]["trecho"]
    coluna_tabela, coluna_detalhe = st.columns([0.6, 0.4], gap="medium")
    with coluna_tabela:
        linhas = [(str(posicao), item["trecho"], item["categoria"], formatting.pontuacao(item["pontuacao"]),
                   item["incerteza"], formatting.inteiro(len(item["ausentes"])))
                  for posicao, item in enumerate(vitrine.FILA, start=1)]
        vm = tabela.vm_tabela(vitrine.FILA_COLUNAS, linhas, chaves=tuple(fila), larguras=(40, 58, 72, 150, 232, 66))
        tabela.tabela(vm, key=f"ag-ciclo-fila-{escolhido}", selecionada=escolhido,
                      on_selecionar=lambda trecho: st.session_state.__setitem__(CHAVE_FILA, trecho))
    item = fila[escolhido]
    with coluna_detalhe, st.container(border=True, key="ag-ciclo-fila-detalhe"):
        st.html(f'<p class="ag-detalhe__titulo">{_esc(item["trecho"])} · {_esc(item["categoria"])}</p>')
        _atributos((("Pontuação", f'{formatting.pontuacao(item["pontuacao"])} (não calibrada)'),
                    ("Incerteza cadastral", item["incerteza"]), ("Ajuste de incerteza", _sinal(item["ajuste"])),
                    ("Consequência", item["consequencia"]), ("Recomendação", item["recomendacao"])))
        _overline("Contribuição dos fatores (ablação)")
        _atributos((fator, _sinal(contribuicao)) for fator, contribuicao in item["fatores"])
        _overline("Fatores ausentes")
        if item["ausentes"]:
            st.html(f'<p class="ag-ausente">{_esc(", ".join(item["ausentes"]))}</p>')
        else:
            st.caption("Nenhum")


def _abrir_registro() -> None:
    """§4.6.4: o diálogo é aberto por estado (`ag_dialogo`), não pelo clique; a faixa não refaz a página com ele."""
    ocorrencia_id, trecho_id = vitrine.REGISTRO_ALVO
    st.session_state[replay_bar.CHAVE_DIALOGO] = {"tipo": "registro_campo", "ids": (ocorrencia_id, trecho_id)}


def _fechar_registro() -> None:
    st.session_state.pop(replay_bar.CHAVE_DIALOGO, None)


@st.dialog(textos.ACOES["registrar_campo"], width="large", on_dismiss=_fechar_registro)
def _dialogo_registro(instante: str | None) -> None:
    ocorrencia_id, trecho_id = vitrine.REGISTRO_ALVO
    st.html(f'<p class="ag-sub">{_esc(textos.ELEMENTOS["ocorrencia"])} {_esc(ocorrencia_id)} · Trecho '
            f'{_esc(trecho_id)}</p>')
    tipo = st.segmented_control("Tipo de inspeção", options=vitrine.TIPOS_INSPECAO, default="Acústica",
                                required=True, key="ag_vitrine_tipo")
    st.caption(f"Data e hora: {instante or '—'} — data de demonstração")
    resultado = st.radio("Resultado", options=vitrine.RESULTADOS, index=None, horizontal=True,
                         key="ag_vitrine_resultado")
    observacao = st.text_area("Observação", key="ag_vitrine_observacao",
                              placeholder="Notas do inspetor — exibidas sempre como citação")
    with st.container(horizontal=True, horizontal_alignment="right", vertical_alignment="center", gap="small"):
        aviso = st.empty()                                  # sem botão desabilitado: o texto escuro do CTA sumiria
        cancelar = st.button("Cancelar", key="ag-acao-registro-cancelar")
        registrar = st.button("Registrar", type="primary", key="ag-cta-registro-registrar")
    if cancelar:
        _fechar_registro()
        st.rerun()
    if registrar and resultado is None:
        aviso.caption("Escolha o resultado para registrar.")
    elif registrar:                                         # só na sessão: nada é persistido (demonstração)
        registros = list(st.session_state.get(CHAVE_REGISTROS, ()))
        registros.insert(0, {"quando": instante or "—", "tipo": tipo, "resultado": resultado,
                             "observacao": observacao.strip()})
        st.session_state[CHAVE_REGISTROS] = registros
        st.session_state[CHAVE_REGISTRADO] = resultado
        st.session_state[CHAVE_ABAS] = ABA_REGISTROS
        _fechar_registro()
        st.rerun()


def _html_evento(quando: str, titulo: str, texto: str, citacao: str | None, *, atual: bool = False) -> str:
    classe = "ag-tl__item ag-tl__item--atual" if atual else "ag-tl__item"
    citacao_html = f'<blockquote class="ag-citacao">{_esc(citacao)}</blockquote>' if citacao else ""
    return (f'<li class="{classe}"><div class="ag-tl__quando">{_esc(quando)}</div>'
            f'<div class="ag-tl__titulo">{_esc(titulo)}</div><div class="ag-tl__texto">{_esc(texto)}</div>'
            f'{citacao_html}</li>')


def _aba_registros() -> None:
    with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center"):
        _selos(SELO_SINTETICO, SELO_ILUSTRATIVO)
        st.button(textos.ACOES["registrar_campo"], icon=":material/edit_note:", key="ag-acao-ciclo-registrar",
                  on_click=_abrir_registro)
    registrado = st.session_state.pop(CHAVE_REGISTRADO, None)
    if registrado is not None:
        st.toast("Resultado registrado nesta sessão (demonstração, sem persistência)", icon=":material/check_circle:")
        detalhe = "A ocorrência continua Em investigação."
        if registrado == "Inconclusivo":
            detalhe = f"{textos.CA_010_RECOMENDACAO} {detalhe}"
        states.estado(states.vm_concluido("Resultado de campo registrado nesta sessão", detalhe),
                      key="ciclo-registrado")
    ocorrencia_id, trecho_id = vitrine.REGISTRO_ALVO
    _overline(f"Histórico · {ocorrencia_id}")
    eventos = [_html_evento(registro["quando"], f'Inspeção {registro["tipo"].lower()} no {trecho_id} — '
                            f'{registro["resultado"].lower()}', "Registrado nesta sessão · sem persistência",
                            registro["observacao"] or None, atual=indice == 0)
               for indice, registro in enumerate(st.session_state.get(CHAVE_REGISTROS, ()))]
    eventos += [_html_evento(evento["quando"], evento["titulo"], evento["texto"], evento["citacao"],
                             atual=not eventos and indice == 0)
                for indice, evento in enumerate(vitrine.HISTORICO)]
    st.html(f'<ol class="ag-tl">{"".join(eventos)}</ol>')


def _aba_pendencias() -> None:
    lote = vitrine.LOTE
    _selos(SELO_SINTETICO, SELO_ILUSTRATIVO)
    contagens = (("Recebidos", lote["recebidos"]), ("Validados", lote["validados"]),
                 ("Rejeitados", lote["rejeitados"]), ("Em quarentena", lote["quarentena"]),
                 ("Conflitos", lote["conflitos"]))
    st.html(f'<p class="ag-overline">{_esc(lote["rotulo"])}</p><div class="ag-contagens">' + "".join(
        f'<div class="ag-contagem"><span class="ag-contagem__n">{formatting.inteiro(valor)}</span>'
        f'<span class="ag-contagem__r">{_esc(rotulo)}</span></div>' for rotulo, valor in contagens) + "</div>")
    _overline(f"Registros em quarentena · {textos.SEM_VINCULO}")
    tabela.tabela(tabela.vm_tabela(vitrine.QUARENTENA_COLUNAS, vitrine.QUARENTENA), key="ag-ciclo-quarentena")
    _overline("Conflitos de cadastro")
    tabela.tabela(tabela.vm_tabela(vitrine.CONFLITOS_COLUNAS, vitrine.CONFLITOS), key="ag-ciclo-conflitos")


def _abas_do_ciclo(alertas, falhou: bool, instante: str | None) -> None:
    """As abas do ciclo abaixo do mapa (cap. 4 §4.6.3). O diálogo de registro de campo é chamado antes das abas, em
    toda execução enquanto `ag_dialogo` existir (§4.6.4), para que o envio ainda possa trocar a aba ativa."""
    if (st.session_state.get(replay_bar.CHAVE_DIALOGO) or {}).get("tipo") == "registro_campo":
        _dialogo_registro(instante)
    alerta, ocorrencias, fila, registros, pendencias = st.tabs(list(ABAS), key=CHAVE_ABAS, on_change="rerun")
    with alerta:
        _aba_alertas(alertas, falhou)
    with ocorrencias:
        _aba_ocorrencias(instante)
    with fila:
        _aba_fila()
    with registros:
        _aba_registros()
    with pendencias:
        _aba_pendencias()


def _tela(ctx) -> None:
    consulta = ctx.consulta
    sector_sync.inicializar()
    sector_sync.aplicar_parametro_da_url()
    renderizado = state.registrar_renderizado()
    replay_bar.observar_reproducao(state.consultar_reproducao, renderizado=renderizado)

    setores, falhou = _consultar("setores", consulta.get_sectors)
    setor = None
    if setores:
        setor, falhou = _consultar("setor", consulta.get_sector_detail, setores[0].setor_id)
    alertas = []
    if setor is not None and setor.instante_referencia is not None and ctx.alertas is not None:
        alertas, _ = _consultar("alertas", ctx.alertas.derive, setor.setor_id, setor.instante_referencia)
        alertas = alertas or []
    selecao = sector_sync.selecao_atual()
    locais = _locais_das_ocorrencias(consulta, alertas, selecao)

    banner, kpis = (cards.vm_banner_falha(), None) if setor is None else sector_dashboard.vm_setor(setor)
    sector_dashboard.linha_setor(banner, kpis, on_acao=_acao_do_banner(setor))

    camada, sobrepor = _controles_do_mapa()
    coluna_mapa, coluna_detalhe = st.columns([0.68, 0.32], gap="medium")
    with coluna_detalhe:
        _busca(_opcoes_de_busca(consulta, setor, locais))
        vm, estado = _detalhe(ctx, alertas, locais)
        pipe_inspector.painel_detalhes(_com_investigacao(vm), vazio=estado, on_acao=_acao_do_painel)
    with coluna_mapa:
        _mapa(consulta, setor, alertas, locais, camada, sobrepor)
        _lista_de_sensores(setor)

    instante = None
    if setor is not None and setor.instante_referencia is not None:
        instante = formatting.instante_simulado(setor.instante_referencia)
    _abas_do_ciclo(alertas, setor is None, instante)


_cabecalho()
try:
    _contexto = state.contexto()
except Exception:                                           # noqa: BLE001 — configuração ilegível: a faixa mostra a falha
    _contexto = None
if _contexto is None or _contexto.consulta is None:
    _casca_sem_servicos()
else:
    _tela(_contexto)
badges.rodape_fontes(key="ag-fontes-tela1")
