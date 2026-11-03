"""TNET3-08 (cap. 2 §2.2.3 e §2.5.3; DEC-041, itens 5 e 6; `contracts/replay-temporal.md` v2): preparação validada.

Lê e valida um diretório de preparação hidráulica (`reference-v1` e as gravadas por
`src/simulation/preparation.py`) **antes** de qualquer importação. Camada `replay` (cap. 2 §2.3.1): só
biblioteca padrão; não lê banco, não executa WNTR e nunca escreve no diretório lido.

`carregar_preparacao(diretorio)` devolve uma `PreparacaoValidada` ou levanta `PreparacaoInvalida` com o
motivo. Exige (contrato do replay, "Artefato de preparação"; spec F11 §6.1):
- manifesto com `status = "passed"`, `contract_version = 1`, `source = "simulado"`, origem temporal
  `demonstracao_sintetica`, semente nula e passo amostral de 3600 s (DEC-017);
- hash da rede (`network_sha256`) igual ao do cenário, ao da proveniência do `.inp` e ao conferido
  depois da preparação (`input_sha256_after`): a referência não foi alterada;
- SHA-256 de **cada** arquivo listado em `manifest["files"]` igual ao dos bytes em disco (os CSV, o
  relatório EPANET e o cenário), com `samples.csv`, `nodes.csv`, `links.csv` e `scenario.json`
  obrigatórios e nomes sem caminho;
- cabeçalhos exatos dos CSV; índices `0..n-1` contíguos; `instante_relativo_s = i * 3600`;
  `data_hora_simulada = simulated_start + i h`; o mesmo conjunto de nós e de ligações em cada amostra;
  tipos WNTR preservados; valores finitos; bomba sem velocidade (vazio, nunca zero);
- só valores que o PostgreSQL aceita (REV-M1): inteiros na faixa da coluna de destino (`estado_codigo`
  em `smallint`, índices e instantes em `integer`), texto sem NUL e JSON representável em `jsonb` (sem
  `NaN`/`Infinity`, sem `\\u0000`); assim a memória e o banco aceitam e recusam as mesmas preparações;
- contagens do manifesto (`counts`) iguais às linhas lidas e coerentes entre si
  (`node_rows = samples * nodes`, `link_rows = samples * links`): 169/97/119/16.393/20.111 em `reference-v1`.

`manifest_sha256` é o SHA-256 dos **bytes LF versionados** do `manifest.json`: os bytes lidos passam por
CRLF→LF **em memória** antes do hash, e o arquivo nunca é regravado (DEC-041, item 5). Em
`reference-v1`, dá `331762ce…` em qualquer checkout, inclusive na cópia CRLF desta máquina (`3e1df4b8…`
no disco). Os demais arquivos são conferidos byte a byte, sem normalização (já têm `-text`).

As linhas ficam na `PreparacaoValidada`, lidas dos **mesmos bytes** cujo hash foi conferido (o arquivo
não é relido na importação), ordenadas por (índice, ID nativo) — a ordem em que o PostgreSQL as devolve
(`COLLATE "C"`).
"""

import csv
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import re
from typing import Any, NamedTuple


CONTRACT_VERSION = 1
FONTE = "simulado"                          # toda a série é simulada (contrato do replay; DEC-033)
ORIGEM_TEMPORAL = "demonstracao_sintetica"  # datas simuladas são demonstrativas (spec F11 §7, regra 6)
PASSO_AMOSTRAL_S = 3600                     # DEC-017: 1 hora simulada por amostra
STATUS_APROVADO = "passed"

ARQUIVO_MANIFESTO = "manifest.json"
ARQUIVO_AMOSTRAS = "samples.csv"
ARQUIVO_NOS = "nodes.csv"
ARQUIVO_LIGACOES = "links.csv"
ARQUIVO_CENARIO = "scenario.json"
ARQUIVOS_OBRIGATORIOS = (ARQUIVO_AMOSTRAS, ARQUIVO_NOS, ARQUIVO_LIGACOES, ARQUIVO_CENARIO)

# Cabeçalhos dos CSV (contracts/replay-temporal.md, "Artefato de preparação"; test_contrato_replay).
COLUNAS_AMOSTRAS = ("indice_amostra", "instante_relativo_s", "data_hora_simulada")
COLUNAS_NOS = ("indice_amostra", "instante_relativo_s", "no_id", "no_tipo", "pressao_mca",
               "carga_hidraulica_m", "demanda_ls", "qualidade_trace_pct")
COLUNAS_LIGACOES = ("indice_amostra", "instante_relativo_s", "ligacao_id", "ligacao_tipo", "no_montante_id",
                    "no_jusante_id", "vazao_ls", "velocidade_ms", "perda_carga_m", "estado_codigo")

TIPOS_NO = ("Junction", "Reservoir", "Tank")
TIPOS_LIGACAO = ("Pipe", "Pump", "Valve")

# Faixas dos tipos inteiros das colunas da 0001 (cap. 2 §2.6.2): a validação recusa o que o PostgreSQL
# recusaria (REV-M1): `sample_index`/`elapsed_s` são `integer` (int4); `estado_codigo` é `smallint` (int2).
FAIXA_INT4 = (-2_147_483_648, 2_147_483_647)
FAIXA_SMALLINT = (-32_768, 32_767)
CHAVES_CONTAGEM = ("samples", "nodes", "links", "node_rows", "link_rows")

# Chaves do manifesto de PREPARAÇÃO lidas aqui (DEC-041, item 6: só o schema do manifesto de preparação).
CHAVES_MANIFESTO = (
    "contract_version", "id", "scenario_id", "source", "status", "simulated_start", "temporal_origin",
    "seed", "network_sha256", "input_provenance", "input_sha256_after", "replay_configuration",
    "counts", "files",
)

_SHA256 = re.compile(r"[0-9a-f]{64}")


class PreparacaoInvalida(ValueError):
    """Preparação recusada pela validação ou por uma restrição do banco: nada é importado."""


class PreparacaoJaRegistrada(ValueError):
    """Reimportação recusada: a preparação já está registrada e é append-only (CA-040; DEC-041, item 6)."""


class AmostraPreparada(NamedTuple):
    """Linha de `samples.csv` (→ `hydraulic_samples`)."""

    indice: int
    instante_relativo_s: int
    simulated_at: datetime


class LinhaNoPreparada(NamedTuple):
    """Linha de `nodes.csv` (→ `hydraulic_node_results`), com o ID nativo do `.inp`."""

    indice: int
    no_id: str
    no_tipo: str
    pressao_mca: float           # negativas preservadas, sem coerção
    carga_hidraulica_m: float
    demanda_ls: float
    qualidade_trace_pct: float


class LinhaLigacaoPreparada(NamedTuple):
    """Linha de `links.csv` (→ `hydraulic_link_results`), com os IDs nativos do `.inp`."""

    indice: int
    ligacao_id: str
    ligacao_tipo: str
    no_montante_id: str
    no_jusante_id: str
    vazao_ls: float
    velocidade_ms: float | None  # bomba: None (campo vazio), nunca zero
    perda_carga_m: float
    estado_codigo: int


@dataclass(frozen=True, kw_only=True)
class PreparacaoValidada:
    """Preparação conferida por `carregar_preparacao` (cap. 2 §2.5.3), pronta para `PreparationRepository`.

    `diretorio` é de onde ela foi lida (None quando devolvida por um repositório) e não entra na igualdade.
    """

    id: str
    scenario_id: str
    network_sha256: str
    manifest_sha256: str         # SHA-256 dos bytes LF versionados (DEC-041, item 5)
    simulated_start: datetime
    sample_step_s: int
    sample_count: int
    source: str
    contract_version: int
    manifest: dict[str, Any] = field(repr=False)
    amostras: tuple[AmostraPreparada, ...] = field(repr=False)
    nos: tuple[LinhaNoPreparada, ...] = field(repr=False)
    ligacoes: tuple[LinhaLigacaoPreparada, ...] = field(repr=False)
    diretorio: Path | None = field(default=None, compare=False)

    def __post_init__(self) -> None:
        for nome in ("id", "scenario_id", "source"):
            if not isinstance(getattr(self, nome), str) or not getattr(self, nome).strip():
                raise TypeError(f"PreparacaoValidada.{nome} deve ser texto não vazio")
        for nome in ("network_sha256", "manifest_sha256"):
            if not isinstance(getattr(self, nome), str) or not _SHA256.fullmatch(getattr(self, nome)):
                raise TypeError(f"PreparacaoValidada.{nome} deve ser SHA-256 em hexadecimal minúsculo")
        if not isinstance(self.simulated_start, datetime) or self.simulated_start.utcoffset() is None:
            raise TypeError("PreparacaoValidada.simulated_start deve ser datetime com timezone")
        if not isinstance(self.manifest, dict):
            raise TypeError("PreparacaoValidada.manifest deve ser dict")
        for nome in ("amostras", "nos", "ligacoes"):
            if not isinstance(getattr(self, nome), tuple):
                raise TypeError(f"PreparacaoValidada.{nome} deve ser tuple")

    @property
    def contagens(self) -> dict[str, int]:
        """Contagens das linhas carregadas, no formato de `manifest["counts"]`."""
        nos = {linha.no_id for linha in self.nos}
        ligacoes = {linha.ligacao_id for linha in self.ligacoes}
        return {"samples": len(self.amostras), "nodes": len(nos), "links": len(ligacoes),
                "node_rows": len(self.nos), "link_rows": len(self.ligacoes)}


# --------------------------------------------------------------------------------------------------
# Hashes


def sha256_bytes(dados: bytes) -> str:
    return hashlib.sha256(dados).hexdigest()


def sha256_manifesto(dados: bytes) -> str:
    """SHA-256 dos bytes LF do manifesto: CRLF→LF em memória, sem regravar o arquivo (DEC-041, item 5)."""
    return sha256_bytes(dados.replace(b"\r\n", b"\n"))


# --------------------------------------------------------------------------------------------------
# Validação


def _exigir(condicao: bool, mensagem: str) -> None:
    if not condicao:
        raise PreparacaoInvalida(mensagem)


def _texto(valor: object, nome: str) -> str:
    _exigir(isinstance(valor, str) and bool(valor.strip()), f"manifesto: {nome} deve ser texto não vazio")
    return valor


def _sha(valor: object, nome: str) -> str:
    _exigir(isinstance(valor, str) and bool(_SHA256.fullmatch(valor)),
            f"{nome} deve ser SHA-256 em hexadecimal minúsculo (64 caracteres)")
    return valor


def _inteiro_json(valor: object, nome: str) -> int:
    _exigir(isinstance(valor, int) and not isinstance(valor, bool), f"manifesto: {nome} deve ser inteiro")
    return valor


def _instante(texto: str, nome: str) -> datetime:
    try:
        instante = datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        raise PreparacaoInvalida(f"{nome}: data ISO 8601 inválida ({texto!r})") from None
    _exigir(instante.utcoffset() is not None, f"{nome}: data sem timezone ({texto!r})")
    return instante


def _recusar_constante(constante: str) -> float:
    raise PreparacaoInvalida(f"valor não finito {constante} (o jsonb do PostgreSQL não o aceita)")


def _float_json(texto: str) -> float:
    valor = float(texto)
    _exigir(math.isfinite(valor), f"número fora da faixa de double precision {texto[:40]!r}")
    return valor


def problema_jsonb(valor: object, caminho: str = "$") -> str | None:
    """Motivo pelo qual `valor` não é representável em `jsonb` (None se for): NaN/Infinity, NUL ou texto
    que não é UTF-8 válido (substituto isolado). Usado pela validação e pelo espelho da memória (REV-M1)."""
    if isinstance(valor, float):
        return None if math.isfinite(valor) else f"{caminho}: valor não finito {valor!r}"
    if isinstance(valor, str):
        if "\x00" in valor:
            return f"{caminho}: texto com o caractere NUL (\\u0000)"
        try:
            valor.encode("utf-8")
        except UnicodeEncodeError:
            return f"{caminho}: texto que não é UTF-8 válido"
        return None
    if isinstance(valor, dict):
        for chave, item in valor.items():
            motivo = problema_jsonb(chave, f"{caminho} (chave)") or problema_jsonb(item, f"{caminho}.{chave}")
            if motivo:
                return motivo
        return None
    if isinstance(valor, list):
        for posicao, item in enumerate(valor):
            motivo = problema_jsonb(item, f"{caminho}[{posicao}]")
            if motivo:
                return motivo
    return None


def _ler_json(dados: bytes, nome: str) -> dict:
    try:
        conteudo = json.loads(dados.decode("utf-8"), parse_constant=_recusar_constante, parse_float=_float_json)
    except PreparacaoInvalida as erro:
        raise PreparacaoInvalida(f"{nome}: JSON inválido: {erro}") from None
    except ValueError as erro:          # UnicodeDecodeError, JSONDecodeError, inteiro longo demais
        raise PreparacaoInvalida(f"{nome}: JSON inválido ({erro})") from None
    _exigir(isinstance(conteudo, dict), f"{nome}: esperado um objeto JSON")
    motivo = problema_jsonb(conteudo)
    _exigir(motivo is None, f"{nome}: conteúdo que o jsonb do PostgreSQL recusa ({motivo})")
    return conteudo


def _linhas_csv(dados: bytes, nome: str, colunas: tuple[str, ...]) -> list[list[str]]:
    try:
        texto = dados.decode("utf-8")
    except UnicodeDecodeError as erro:
        raise PreparacaoInvalida(f"{nome}: não é UTF-8 ({erro})") from None
    _exigir("\x00" not in texto, f"{nome}: contém o caractere NUL (o text do PostgreSQL não o aceita)")
    leitor = csv.reader(io.StringIO(texto, newline=""))
    cabecalho = next(leitor, None)
    _exigir(cabecalho is not None and tuple(cabecalho) == colunas,
            f"{nome}: cabeçalho {cabecalho} diferente do contrato {list(colunas)}")
    linhas = []
    for numero, linha in enumerate(leitor, start=2):
        _exigir(len(linha) == len(colunas), f"{nome}, linha {numero}: {len(linha)} campos, esperado {len(colunas)}")
        linhas.append(linha)
    return linhas


def _int_csv(texto: str, nome: str, numero: int, faixa: tuple[int, int] = FAIXA_INT4) -> int:
    """Inteiro do CSV dentro da `faixa` do tipo da coluna de destino (int4 por padrão; REV-M1)."""
    try:
        valor = int(texto)
    except ValueError:
        raise PreparacaoInvalida(f"{nome}, linha {numero}: inteiro inválido {texto!r}") from None
    _exigir(faixa[0] <= valor <= faixa[1],
            f"{nome}, linha {numero}: inteiro {valor} fora da faixa {faixa[0]}..{faixa[1]} da coluna de destino")
    return valor


def _float_csv(texto: str, nome: str, numero: int) -> float:
    try:
        valor = float(texto)
    except ValueError:
        raise PreparacaoInvalida(f"{nome}, linha {numero}: número inválido {texto!r}") from None
    _exigir(math.isfinite(valor), f"{nome}, linha {numero}: valor não finito {texto!r}")
    return valor


def _conferir_arquivos(diretorio: Path, arquivos: object) -> dict[str, bytes]:
    """Confere o SHA-256 de cada arquivo listado no manifesto e devolve os bytes lidos (uma única leitura)."""
    _exigir(isinstance(arquivos, dict) and bool(arquivos), "manifesto: files deve listar os arquivos e seus SHA-256")
    for obrigatorio in ARQUIVOS_OBRIGATORIOS:
        _exigir(obrigatorio in arquivos, f"manifesto: files sem {obrigatorio}")
    _exigir(ARQUIVO_MANIFESTO not in arquivos, "manifesto: files não pode listar o próprio manifest.json")
    conteudos = {}
    for nome, esperado in arquivos.items():
        _exigir(isinstance(nome, str) and nome == Path(nome).name and nome not in ("", ".", "..")
                and "/" not in nome and "\\" not in nome,
                f"manifesto: nome de arquivo inválido em files ({nome!r}); só nomes, sem caminho")
        _sha(esperado, f"manifesto: files[{nome!r}]")
        caminho = diretorio / nome
        _exigir(caminho.is_file(), f"arquivo listado no manifesto ausente: {nome}")
        dados = caminho.read_bytes()
        obtido = sha256_bytes(dados)
        _exigir(obtido == esperado, f"hash divergente em {nome}: manifesto {esperado[:12]}…, arquivo {obtido[:12]}…")
        conteudos[nome] = dados
    return conteudos


def _amostras(dados: bytes, inicio: datetime) -> tuple[AmostraPreparada, ...]:
    amostras = []
    for numero, linha in enumerate(_linhas_csv(dados, ARQUIVO_AMOSTRAS, COLUNAS_AMOSTRAS), start=2):
        indice = _int_csv(linha[0], ARQUIVO_AMOSTRAS, numero)
        instante = _int_csv(linha[1], ARQUIVO_AMOSTRAS, numero)
        esperado = len(amostras)
        _exigir(indice == esperado, f"{ARQUIVO_AMOSTRAS}, linha {numero}: índice {indice}, esperado {esperado} "
                                    "(índices 0..n-1 contíguos)")
        _exigir(instante == indice * PASSO_AMOSTRAL_S,
                f"{ARQUIVO_AMOSTRAS}, linha {numero}: instante_relativo_s {instante}, esperado {indice * PASSO_AMOSTRAL_S}")
        simulado = _instante(linha[2], f"{ARQUIVO_AMOSTRAS}, linha {numero}")
        _exigir(simulado == inicio + timedelta(seconds=instante),
                f"{ARQUIVO_AMOSTRAS}, linha {numero}: data_hora_simulada {linha[2]} ≠ simulated_start + {instante} s")
        amostras.append(AmostraPreparada(indice, instante, simulado))
    _exigir(bool(amostras), f"{ARQUIVO_AMOSTRAS}: nenhuma amostra")
    return tuple(amostras)


def _por_amostra(linhas: list, nome: str, amostras: tuple[AmostraPreparada, ...], chave, tipo) -> None:
    """Mesmo conjunto de elementos (ID → tipo) em cada amostra, sem ID repetido; índice e instante coerentes."""
    elementos: dict[int, dict] = {amostra.indice: {} for amostra in amostras}
    for numero, (linha, instante) in enumerate(linhas, start=2):
        _exigir(linha.indice in elementos, f"{nome}, linha {numero}: índice {linha.indice} sem amostra")
        _exigir(instante == amostras[linha.indice].instante_relativo_s,
                f"{nome}, linha {numero}: instante_relativo_s {instante} ≠ o da amostra {linha.indice}")
        _exigir(chave(linha) not in elementos[linha.indice],
                f"{nome}, linha {numero}: elemento {chave(linha)} repetido na amostra {linha.indice}")
        elementos[linha.indice][chave(linha)] = tipo(linha)
    primeiro = elementos[0]
    _exigir(bool(primeiro), f"{nome}: nenhuma linha na amostra 0")
    for indice, conjunto in elementos.items():
        _exigir(conjunto == primeiro, f"{nome}: a amostra {indice} não tem os mesmos elementos da amostra 0")


def _nos(dados: bytes, amostras: tuple[AmostraPreparada, ...]) -> tuple[LinhaNoPreparada, ...]:
    lidas = []
    for numero, linha in enumerate(_linhas_csv(dados, ARQUIVO_NOS, COLUNAS_NOS), start=2):
        _exigir(linha[3] in TIPOS_NO, f"{ARQUIVO_NOS}, linha {numero}: tipo {linha[3]!r} fora de {TIPOS_NO}")
        _exigir(bool(linha[2]), f"{ARQUIVO_NOS}, linha {numero}: no_id vazio")
        no = LinhaNoPreparada(
            _int_csv(linha[0], ARQUIVO_NOS, numero), linha[2], linha[3],
            *(_float_csv(valor, ARQUIVO_NOS, numero) for valor in linha[4:8]))
        lidas.append((no, _int_csv(linha[1], ARQUIVO_NOS, numero)))
    _por_amostra(lidas, ARQUIVO_NOS, amostras, lambda no: no.no_id, lambda no: no.no_tipo)
    return tuple(sorted((no for no, _ in lidas), key=lambda no: (no.indice, no.no_id)))


def _ligacoes(dados: bytes, amostras: tuple[AmostraPreparada, ...]) -> tuple[LinhaLigacaoPreparada, ...]:
    lidas = []
    for numero, linha in enumerate(_linhas_csv(dados, ARQUIVO_LIGACOES, COLUNAS_LIGACOES), start=2):
        tipo = linha[3]
        _exigir(tipo in TIPOS_LIGACAO, f"{ARQUIVO_LIGACOES}, linha {numero}: tipo {tipo!r} fora de {TIPOS_LIGACAO}")
        _exigir(all(linha[i] for i in (2, 4, 5)), f"{ARQUIVO_LIGACOES}, linha {numero}: ID ou extremidade vazia")
        velocidade = None if linha[7] == "" else _float_csv(linha[7], ARQUIVO_LIGACOES, numero)
        _exigir(not (tipo == "Pump" and velocidade is not None),
                f"{ARQUIVO_LIGACOES}, linha {numero}: bomba com velocidade (deve ficar vazia, nunca zero)")
        ligacao = LinhaLigacaoPreparada(
            _int_csv(linha[0], ARQUIVO_LIGACOES, numero), linha[2], tipo, linha[4], linha[5],
            _float_csv(linha[6], ARQUIVO_LIGACOES, numero), velocidade,
            _float_csv(linha[8], ARQUIVO_LIGACOES, numero),
            _int_csv(linha[9], ARQUIVO_LIGACOES, numero, FAIXA_SMALLINT))     # estado_codigo smallint
        lidas.append((ligacao, _int_csv(linha[1], ARQUIVO_LIGACOES, numero)))
    _por_amostra(lidas, ARQUIVO_LIGACOES, amostras,
                 lambda ligacao: ligacao.ligacao_id,
                 lambda ligacao: (ligacao.ligacao_tipo, ligacao.no_montante_id, ligacao.no_jusante_id))
    return tuple(sorted((ligacao for ligacao, _ in lidas), key=lambda ligacao: (ligacao.indice, ligacao.ligacao_id)))


def _conferir_contagens(declaradas: object, preparacao_contagens: dict[str, int]) -> None:
    _exigir(isinstance(declaradas, dict), "manifesto: counts ausente")
    for chave in CHAVES_CONTAGEM:
        _inteiro_json(declaradas.get(chave), f"counts.{chave}")
    _exigir(declaradas["node_rows"] == declaradas["samples"] * declaradas["nodes"],
            "manifesto: counts.node_rows ≠ samples × nodes")
    _exigir(declaradas["link_rows"] == declaradas["samples"] * declaradas["links"],
            "manifesto: counts.link_rows ≠ samples × links")
    for chave in CHAVES_CONTAGEM:
        _exigir(declaradas[chave] == preparacao_contagens[chave],
                f"contagem divergente em {chave}: manifesto {declaradas[chave]}, lido {preparacao_contagens[chave]}")


def carregar_preparacao(diretorio: Path) -> PreparacaoValidada:
    """Valida o diretório de preparação e devolve a `PreparacaoValidada` (cap. 2 §2.5.3; DEC-041).

    Levanta `PreparacaoInvalida` com o motivo na primeira divergência. Não escreve nada.
    """
    diretorio = Path(diretorio)
    _exigir(diretorio.is_dir(), f"diretório de preparação inexistente: {diretorio}")
    caminho_manifesto = diretorio / ARQUIVO_MANIFESTO
    _exigir(caminho_manifesto.is_file(), f"{ARQUIVO_MANIFESTO} ausente em {diretorio}")
    bruto = caminho_manifesto.read_bytes()
    manifesto = _ler_json(bruto, ARQUIVO_MANIFESTO)

    faltam = [chave for chave in CHAVES_MANIFESTO if chave not in manifesto]
    _exigir(not faltam, f"manifesto sem {', '.join(faltam)}")
    _exigir(manifesto["status"] == STATUS_APROVADO,
            f"manifesto com status {manifesto['status']!r}: só preparações {STATUS_APROVADO!r} são importadas")
    _exigir(_inteiro_json(manifesto["contract_version"], "contract_version") == CONTRACT_VERSION,
            f"manifesto: contract_version {manifesto['contract_version']}, esperado {CONTRACT_VERSION}")
    _exigir(manifesto["source"] == FONTE, f"manifesto: source {manifesto['source']!r}, esperado {FONTE!r}")
    _exigir(manifesto["temporal_origin"] == ORIGEM_TEMPORAL,
            f"manifesto: temporal_origin {manifesto['temporal_origin']!r}, esperado {ORIGEM_TEMPORAL!r}")
    _exigir(manifesto["seed"] is None, "manifesto: seed deve ser null (preparação sem aleatoriedade)")
    identificador = _texto(manifesto["id"], "id")
    cenario_id = _texto(manifesto["scenario_id"], "scenario_id")
    inicio = _instante(_texto(manifesto["simulated_start"], "simulated_start"), "manifesto: simulated_start")
    configuracao = manifesto["replay_configuration"]
    _exigir(isinstance(configuracao, dict)
            and _inteiro_json(configuracao.get("sample_step_s"), "replay_configuration.sample_step_s") == PASSO_AMOSTRAL_S,
            f"manifesto: replay_configuration.sample_step_s deve ser {PASSO_AMOSTRAL_S} (DEC-017)")

    rede = _sha(manifesto["network_sha256"], "manifesto: network_sha256")
    proveniencia = manifesto["input_provenance"]
    modelo = proveniencia.get("model") if isinstance(proveniencia, dict) else None
    _exigir(isinstance(modelo, dict) and modelo.get("sha256") == rede,
            "manifesto: input_provenance.model.sha256 diferente de network_sha256")
    _exigir(manifesto["input_sha256_after"] == rede,
            "manifesto: input_sha256_after diferente de network_sha256 (.inp alterado durante a preparação)")

    conteudos = _conferir_arquivos(diretorio, manifesto["files"])
    cenario = _ler_json(conteudos[ARQUIVO_CENARIO], ARQUIVO_CENARIO)
    _exigir(cenario.get("id") == cenario_id, f"{ARQUIVO_CENARIO}: id {cenario.get('id')!r} ≠ scenario_id {cenario_id!r}")
    _exigir(cenario.get("network_sha256") == rede, f"{ARQUIVO_CENARIO}: network_sha256 diferente do manifesto")

    amostras = _amostras(conteudos[ARQUIVO_AMOSTRAS], inicio)
    preparacao = PreparacaoValidada(
        id=identificador, scenario_id=cenario_id, network_sha256=rede, manifest_sha256=sha256_manifesto(bruto),
        simulated_start=inicio, sample_step_s=PASSO_AMOSTRAL_S, sample_count=len(amostras), source=FONTE,
        contract_version=CONTRACT_VERSION, manifest=manifesto, amostras=amostras,
        nos=_nos(conteudos[ARQUIVO_NOS], amostras), ligacoes=_ligacoes(conteudos[ARQUIVO_LIGACOES], amostras),
        diretorio=diretorio,
    )
    _conferir_contagens(manifesto["counts"], preparacao.contagens)
    return preparacao
