"""DF-03 (cap. 4 §4.2.5, §4.4.1, §4.4.4, §4.5.5 e §4.9; DEC-029, DEC-034): legenda do mapa e domínios FIXOS das
escalas — fonte única das classes e cores que o mapa (`map_layers`) e a legenda usam.

As classes são **constantes de apresentação** (cap. 4 §4.2.5), não limiares de alerta, e o domínio é fixo — nunca o
mínimo ou o máximo da série (não vaza futuro). A pressão abaixo de zero fica **fora da escala** (marcador próprio e
legenda `< 0 mca · valor do modelo preservado`, DEC-034); a vazão é classificada pelo valor absoluto (o sentido vai em
texto). Severidade e qualidade do cadastro chegam decididas do serviço; aqui só se escolhe a cor do token.

Funções puras: `classe_escala`, `cor_pressao`, `cor_vazao`, `cor_cadastro`, `vm_legenda` (só o que está visível: a
camada temática com título e unidade, as sobreposições ligadas, a fonte com o instante e o selo do bloco) e
`html_legenda`. Componente: `legenda_mapa` — nunca uma legenda de camada invisível, nunca sem unidade nem sem o caso
`< 0` (cap. 4 §4.4.4).
"""

from collections.abc import Iterable
from datetime import datetime
import html

import streamlit as st

from src.services.network_query import InstantaneoMapa
from src.ui.components import badges, formatting, states, textos
from src.ui.components.theme import TOKENS
from src.ui.components.vm import EstadoVM, ItemLegendaVM, LegendaVM


LIMITES_PRESSAO_MCA = (20, 40, 60, 80)
"""Pressão (mca): `<20` · `20–40` · `40–60` · `60–80` · `≥80` (cap. 4 §4.2.5)."""
LIMITES_VAZAO_LS = (10, 50, 150, 400)
"""Vazão (L/s, valor absoluto): `<10` · `10–50` · `50–150` · `150–400` · `≥400`."""
ESCALA = tuple(TOKENS[f"mapa.seq.{classe}"] for classe in range(1, 6))
COR_FORA_DA_ESCALA = TOKENS["mapa.fora"]
COR_REDE = TOKENS["mapa.rede"]
COR_NO = TOKENS["mapa.no"]
CORES_CADASTRO = {qualidade: TOKENS[f"mapa.cad.{qualidade}"]
                  for qualidade in ("completo", "parcial", "estimado", "desconhecido")}
CADASTRO_TRACEJADO = frozenset({"desconhecido"})
"""Cadastro desconhecido: tracejado, além da cor (nada só por cor)."""

COR_SEVERIDADE = {"critico": TOKENS["sev.critico"], "alto": TOKENS["sev.alto"], "atencao": TOKENS["sev.atencao"]}
COR_TEXTO_SEVERIDADE = {"critico": TOKENS["chip.critico.texto"], "alto": TOKENS["chip.alto.texto"],
                        "atencao": TOKENS["chip.atencao.texto"]}
SEVERIDADES_NO_MAPA = ("critico", "alto", "atencao")
"""Cap. 4 §4.2.2, coluna "No mapa": Crítico, Alto e Atenção ganham anel (nó) ou sublinhado (ligação) + rótulo;
Informativo aparece só na lista."""

COR_SENSOR = {"ativo": TOKENS["accent"], "intermitente": TOKENS["sev.atencao"],
              "sem_comunicacao": TOKENS["mapa.sensor.sem"], "desativado": TOKENS["mapa.sensor.desativado"]}
FORMA_SENSOR = {"ativo": "ponto", "intermitente": "anel", "sem_comunicacao": "x", "desativado": "anel"}


def classe_escala(valor: float, limites: tuple[float, ...]) -> int:
    """Índice da classe (0…len(limites)) de `valor` nos limites fixos (limite inferior incluído na classe acima)."""
    indice = 0
    while indice < len(limites) and valor >= limites[indice]:
        indice += 1
    return indice


def cor_pressao(valor: float) -> str:
    """Cor da pressão do nó; abaixo de zero, o marcador fora da escala (DEC-034), sem recortar o valor."""
    if valor < 0:
        return COR_FORA_DA_ESCALA
    return ESCALA[classe_escala(valor, LIMITES_PRESSAO_MCA)]


def cor_vazao(valor: float) -> str:
    """Cor da vazão da ligação pelo valor absoluto (o sentido vai em texto, DEC-034)."""
    return ESCALA[classe_escala(abs(valor), LIMITES_VAZAO_LS)]


def cor_cadastro(qualidade: str) -> str:
    return CORES_CADASTRO[qualidade]


def _rotulos_classes(limites: tuple[float, ...]) -> tuple[str, ...]:
    numeros = [formatting.numero(limite, 0) for limite in limites]
    meio = [f"{a}–{b}" for a, b in zip(numeros, numeros[1:])]
    return (f"< {numeros[0]}", *meio, f"≥ {numeros[-1]}")


def itens_camada(camada: str, classes_presentes: Iterable[str] = ()) -> tuple[ItemLegendaVM, ...]:
    """Itens da camada temática: as classes fixas (pressão com o caso `< 0`) ou as qualidades presentes (cadastro)."""
    if camada == "pressao":
        classes = tuple(ItemLegendaVM(rotulo, cor, "ponto")
                        for rotulo, cor in zip(_rotulos_classes(LIMITES_PRESSAO_MCA), ESCALA))
        return classes + (ItemLegendaVM(textos.PRESSAO_NEGATIVA_LEGENDA, COR_FORA_DA_ESCALA, "fora"),)
    if camada == "vazao":
        return tuple(ItemLegendaVM(rotulo, cor, "linha") for rotulo, cor in zip(_rotulos_classes(LIMITES_VAZAO_LS),
                                                                                 ESCALA))
    if camada == "cadastro":
        presentes = set(classes_presentes)
        return tuple(ItemLegendaVM(textos.QUALIDADES_CADASTRO[qualidade], cor,
                                   "tracejado" if qualidade in CADASTRO_TRACEJADO else "linha")
                     for qualidade, cor in CORES_CADASTRO.items() if qualidade in presentes)
    return ()


def vm_legenda(instantaneo: InstantaneoMapa | None, camada: str, *, sobreposicoes: Iterable[str] = (),
               severidades_alerta: Iterable[str] = (), status_sensores: Iterable[str] = (),
               instante: datetime | None = None, falha: bool = False) -> LegendaVM:
    """Legenda do que está visível (cap. 4 §4.5.5). `severidades_alerta` (nível da UI) e `status_sensores` (status de
    comunicação) são os presentes no mapa; `falha`: a consulta da camada falhou (estado de falha, nunca vazio)."""
    sobrepor = frozenset(sobreposicoes)
    titulo = textos.LEGENDAS_CAMADA[camada]
    estado: EstadoVM | None = None
    itens: tuple[ItemLegendaVM, ...] = ()
    selo = None
    if falha:
        estado = states.vm_falha_dados()
    elif instantaneo is None or instantaneo.estado == "indisponivel":
        estado = (states.vm_indisponivel(textos.PRIORIDADE_INDISPONIVEL, textos.PRIORIDADE_INDISPONIVEL_DETALHE)
                  if camada == "prioridade" else states.vm_vazio(textos.DADOS_HIDRAULICOS_INDISPONIVEIS))
    elif instantaneo.estado == "nao_iniciada":
        estado = states.vm_vazio(textos.SEM_LEITURAS, textos.SEM_LEITURAS_DETALHE)
    else:
        itens = itens_camada(camada, (valor.classe for valor in instantaneo.valores if valor.classe))
        if instantaneo.proveniencia is not None:
            selo = badges.vm_selo(instantaneo.proveniencia)
    if camada == "cadastro" and estado is None:
        fonte = textos.LEGENDA_FONTE_CADASTRO
    elif instante is not None:
        fonte = textos.SEPARADOR.join((textos.LEGENDA_FONTE_HIDRAULICA, formatting.instante_simulado(instante),
                                       textos.LEGENDA_DATA_DEMO))
    else:
        fonte = textos.LEGENDA_FONTE_HIDRAULICA

    extras = []
    if "alertas" in sobrepor:
        presentes = set(severidades_alerta)
        extras += [ItemLegendaVM(textos.LEGENDA_ALERTA.format(nivel=textos.SEVERIDADES[nivel]), COR_SEVERIDADE[nivel],
                                 "anel") for nivel in SEVERIDADES_NO_MAPA if nivel in presentes]
    if "sensores" in sobrepor:
        presentes = set(status_sensores)
        extras += [ItemLegendaVM(textos.LEGENDA_SENSOR.format(status=textos.STATUS_SENSOR[status].lower()),
                                 COR_SENSOR[status], FORMA_SENSOR[status])
                   for status in COR_SENSOR if status in presentes]
    avisos = (textos.CANDIDATOS_EM_BREVE,) if "candidatos" in sobrepor else ()
    return LegendaVM(titulo=titulo, itens=itens, sobreposicoes=tuple(extras), fonte=fonte, selo=selo, estado=estado,
                     avisos=avisos)


def _html_item(item: ItemLegendaVM) -> str:
    cor = html.escape(item.cor)
    return (f'<span class="ag-legenda__item"><span class="ag-legenda__marca ag-legenda__marca--{item.forma}" '
            f'style="--ag-cor:{cor}" aria-hidden="true"></span>{html.escape(item.rotulo)}</span>')


def html_legenda(vm: LegendaVM) -> str:
    """A legenda como HTML (`.ag-legenda`): título com a unidade, itens (marca + texto), sobreposições e a fonte. Todo
    texto passa por `html.escape`; a cor vem de token."""
    partes = [f'<span class="ag-legenda__titulo">{html.escape(vm.titulo)}</span>']
    partes += [_html_item(item) for item in vm.itens]
    if vm.sobreposicoes:
        partes.append('<span class="ag-legenda__sep" aria-hidden="true"></span>')
        partes += [_html_item(item) for item in vm.sobreposicoes]
    avisos = "".join(f'<p class="ag-legenda__aviso">{html.escape(aviso)}</p>' for aviso in vm.avisos)
    return (f'<div class="ag-legenda" role="group" aria-label="{html.escape(vm.titulo)}">'
            f'<div class="ag-legenda__linha">{"".join(partes)}</div>'
            f'<p class="ag-legenda__fonte">{html.escape(vm.fonte)}</p>{avisos}</div>')


def legenda_mapa(vm: LegendaVM, *, key: str) -> None:
    """Desenha a legenda abaixo do mapa, com o selo do bloco (e o popover "Proveniência") logo abaixo; sem dados da
    camada, o estado no lugar das classes."""
    with st.container(gap="xsmall", key=f"ag-legenda-{key}"):
        st.html(html_legenda(vm))
        if vm.selo is not None:
            badges.selo_proveniencia(vm.selo, key=f"legenda-{key}")
    if vm.estado is not None:
        states.estado(vm.estado, key=f"legenda-{key}")
