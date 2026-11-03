"""TUI-03 / DF-02 (cap. 4 §4.8; CA-006, CA-011, CA-042, CA-043, CA-046, CA-051): estados explícitos de um bloco —
vazio, carregando, executando, pendente, falha, indisponível, ilustrativo e concluído.

Nenhum zero nem vazio no lugar do dado ausente; falha nunca vira "vazio" nem "Normal" e tem borda **neutra**, não
vermelha (CA-042); as ações exigidas (ex.: CA-006, `Executar Simulação` e `Carregar Resultado Ilustrativo`) nunca são
escondidas. O componente só desenha o `EstadoVM` pronto e devolve a chave da ação clicada; quem chama o serviço é a
página (cap. 4 §4.4.2).

Construtores puros dos estados canônicos: `vm_vazio`, `vm_falha_dados`, `vm_processamento_indisponivel`,
`vm_pendente` (CA-006), `vm_ilustrativo`, `vm_executando` (CA-043), `vm_indisponivel` (CA-011/046) e `vm_concluido`.
"""

from collections.abc import Callable
import html

import streamlit as st

from src.ui.components import textos
from src.ui.components.vm import EstadoVM


ICONES = {
    "vazio": ":material/inbox:",
    "carregando": ":material/hourglass_empty:",
    "executando": ":material/play_arrow:",
    "pendente": ":material/draft:",
    "falha": ":material/error:",
    "indisponivel": ":material/info:",
    "ilustrativo": ":material/info:",
    "concluido": ":material/check_circle:",
}
"""Ícone nativo de cada estado (cap. 4 §4.2.8): sempre acompanhado do texto."""

ICONES_ACAO = {
    "tentar_novamente": ":material/refresh:",
    "ver_detalhes": ":material/info:",
    "executar_simulacao": ":material/play_arrow:",
    "carregar_ilustrativo": ":material/draft:",
}
ACOES_PRIMARIAS = frozenset({"executar_simulacao"})
"""Ações primárias (botão `primary`, key `ag-cta-<chave>`: texto escuro sobre o acento, cap. 4 §4.3.3 regra 7)."""


# -- Construtores dos estados canônicos (funções puras) -----------------------------------------------------------


def vm_vazio(titulo: str, texto: str = "") -> EstadoVM:
    """Consulta válida sem itens: um dos textos de vazio da DEC-051 (ex.: `textos.NENHUM_SENSOR`)."""
    return EstadoVM("vazio", titulo, texto)


def vm_falha_dados(*, com_detalhes: bool = False) -> EstadoVM:
    """CA-042: falha ao obter os dados — "não indica ausência de anomalia"; `Tentar Novamente` (e `Ver Detalhes`)."""
    acoes = ("tentar_novamente", "ver_detalhes") if com_detalhes else ("tentar_novamente",)
    return EstadoVM("falha", textos.FALHA_DADOS, textos.FALHA_NAO_INDICA, acoes)


def vm_processamento_indisponivel() -> EstadoVM:
    """Worker sem sinal (cap. 2 §2.7.3; achado B3 da revisão do M2): estado de **falha**, não de espera."""
    return EstadoVM("falha", textos.PROCESSAMENTO_INDISPONIVEL, textos.PROCESSAMENTO_INDISPONIVEL_DETALHE)


def vm_pendente() -> EstadoVM:
    """CA-006: cenário sem resultado — texto e as duas ações, sem número nenhum."""
    return EstadoVM("pendente", textos.RESULTADO_PENDENTE, textos.RESULTADO_PENDENTE_DETALHE,
                    ("executar_simulacao", "carregar_ilustrativo"))


def vm_ilustrativo() -> EstadoVM:
    """Resultado carregado por "Carregar Resultado Ilustrativo": selo e hachura indeléveis (F05)."""
    return EstadoVM("ilustrativo", textos.SELO_ILUSTRATIVO, textos.ILUSTRATIVO_DETALHE)


def vm_executando(*, tentativa: int, limite: int, limite_s: int, execucao: str) -> EstadoVM:
    """CA-043: tarefa em execução, com tentativa, limite e ID da execução (dados do serviço)."""
    detalhe = textos.EXECUTANDO_DETALHE.format(limite_s=limite_s, execucao=execucao)
    return EstadoVM("executando", textos.EXECUTANDO.format(tentativa=tentativa, limite=limite),
                    f"{detalhe}. {textos.EXECUTANDO_TELA_1}")


def vm_indisponivel(titulo: str = textos.ASSISTENTE_INDISPONIVEL,
                    texto: str = textos.ASSISTENTE_INDISPONIVEL_DETALHE) -> EstadoVM:
    """Dependência fora (assistente, topologia): texto discreto; o resto segue (CA-011/CA-046)."""
    return EstadoVM("indisponivel", titulo, texto)


def vm_concluido(titulo: str, texto: str = "") -> EstadoVM:
    return EstadoVM("concluido", titulo, texto)


# -- Componente ----------------------------------------------------------------------------------------------------


def estado(vm: EstadoVM, *, key: str, on_acao: Callable[[str], None] | None = None) -> str | None:
    """Desenha o estado num contêiner com borda neutra (`key` = `ag-estado-<key>`); devolve a chave da ação clicada.

    O ilustrativo leva o bloco hachurado (`.ag-ilustrativo`); os demais, ícone nativo + título + texto."""
    clicada = None
    with st.container(border=True, key=f"ag-estado-{key}"):
        if vm.tipo == "ilustrativo":
            st.html(f'<div class="ag-ilustrativo" role="note"><strong>{html.escape(vm.titulo)}</strong>'
                    f'<br>{html.escape(vm.texto)}</div>')
        else:
            st.markdown(f"{ICONES[vm.tipo]} **{vm.titulo}**")
            if vm.texto:
                st.caption(vm.texto)
        if vm.acoes:
            with st.container(horizontal=True, gap="small"):
                for acao in vm.acoes:
                    primaria = acao in ACOES_PRIMARIAS
                    if st.button(textos.ACOES[acao], icon=ICONES_ACAO.get(acao),
                                 type="primary" if primaria else "secondary",
                                 key=f"ag-cta-{key}-{acao}" if primaria else f"ag-acao-{key}-{acao}"):
                        clicada = acao
    if clicada is not None and on_acao is not None:
        on_acao(clicada)
    return clicada


def aviso_em_construcao(titulo: str, texto: str, *, key: str) -> None:
    """Placeholder honesto da casca (TUI-02): diz o que ainda não existe, sem simular conteúdo."""
    with st.container(border=True, key=f"ag-construcao-{key}"):
        st.markdown(f":material/construction: **{titulo}**")
        st.caption(texto)
