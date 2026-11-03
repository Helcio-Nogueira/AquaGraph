"""DF-03 (cap. 4 §4.2.2, §4.2.5, §4.4.3, §4.5.3, §4.5.5 e §4.5.10; DEC-029, DEC-030, DEC-034, DEC-042): dados das
camadas do mapa a partir de DTOs prontos — função pura `vm_mapa` → `MapaVM`.

Entram a topologia esquemática (`TopologiaRede`, coordenadas de **desenho** `ESQUEMA:net3`, sem georreferência), o
instantâneo da camada temática **na amostra do cursor** (`InstantaneoMapa`), as marcas de alerta (severidade decidida
pelo `AlertService`; `marcas_de_alertas`), os sensores com o status avaliado pelo serviço (`SensorDetail`) e a seleção.
Saem as camadas deck.gl do cap. 4 §4.5.3, de baixo para cima, como listas de dicionários com x/y de desenho, RGBA de
token e os textos do tooltip já formatados **e escapados** (o template do tooltip é HTML):

`destaque-lig` · `alerta-lig` · `ligacoes` · `sensores` · `sensores-glifo` · `nos` · `aneis` · `destaque-no` ·
`rotulos` · `rotulos-alerta`.

Nada aqui decide regra: a cor da pressão/vazão vem dos domínios fixos de `legend.py` (constantes de apresentação), a
severidade e o status vêm do serviço, a vazão é classificada pelo valor absoluto e o sentido vai em texto (DEC-034),
pressão negativa fica fora da escala com o valor preservado, ligação nunca é colorida por pressão (cap. 4 §4.5.10).
Camada `candidatos` (F04/F10) entra com a investigação (DF-04); `prioridade` (F07) com a DF-05.
"""

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
import html

from src.services.alert_service import Alerta
from src.services.network_query import ElementoRede, InstantaneoMapa, SensorDetail, TopologiaRede
from src.ui.components import badges, formatting, legend, textos
from src.ui.components.theme import TOKENS
from src.ui.components.vm import CamadaMapaVM, MapaVM, RefElemento


ZOOM_PADRAO = 3.9
"""Rede inteira na coluna do mapa a partir de 1366 px de janela (2^3,9 ≈ 15 px por unidade de desenho)."""
ZOOM_ALVO = 5.0
"""Seleção externa: o deck remonta centralizado no elemento (cap. 4 §4.5.4)."""

RAIO_NO_PX = 4                                            # revisão da DF-03: 3 px escondia a cor da classe
RAIO_NO_GRANDE_PX = 6                                     # tanque e reservatório
RAIO_FORA_DA_ESCALA_PX = 6                                # pressão < 0: marcador maior, com contorno (forma + cor)
TIPOS_NO_GRANDE = frozenset({"tanque", "reservatório"})
LARGURA_BOMBA_PX = 3
LARGURAS_POR_DN = ((250, 1), (450, 2), (700, 3))          # (DN limite exclusivo em mm, px); ≥ 700 → 4 px
LARGURA_MAXIMA_PX = 4
ALERTA_LIG_EXTRA_PX = 2                                   # sublinhado de alerta: largura base + 2 px
ANEL = {"critico": (15, 3.5), "alto": (13, 2.5), "atencao": (11, 2.0)}   # (raio px, traço px) — §4.2.2
RAIO_SENSOR_PX = 6
RAIO_SENSOR_ANEL_PX = 7
TRACEJADO = (4, 3)
SOLIDO = (0, 0)
ROTULO_DESLOCAMENTO_PX = 14
FRACAO_ROTULO_A_DIREITA = 0.7
"""Rótulo "ID · nível" à direita do elemento (cap. 4 §4.5.3); no terço direito do desenho, à esquerda (não sai do
canvas)."""

TIPOS_REF_NO = "no"
TIPOS_REF_LIGACAO = "trecho"


def rgba(hexadecimal: str, alfa: int = 255) -> list[int]:
    """`#RRGGBB` (token) → `[r, g, b, a]` para o deck.gl."""
    texto = hexadecimal.lstrip("#")
    return [int(texto[i:i + 2], 16) for i in (0, 2, 4)] + [alfa]


@dataclass(frozen=True)
class MarcaAlerta:
    """Um alerta desenhado no mapa: elemento do mapa (nó ou ligação), nível da UI e o rótulo "ID · nível"."""

    elemento_id: str
    nivel: str
    rotulo: str


def marcas_de_alertas(alertas: Iterable[Alerta], locais_ocorrencia: Mapping[str, Sequence[str]]) -> tuple[MarcaAlerta, ...]:
    """Marcas de alerta na ordem do serviço (maior severidade primeiro), só Crítico, Alto e Atenção (cap. 4 §4.2.2,
    coluna "No mapa"; Informativo fica só na lista). O elemento do mapa é o local do alerta (`localizacao_id`; sensor →
    nó ou trecho) ou, na ocorrência, os locais que o serviço informa (`OccurrenceDetail.localizacao_ids`). Um elemento
    recebe uma marca só (a do primeiro alerta, o mais severo)."""
    marcas, vistos = [], set()
    for alerta in alertas:
        nivel = badges.severidade_ui(alerta.severidade)
        if nivel not in legend.SEVERIDADES_NO_MAPA:
            continue
        locais = (alerta.localizacao_id,) if alerta.localizacao_id else tuple(locais_ocorrencia.get(alerta.elemento_id,
                                                                                                    ()))
        rotulo = textos.ROTULO_ALERTA_MAPA.format(id=alerta.elemento_id, nivel=textos.SEVERIDADES[nivel])
        for local in locais:
            if local not in vistos:
                vistos.add(local)
                marcas.append(MarcaAlerta(local, nivel, rotulo))
    return tuple(marcas)


def largura_ligacao(elemento: ElementoRede) -> int:
    """Largura por diâmetro do modelo (1/2/3/4 px para < 250/< 450/< 700/≥ 700 mm); bomba 3 px (cap. 4 §4.2.5)."""
    if elemento.tipo == "bomba":
        return LARGURA_BOMBA_PX
    if elemento.diametro_mm is None:
        return 2
    for limite, largura in LARGURAS_POR_DN:
        if elemento.diametro_mm < limite:
            return largura
    return LARGURA_MAXIMA_PX


def ponto_medio(elemento: ElementoRede) -> tuple[float, float]:
    (x1, y1), (x2, y2) = elemento.pontos[0], elemento.pontos[-1]
    return ((x1 + x2) / 2, (y1 + y2) / 2)


def _esc(texto: str) -> str:
    return html.escape(texto, quote=False)


def _ref(tipo: str, id_: str) -> str:
    return f"{tipo}:{id_}"


def _sentido(vazao: float) -> str:
    """Sinal → texto do sentido (DEC-034, item 4: + = nó de montante → nó de jusante do modelo)."""
    return textos.SENTIDOS["montante_para_jusante" if vazao >= 0 else "jusante_para_montante"]


def vm_mapa(topologia: TopologiaRede, instantaneo: InstantaneoMapa | None, *, camada: str,
            sobreposicoes: Iterable[str] = (), marcas: Sequence[MarcaAlerta] = (),
            sensores: Sequence[SensorDetail] = (), selecao: RefElemento | None = None,
            locais_ocorrencia: Mapping[str, Sequence[str]] | None = None,
            alvo: RefElemento | None = None) -> MapaVM:
    """`MapaVM` da Tela 1 (cap. 4 §4.5.3). `instantaneo` None ou sem dados → rede neutra (o estado vai na legenda).
    `selecao`: o halo ciano (nó, sensor ou os locais da ocorrência; ligação com sublinhado). `alvo`: elemento em que
    a vista inicial se centraliza (seleção externa; cap. 4 §4.5.4)."""
    sobrepor = frozenset(sobreposicoes)
    locais_ocorrencia = locais_ocorrencia or {}
    valores = {}
    instante = None
    prov_valor = None
    if instantaneo is not None and instantaneo.estado == "disponivel":
        valores = {valor.elemento_id: valor for valor in instantaneo.valores}
        instante = instantaneo.instante_simulado
        if instantaneo.proveniencia is not None:
            prov_valor = badges.vm_selo(instantaneo.proveniencia).texto
    prov_modelo = textos.SELO_MODELO
    quando = formatting.instante_simulado(instante) if instante is not None else ""
    posicoes = {no.id: no.pontos[0] for no in topologia.nos}
    marcas_por_elemento = {marca.elemento_id: marca for marca in marcas} if "alertas" in sobrepor else {}

    nos = []
    for no in topologia.nos:
        valor = valores.get(no.id) if camada == "pressao" else None
        cor = legend.COR_NO
        linha1 = ""
        fora = False
        if camada == "pressao" and valores:
            if valor is not None and valor.valor is not None:
                cor = legend.cor_pressao(valor.valor)
                fora = valor.valor < 0
                linha1 = f"{textos.GRANDEZAS['pressao']} {formatting.pressao(valor.valor)}{textos.SEPARADOR}{quando}"
            else:
                linha1 = f"{textos.GRANDEZAS['pressao']}: {textos.NAO_SE_APLICA.lower()} ({no.tipo})"
        marca = marcas_por_elemento.get(no.id)
        nos.append({
            "p": list(no.pontos[0]), "c": rgba(cor), "lw": 2 if fora else 1,
            "r": RAIO_FORA_DA_ESCALA_PX if fora else RAIO_NO_GRANDE_PX if no.tipo in TIPOS_NO_GRANDE else RAIO_NO_PX,
            "titulo": _esc(formatting.identificador(no.tipo, no.id, no.id_nativo)), "linha1": _esc(linha1),
            "linha2": _esc(marca.rotulo) if marca else "",
            "prov": _esc(prov_valor if linha1 and valor is not None and valor.valor is not None else prov_modelo),
            "ref": _ref(TIPOS_REF_NO, no.id),
        })

    ligacoes = []
    tracejado = False
    for ligacao in topologia.ligacoes:
        valor = valores.get(ligacao.id) if camada in ("vazao", "cadastro") else None
        cor = legend.COR_REDE
        traco = SOLIDO
        linha1 = ""
        prov = prov_modelo
        if valor is not None and camada == "vazao" and valor.valor is not None:
            cor = legend.cor_vazao(valor.valor)
            linha1 = (f"{textos.GRANDEZAS['vazao']} {formatting.vazao(valor.valor)}{textos.SEPARADOR}"
                      f"{_sentido(valor.valor)}{textos.SEPARADOR}{quando}")
            prov = prov_valor or prov_modelo
        elif valor is not None and camada == "cadastro" and valor.classe:
            cor = legend.cor_cadastro(valor.classe)
            if valor.classe in legend.CADASTRO_TRACEJADO:
                traco, tracejado = TRACEJADO, True
            linha1 = f"{textos.QUALIDADE_DO_CADASTRO}: {textos.QUALIDADES_CADASTRO[valor.classe]}"
            prov = prov_valor or prov_modelo
        marca = marcas_por_elemento.get(ligacao.id)
        ligacoes.append({
            "s": list(ligacao.pontos[0]), "t": list(ligacao.pontos[-1]), "path": [list(p) for p in ligacao.pontos],
            "c": rgba(cor), "w": largura_ligacao(ligacao), "d": list(traco),
            "titulo": _esc(formatting.identificador(ligacao.tipo, ligacao.id, ligacao.id_nativo)),
            "linha1": _esc(linha1), "linha2": _esc(marca.rotulo) if marca else "", "prov": _esc(prov),
            "ref": _ref(TIPOS_REF_LIGACAO, ligacao.id),
        })
    if not tracejado:
        for item in ligacoes:
            del item["path"], item["d"]

    elementos = {elemento.id: elemento for elemento in (*topologia.nos, *topologia.ligacoes)}
    x_min, _, x_max, _ = topologia.extensao
    limite_rotulo_a_direita = x_min + FRACAO_ROTULO_A_DIREITA * (x_max - x_min)
    aneis, alerta_lig, rotulos_alerta = [], [], []
    for marca in marcas_por_elemento.values():
        elemento = elementos.get(marca.elemento_id)
        if elemento is None:
            continue
        cor = legend.COR_SEVERIDADE[marca.nivel]
        if elemento.familia == "no":
            raio, traco = ANEL[marca.nivel]
            aneis.append({"p": list(elemento.pontos[0]), "c": rgba(cor), "r": raio, "lw": traco})
            posicao = elemento.pontos[0]
        else:
            alerta_lig.append({"s": list(elemento.pontos[0]), "t": list(elemento.pontos[-1]), "c": rgba(cor),
                               "w": largura_ligacao(elemento) + ALERTA_LIG_EXTRA_PX})
            posicao = ponto_medio(elemento)
        a_esquerda = posicao[0] > limite_rotulo_a_direita
        rotulos_alerta.append({"p": list(posicao), "texto": marca.rotulo,
                               "c": rgba(legend.COR_TEXTO_SEVERIDADE[marca.nivel]),
                               "a": "end" if a_esquerda else "start",
                               "o": [-ROTULO_DESLOCAMENTO_PX if a_esquerda else ROTULO_DESLOCAMENTO_PX, 0]})

    sensores_dados, glifos = [], []
    if "sensores" in sobrepor:
        for sensor in sensores:
            status = sensor.status_comunicacao or sensor.status_cadastral
            cor = legend.COR_SENSOR.get(status, legend.COR_SENSOR["desativado"])
            anel = status != "ativo"
            local = sensor.localizacao_no_id or sensor.localizacao_trecho_id
            sensores_dados.append({                             # ativo: disco com contorno escuro sob o nó
                "p": list(sensor.ponto), "f": rgba(cor, 0 if anel else 255),
                "c": rgba(cor if anel else TOKENS["bg.app"]),
                "r": RAIO_SENSOR_ANEL_PX if anel else RAIO_SENSOR_PX, "lw": 2 if anel else 1.5,
                "titulo": _esc(f"{textos.ELEMENTOS['sensor']} {sensor.id}{textos.SEPARADOR}"
                               f"{sensor.grandeza_observada} em {local}"),
                "linha1": _esc(textos.STATUS_SENSOR.get(status, status)),
                "linha2": "", "prov": _esc(badges.vm_selo(sensor.proveniencia).texto),
                "ref": _ref("sensor", sensor.id),
            })
            if status == "sem_comunicacao":                         # CA-004: ícone distintivo de inoperância
                glifos.append({"p": list(sensor.ponto), "texto": "x", "c": rgba(TOKENS["mapa.sensor.x"])})

    destaque_no, destaque_lig = [], []
    if selecao is not None:
        if selecao.tipo == "no" and selecao.id in posicoes:
            destaque_no.append({"p": list(posicoes[selecao.id])})
        elif selecao.tipo == "trecho" and selecao.id in elementos:
            ligacao = elementos[selecao.id]
            destaque_lig.append({"s": list(ligacao.pontos[0]), "t": list(ligacao.pontos[-1])})
        elif selecao.tipo == "sensor":
            destaque_no += [{"p": list(sensor.ponto)} for sensor in sensores if sensor.id == selecao.id]
        elif selecao.tipo == "ocorrencia":
            destaque_no += [{"p": list(posicoes[local])} for local in locais_ocorrencia.get(selecao.id, ())
                            if local in posicoes]

    rotulos = []
    for no in topologia.nos:
        if no.tipo == "reservatório":
            rotulos.append({"p": list(no.pontos[0]), "texto": no.id_nativo})
        elif no.tipo == "tanque":
            rotulos.append({"p": list(no.pontos[0]), "texto": textos.ROTULO_TANQUE.format(id=no.id_nativo)})

    centro, zoom = centro_padrao(topologia), ZOOM_PADRAO
    ponto_alvo = posicao_de(alvo, elementos, sensores, locais_ocorrencia) if alvo is not None else None
    if ponto_alvo is not None:
        centro, zoom = ponto_alvo, ZOOM_ALVO

    camadas = (
        CamadaMapaVM("destaque-lig", tuple(destaque_lig)),
        CamadaMapaVM("alerta-lig", tuple(alerta_lig)),
        CamadaMapaVM("ligacoes", tuple(ligacoes)),
        CamadaMapaVM("sensores", tuple(sensores_dados)),
        CamadaMapaVM("sensores-glifo", tuple(glifos)),
        CamadaMapaVM("nos", tuple(nos)),
        CamadaMapaVM("aneis", tuple(aneis)),
        CamadaMapaVM("destaque-no", tuple(destaque_no)),
        CamadaMapaVM("rotulos", tuple(rotulos)),
        CamadaMapaVM("rotulos-alerta", tuple(rotulos_alerta)),
    )
    return MapaVM(camadas=camadas, centro=centro, zoom=zoom,
                  alt=textos.MAPA_ALT.format(nos=len(topologia.nos), ligacoes=len(topologia.ligacoes)))


def centro_padrao(topologia: TopologiaRede) -> tuple[float, float]:
    """Centro da extensão de desenho (x_min, y_min, x_max, y_max)."""
    x_min, y_min, x_max, y_max = topologia.extensao
    return ((x_min + x_max) / 2, (y_min + y_max) / 2)


def posicao_de(ref: RefElemento, elementos: Mapping[str, ElementoRede], sensores: Sequence[SensorDetail],
               locais_ocorrencia: Mapping[str, Sequence[str]]) -> tuple[float, float] | None:
    """Ponto de desenho de um elemento selecionável (nó, ponto médio da ligação, sensor, primeiro local da
    ocorrência), ou None."""
    if ref.tipo in ("no", "trecho") and ref.id in elementos:
        elemento = elementos[ref.id]
        return elemento.pontos[0] if elemento.familia == "no" else ponto_medio(elemento)
    if ref.tipo == "sensor":
        return next((sensor.ponto for sensor in sensores if sensor.id == ref.id), None)
    if ref.tipo == "ocorrencia":
        locais = [local for local in locais_ocorrencia.get(ref.id, ()) if local in elementos]
        return elementos[locais[0]].pontos[0] if locais else None
    return None
