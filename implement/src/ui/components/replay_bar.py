"""TUI-02 / DF-02 (cap. 4 §4.4.4, §4.6.2 e §4.6.7; DEC-015, DEC-017, DEC-035, DEC-041, DEC-042, DEC-051): faixa de
reprodução e painel "Controle da demonstração".

**Faixa** (achados B1–B3 da revisão do M2): **uma linha de texto** — o rótulo `Modo demonstração — telemetria
simulada` é a borda superior, a trilha fina (2 px, liberada **só até o cursor**, com as divisas dos dias D1…Dn) é a
borda inferior e, na linha, ficam o estado da reprodução, `Amostra k de N`, o instante simulado do cursor
(`Dia N · HH:MM UTC`), o processamento (`ativo` | `indisponível`) e o popover "Proveniência" (velocidade e IDs
técnicos, com o selo `Simulado — Net3/WNTR`). O selo não se repete na linha: o rótulo do modo já diz que a telemetria é
simulada (cap. 4 §4.9). O ponto pulsante só aparece com a reprodução em andamento **e** o processamento ativo (B2);
processamento indisponível é **falha** (B3): marcador próprio de status na linha e, abaixo, o estado de falha.

- `vm_reproducao(dto)` (função pura): `EstadoOperacionalDTO` → `ReproducaoVM`. Só formata e mapeia estado → texto;
  o processamento (`ativo`/`indisponivel`) chega decidido pelo serviço.
- `html_faixa(vm)` (função pura): o HTML da linha, com todo texto escapado.
- `faixa_reproducao(vm)`: desenha a faixa. Não chama `tick()` nem `liberar`, não avança, recua nem reinicia, não
  oferece velocidade nem controles (DEC-017, DEC-042): avaliadores só leem.
- `observar_reproducao(consultar)`: fragmento de 1 s que redesenha só a faixa e o estado logo abaixo dela. Consultar
  não avança o relógio (DEC-041), por isso recarregar a página (F5) não altera o cursor.

**Painel "Controle da demonstração"** (DEC-042; cap. 4 §4.6.7; DF-02): `vm_controle` (pura) e `painel_controle`,
desenhado pela casca na barra lateral **só** com `AQUAGRAPH_MODO_OPERADOR=1` e um `ControleDemonstracao` no contexto
(perfil `demo`). O componente só oferece as ações e a velocidade e devolve a escolha por callback; quem chama o
serviço é a casca (`state.aplicar_controle`).

DF-03 (cap. 4 §4.5.6 e §4.6.7, parte da TUI-04 antecipada): `deve_reexecutar(renderizado, vm, interacao_aberta)`
(pura) e `chave_renderizada(vm)`. A página grava, no início da execução, a chave `(cursor, estado, processamento)` do
que desenhou (`ag_cursor_renderizado`) e a passa a `observar_reproducao(…, renderizado=…)`; o fragmento de 1 s só
redesenha a faixa e, quando a chave consultada difere da desenhada **e** não há diálogo aberto (`ag_dialogo`), chama
`st.rerun(scope="app")` — a página inteira (mapa, KPIs, painel) se refaz **uma vez por amostra**, com a mesma `key` e
a mesma vista do mapa (zoom e pan preservados), e nunca a cada segundo. Sem `renderizado` (Tela 2, perfis sem mapa),
nada além da faixa se refaz. A TUI-04 completa o resto: `Sem atualização há N min`, o aviso de formulário aberto e o
`st.toast` de mudança de estado.
"""

from collections.abc import Callable
from datetime import datetime
import html
import logging

import streamlit as st

from src.domain.replay import EstadoOperacionalDTO
from src.ui.components import badges, formatting, states, textos
from src.ui.components.vm import AcaoVM, ControleVM, EstadoVM, ReproducaoVM, SeloVM


INTERVALO_S = 1.0
"""Período do fragmento da faixa (DEC-017: consulta a cada 1 s; cap. 4 §4.6.7)."""

AMOSTRAS_POR_DIA = 24
"""Passo fixo de 3.600 s (`hydraulic_preparations.sample_step_s = 3600`): 24 amostras por dia simulado."""

SEGUNDOS_POR_AMOSTRA_PADRAO = 60
"""DEC-017: 1 h simulada = 1 min (o texto `textos.VELOCIDADE`)."""

NAO_INICIADA = "nao_iniciada"
CHAVE_FAIXA = "ag-faixa"
CHAVE_LINHA = "ag-faixa-linha"
CHAVE_PROVENIENCIA = "ag-faixa-proveniencia"
CHAVE_CONTROLE = "ag-controle"
CHAVE_VELOCIDADE = "ag-controle-velocidade"
CHAVE_RENDERIZADO = "ag_cursor_renderizado"
"""Sessão (cap. 4 §4.4.6): `(cursor, estado, processamento)` do snapshot desenhado, gravado pela página."""
CHAVE_DIALOGO = "ag_dialogo"
"""Sessão (cap. 4 §4.4.6): diálogo aberto (registro de campo, assistente); com ele, a página não se refaz."""

ACOES_POR_ESTADO = {
    "executando": ("pausar", "reiniciar"),
    "pausada": ("retomar", "reiniciar"),
}
"""Ações do painel em cada estado; nos demais (não iniciada, concluída, encerrada, falha), só `reiniciar`. Quem
confere se a ação vale é o serviço (um comando fora de hora é recusado sem efeito)."""
ICONES_CONTROLE = {"pausar": ":material/pause:", "retomar": ":material/play_arrow:", "reiniciar": ":material/replay:"}

log = logging.getLogger("aquagraph.ui")


def rotulo_instante(instante: datetime) -> str:
    """`Dia N · HH:MM UTC` (DEC-035); delega a `formatting.instante_simulado`."""
    return formatting.instante_simulado(instante)


def rotulo_velocidade(segundos_por_amostra: int | None) -> str:
    """Velocidade da reprodução (DEC-017): o texto padrão (60 s por amostra) ou, no perfil `demo` com outra
    velocidade (DF-01/DF-02), a que o serviço informou — nunca um rótulo que não corresponda ao relógio."""
    if segundos_por_amostra is None or segundos_por_amostra == SEGUNDOS_POR_AMOSTRA_PADRAO:
        return textos.VELOCIDADE
    return textos.VELOCIDADE_AJUSTADA.format(segundos=segundos_por_amostra)


def vm_reproducao(dto: EstadoOperacionalDTO, *, segundos_por_amostra: int | None = None) -> ReproducaoVM:
    """`EstadoOperacionalDTO` → `ReproducaoVM`. Antes da primeira amostra não há amostra, instante nem selo
    (nunca "Amostra 0"); a trilha nunca passa do cursor. `segundos_por_amostra`: a velocidade informada pelo
    controle da demonstração (perfil `demo`); None = DEC-017."""
    velocidade = rotulo_velocidade(segundos_por_amostra)
    replay = dto.replay
    estado = NAO_INICIADA if replay is None else replay.state
    estado_rotulo = textos.REPRODUCAO_NAO_INICIADA if replay is None else textos.ESTADOS_REPRODUCAO[replay.state]
    cursor, total = dto.cursor, dto.total
    liberou = replay is not None and cursor >= 0
    instante = dto.instante_simulado if liberou else None

    if not liberou or total <= 0:
        fracao = 0.0
    elif total == 1:
        fracao = 1.0
    else:
        fracao = min(1.0, cursor / (total - 1))

    selo = None
    if liberou:
        detalhes = [(textos.DETALHE_VELOCIDADE, velocidade),
                    (textos.DETALHE_CENARIO, replay.scenario_id),
                    (textos.DETALHE_PREPARACAO, replay.preparation_id),
                    (textos.DETALHE_REPRODUCAO, replay.replay_id)]
        if instante is not None:
            detalhes.append((textos.DETALHE_INSTANTE, formatting.instante_iso(instante)))
        detalhes.append((textos.DETALHE_FUSO, textos.ROTULO_UTC))
        selo = SeloVM("simulado", textos.SELO_SIMULADO, tuple(detalhes))

    if dto.processamento == "indisponivel":
        bloco = states.vm_processamento_indisponivel()                 # falha, não espera (achado B3)
    elif not liberou:
        bloco = states.vm_vazio(textos.SEM_LEITURAS, textos.SEM_LEITURAS_DETALHE)
    else:
        bloco = None

    marcas = ()
    if replay is not None and total > 0:
        marcas = tuple((textos.MARCA_DIA.format(dia=indice // AMOSTRAS_POR_DIA + 1),
                        indice / (total - 1) if total > 1 else 0.0)
                       for indice in range(0, total, AMOSTRAS_POR_DIA))

    return ReproducaoVM(
        estado=estado,
        estado_rotulo=estado_rotulo,
        amostra_rotulo=textos.AMOSTRA.format(numero=cursor + 1, total=total) if liberou else "",
        instante_rotulo=rotulo_instante(instante) if instante is not None else "",
        velocidade_rotulo=velocidade,
        processamento=dto.processamento,
        processamento_rotulo=textos.PROCESSAMENTO[dto.processamento],
        fracao_liberada=fracao,
        cursor=cursor,
        marcas=marcas,
        selo=selo,
        estado_bloco=bloco,
    )


def _marcador(estado: str, processamento: str) -> str:
    """Forma + cor do estado (nada só por cor: o texto do estado vem ao lado). O ponto pulsante só com a reprodução
    em andamento **e** o processamento ativo: sem processamento, nada avança (achado B2)."""
    if estado == "executando" and processamento == "ativo":
        return '<span class="ag-pulso" aria-hidden="true"></span>'
    if estado == "falhou":
        return '<span class="ag-replay__falha" aria-hidden="true"></span>'
    return '<span class="ag-replay__parado" aria-hidden="true"></span>'


def html_modo() -> str:
    """O rótulo do modo, que fica sobre a borda superior da caixa (bloco de altura zero, `.ag-replay__borda`)."""
    return (f'<div class="ag-replay__borda"><span class="ag-replay__modo">'
            f'{html.escape(textos.FAIXA_MODO)}</span></div>')


def html_linha(vm: ReproducaoVM) -> str:
    """A linha da faixa (`.ag-replay`): estado com marcador, amostra, instante, processamento; texto escapado."""
    esc = html.escape
    itens = [f'<span class="ag-replay__estado">{_marcador(vm.estado, vm.processamento)}{esc(vm.estado_rotulo)}</span>']
    if vm.amostra_rotulo:
        itens.append(f'<span class="ag-num">{esc(vm.amostra_rotulo)}</span>')
    if vm.instante_rotulo:
        itens.append(f'<span class="ag-num">{esc(vm.instante_rotulo)}</span>')
    if vm.processamento == "ativo":
        itens.append(f'<span class="ag-status">{esc(vm.processamento_rotulo)}</span>')
    else:
        itens.append(f'<span class="ag-status ag-status--falha">{esc(vm.processamento_rotulo)}</span>')
    if vm.sem_atualizacao_rotulo:
        itens.append(f"<span>{esc(vm.sem_atualizacao_rotulo)}</span>")
    return (f'<div class="ag-replay" role="group" aria-label="{esc(textos.FAIXA_MODO)}">'
            f'<div class="ag-replay__linha">{"".join(itens)}</div></div>')


def html_trilha(vm: ReproducaoVM) -> str:
    """A trilha fina (borda inferior): liberada só até o cursor, com as divisas internas dos dias (D2…D7, só como
    marca e `title`; nenhum valor nem marcador futuro). Vazia sem reprodução."""
    if not vm.marcas:
        return ""
    esc = html.escape
    marcas = "".join(f'<span class="ag-replay__marca" style="left:{100 * posicao:.2f}%" title="{esc(rotulo)}"></span>'
                     for rotulo, posicao in vm.marcas[1:-1])
    return (f'<div class="ag-replay__trilha" aria-hidden="true"><div class="ag-replay__liberado" '
            f'style="width:{100 * vm.fracao_liberada:.2f}%"></div>{marcas}</div>')


def html_faixa(vm: ReproducaoVM) -> str:
    """A faixa inteira, na ordem em que a caixa a desenha: rótulo do modo (borda superior), linha e trilha (borda
    inferior). Funções puras; todo texto passa por `html.escape`."""
    return html_modo() + html_linha(vm) + html_trilha(vm)


def faixa_reproducao(vm: ReproducaoVM) -> None:
    """Desenha a faixa numa caixa só (`.st-key-ag-faixa`, sem espaço entre os filhos): o rótulo do modo na borda
    superior, a linha com o popover "Proveniência" dentro dela (só com amostra liberada) e a trilha na borda inferior.
    Só lê o view-model."""
    with st.container(key=CHAVE_FAIXA, gap=None):
        st.html(html_modo())
        with st.container(horizontal=True, vertical_alignment="center", gap="small", key=CHAVE_LINHA):
            st.html(html_linha(vm))
            if vm.selo is not None and vm.selo.detalhes:
                with st.popover(textos.PROVENIENCIA, icon=":material/info:", type="tertiary",
                                key=CHAVE_PROVENIENCIA):
                    badges.detalhes_proveniencia(vm.selo)
        trilha = html_trilha(vm)
        if trilha:
            st.html(trilha)


def desenhar_faixa(consultar: Callable[[], ReproducaoVM]) -> ReproducaoVM | None:
    """Consulta o estado operacional e desenha a faixa e o estado abaixo dela; falha na consulta vira estado de
    falha (nunca "vazio" nem "Normal"; CA-042), com `Tentar Novamente`. Devolve o view-model desenhado (None na
    falha)."""
    try:
        vm = consultar()
    except Exception:                                          # banco, configuração ou serviço: a tela não quebra
        log.exception("falha ao obter o estado operacional da reprodução", extra={"evento": "ui.falha_reproducao"})
        st.html(f'<p class="ag-overline">{html.escape(textos.FAIXA_MODO)}</p>')
        states.estado(states.vm_falha_dados(), key="faixa")
        return None
    faixa_reproducao(vm)
    if vm.estado_bloco is not None:
        states.estado(vm.estado_bloco, key="faixa")
    return vm


def chave_renderizada(vm: ReproducaoVM) -> tuple[int, str, str]:
    """A chave do snapshot (cap. 4 §4.6.7): `(cursor, estado, processamento)`."""
    return (vm.cursor, vm.estado, vm.processamento)


def deve_reexecutar(renderizado: tuple[int, str, str] | None, vm: ReproducaoVM, interacao_aberta: bool) -> bool:
    """Refazer a página inteira? Só quando cursor, estado **ou** processamento mudaram em relação ao que foi
    desenhado e não há diálogo aberto (cap. 4 §4.4.4 e §4.6.7). Sem chave desenhada (None), nunca."""
    if renderizado is None or interacao_aberta:
        return False
    return tuple(renderizado) != chave_renderizada(vm)


@st.fragment(run_every=INTERVALO_S)
def _faixa_viva(consultar: Callable[[], ReproducaoVM], renderizado: tuple[int, str, str] | None) -> None:
    vm = desenhar_faixa(consultar)
    if vm is not None and deve_reexecutar(renderizado, vm, bool(st.session_state.get(CHAVE_DIALOGO))):
        st.rerun(scope="app")


def observar_reproducao(consultar: Callable[[], ReproducaoVM], *,
                        renderizado: tuple[int, str, str] | None = None) -> None:
    """Faixa viva: o fragmento redesenha só a faixa a cada `INTERVALO_S` s, a partir de `consultar()` (que lê
    `estado_operacional()`); nada é gravado e nenhuma amostra é liberada pela interface. Com `renderizado` (a chave do
    snapshot que a página desenhou), refaz a página quando `deve_reexecutar` (DF-03)."""
    _faixa_viva(consultar, renderizado)


# -- Controle da demonstração (DEC-042; DF-02) --------------------------------------------------------------------


def vm_controle(dto: EstadoOperacionalDTO, *, velocidade: int, velocidades: tuple[int, ...]) -> ControleVM:
    """Ações oferecidas no estado corrente e a velocidade (as opções vêm do serviço `ControleDemonstracao`)."""
    estado = None if dto.replay is None else dto.replay.state
    acoes = tuple(AcaoVM(chave, textos.ACOES[chave], ICONES_CONTROLE[chave])
                  for chave in ACOES_POR_ESTADO.get(estado, ("reiniciar",)))
    return ControleVM(acoes=acoes, velocidade=velocidade, velocidades=tuple(velocidades),
                      rotulos_velocidade=tuple(textos.CONTROLE_SEGUNDOS.format(segundos=segundos)
                                               for segundos in velocidades))


def painel_controle(vm: ControleVM, *, on_acao: Callable[[str], None],
                    on_velocidade: Callable[[int], None]) -> None:
    """Painel "Controle da demonstração" (barra lateral; só o operador o vê). Os botões e a velocidade chamam
    `on_acao(chave)` / `on_velocidade(segundos)` antes da reexecução (callbacks do Streamlit), de modo que o painel e a
    faixa já se desenham com o estado novo."""
    rotulos = dict(zip(vm.velocidades, vm.rotulos_velocidade))
    if st.session_state.get(CHAVE_VELOCIDADE) != vm.velocidade:
        st.session_state[CHAVE_VELOCIDADE] = vm.velocidade         # outra sessão (ou o reinício) mudou a velocidade

    def _velocidade() -> None:
        escolhida = st.session_state.get(CHAVE_VELOCIDADE)
        if escolhida is not None and escolhida != vm.velocidade:
            on_velocidade(escolhida)

    with st.container(border=True, key=CHAVE_CONTROLE):
        st.html(f'<p class="ag-overline">{html.escape(textos.CONTROLE_DEMONSTRACAO)}</p>')
        for acao in vm.acoes:
            st.button(acao.rotulo, icon=acao.icone, key=f"ag-controle-{acao.chave}", on_click=on_acao,
                      args=(acao.chave,), width="stretch")
        st.selectbox(textos.CONTROLE_VELOCIDADE, options=vm.velocidades, format_func=rotulos.__getitem__,
                     key=CHAVE_VELOCIDADE, on_change=_velocidade)
        st.caption(textos.CONTROLE_ALCANCE)
