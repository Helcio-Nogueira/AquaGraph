"""TUI-03 / DF-02 (cap. 4 §4.2.2–§4.2.4 e §4.4.4; DEC-033, DEC-042, DEC-051, DEC-052): selos de proveniência, chips de
status e de severidade, quádrupla de qualidade e ausências.

Quatro linguagens visuais, sem colisão (cap. 4, escolhas principais): severidade = chip preenchido (`st.badge` com a
cor do nível); status de ocorrência, cenário, tarefa ou sensor = chip neutro (cinza, nunca cor de severidade);
proveniência = selo com contorno (`.ag-selo`); qualidade = quádrupla + chips "fantasma" (`.ag-q`).

Funções puras (testáveis sem Streamlit), que só formatam e mapeiam enum → rótulo/token:
- `severidade_ui(severidade)`: valor de contrato (`informativo < atencao < alerta < critico`, DEC-042) → nível da UI
  (`alerta` → `alto`, exibido "Alto");
- `vm_selo(proveniencia, …)`: classe do conjunto (eixo B) + origem do valor (eixo A) → `SeloVM` (eixo C, cap. 3
  §3.6): `simulado` → "Simulado — Net3/WNTR"; `sintetico` com origem `modelo` → "Modelo Net3 — exemplo EPANET" (nunca
  "Sintético"); `sintetico` → "Sintético — dado demonstrativo"; `ilustrativo` → "Resultado Ilustrativo — Mock
  Demonstrativo"; `real` é recusada (Etapa C fora do MVP). O serviço não escolhe texto de selo; a UI não infere a
  classe;
- `vm_selo_bloco(bloco)` e `vm_atributo(atributo)`: o selo de um bloco de atributos (o `.inp` → "Modelo Net3 —
  exemplo EPANET") e o atributo com o valor em pt-BR ou o texto da ausência (`Desconhecido`/`Não informado`; CA-002);
- `vm_qualidade(leitura)`: a quádrupla `Origem · Disponibilidade · Validade · Atualidade` e as exceções, com a duração
  calculada pelo serviço (`LeituraTelemetria.idade`); nunca a proveniência (ela está no selo do bloco);
- `html_selo`, `html_qualidade`, `html_ausente`: o HTML próprio, com todo texto escapado.

Componentes: `chip_status`, `chip_neutro`, `selo_proveniencia` (+ popover "Proveniência"), `linha_qualidade`,
`valor_ausente` e o rodapé `rodape_fontes` ("Fontes de dados", DEC-052).
"""

import html

import streamlit as st

from src.services.network_query import Atributo, BlocoAtributos
from src.services.proveniencia import Proveniencia
from src.services.simulated_telemetry import LeituraTelemetria
from src.ui.components import formatting, textos
from src.ui.components.vm import AtributoVM, QualidadeVM, SeloVM


SEVERIDADE_DO_CONTRATO = {"critico": "critico", "alerta": "alto", "atencao": "atencao", "informativo": "informativo"}
"""Valor de contrato (DEC-042) → nível da UI. "Normal" não é severidade de alerta: só o serviço o declara (CA-042)."""

COR_BADGE = {"critico": "red", "alto": "orange", "atencao": "yellow", "normal": "green", "informativo": "gray"}
ICONE_SEVERIDADE = {"critico": ":material/error:", "alto": ":material/warning:", "atencao": ":material/report:",
                    "normal": ":material/check_circle:", "informativo": ":material/info:"}
CLASSE_SEVERIDADE = {"critico": "critico", "alto": "alto", "atencao": "atencao", "normal": "normal",
                     "informativo": "info", "falha": "falha"}
"""Nível → sufixo das classes `.ag-sev--*` de `theme.css`."""

EXCECOES_QUALIDADE = ("desatualizada", "suspeita", "indisponivel", "invalida")

NATUREZA_DA_ORIGEM = {"modelo": "modelo", "cadastro": "cadastro", "estimativa": "estimativa",
                      "desconhecido": "desconhecido"}
"""Origem do atributo (eixo A, cap. 3 §3.6.1) → natureza do `AtributoVM`."""
ATRIBUTOS_COM_ORIGEM_EXPLICITA = frozenset({"material", "elevacao_m"})
"""DEC-051: nulos com origem explicitamente "desconhecida" (`material_origem`, `elevacao_origem`) → `Desconhecido`;
os demais nulos cadastrais (ano, profundidade, diâmetro, extensão) → `Não informado`."""
ATRIBUTOS_SEM_MILHAR = frozenset({"ano_instalacao"})
"""Anos não levam ponto de milhar ("1987", nunca "1.987")."""


def severidade_ui(severidade: str) -> str:
    """`alerta` → `alto` (rótulo "Alto"); valor fora do contrato → `ValueError` (a UI não inventa nível)."""
    try:
        return SEVERIDADE_DO_CONTRATO[severidade]
    except KeyError:
        raise ValueError(f"severidade fora do contrato: {severidade!r}") from None


def vm_selo(proveniencia: Proveniencia, *, origem: str | None = None, experimental: bool = False,
            detalhes: tuple[tuple[str, str], ...] = ()) -> SeloVM:
    """Selo do bloco a partir da classe do conjunto e da origem do valor (DEC-033); `detalhes` extras vão para o popover
    depois do conjunto, do gerador e do lote."""
    classe = proveniencia.classe
    if classe == "real":
        raise ValueError("classe `real` não existe no MVP (Etapa C fora do escopo)")
    if experimental:
        tipo = "experimental"
    elif classe == "simulado":
        tipo = "simulado"
    elif classe == "ilustrativo":
        tipo = "ilustrativo"
    elif origem == "modelo":
        tipo = "modelo"
    elif origem == "estimativa":
        tipo = "estimado"
    else:
        tipo = "sintetico"
    linhas = [(textos.DETALHE_CONJUNTO, proveniencia.conjunto_id)]
    if proveniencia.gerado_por:
        linhas.append((textos.DETALHE_GERADO_POR, proveniencia.gerado_por))
    if proveniencia.lote_id:
        linhas.append((textos.DETALHE_LOTE, proveniencia.lote_id))
    return SeloVM(tipo, textos.SELOS[tipo], tuple(linhas) + tuple(detalhes))


def vm_selo_bloco(bloco: BlocoAtributos) -> SeloVM:
    """Selo de um bloco de atributos do painel: "Modelo Net3 — exemplo EPANET" quando **todos** os atributos têm a
    origem `modelo` (o `.inp`; DEC-015, DEC-033), nunca "Sintético" por causa da classe do conjunto; o cadastro
    complementar (cadastro, estimativa, desconhecido) leva "Sintético — dado demonstrativo"."""
    origens = {atributo.origem for atributo in bloco.atributos}
    return vm_selo(bloco.proveniencia, origem="modelo" if origens == {"modelo"} else None)


def vm_atributo(atributo: Atributo) -> AtributoVM:
    """Atributo pronto para o painel: rótulo de `textos.ATRIBUTOS`, valor em pt-BR com a unidade ou o texto da
    ausência (DEC-051; CA-002) — `Desconhecido` só onde a origem é explicitamente desconhecida (`material`,
    `elevacao_m`), `Não informado` nos demais nulos — e a natureza (eixo A), com a hipótese do valor estimado."""
    rotulo = textos.ATRIBUTOS.get(atributo.nome, atributo.nome)
    if atributo.valor is None:
        natureza = "desconhecido" if atributo.nome in ATRIBUTOS_COM_ORIGEM_EXPLICITA else "nao_informado"
        return AtributoVM(rotulo, formatting.ausente(natureza), natureza)
    valor = atributo.valor
    if isinstance(valor, str):                                    # DF-03: códigos (material, estado) → texto
        texto = textos.VALORES_ATRIBUTO.get(atributo.nome, {}).get(valor, valor)
    elif isinstance(valor, bool):
        texto = str(valor)
    elif atributo.nome in ATRIBUTOS_SEM_MILHAR:
        texto = str(int(valor))
    elif atributo.unidade:
        texto = formatting.compacto(valor, atributo.unidade)
    else:
        texto = formatting.compacto(valor, "").strip()
    return AtributoVM(rotulo, texto, NATUREZA_DA_ORIGEM[atributo.origem], nota=atributo.hipotese)


def vm_qualidade(leitura: LeituraTelemetria) -> QualidadeVM:
    """Quádrupla da leitura (RNF-003): origem e as três dimensões avaliadas pelo serviço, mais as exceções. A
    duração de "Desatualizada há …" é a `idade` que o serviço informa (cap. 4 §4.2.4: a UI não calcula)."""
    excecoes = []
    if leitura.atualidade == "desatualizada":
        excecoes.append(("desatualizada", textos.DESATUALIZADA_HA.format(duracao=formatting.duracao(leitura.idade))))
    if leitura.validade == "suspeita":
        texto = textos.VALIDADES["suspeita"]
        excecoes.append(("suspeita", f"{texto} — {leitura.qualidade_notas}" if leitura.qualidade_notas else texto))
    if leitura.validade == "invalida":
        excecoes.append(("invalida", textos.VALIDADES["invalida"]))
    if leitura.disponibilidade == "indisponivel":
        excecoes.append(("indisponivel", textos.DISPONIBILIDADES["indisponivel"]))
    return QualidadeVM(
        origem=textos.ORIGENS_LEITURA[leitura.origem],
        disponibilidade=textos.DISPONIBILIDADES[leitura.disponibilidade],
        validade=textos.VALIDADES[leitura.validade],
        atualidade=textos.ATUALIDADES[leitura.atualidade],
        excecoes=tuple(excecoes))


# -- HTML próprio (funções puras) ---------------------------------------------------------------------------------


def html_selo(vm: SeloVM) -> str:
    """O selo como HTML (classes `.ag-selo--<tipo>` de `theme.css`); o texto passa por `html.escape`."""
    return f'<span class="ag-selo ag-selo--{html.escape(vm.tipo)}">{html.escape(vm.texto)}</span>'


def html_qualidade(vm: QualidadeVM) -> str:
    """`Simulada · Disponível · Válida · Atual` + chips fantasma das exceções (`.ag-q--<tipo>`)."""
    quadrupla = textos.SEPARADOR.join((vm.origem, vm.disponibilidade, vm.validade, vm.atualidade))
    chips = "".join(f'<span class="ag-q ag-q--{html.escape(tipo)}">{html.escape(texto)}</span>'
                    for tipo, texto in vm.excecoes if tipo in EXCECOES_QUALIDADE)
    return f'<p class="ag-quadrupla"><span>{html.escape(quadrupla)}</span>{chips}</p>'


def html_ausente(natureza: str) -> str:
    """Valor ausente com o texto canônico (DEC-051), nunca "0" nem vazio: `Desconhecido` sublinhado tracejado,
    `Não informado`/`Não se aplica` em itálico."""
    classe = "ag-desconhecido" if natureza == "desconhecido" else "ag-ausente"
    return f'<span class="{classe}">{html.escape(formatting.ausente(natureza))}</span>'


# -- Componentes ---------------------------------------------------------------------------------------------------


def chip_status(rotulo: str, severidade: str, *, ajuda: str | None = None) -> None:
    """Chip preenchido de severidade (`st.badge`): texto + ícone + cor do nível (nada só por cor). `severidade` é o
    nível da UI já decidido (`critico|alto|atencao|normal|informativo`)."""
    st.badge(rotulo, icon=ICONE_SEVERIDADE[severidade], color=COR_BADGE[severidade], help=ajuda)


def chip_neutro(rotulo: str, *, icone: str | None = None, ajuda: str | None = None) -> None:
    """Chip cinza para status (ocorrência, cenário, tarefa, sensor): nunca cor de severidade (cap. 4 §4.2.2)."""
    st.badge(rotulo, icon=icone, color="gray", help=ajuda)


def detalhes_proveniencia(vm: SeloVM) -> None:
    """Conteúdo do popover "Proveniência": o selo e os pares (rótulo, valor), IDs técnicos só aqui (cap. 4 §4.2.3)."""
    linhas = "".join(
        f'<p class="ag-overline">{html.escape(rotulo)}</p><p class="ag-sub ag-num">{html.escape(valor)}</p>'
        for rotulo, valor in vm.detalhes)
    st.html(f'<div class="ag-detalhes">{html_selo(vm)}{linhas}</div>')


def selo_proveniencia(vm: SeloVM, *, key: str) -> None:
    """Selo do bloco seguido do popover "Proveniência" (só quando há detalhes)."""
    with st.container(horizontal=True, vertical_alignment="center", gap="small", key=f"ag-selo-{key}"):
        st.html(html_selo(vm), width="content")
        if vm.detalhes:
            with st.popover(textos.PROVENIENCIA, icon=":material/info:", type="tertiary", key=f"ag-prov-{key}"):
                detalhes_proveniencia(vm)


def linha_qualidade(vm: QualidadeVM) -> None:
    """A quádrupla sempre visível, em linha compacta (`.ag-quadrupla`)."""
    st.html(html_qualidade(vm))


def valor_ausente(natureza: str) -> None:
    """Desenha o texto canônico da ausência."""
    st.html(html_ausente(natureza))


def rodape_fontes(*, key: str) -> None:
    """Rodapé de cada tela: o popover único "Fontes de dados", com o texto exato da DEC-052 (não se repete na barra
    lateral nem no corpo), e o sentinela `.ag-fim-pagina` que a ferramenta de capturas espera (TUI-08)."""
    with st.popover(textos.FONTES_DE_DADOS, icon=":material/database:", key=key):
        st.caption(textos.FONTES_TEXTO)
    st.html('<div class="ag-fim-pagina">fim</div>')
