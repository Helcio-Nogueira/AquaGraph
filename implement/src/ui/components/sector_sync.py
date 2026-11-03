"""DF-03 (cap. 4 §4.4.6, §4.5.4 e §4.6.1; CA-001): seleção única `(tipo, id)` da Tela 1, sincronizada entre o mapa,
a busca, a lista de sensores, o banner e o painel de detalhes — clique nativo × seleção externa.

Chaves de sessão (cap. 4 §4.4.6): `ag_selecao` (`RefElemento | None`), `ag_mapa_versao` (sufixo da `key` do mapa),
`ag_mapa_alvo` (elemento em que o mapa se centraliza), `ag_camada` e `ag_sobreposicoes` (controles do mapa) e
`ag_busca` (valor do "Buscar elemento").

- **Clique no mapa** (`ao_clicar_no_mapa`, callback do `st.pydeck_chart`): lê `st.session_state[chave_mapa()]`
  (`PydeckState.selection.objects[<camada>][0]`) por `ref_do_evento` (pura) e grava `ag_selecao`; clique vazio ou
  repetido limpa a seleção. A vista (key e `initial_view_state`) não muda: zoom e pan se preservam.
- **Seleção externa** (`selecionar_externamente`: busca, lista, banner, `?elemento=<tipo>:<id>`): grava `ag_selecao`,
  incrementa `ag_mapa_versao` (nova key: zera a seleção nativa, sem esmaecimento) e grava `ag_mapa_alvo` (o deck
  remonta centralizado no elemento, zoom 5).
- `ref_de_texto` / `texto_de_ref` (puras): `trecho:T-149` ⇄ `RefElemento("trecho", "T-149")` (query param e busca).

O AppTest não simula clique em pydeck: testam-se `ref_do_evento` e a injeção de `ag_selecao` (cap. 4 §4.5.4).
"""

from collections.abc import Mapping

import streamlit as st

from src.ui.components.vm import RefElemento


CHAVE_SELECAO = "ag_selecao"
CHAVE_VERSAO = "ag_mapa_versao"
CHAVE_ALVO = "ag_mapa_alvo"
CHAVE_CAMADA = "ag_camada"
CHAVE_SOBREPOSICOES = "ag_sobreposicoes"
CHAVE_BUSCA = "ag_busca"
PREFIXO_MAPA = "ag-deck"
PARAMETRO_ELEMENTO = "elemento"                           # ?elemento=<tipo>:<id> (cap. 4 §4.6.1)

TIPOS = ("no", "trecho", "sensor", "ocorrencia")
CAMADA_PADRAO = "pressao"
SOBREPOSICOES_PADRAO = ("alertas", "sensores")
CAMADAS_DE_SELECAO = ("nos", "ligacoes", "sensores")
"""Camadas `pickable` do mapa (cap. 4 §4.5.3)."""


def inicializar() -> None:
    """Valores iniciais das chaves de seleção da Tela 1 (sem sobrescrever os da sessão). A camada e as
    sobreposições **não** entram aqui: o padrão vai no `default=` dos próprios widgets (`CAMADA_PADRAO`,
    `SOBREPOSICOES_PADRAO`) — gravado por `setdefault`, o valor valia só na execução que o gravou, e uma primeira
    execução interrompida por uma reexecução (amostra nova no meio dela) fazia os controles nascerem desmarcados
    (revisão da DF-03, achado 1)."""
    st.session_state.setdefault(CHAVE_SELECAO, None)
    st.session_state.setdefault(CHAVE_VERSAO, 0)
    st.session_state.setdefault(CHAVE_ALVO, None)


def chave_mapa() -> str:
    """`key` do `st.pydeck_chart`: muda só com a seleção externa (`ag_mapa_versao`)."""
    return f"{PREFIXO_MAPA}-{st.session_state.get(CHAVE_VERSAO, 0)}"


def selecao_atual() -> RefElemento | None:
    selecao = st.session_state.get(CHAVE_SELECAO)
    return selecao if isinstance(selecao, RefElemento) else None


def alvo_atual() -> RefElemento | None:
    alvo = st.session_state.get(CHAVE_ALVO)
    return alvo if isinstance(alvo, RefElemento) else None


def ref_de_texto(texto: object) -> RefElemento | None:
    """`trecho:T-149` → `RefElemento("trecho", "T-149")`; tipo fora de `TIPOS`, ID vazio ou texto inválido → None."""
    if not isinstance(texto, str) or ":" not in texto:
        return None
    tipo, _, id_ = texto.partition(":")
    tipo, id_ = tipo.strip(), id_.strip()
    if tipo not in TIPOS or not id_ or len(id_) > 64:
        return None
    return RefElemento(tipo, id_)


def texto_de_ref(ref: RefElemento) -> str:
    return f"{ref.tipo}:{ref.id}"


def _campo(objeto, nome: str):
    if isinstance(objeto, Mapping):
        return objeto.get(nome)
    return getattr(objeto, nome, None)


def ref_do_evento(estado) -> RefElemento | None:
    """`(tipo, id)` do objeto selecionado no `PydeckState` (`selection.objects[<camada>][0]["ref"]`); nenhum objeto
    (clique vazio ou repetido, "Clear selection") → None."""
    selecao = _campo(estado, "selection") if estado is not None else None
    objetos = _campo(selecao, "objects") if selecao is not None else None
    if not objetos:
        return None
    for camada in CAMADAS_DE_SELECAO:
        for objeto in _campo(objetos, camada) or ():
            ref = ref_de_texto(_campo(objeto, "ref"))
            if ref is not None:
                return ref
    return None


def ao_clicar_no_mapa() -> None:
    """Callback do `st.pydeck_chart` (on_select): a seleção nativa vira `ag_selecao`; a vista não muda."""
    st.session_state[CHAVE_SELECAO] = ref_do_evento(st.session_state.get(chave_mapa()))


def selecionar_externamente(ref: RefElemento | None) -> None:
    """Seleção pela busca, pela lista, pelo banner ou pelo query param: o mapa remonta (nova key) centralizado."""
    st.session_state[CHAVE_SELECAO] = ref
    st.session_state[CHAVE_VERSAO] = st.session_state.get(CHAVE_VERSAO, 0) + 1
    st.session_state[CHAVE_ALVO] = ref


def aplicar_parametro_da_url() -> RefElemento | None:
    """`?elemento=<tipo>:<id>` entra por `selecionar_externamente` e sai da URL (a seleção seguinte não o reaplica).
    Valor inválido é ignorado (e também sai da URL)."""
    if PARAMETRO_ELEMENTO not in st.query_params:
        return None
    ref = ref_de_texto(st.query_params.get(PARAMETRO_ELEMENTO))
    del st.query_params[PARAMETRO_ELEMENTO]
    if ref is not None:
        selecionar_externamente(ref)
    return ref
