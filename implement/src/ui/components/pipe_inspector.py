"""DF-03 (cap. 4 §4.2.3, §4.2.4, §4.4.4 e §4.6.2; DEC-030, DEC-033, DEC-034, DEC-036, DEC-051; CA-002, CA-003,
CA-004; RNF-003): `painel_detalhes` — o painel da Tela 1 por tipo de elemento (F03).

Funções puras (DTO do serviço → `DetalheVM`), que só formatam:
- **trecho** (`vm_detalhe_trecho`, `PipeDetail`): bloco "Modelo Net3" (atributos do `.inp`, selo `Modelo Net3 —
  exemplo EPANET`), bloco "Cadastro complementar" (natureza de cada atributo, ausências com o texto canônico, selo
  `Sintético — dado demonstrativo`) e "Hidráulica no instante" (vazão com o sentido em texto, velocidade, pressão dos
  **nós** extremos — nunca interpolada no trecho —, a quádrupla e o selo `Simulado — Net3/WNTR`), mais a série até o
  cursor (`reading_timeline`);
- **nó** (`vm_detalhe_no`, `NodeDetail`): pressão (ou nível do tanque), carga e demanda, com a quádrupla;
- **sensor** (`vm_detalhe_sensor`, `SensorDetail`): status (chip neutro), última comunicação e o último valor **com
  ressalva** quando a comunicação está interrompida (CA-004), com a quádrupla da leitura (CA-003);
- **ocorrência** (`vm_detalhe_ocorrencia`, `OccurrenceDetail`): resumo (tipo, origem, registro, local, descrição
  como citação) e `Abrir Investigação` — desabilitado com o motivo até a investigação existir (DF-04).

`alertas_do_elemento` (pura) filtra, dos alertas do serviço, os do elemento (por ID, local ou local da ocorrência).
O componente `painel_detalhes` só desenha o view-model (`st.container(border=True, key="ag-detalhe")`) e devolve a
chave da ação clicada; não consulta serviço, não transforma ausência em 0 e não executa a ação.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from datetime import timedelta
import html

import streamlit as st

from src.services.alert_service import Alerta
from src.services.hydraulic_data import DadosHidraulicos, DadosHidraulicosNo, SerieElemento, ValorComOrigem
from src.services.network_query import NodeDetail, OccurrenceDetail, PipeDetail, SensorDetail
from src.ui.components import badges, cards, formatting, reading_timeline, states, textos
from src.ui.components.vm import (
    AcaoVM, AtributoVM, ChipVM, DetalheVM, EstadoVM, QualidadeVM, RefElemento, SecaoVM, SeloVM,
)


CHAVE_PAINEL = "ag-detalhe"
ICONES_STATUS_SENSOR = {"ativo": ":material/sensors:", "intermitente": ":material/sensors:",
                        "sem_comunicacao": ":material/sensors_off:", "desativado": ":material/sensors_off:"}


# -- Funções puras ---------------------------------------------------------------------------------------------------


def alertas_do_elemento(ref: RefElemento, alertas: Iterable[Alerta],
                        locais_ocorrencia: Mapping[str, Sequence[str]] | None = None) -> tuple[Alerta, ...]:
    """Alertas do serviço (na ordem dele) que tratam do elemento: o próprio (sensor, ocorrência), os localizados nele
    (`localizacao_id`) e, num nó, as ocorrências relatadas ali (`OccurrenceDetail.localizacao_ids`)."""
    locais_ocorrencia = locais_ocorrencia or {}
    return tuple(alerta for alerta in alertas
                 if alerta.elemento_id == ref.id or alerta.localizacao_id == ref.id
                 or ref.id in locais_ocorrencia.get(alerta.elemento_id, ()))


def vm_sem_selecao() -> EstadoVM:
    return EstadoVM("vazio", textos.NENHUM_SELECIONADO, textos.NENHUM_SELECIONADO_DETALHE)


def _simulado(rotulo: str, texto: str) -> AtributoVM:
    return AtributoVM(rotulo, texto, "simulado")


def _nao_se_aplica(rotulo: str, tipo: str | None = None) -> AtributoVM:
    nota = textos.NAO_SE_APLICA_EM.format(tipo=tipo) if tipo else None
    return AtributoVM(rotulo, textos.NAO_SE_APLICA, "nao_aplicavel", nota=nota)


def _pressao(rotulo: str, valor: ValorComOrigem | None, tipo_no: str | None = None) -> AtributoVM:
    return _nao_se_aplica(rotulo, tipo_no) if valor is None else _simulado(rotulo, formatting.pressao(valor.valor))


def _sentido(vazao: float) -> str:
    """DEC-034, item 4: + = nó de montante → nó de jusante do modelo; o valor original é mantido."""
    return textos.SENTIDOS["montante_para_jusante" if vazao >= 0 else "jusante_para_montante"]


def _excecoes(valores: Iterable[ValorComOrigem | None]) -> tuple[tuple[str, str], ...]:
    """Chips fantasma das validades que o serviço declarou (suspeita com a nota; inválida), sem repetição."""
    saida = []
    for valor in valores:
        if valor is None or valor.validade == "valida":
            continue
        texto = textos.VALIDADES[valor.validade]
        item = (valor.validade, f"{texto} — {valor.nota}" if valor.nota and valor.validade == "suspeita" else texto)
        if item not in saida:
            saida.append(item)
    return tuple(saida)


def vm_qualidade_hidraulica(dados: DadosHidraulicos | DadosHidraulicosNo,
                            valores: Sequence[ValorComOrigem | None]) -> QualidadeVM:
    """Quádrupla do bloco hidráulico (cap. 4 §4.6.2): origem dos valores, disponível (o bloco existe), a validade e a
    atualidade que o serviço declarou (`DadosHidraulicos.validade`/`.atualidade`); nunca a proveniência."""
    origem = next(valor.origem for valor in valores if valor is not None)
    return QualidadeVM(origem=textos.ORIGENS_LEITURA[origem], disponibilidade=textos.DISPONIBILIDADES["disponivel"],
                       validade=textos.VALIDADES[dados.validade], atualidade=textos.ATUALIDADES[dados.atualidade],
                       excecoes=_excecoes(valores))


def _selo_hidraulica(dados: DadosHidraulicos | DadosHidraulicosNo) -> SeloVM:
    return badges.vm_selo(dados.proveniencia, detalhes=((textos.DETALHE_INSTANTE,
                                                         formatting.instante_iso(dados.instante_simulado)),))


def _secao_vazia_hidraulica() -> SecaoVM:
    return SecaoVM(textos.SECAO_HIDRAULICA, (), estado=states.vm_vazio(textos.DADOS_HIDRAULICOS_INDISPONIVEIS,
                                                                       textos.SEM_LEITURAS_DETALHE))


def _notas_estimadas(atributos) -> tuple[str, ...]:
    return tuple(textos.ESTIMADO_HIPOTESE.format(hipotese=atributo.hipotese) for atributo in atributos
                 if atributo.origem == "estimativa" and atributo.hipotese)


def _alertas(alertas: Iterable[Alerta]):
    return tuple(cards.vm_linha_alerta(alerta) for alerta in alertas)


def _subtitulo(*partes: str) -> str:
    return textos.SEPARADOR.join(parte for parte in partes if parte)


def _sensores_aqui(ids: Sequence[str]) -> str:
    return f"{textos.SENSORES_NO_ELEMENTO}: {', '.join(ids)}" if ids else ""


def vm_detalhe_trecho(detalhe: PipeDetail, *, alertas: Iterable[Alerta] = (),
                      serie: SerieElemento | None = None) -> DetalheVM:
    """Trecho (tubulação ou bomba): modelo, cadastro complementar, hidráulica no instante com a quádrupla e a série
    até o cursor."""
    secoes = [SecaoVM(textos.SECAO_MODELO, tuple(map(badges.vm_atributo, detalhe.modelo.atributos)),
                      selo=badges.vm_selo_bloco(detalhe.modelo))]
    if detalhe.cadastro is not None:
        atributos = tuple(map(badges.vm_atributo, detalhe.cadastro.atributos))
        if detalhe.qualidade_cadastro is not None:
            atributos += (AtributoVM(textos.QUALIDADE_DO_CADASTRO,
                                     textos.QUALIDADES_CADASTRO[detalhe.qualidade_cadastro], "cadastro"),)
        secoes.append(SecaoVM(textos.SECAO_CADASTRO, atributos, selo=badges.vm_selo_bloco(detalhe.cadastro),
                              notas=_notas_estimadas(detalhe.cadastro.atributos)))
    hidraulica = detalhe.hidraulica
    if hidraulica is None:
        secoes.append(_secao_vazia_hidraulica())
    else:
        vazao = hidraulica.vazao.valor
        velocidade = (_nao_se_aplica(textos.GRANDEZAS["velocidade"], textos.ELEMENTOS["bomba"])
                      if hidraulica.velocidade is None
                      else _simulado(textos.GRANDEZAS["velocidade"], formatting.velocidade(hidraulica.velocidade.valor)))
        atributos = (
            _simulado(textos.GRANDEZAS["vazao"], f"{formatting.vazao(vazao)}{textos.SEPARADOR}{_sentido(vazao)}"),
            velocidade,
            _pressao(textos.PRESSAO_EM.format(no=hidraulica.no_montante_id), hidraulica.pressao_montante),
            _pressao(textos.PRESSAO_EM.format(no=hidraulica.no_jusante_id), hidraulica.pressao_jusante),
        )
        valores = (hidraulica.vazao, hidraulica.velocidade, hidraulica.pressao_montante, hidraulica.pressao_jusante)
        secoes.append(SecaoVM(textos.SECAO_HIDRAULICA, atributos, selo=_selo_hidraulica(hidraulica),
                              qualidade=vm_qualidade_hidraulica(hidraulica, valores)))
    return DetalheVM(
        ref=RefElemento("trecho", detalhe.id),
        titulo=formatting.identificador(detalhe.tipo, detalhe.id, detalhe.id_nativo),
        subtitulo=_subtitulo(textos.LIGACAO_DE_PARA.format(montante=detalhe.no_montante_id,
                                                           jusante=detalhe.no_jusante_id),
                             _sensores_aqui(detalhe.sensores_ids)),
        secoes=tuple(secoes), alertas=_alertas(alertas),
        serie=reading_timeline.vm_serie(serie) if serie is not None else None)


def vm_detalhe_no(detalhe: NodeDetail, *, alertas: Iterable[Alerta] = ()) -> DetalheVM:
    """Nó (junção, tanque, reservatório): cota do modelo e pressão (ou nível), carga e demanda no instante."""
    secoes = [SecaoVM(textos.SECAO_MODELO, tuple(map(badges.vm_atributo, detalhe.modelo.atributos)),
                      selo=badges.vm_selo_bloco(detalhe.modelo), notas=_notas_estimadas(detalhe.modelo.atributos))]
    hidraulica = detalhe.hidraulica
    if hidraulica is None:
        secoes.append(_secao_vazia_hidraulica())
    else:
        if hidraulica.nivel is not None:
            principal = _simulado(textos.GRANDEZAS["nivel"], formatting.com_unidade(hidraulica.nivel.valor, "m"))
        else:
            principal = _pressao(textos.GRANDEZAS["pressao"], hidraulica.pressao, detalhe.tipo)
        atributos = (principal,
                     _simulado(textos.GRANDEZAS["carga"], formatting.com_unidade(hidraulica.carga.valor, "m")),
                     _simulado(textos.GRANDEZAS["demanda"], formatting.com_unidade(hidraulica.demanda.valor, "L/s")))
        valores = (hidraulica.pressao, hidraulica.nivel, hidraulica.carga, hidraulica.demanda)
        secoes.append(SecaoVM(textos.SECAO_HIDRAULICA, atributos, selo=_selo_hidraulica(hidraulica),
                              qualidade=vm_qualidade_hidraulica(hidraulica, valores)))
    return DetalheVM(ref=RefElemento("no", detalhe.id),
                     titulo=formatting.identificador(detalhe.tipo, detalhe.id, detalhe.id_nativo),
                     subtitulo=_sensores_aqui(detalhe.sensores_ids), secoes=tuple(secoes),
                     alertas=_alertas(alertas))


def _valor_leitura(valor: float, unidade: str) -> str:
    return formatting.pressao(valor) if unidade == "mca" else formatting.com_unidade(valor, unidade)


def vm_detalhe_sensor(detalhe: SensorDetail, *, alertas: Iterable[Alerta] = ()) -> DetalheVM:
    """Sensor: status (chip neutro, ícone de inoperância sem comunicação — CA-004), última comunicação e o último
    valor com a quádrupla da leitura e, sem comunicação, a ressalva expressa (CA-004, item 4)."""
    local = detalhe.localizacao_no_id or detalhe.localizacao_trecho_id
    status = detalhe.status_comunicacao
    chips = ()
    if status is not None:
        chips = (ChipVM(textos.STATUS_SENSOR.get(status, status), None, ICONES_STATUS_SENSOR.get(status)),)
    disponivel = detalhe.ultima_leitura_disponivel
    cadastro = [
        AtributoVM(textos.GRANDEZA_OBSERVADA, f"{detalhe.grandeza_observada} ({detalhe.unidade})", "cadastro"),
        AtributoVM(textos.LOCAL, local, "cadastro"),
    ]
    if detalhe.sentido_positivo:
        cadastro.append(AtributoVM(textos.SENTIDO_POSITIVO, textos.SENTIDOS[detalhe.sentido_positivo], "cadastro"))
    cadastro += [
        AtributoVM(textos.PERIODICIDADE, formatting.duracao(timedelta(seconds=detalhe.periodicidade_s)), "cadastro"),
        AtributoVM(textos.TAG_SCADA, detalhe.tag_scada, "cadastro"),
    ]
    if detalhe.status_avaliado_em is not None:
        cadastro.append(AtributoVM(textos.ULTIMA_COMUNICACAO,
                                   formatting.instante_simulado(detalhe.ultima_comunicacao)
                                   if detalhe.ultima_comunicacao is not None else textos.NUNCA_COMUNICOU,
                                   "cadastro" if detalhe.ultima_comunicacao is not None else "nao_informado"))
    secoes = [SecaoVM(textos.SECAO_SENSOR, tuple(cadastro), selo=badges.vm_selo(detalhe.proveniencia))]
    if detalhe.status_avaliado_em is None:
        secoes.append(SecaoVM(textos.SECAO_ULTIMA_LEITURA, (),
                              estado=states.vm_vazio(textos.SEM_LEITURAS, textos.SEM_LEITURAS_DETALHE)))
    elif disponivel is None:
        secoes.append(SecaoVM(textos.SECAO_ULTIMA_LEITURA, (), estado=states.vm_vazio(textos.NUNCA_COMUNICOU)))
    else:
        notas = []
        if status == "sem_comunicacao":
            notas.append(textos.RESSALVA_SEM_COMUNICACAO.format(duracao=formatting.duracao(disponivel.idade)))
        elif detalhe.ultima_leitura is not None and detalhe.ultima_leitura.disponibilidade == "indisponivel":
            notas.append(textos.VALOR_AUSENTE_LEITURA)
        if disponivel.qualidade_notas and disponivel.validade != "suspeita":
            notas.append(disponivel.qualidade_notas)
        # a origem exata da leitura (Simulada, Estimada) vai na quádrupla; o instante, em "Última comunicação"
        atributos = (AtributoVM(textos.ULTIMO_VALOR, _valor_leitura(disponivel.valor, disponivel.unidade),
                                "simulado"),)
        secoes.append(SecaoVM(textos.SECAO_ULTIMA_LEITURA, atributos, selo=badges.vm_selo(disponivel.proveniencia),
                              qualidade=badges.vm_qualidade(disponivel), notas=tuple(notas)))
    return DetalheVM(ref=RefElemento("sensor", detalhe.id),
                     titulo=f"{textos.ELEMENTOS['sensor']} {detalhe.id}",
                     subtitulo=f"{detalhe.grandeza_observada.capitalize()} em {local}",
                     secoes=tuple(secoes), status=chips, alertas=_alertas(alertas))


def vm_detalhe_ocorrencia(detalhe: OccurrenceDetail, *, alertas: Iterable[Alerta] = ()) -> DetalheVM:
    """Ocorrência: resumo e `Abrir Investigação` (desabilitado, com o motivo, até a investigação existir — DF-04)."""
    nivel = badges.severidade_ui(detalhe.severidade)
    chips = (ChipVM(textos.SEVERIDADES[nivel], nivel),
             ChipVM(textos.STATUS_OCORRENCIA.get(detalhe.status, detalhe.status)))
    atributos = (
        AtributoVM(textos.TIPO_OCORRENCIA, textos.TIPOS_OCORRENCIA.get(detalhe.tipo, detalhe.tipo), "cadastro"),
        AtributoVM(textos.ORIGEM_DETECCAO, textos.ORIGENS_DETECCAO.get(detalhe.origem_deteccao,
                                                                       detalhe.origem_deteccao), "cadastro"),
        AtributoVM(textos.REGISTRADA_EM, formatting.instante_simulado(detalhe.timestamp_deteccao), "cadastro"),
        AtributoVM(textos.LOCAL_RELATADO, ", ".join(detalhe.localizacao_ids) or textos.NAO_INFORMADO,
                   "cadastro" if detalhe.localizacao_ids else "nao_informado"),
    )
    secao = SecaoVM(textos.SECAO_OCORRENCIA, atributos, selo=badges.vm_selo(detalhe.proveniencia),
                    citacao=detalhe.descricao)
    acao = AcaoVM("abrir_investigacao", textos.ACOES["abrir_investigacao"], ":material/travel_explore:",
                  motivo_desabilitada=textos.INVESTIGACAO_EM_BREVE)
    return DetalheVM(ref=RefElemento("ocorrencia", detalhe.id), titulo=f"{textos.ELEMENTOS['ocorrencia']} {detalhe.id}",
                     subtitulo=textos.TIPOS_OCORRENCIA.get(detalhe.tipo, detalhe.tipo), secoes=(secao,),
                     acoes=(acao,), severidade=nivel, status=chips, alertas=())


# -- HTML próprio (puro) -------------------------------------------------------------------------------------------


def _html_valor(atributo: AtributoVM) -> str:
    texto = html.escape(atributo.valor)
    if atributo.natureza == "desconhecido":
        return f'<span class="ag-desconhecido">{texto}</span>'
    if atributo.natureza in ("nao_informado", "nao_aplicavel"):
        return f'<span class="ag-ausente">{texto}</span>'
    if atributo.natureza == "estimativa":
        return f'{texto} <span class="ag-tag ag-tag--estimado">{html.escape(textos.SELO_ESTIMADO)}</span>'
    return texto


def html_atributos(atributos: Sequence[AtributoVM]) -> str:
    """Lista rótulo → valor (`.ag-attrs`), com a ausência no texto canônico (nunca "0" nem vazio)."""
    linhas = "".join(f'<span class="ag-attrs__k">{html.escape(atributo.rotulo)}</span>'
                     f'<span class="ag-attrs__v ag-num">{_html_valor(atributo)}</span>' for atributo in atributos)
    return f'<div class="ag-attrs" role="list">{linhas}</div>' if linhas else ""


def html_secao(secao: SecaoVM) -> str:
    """Corpo da seção: o selo do bloco, atributos, quádrupla, notas e a citação (texto livre dos dados, escapado)."""
    partes = [f'<p class="ag-secao__selo">{badges.html_selo(secao.selo)}</p>' if secao.selo is not None else "",
              html_atributos(secao.atributos)]
    if secao.qualidade is not None:
        partes.append(badges.html_qualidade(secao.qualidade))
    partes += [f'<p class="ag-nota">{html.escape(nota)}</p>' for nota in secao.notas]
    if secao.citacao:
        partes.append(f'<blockquote class="ag-citacao">{html.escape(secao.citacao)}</blockquote>')
    return "".join(partes)


def html_cabecalho(vm: DetalheVM) -> str:
    subtitulo = f'<p class="ag-sub ag-detalhe__sub">{html.escape(vm.subtitulo)}</p>' if vm.subtitulo else ""
    return (f'<p class="ag-overline">{html.escape(textos.DETALHES)}</p>'
            f'<p class="ag-detalhe__titulo">{html.escape(vm.titulo)}</p>{subtitulo}')


# -- Componente ----------------------------------------------------------------------------------------------------


def _secao(secao: SecaoVM, *, chave: str) -> None:
    with st.container(gap="xsmall", key=f"ag-secao-{chave}"):
        with st.container(horizontal=True, vertical_alignment="center", gap="small", wrap=False):
            st.html(f'<p class="ag-overline">{html.escape(secao.titulo)}</p>')
            if secao.selo is not None and secao.selo.detalhes:      # IDs técnicos só no popover (cap. 4 §4.2.3)
                with st.popover(textos.PROVENIENCIA, icon=":material/info:", type="tertiary",
                                key=f"ag-prov-{chave}"):
                    badges.detalhes_proveniencia(secao.selo)
        corpo = html_secao(secao)
        if corpo:
            st.html(corpo)
        if secao.estado is not None:
            states.estado(secao.estado, key=chave)


def painel_detalhes(vm: DetalheVM | None, *, vazio: EstadoVM | None = None,
                    on_acao: Callable[[str], None] | None = None) -> str | None:
    """Painel à direita do mapa. Sem seleção, o estado `vazio` (o que fazer para selecionar)."""
    clicada = None
    with st.container(border=True, key=CHAVE_PAINEL):
        if vm is None:
            st.html(f'<p class="ag-overline">{html.escape(textos.DETALHES)}</p>')
            states.estado(vazio or vm_sem_selecao(), key="detalhe-vazio")
            return None
        st.html(html_cabecalho(vm))
        if vm.status:
            with st.container(horizontal=True, gap="small", key="ag-detalhe-status"):
                for chip in vm.status:
                    if chip.nivel is None:
                        badges.chip_neutro(chip.rotulo, icone=chip.icone)
                    else:
                        badges.chip_status(chip.rotulo, chip.nivel)
        if vm.alertas:
            with st.container(gap="small", key="ag-detalhe-alertas"):
                st.html(f'<p class="ag-overline">{html.escape(textos.SECAO_ALERTAS)}</p>')
                for indice, linha in enumerate(vm.alertas):
                    with st.container(horizontal=True, gap="small", vertical_alignment="center",
                                      key=f"ag-detalhe-alerta-{indice}"):
                        badges.chip_status(textos.SEVERIDADES[linha.severidade], linha.severidade)
                        st.html(f'<p class="ag-sub">{html.escape(linha.tipo_rotulo)}{textos.SEPARADOR}'
                                f'{html.escape(linha.texto)}</p>')
        for indice, secao in enumerate(vm.secoes):
            _secao(secao, chave=f"{vm.ref.tipo}-{indice}")
        if vm.serie is not None:
            reading_timeline.grafico_serie(vm.serie, key=f"ag-serie-{vm.ref.tipo}")
        for acao in vm.acoes:
            desabilitada = acao.motivo_desabilitada is not None
            chave = f"ag-cta-detalhe-{acao.chave}" if acao.primaria else f"ag-acao-detalhe-{acao.chave}"
            if st.button(acao.rotulo, icon=acao.icone, type="primary" if acao.primaria else "secondary", key=chave,
                         disabled=desabilitada, help=acao.motivo_desabilitada):
                clicada = acao.chave
            if desabilitada:
                st.caption(acao.motivo_desabilitada)
    if clicada is not None and on_acao is not None:
        on_acao(clicada)
    return clicada
