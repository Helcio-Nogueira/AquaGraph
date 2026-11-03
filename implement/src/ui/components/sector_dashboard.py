"""DF-03 (cap. 4 §4.2.2, §4.4.1, §4.6.2 e §4.9; DEC-028, DEC-042; CA-042): KPIs da F02 e banner na **mesma linha**.

- `vm_setor(setor)` (pura): `SectorDetail` → (banner | None, KPIs | None). O item do banner, o número de situações
  (`situacoes_banner`) e as contagens vêm do serviço (`NetworkQueryService.get_sector_detail`); aqui só se formata.
  Sem "agora" simulado (antes da primeira amostra) não há KPIs nem banner: nunca zeros (CA-042).
- `linha_setor(banner, kpis, …)`: `st.container(horizontal=True)` com o banner (só com severidade ≥ Alto ou falha de
  dados) e os três cartões (Sensores com "k sem comunicação", Alertas ativos, Ocorrências abertas); sem banner, os KPIs
  ocupam a linha. Devolve a chave da ação clicada no banner (a página decide o que fazer).
- `vm_lista_sensores(sensores)` (pura): a lista sincronizada dos sensores do setor (cap. 4 §4.5.9: a seleção existe
  também numa lista operável por teclado) — status avaliado pelo serviço ("Sem comunicação", CA-004) e o último valor
  recebido com a idade informada pelo serviço (`LeituraTelemetria.idade`) quando está desatualizado (CA-003), em
  colunas de largura fixa (nada truncado em 1366×768).
"""

from collections.abc import Callable, Sequence

import streamlit as st

from src.services.network_query import SectorDetail, SensorDetail
from src.ui.components import cards, formatting, states, tabela, textos
from src.ui.components.vm import BannerVM, KpiVM, TabelaVM


CHAVE_LINHA = "ag-setor"
LARGURAS_SENSORES = (60, 72, 64, 136, 248)
"""px de cada coluna da lista de sensores: cabe na coluna do mapa em 1366×768 sem truncar (revisão da DF-03)."""


def vm_setor(setor: SectorDetail) -> tuple[BannerVM | None, tuple[KpiVM, KpiVM, KpiVM] | None]:
    """Banner do item escolhido pelo serviço e os 3 KPIs, com o instante simulado na ajuda de cada cartão."""
    banner = None
    if setor.banner is not None:
        banner = cards.vm_banner(setor.banner, situacoes=setor.situacoes_banner)
    return banner, cards.vm_kpis(setor.kpis, instante=setor.instante_referencia)


def linha_setor(banner: BannerVM | None, kpis: tuple[KpiVM, ...] | None, *,
                on_acao: Callable[[str], None] | None = None) -> str | None:
    """Banner e KPIs numa linha (cap. 4 §4.6.2). Nada sem view-model: sem banner nem KPIs, nada é desenhado."""
    if banner is None and not kpis:
        return None
    clicada = None
    with st.container(horizontal=True, vertical_alignment="top", gap="small", key=CHAVE_LINHA):
        if banner is not None:
            clicada = cards.banner_prioritario(banner, key="setor", on_acao=on_acao, compacto=True)
        for kpi in kpis or ():
            cards.cartao_kpi(kpi, largura="content" if banner is not None else "stretch", altura="stretch")
    return clicada


def _ultimo_valor(sensor: SensorDetail) -> str:
    """Último valor recebido, curto para caber na coluna (1366×768): a idade quando a leitura está desatualizada ou a
    comunicação interrompida (a coluna Status diz "Sem comunicação"; o painel traz a ressalva completa do CA-004) e
    "suspeita" na pressão negativa do modelo (o painel traz a nota da DEC-034)."""
    leitura = sensor.ultima_leitura_disponivel
    if leitura is None:
        return textos.NUNCA_COMUNICOU if sensor.status_avaliado_em is not None else textos.SEM_LEITURAS
    valor = (formatting.pressao(leitura.valor, nota_negativo=False) if leitura.unidade == "mca"
             else formatting.com_unidade(leitura.valor, leitura.unidade))
    if leitura.validade == "suspeita":
        valor = textos.VALOR_SUSPEITO.format(valor=valor)
    if sensor.status_comunicacao == "sem_comunicacao" or leitura.atualidade == "desatualizada":
        return textos.VALOR_HA.format(valor=valor, duracao=formatting.duracao(leitura.idade))
    return valor


def vm_lista_sensores(sensores: Sequence[SensorDetail]) -> TabelaVM:
    """Lista dos sensores na ordem do serviço (chave = ID do sensor); sem sensores, o estado vazio canônico."""
    linhas = [(sensor.id, sensor.grandeza_observada, sensor.localizacao_no_id or sensor.localizacao_trecho_id,
               textos.STATUS_SENSOR.get(sensor.status_comunicacao, textos.REPRODUCAO_NAO_INICIADA)
               if sensor.status_comunicacao else textos.REPRODUCAO_NAO_INICIADA,
               _ultimo_valor(sensor)) for sensor in sensores]
    return tabela.vm_tabela(textos.COLUNAS_SENSORES, linhas, chaves=[sensor.id for sensor in sensores],
                            vazio=states.vm_vazio(textos.NENHUM_SENSOR), larguras=LARGURAS_SENSORES)
