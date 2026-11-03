"""TUI-02 / DF-03 (cap. 4 §4.5, §4.6.2 e §4.6.7; DEC-015, DEC-028, DEC-029, DEC-042, DEC-051, DEC-054): Tela 1 —
Monitoramento Operacional.

De cima para baixo (layout compacto do cap. 4 §4.6.2, para o mapa ficar acima da dobra): título e setor único; a
faixa de reprodução (fragmento de 1 s); banner e os 3 KPIs **na mesma linha**; os controles do mapa (uma camada
temática por vez em `st.segmented_control` e as sobreposições em `st.pills`) com o rótulo do esquema; o mapa pydeck
(`OrthographicView`, coordenadas de desenho, sem mapa-base) com a legenda e a lista de sensores, e, à direita, "Buscar
elemento" e o painel de detalhes por tipo (trecho, nó, sensor, ocorrência); o rodapé "Fontes de dados".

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
import logging

import streamlit as st

from src.ui import state
from src.ui.components import (
    badges, cards, legend, map_layers, map_viewer, pipe_inspector, replay_bar, sector_dashboard, sector_sync,
    states, tabela, textos,
)
from src.ui.components.vm import EstadoVM, RefElemento


log = logging.getLogger("aquagraph.ui")

CHAVE_MAPA = "ag-mapa"
CHAVE_CONTROLES = "ag-controles-mapa"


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


def _acao_do_banner(setor) -> Callable[[str], None]:
    def acao(chave: str) -> None:
        item = setor.banner if setor is not None else None
        if item is None:                                    # "Tentar Novamente": o clique já refaz a página
            return
        if chave == "abrir_investigacao":                   # a aba de investigação entra na DF-04: o resumo abre
            sector_sync.selecionar_externamente(RefElemento("ocorrencia", item.elemento_id))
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
        pipe_inspector.painel_detalhes(vm, vazio=estado)
    with coluna_mapa:
        _mapa(consulta, setor, alertas, locais, camada, sobrepor)
        _lista_de_sensores(setor)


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
