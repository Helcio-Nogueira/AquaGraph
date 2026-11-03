"""TUI-03 / DF-02 (cap. 4 §4.2.2, §4.4.4, §4.6.2 e §4.6.3; DEC-042, DEC-051; CA-042): cartões de KPI, banner
prioritário e a descrição de um alerta.

Funções puras (testáveis sem Streamlit):
- `vm_kpis(kpis)`: os **três** KPIs da F02 (Sensores com "k sem comunicação", Alertas ativos, Ocorrências abertas),
  com os números do serviço formatados; sem KPIs (antes da primeira amostra) → None, e a tela mostra um estado, nunca
  zeros (cap. 4 §4.4.4);
- `descricao_alerta(alerta)` / `vm_linha_alerta(alerta)`: o texto de um alerta composto **aqui**, com os textos
  canônicos (DEC-051), a partir dos dados que o serviço devolve (tipo, elemento, local, duração, valor, status);
- `vm_banner(alerta, situacoes=…)`: o banner do item escolhido pelo serviço (`escolher_banner`, DEC-042), com o título
  "N situação(ões) exige(m) atenção", o nível, a ação e o **selo de proveniência** do item; `vm_banner_falha()` para
  a falha de dados (borda neutra; "não indica ausência de anomalia");
- `html_banner(vm)`: o HTML próprio (`.ag-banner`), com todo texto escapado.

Componentes: `cartao_kpi` (`st.metric(border=True)`, sem delta nem tendência: o detalhe vai em cinza e sem seta),
`linha_kpis` e `banner_prioritario`. Nenhum deles conta, escolhe ou deriva: a ordem, a severidade, o item do banner e
as contagens vêm do serviço.
"""

from collections.abc import Callable
import html

import streamlit as st

from src.services.alert_service import Alerta
from src.services.network_query import KpisSetor
from src.ui.components import badges, formatting, textos
from src.ui.components.vm import AcaoVM, BannerVM, KpiVM, LinhaAlertaVM, RefElemento


REF_DO_ELEMENTO = {"sensor": "sensor", "no": "no", "trecho": "trecho", "bomba": "trecho", "ocorrencia": "ocorrencia"}
"""`Alerta.elemento_tipo` → tipo de seleção (`RefElemento`); reprodução e detecção não são selecionáveis no mapa."""


def vm_kpis(kpis: KpisSetor | None) -> tuple[KpiVM, KpiVM, KpiVM] | None:
    """Os 3 KPIs da Tela 1 (F02). None sem KPIs (antes da primeira amostra: nunca "0" inventado; CA-042)."""
    if kpis is None:
        return None
    return (
        KpiVM(textos.KPI_SENSORES, formatting.inteiro(kpis.sensores),
              textos.KPI_SEM_COMUNICACAO.format(n=formatting.inteiro(kpis.sensores_sem_comunicacao))),
        KpiVM(textos.KPI_ALERTAS, formatting.inteiro(kpis.alertas_ativos)),
        KpiVM(textos.KPI_OCORRENCIAS, formatting.inteiro(kpis.ocorrencias_abertas)),
    )


def descricao_alerta(alerta: Alerta) -> str:
    """Texto do alerta com os textos canônicos: `S-002 em T-149 · há 2 d 23 h (simulado)`,
    `S-006 em N-10 · −0,7 mca (abaixo de zero; valor do modelo preservado)`, `OCO-2026-001 · Em investigação`.
    Nenhum ID técnico de reprodução no corpo da tela (cap. 4 §4.9)."""
    if alerta.elemento_tipo == "reproducao":
        return textos.ALERTAS[alerta.tipo]
    elemento = alerta.elemento_id
    partes = [textos.ALERTA_EM.format(elemento=elemento, local=alerta.localizacao_id)
              if alerta.localizacao_id else elemento]
    if alerta.tipo in ("sensor_sem_comunicacao", "leitura_desatualizada"):
        partes.append(textos.ALERTA_HA.format(duracao=formatting.duracao(alerta.duracao)))
    if alerta.valor is not None:
        if alerta.unidade == "mca":
            partes.append(formatting.pressao(alerta.valor))
        else:
            partes.append(formatting.com_unidade(alerta.valor, alerta.unidade))
    if alerta.estado_item is not None:
        partes.append(textos.STATUS_OCORRENCIA.get(alerta.estado_item, alerta.estado_item))
    return textos.SEPARADOR.join(partes)


def vm_linha_alerta(alerta: Alerta) -> LinhaAlertaVM:
    """Linha da aba Detecta: severidade da UI, rótulo do tipo, texto, desde quando e o selo do item."""
    tipo_ref = REF_DO_ELEMENTO.get(alerta.elemento_tipo)
    return LinhaAlertaVM(
        severidade=badges.severidade_ui(alerta.severidade),
        tipo_rotulo=textos.ALERTAS[alerta.tipo],
        texto=descricao_alerta(alerta),
        quando=formatting.instante_simulado(alerta.desde),
        selo=badges.vm_selo(alerta.proveniencia, experimental=alerta.tipo == "deteccao_experimental"),
        ref=RefElemento(tipo_ref, alerta.elemento_id) if tipo_ref else None,
    )


def vm_banner(alerta: Alerta | None, *, situacoes: int) -> BannerVM | None:
    """Banner do item escolhido pelo serviço (DEC-042: só com severidade ≥ `alerta`; o serviço decide). `situacoes`:
    quantas situações exigem atenção, informado pelo serviço. None sem item (sem banner: os KPIs ocupam a linha)."""
    if alerta is None:
        return None
    if type(situacoes) is not int or situacoes < 1:
        raise ValueError("situacoes deve ser inteiro ≥ 1 quando há banner")
    titulo = textos.BANNER_UMA_SITUACAO if situacoes == 1 else textos.BANNER_SITUACOES.format(n=situacoes)
    if alerta.elemento_tipo == "ocorrencia":
        acao = AcaoVM("abrir_investigacao", textos.ACOES["abrir_investigacao"], ":material/travel_explore:")
    elif alerta.elemento_tipo in REF_DO_ELEMENTO:
        acao = AcaoVM("ver_no_mapa", textos.ACOES["ver_no_mapa"])
    else:
        acao = None
    return BannerVM(
        nivel=badges.severidade_ui(alerta.severidade),
        titulo=titulo,
        texto=f"{textos.ALERTAS[alerta.tipo]}{textos.SEPARADOR}{descricao_alerta(alerta)}"
        if alerta.elemento_tipo != "reproducao" else descricao_alerta(alerta),
        acao=acao,
        selo=badges.vm_selo(alerta.proveniencia, experimental=alerta.tipo == "deteccao_experimental"),
    )


def vm_banner_falha() -> BannerVM:
    """Falha de dados (CA-042): borda neutra, nunca verde nem "Normal"; `Tentar Novamente`."""
    return BannerVM(nivel="falha", titulo=textos.FALHA_DADOS, texto=textos.FALHA_NAO_INDICA,
                    acao=AcaoVM("tentar_novamente", textos.ACOES["tentar_novamente"], ":material/refresh:"))


def html_banner(vm: BannerVM) -> str:
    """O banner (`.ag-banner` com a borda esquerda do nível; falha = borda neutra) com o rótulo do nível em texto."""
    esc = html.escape
    classe = badges.CLASSE_SEVERIDADE[vm.nivel]
    papel = "alert" if vm.nivel == "falha" else "status"
    nivel = "" if vm.nivel == "falha" else (
        f'<p class="ag-banner__nivel ag-nivel--{esc(vm.nivel)}">{esc(textos.SEVERIDADES[vm.nivel])}</p>')
    selo = badges.html_selo(vm.selo) if vm.selo is not None else ""
    return (f'<div class="ag-banner ag-sev--{classe}" role="{papel}"><div class="ag-banner__corpo">{nivel}'
            f'<p class="ag-banner__titulo">{esc(vm.titulo)}</p><p class="ag-banner__texto">{esc(vm.texto)}</p>'
            f'{selo}</div></div>')


def cartao_kpi(vm: KpiVM) -> None:
    """Um KPI (`st.metric(border=True)`). O detalhe ("1 sem comunicação") vai na linha do delta, em cinza e sem
    seta: não é variação nem tendência (não há lastro para isso; cap. 4 §4.4.4)."""
    st.metric(vm.rotulo, vm.valor, delta=vm.detalhe or None, delta_color="off", delta_arrow="off", help=vm.ajuda,
              border=True)


def linha_kpis(kpis: tuple[KpiVM, ...], *, key: str) -> None:
    """Os KPIs lado a lado (na mesma linha do banner, cap. 4 §4.6.2)."""
    with st.container(horizontal=True, gap="small", key=f"ag-kpis-{key}"):
        for kpi in kpis:
            cartao_kpi(kpi)


def banner_prioritario(vm: BannerVM | None, *, key: str, on_acao: Callable[[str], None] | None = None) -> str | None:
    """Banner com a ação ao lado; nada sem view-model. Devolve a chave da ação clicada (a página chama o serviço)."""
    if vm is None:
        return None
    clicada = None
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ag-banner-{key}"):
        st.html(html_banner(vm))
        if vm.acao is not None:
            primaria = vm.acao.primaria
            if st.button(vm.acao.rotulo, icon=vm.acao.icone, type="primary" if primaria else "secondary",
                         key=f"ag-cta-{key}-{vm.acao.chave}" if primaria else f"ag-acao-{key}-{vm.acao.chave}"):
                clicada = vm.acao.chave
    if clicada is not None and on_acao is not None:
        on_acao(clicada)
    return clicada
