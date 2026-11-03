"""DF-03 (cap. 4 §4.4.3, §4.4.4 e §4.6.2; DEC-034, DEC-035; RNF-014): `grafico_serie` — a série de um elemento **até
o cursor**, em Altair (já no lock; sem Plotly).

- `vm_serie(serie, …)` (pura): `SerieElemento` (do `HydraulicDataService.series(…, ate_indice=…)`) → `SerieVM`. O
  domínio do eixo X vai da primeira amostra à **última amostra recebida** (≤ cursor): nunca além do cursor e nunca
  derivado do mín./máx. da série completa (que a UI não tem). Valores negativos não são recortados (DEC-034); ponto
  sem valor (não se aplica) fica fora da linha, nunca vira 0.
- `grafico_serie(vm, key=…)`: linha fina na cor do selo `Simulado — Net3/WNTR`, eixo X com `Dia N · HH:MM` (UTC,
  DEC-035) e números com vírgula decimal; tooltip com o rótulo pt-BR pronto de cada ponto; `alt` com o resumo.
  Não busca série nem passa do cursor.

A `linha_do_tempo` (aba Aprende) entra com a DF-05.
"""

from datetime import datetime, timezone
import html

import altair as alt
import pandas as pd
import streamlit as st

from src.services.hydraulic_data import SerieElemento
from src.ui.components import badges, formatting, textos
from src.ui.components.theme import TOKENS
from src.ui.components.vm import PontoSerieVM, SerieVM


ALTURA_PX = 150
DIA_1_MS = int(datetime(formatting.DIA_1.year, formatting.DIA_1.month, formatting.DIA_1.day,
                        tzinfo=timezone.utc).timestamp() * 1000)
"""Dia 1 da demonstração (DEC-035) em ms desde a época: base do rótulo `Dia N` do eixo X."""
ROTULO_EIXO_X = (f"'Dia ' + (floor((datum.value - {DIA_1_MS}) / 86400000) + 1) + ' · ' "
                 "+ utcFormat(datum.value, '%H:%M')")
ROTULO_EIXO_Y = "replace(format(datum.value, '.1f'), '.', ',')"
"""Números do eixo Y com vírgula decimal (cap. 4 §4.2.9); o d3-format já usa o sinal de menos U+2212."""

CASAS_POR_GRANDEZA = {"pressao": 1, "carga": 1, "nivel": 1, "demanda": 1, "vazao": 1, "velocidade": 2}


def _valor(valor: float, grandeza: str, unidade: str) -> str:
    if grandeza == "pressao":
        return formatting.pressao(valor)
    return formatting.com_unidade(valor, unidade, CASAS_POR_GRANDEZA.get(grandeza, 1))


def vm_serie(serie: SerieElemento) -> SerieVM | None:
    """`SerieVM` da série até o cursor; None sem pontos (o painel mostra o estado vazio)."""
    if not serie.pontos:
        return None
    grandeza = textos.GRANDEZAS.get(serie.grandeza, serie.grandeza)
    pontos = tuple(
        PontoSerieVM(instante=ponto.instante_simulado, valor=ponto.valor,
                     rotulo=textos.SEPARADOR.join((formatting.instante_simulado(ponto.instante_simulado),
                                                   _valor(ponto.valor, serie.grandeza, serie.unidade)
                                                   if ponto.valor is not None else textos.NAO_SE_APLICA)))
        for ponto in serie.pontos)
    inicio, fim = pontos[0].instante, pontos[-1].instante
    rotulo_fim = formatting.instante_simulado(fim)
    return SerieVM(
        titulo=textos.SERIE_TITULO.format(grandeza=grandeza, unidade=serie.unidade, instante=rotulo_fim),
        unidade=serie.unidade,
        eixo_y=f"{grandeza} ({serie.unidade})",
        pontos=pontos,
        dominio_x=(inicio, fim),
        resumo=textos.SERIE_RESUMO.format(grandeza=grandeza, inicio=formatting.instante_simulado(inicio),
                                          fim=rotulo_fim, n=formatting.inteiro(len(pontos))),
        selo=badges.vm_selo(serie.proveniencia),
    )


def grafico(vm: SerieVM) -> alt.Chart:
    """O gráfico Altair (puro): linha + pontos de `vm.dominio_x[0]` a `vm.dominio_x[1]` (o cursor), em UTC."""
    dados = pd.DataFrame({                        # datetime UTC (Arrow timestamp); int64 chegaria como BigInt
        "instante": pd.to_datetime([ponto.instante for ponto in vm.pontos], utc=True),
        "valor": [ponto.valor for ponto in vm.pontos],
        "rotulo": [ponto.rotulo for ponto in vm.pontos],
    })
    cor = TOKENS["selo.simulado"]
    # o domínio é o dos próprios pontos (primeira amostra → cursor): a série nunca passa do cursor. Um `domain`
    # explícito em ms some com os pontos no Streamlit 1.66.1 (verificado no navegador; DF-03)
    eixo_x = alt.X("instante:T", title=None, scale=alt.Scale(type="utc"),
                   axis=alt.Axis(labelExpr=ROTULO_EIXO_X, tickCount=4, labelAngle=0, labelOverlap=True,
                                 grid=False))
    eixo_y = alt.Y("valor:Q", title=vm.eixo_y, scale=alt.Scale(zero=False),
                   axis=alt.Axis(labelExpr=ROTULO_EIXO_Y, tickCount=4))
    dica = [alt.Tooltip("rotulo:N", title=vm.eixo_y)]
    linha = alt.Chart(dados).mark_line(color=cor, strokeWidth=1.5).encode(x=eixo_x, y=eixo_y, tooltip=dica)
    pontos = alt.Chart(dados).mark_circle(color=cor, size=14, opacity=0.9).encode(x=eixo_x, y=eixo_y, tooltip=dica)
    return (linha + pontos).properties(height=ALTURA_PX)


def grafico_serie(vm: SerieVM, *, key: str) -> None:
    """Desenha a série (título em overline, gráfico e o selo do bloco ficam com o painel)."""
    st.html(f'<p class="ag-overline">{html.escape(vm.titulo)}</p>')
    st.altair_chart(grafico(vm), key=key, width="stretch", alt=vm.resumo)
