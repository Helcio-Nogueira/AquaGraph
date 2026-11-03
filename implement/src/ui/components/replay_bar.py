"""TUI-02 (cap. 4 §4.4.4 e §4.6.7; DEC-015, DEC-017, DEC-035, DEC-041, DEC-042, DEC-051): faixa de reprodução —
versão mínima.

Mostra o modo (`Modo demonstração — telemetria simulada`), o estado da reprodução, `Amostra k de N`, o instante
simulado do cursor (`Dia N · HH:MM UTC`), o processamento (`ativo` | `indisponível`) e a trilha liberada **só até o
cursor**, com o selo `Simulado — Net3/WNTR` e o popover "Proveniência" (velocidade e IDs técnicos). Sem quádrupla de
qualidade (não há leitura de sensor na faixa). Tudo vem de `ReplayService.estado_operacional()`:

- `vm_reproducao(dto)` (função pura): `EstadoOperacionalDTO` → `ReproducaoVM`. Só formata e mapeia estado → texto;
  o processamento (`ativo`/`indisponivel`) chega decidido pelo serviço.
- `html_faixa(vm)` (função pura): o HTML da faixa, com todo texto escapado.
- `faixa_reproducao(vm)`: desenha a faixa. Não chama `tick()` nem `liberar`, não avança, recua nem reinicia, não
  oferece velocidade nem controles (DEC-017, DEC-042): avaliadores só leem.
- `observar_reproducao(consultar)`: fragmento de 1 s que redesenha só a faixa e o estado logo abaixo dela (vazio,
  indisponível ou falha). Consultar não avança o relógio: só o tick do worker libera amostras (DEC-041), por isso
  recarregar a página (F5) não altera o cursor.

A TUI-04 completa o componente: `deve_reexecutar` (reexecução da página quando cursor, estado ou processamento
mudam, nunca com diálogo aberto), `Sem atualização há N min`, o aviso de formulário aberto, o `st.toast` de mudança
de estado e o painel "Controle da demonstração" (só com `AQUAGRAPH_MODO_OPERADOR=1`).
"""

from collections.abc import Callable
from datetime import date, datetime, timezone
import html
import logging

import streamlit as st

from src.domain.replay import EstadoOperacionalDTO
from src.ui.components import badges, states, textos
from src.ui.components.vm import EstadoVM, ReproducaoVM, SeloVM


INTERVALO_S = 1.0
"""Período do fragmento da faixa (DEC-017: consulta a cada 1 s; cap. 4 §4.6.7)."""

DIA_1 = date(2026, 11, 1)
"""DEC-035: Dia 1 da demonstração = 2026-11-01 (UTC)."""

AMOSTRAS_POR_DIA = 24
"""Passo fixo de 3.600 s (`hydraulic_preparations.sample_step_s = 3600`): 24 amostras por dia simulado."""

SEGUNDOS_POR_AMOSTRA_PADRAO = 60
"""DEC-017: 1 h simulada = 1 min (o texto `textos.VELOCIDADE`)."""

NAO_INICIADA = "nao_iniciada"

log = logging.getLogger("aquagraph.ui")


def rotulo_instante(instante: datetime) -> str:
    """`Dia N · HH:MM UTC` (DEC-035): N conta a partir de 2026-11-01; o ISO completo fica no popover."""
    utc = instante.astimezone(timezone.utc)
    return textos.INSTANTE.format(dia=(utc.date() - DIA_1).days + 1, hora=utc.strftime("%H:%M"))


def rotulo_velocidade(segundos_por_amostra: int | None) -> str:
    """Velocidade da reprodução (DEC-017): o texto padrão (60 s por amostra) ou, no perfil `demo` com outra
    velocidade configurada (DF-01), a que o serviço informou — nunca um rótulo que não corresponda ao relógio."""
    if segundos_por_amostra is None or segundos_por_amostra == SEGUNDOS_POR_AMOSTRA_PADRAO:
        return textos.VELOCIDADE
    return textos.VELOCIDADE_AJUSTADA.format(segundos=segundos_por_amostra)


def vm_reproducao(dto: EstadoOperacionalDTO, *, segundos_por_amostra: int | None = None) -> ReproducaoVM:
    """`EstadoOperacionalDTO` → `ReproducaoVM`. Antes da primeira amostra não há amostra, instante nem selo
    (nunca "Amostra 0"); a trilha nunca passa do cursor. `segundos_por_amostra`: a velocidade informada pelo
    controle da demonstração (perfil `demo`, DF-01); None = DEC-017."""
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
            detalhes.append((textos.DETALHE_INSTANTE, instante.astimezone(timezone.utc).isoformat()))
        detalhes.append((textos.DETALHE_FUSO, textos.ROTULO_UTC))
        selo = SeloVM("simulado", textos.SELO_SIMULADO, tuple(detalhes))

    if dto.processamento == "indisponivel":
        bloco = EstadoVM("indisponivel", textos.PROCESSAMENTO_INDISPONIVEL, textos.PROCESSAMENTO_INDISPONIVEL_DETALHE)
    elif not liberou:
        bloco = EstadoVM("vazio", textos.SEM_LEITURAS, textos.SEM_LEITURAS_DETALHE)
    else:
        bloco = None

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
        marcas=tuple(textos.MARCA_DIA.format(dia=indice // AMOSTRAS_POR_DIA + 1)
                     for indice in range(0, max(total, 0), AMOSTRAS_POR_DIA)) if replay is not None else (),
        selo=selo,
        estado_bloco=bloco,
    )


def _marcador(estado: str) -> str:
    """Forma + cor do estado (nada só por cor: o texto do estado vem ao lado)."""
    if estado == "executando":
        return '<span class="ag-pulso" aria-hidden="true"></span>'
    if estado == "falhou":
        return '<span class="ag-replay__falha" aria-hidden="true"></span>'
    return '<span class="ag-replay__parado" aria-hidden="true"></span>'


def html_faixa(vm: ReproducaoVM) -> str:
    """HTML da faixa (classes `.ag-replay*` de `theme.css`); todo texto passa por `html.escape`."""
    esc = html.escape
    selo = badges.html_selo(vm.selo) if vm.selo is not None else ""
    itens = [f'<span class="ag-replay__estado">{_marcador(vm.estado)}{esc(vm.estado_rotulo)}</span>']
    if vm.amostra_rotulo:
        itens.append(f'<span class="ag-num">{esc(vm.amostra_rotulo)}</span>')
    if vm.instante_rotulo:
        itens.append(f'<span class="ag-num">{esc(vm.instante_rotulo)}</span>')
    if vm.processamento == "ativo":
        itens.append(f"<span>{esc(vm.processamento_rotulo)}</span>")
    else:
        itens.append(f'<span class="ag-q ag-q--neutra">{esc(vm.processamento_rotulo)}</span>')
    trilha = ""
    if vm.marcas:
        marcas = "".join(f"<span>{esc(marca)}</span>" for marca in vm.marcas)
        trilha = (f'<div class="ag-replay__trilha"><div class="ag-replay__liberado" '
                  f'style="width:{100 * vm.fracao_liberada:.2f}%"></div></div>'
                  f'<div class="ag-replay__marcas" aria-hidden="true">{marcas}</div>')
    return (f'<div class="ag-replay">'
            f'<div class="ag-replay__cabeca"><span class="ag-replay__modo">{esc(textos.FAIXA_MODO)}</span>{selo}</div>'
            f'<div class="ag-replay__linha">{"".join(itens)}</div>{trilha}</div>')


def faixa_reproducao(vm: ReproducaoVM) -> None:
    """Desenha a faixa e, ao lado, o popover "Proveniência" (só com amostra liberada). Só lê o view-model."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key="ag-faixa"):
        st.html(html_faixa(vm))
        if vm.selo is not None and vm.selo.detalhes:
            with st.popover(textos.PROVENIENCIA, icon=":material/info:", key="ag-faixa-proveniencia"):
                badges.detalhes_proveniencia(vm.selo)


def desenhar_faixa(consultar: Callable[[], ReproducaoVM]) -> ReproducaoVM | None:
    """Consulta o estado operacional e desenha a faixa e o estado abaixo dela; falha na consulta vira estado de
    falha (nunca "vazio" nem "Normal"; CA-042), com `Tentar Novamente`. Devolve o view-model desenhado (None na falha)."""
    try:
        vm = consultar()
    except Exception:                                          # banco, configuração ou serviço: a tela não quebra
        log.exception("falha ao obter o estado operacional da reprodução", extra={"evento": "ui.falha_reproducao"})
        st.html(f'<p class="ag-overline">{html.escape(textos.FAIXA_MODO)}</p>')
        states.estado(EstadoVM("falha", textos.FALHA_DADOS, textos.FALHA_NAO_INDICA, acoes=("tentar_novamente",)),
                      key="faixa")
        return None
    faixa_reproducao(vm)
    if vm.estado_bloco is not None:
        states.estado(vm.estado_bloco, key="faixa")
    return vm


@st.fragment(run_every=INTERVALO_S)
def _faixa_viva(consultar: Callable[[], ReproducaoVM]) -> None:
    desenhar_faixa(consultar)


def observar_reproducao(consultar: Callable[[], ReproducaoVM]) -> None:
    """Faixa viva: o fragmento redesenha só a faixa a cada `INTERVALO_S` s, a partir de `consultar()` (que lê
    `ReplayService.estado_operacional()`); nada é gravado e nenhuma amostra é liberada pela interface."""
    _faixa_viva(consultar)
