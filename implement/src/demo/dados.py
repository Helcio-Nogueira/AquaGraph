"""DF-01 (DEC-030, DEC-041, DEC-054; cap. 3 §3.4 e §3.7; cap. 4 §4.5): dados em memória do perfil `demo` — a
`reference-v1` validada, a topologia Net3 com coordenadas de desenho e o catálogo sintético, com índices por amostra.

`carregar_dados_demo(diretorio_preparacao)`:
1. `carregar_preparacao` (`src/replay/preparacao.py`): só preparação `passed`, com hashes e contagens conferidos
   (DEC-041); nada é escrito;
2. lê o `.inp` indicado no manifesto (`input_provenance.location`) por `src/simulation/topologia_inp.py` (sem WNTR) e
   confere que é o mesmo modelo da preparação (SHA-256 = `network_sha256`) e que nós, ligações, tipos e extremidades
   batem com `nodes.csv`/`links.csv` — senão `DadosDemoInvalidos`, sem demo parcial;
3. gera o catálogo sintético (`src/demo/catalogo.py`) sobre a topologia e confere a data de referência com o
   `simulated_start` da preparação.

O resultado é imutável e fica em cache por diretório (os dados versionados não mudam durante o processo); cada
contexto da demo tem o seu relógio, mas compartilha estes dados. IDs canônicos (DEC-030): prefixo do tipo + ID nativo,
espelho da função SQL `id_canonico` da 0001 e de `src/persistence/memory.py` até o `src/domain/ids.py` (TCV-02.a).
"""

from dataclasses import dataclass
import functools
from pathlib import Path
from types import MappingProxyType
from typing import Mapping

from src.config import RAIZ
from src.demo.catalogo import (
    CadastroNo, CadastroTrecho, CatalogoDemo, DATA_REFERENCIA, OcorrenciaCatalogo, SensorCatalogo, gerar_catalogo,
)
from src.replay.preparacao import (
    LinhaLigacaoPreparada, LinhaNoPreparada, PreparacaoValidada, carregar_preparacao,
)
from src.services.network_query import SISTEMA_COORDENADAS_NET3, ElementoRede, TopologiaRede
from src.services.proveniencia import Proveniencia
from src.simulation.topologia_inp import LigacaoInp, NoInp, TopologiaInp, ler_topologia_inp


SETOR_ID = "net3"
NOME_SETOR = "Net3 — setor demonstrativo"
PREFIXOS_ID_CANONICO = MappingProxyType({"Junction": "N-", "Tank": "TQ-", "Reservoir": "RSV-",
                                         "Pipe": "T-", "Pump": "B-", "Valve": "V-"})
TIPO_NO = MappingProxyType({"Junction": "junção", "Tank": "tanque", "Reservoir": "reservatório"})
TIPO_LIGACAO = MappingProxyType({"Pipe": "tubulacao", "Pump": "bomba", "Valve": "valvula"})


class DadosDemoInvalidos(ValueError):
    """Preparação, modelo `.inp` e catálogo não conferem entre si: a demo não sobe com dado incoerente."""


def id_canonico(tipo_wntr: str, nativo: str) -> str:
    """ID canônico (DEC-030): prefixo do tipo + `-` + ID nativo do `.inp`."""
    return PREFIXOS_ID_CANONICO[tipo_wntr] + nativo


@dataclass(frozen=True, kw_only=True)
class DadosDemo:
    """Tudo o que os serviços da demo leem, imutável. Índices por ID canônico."""

    preparacao: PreparacaoValidada
    topologia: TopologiaRede
    catalogo: CatalogoDemo
    nos_inp: Mapping[str, NoInp]
    ligacoes_inp: Mapping[str, LigacaoInp]
    elementos: Mapping[str, ElementoRede]
    nos_por_amostra: tuple[Mapping[str, LinhaNoPreparada], ...]
    ligacoes_por_amostra: tuple[Mapping[str, LinhaLigacaoPreparada], ...]
    cadastro_trechos: Mapping[str, CadastroTrecho]
    cadastro_nos: Mapping[str, CadastroNo]
    sensores: Mapping[str, SensorCatalogo]
    ocorrencias: Mapping[str, OcorrenciaCatalogo]
    proveniencia_modelo: Proveniencia         # sintetico, net3-wntr-1.5.0-reference (fonte net3_inp)
    proveniencia_hidraulica: Proveniencia     # simulado, ID da preparação (fonte replay_net3)

    @property
    def proveniencia_sintetica(self) -> Proveniencia:
        return self.catalogo.proveniencia


def caminho_modelo(preparacao: PreparacaoValidada) -> Path:
    """O `.inp` registrado no manifesto (`input_provenance.location`, relativo à raiz do repositório)."""
    local = preparacao.manifest.get("input_provenance", {}).get("location")
    if not isinstance(local, str) or not local.strip():
        raise DadosDemoInvalidos("manifesto sem input_provenance.location (o .inp do modelo)")
    caminho = (RAIZ.parent / local).resolve()
    if not caminho.is_relative_to(RAIZ.resolve()):
        raise DadosDemoInvalidos(f"o .inp do manifesto fica fora de implement/: {local}")
    return caminho


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise DadosDemoInvalidos(mensagem)


def _conferir_modelo(inp: TopologiaInp, preparacao: PreparacaoValidada) -> None:
    _exigir(inp.sha256 == preparacao.network_sha256,
            f"o .inp ({inp.sha256[:12]}…) não é o modelo da preparação ({preparacao.network_sha256[:12]}…)")
    nos_csv = {linha.no_id: linha.no_tipo for linha in preparacao.nos if linha.indice == 0}
    _exigir({no.id: no.tipo for no in inp.nos} == nos_csv, "nós ou tipos do .inp diferentes de nodes.csv")
    ligacoes_csv = {linha.ligacao_id: (linha.ligacao_tipo, linha.no_montante_id, linha.no_jusante_id)
                    for linha in preparacao.ligacoes if linha.indice == 0}
    _exigir({lig.id: (lig.tipo, lig.no_inicial, lig.no_final) for lig in inp.ligacoes} == ligacoes_csv,
            "ligações, tipos ou extremidades do .inp diferentes de links.csv")
    _exigir(preparacao.simulated_start == DATA_REFERENCIA,
            f"simulated_start da preparação ({preparacao.simulated_start.isoformat()}) diferente da data de "
            f"referência do catálogo ({DATA_REFERENCIA.isoformat()})")


def _topologia(inp: TopologiaInp, proveniencia: Proveniencia) -> TopologiaRede:
    nos = tuple(ElementoRede(id=id_canonico(no.tipo, no.id), id_nativo=no.id, familia="no", tipo=TIPO_NO[no.tipo],
                             pontos=((no.x, no.y),)) for no in inp.nos)
    tipos_nos = {no.id: no.tipo for no in inp.nos}
    ligacoes = tuple(
        ElementoRede(id=id_canonico(lig.tipo, lig.id), id_nativo=lig.id, familia="ligacao", tipo=TIPO_LIGACAO[lig.tipo],
                     pontos=lig.pontos, no_montante_id=id_canonico(tipos_nos[lig.no_inicial], lig.no_inicial),
                     no_jusante_id=id_canonico(tipos_nos[lig.no_final], lig.no_final), diametro_mm=lig.diametro_mm)
        for lig in inp.ligacoes)
    return TopologiaRede(setor_id=SETOR_ID, sistema_coordenadas=SISTEMA_COORDENADAS_NET3,
                         versao_topologia=inp.sha256, nos=nos, ligacoes=ligacoes, extensao=inp.extensao,
                         fonte="net3_inp", proveniencia=proveniencia)


def montar_dados(preparacao: PreparacaoValidada, inp: TopologiaInp) -> DadosDemo:
    """Confere modelo × preparação e monta os índices e o catálogo (puro; sem E/S)."""
    _conferir_modelo(inp, preparacao)
    entrada = preparacao.manifest.get("input_provenance", {})
    conjunto_modelo = entrada.get("id") if isinstance(entrada, dict) else None
    _exigir(isinstance(conjunto_modelo, str) and bool(conjunto_modelo.strip()),
            "manifesto sem input_provenance.id (conjunto do modelo)")
    _exigir(entrada.get("classification") == "sintetico",
            "o modelo Net3 deve estar classificado como sintetico (exemplo EPANET; cap. 3 §3.6.2)")
    proveniencia_modelo = Proveniencia(classe="sintetico", conjunto_id=conjunto_modelo)
    versao_wntr = preparacao.manifest.get("dependencies", {}).get("wntr")
    proveniencia_hidraulica = Proveniencia(classe="simulado", conjunto_id=preparacao.id,
                                           gerado_por=f"WNTR@{versao_wntr}" if versao_wntr else None)
    topologia = _topologia(inp, proveniencia_modelo)

    tipos_nos = {no.id: no.tipo for no in inp.nos}
    tipos_ligacoes = {lig.id: lig.tipo for lig in inp.ligacoes}
    nos_por_amostra: list[dict[str, LinhaNoPreparada]] = [{} for _ in range(preparacao.sample_count)]
    for linha in preparacao.nos:
        nos_por_amostra[linha.indice][id_canonico(tipos_nos[linha.no_id], linha.no_id)] = linha
    ligacoes_por_amostra: list[dict[str, LinhaLigacaoPreparada]] = [{} for _ in range(preparacao.sample_count)]
    for linha in preparacao.ligacoes:
        ligacoes_por_amostra[linha.indice][id_canonico(tipos_ligacoes[linha.ligacao_id], linha.ligacao_id)] = linha

    tubulacoes = [(elemento.id, elemento.diametro_mm) for elemento in topologia.ligacoes if elemento.tipo == "tubulacao"]
    bombas = [elemento.id for elemento in topologia.ligacoes if elemento.tipo == "bomba"]
    nos = [(elemento.id, elemento.tipo) for elemento in topologia.nos]
    try:
        catalogo = gerar_catalogo(tubulacoes, nos, bombas=bombas)
    except ValueError as erro:
        raise DadosDemoInvalidos(str(erro)) from erro

    return DadosDemo(
        preparacao=preparacao, topologia=topologia, catalogo=catalogo,
        nos_inp=MappingProxyType({id_canonico(no.tipo, no.id): no for no in inp.nos}),
        ligacoes_inp=MappingProxyType({id_canonico(lig.tipo, lig.id): lig for lig in inp.ligacoes}),
        elementos=MappingProxyType({elemento.id: elemento for elemento in (*topologia.nos, *topologia.ligacoes)}),
        nos_por_amostra=tuple(MappingProxyType(indice) for indice in nos_por_amostra),
        ligacoes_por_amostra=tuple(MappingProxyType(indice) for indice in ligacoes_por_amostra),
        cadastro_trechos=MappingProxyType({item.trecho_id: item for item in catalogo.trechos}),
        cadastro_nos=MappingProxyType({item.no_id: item for item in catalogo.nos}),
        sensores=MappingProxyType({sensor.id: sensor for sensor in catalogo.sensores}),
        ocorrencias=MappingProxyType({ocorrencia.id: ocorrencia for ocorrencia in catalogo.ocorrencias}),
        proveniencia_modelo=proveniencia_modelo, proveniencia_hidraulica=proveniencia_hidraulica,
    )


@functools.lru_cache(maxsize=4)
def _carregar(diretorio: str) -> DadosDemo:
    preparacao = carregar_preparacao(Path(diretorio))
    return montar_dados(preparacao, ler_topologia_inp(caminho_modelo(preparacao)))


def carregar_dados_demo(diretorio_preparacao: Path) -> DadosDemo:
    """Dados da demo para a preparação em `diretorio_preparacao` (em cache por diretório resolvido)."""
    return _carregar(str(Path(diretorio_preparacao).resolve()))
