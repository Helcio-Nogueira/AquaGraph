"""T00-17 (DEC-019, DEC-026, DEC-050; cap. 2 §2.5.8 e §2.7.2): configuração e regras versionadas.

Só biblioteca padrão (cap. 2 §2.3.1): `tomllib` para as regras e um leitor próprio de `.env`
(sem python-dotenv). Dois carregadores:

- `carregar_regras(versao, diretorio)`: lê `config/regras-vN.toml`, confere `[meta] versao_regras`
  igual ao nome do arquivo e valida seção, chave e tipo de cada parâmetro contra `ESQUEMA_REGRAS`.
- `carregar_configuracao(ambiente=None, arquivo_env=None)`: variáveis de ambiente > `.env` >
  padrões; nos campos do assistente (DEC-050), variáveis > `.env` > `[f09]` das regras.

Perfis de persistência (`AQUAGRAPH_PERSISTENCIA`): `postgres` (processos reais), `memoria` (testes e AppTest) e
`demo` (DF-01, DEC-054: front-end em modo demonstração, sem PostgreSQL, worker nem Ollama; velocidade do relógio da
demonstração em `AQUAGRAPH_DEMO_S_POR_AMOSTRA`, padrão 60 s por amostra, divisor de 3600). A velocidade só é lida e
validada no perfil `demo` (DF-02, revisão do DF-01, nota d): um valor inválido não impede os perfis `postgres` e
`memoria` de subir.

Modo operador (`AQUAGRAPH_MODO_OPERADOR`, 0|1, padrão 0; DEC-042, item 2): lido na partida do processo; só com 1 o
Web App mostra o painel "Controle da demonstração" (DF-02: no perfil `demo`). Avaliadores nunca veem controles.

Nenhum segredo é lido de arquivo versionado. O token do Ollama (`AQUAGRAPH_OLLAMA_TOKEN`) só vem
do ambiente do processo e não aparece no `repr`.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
import os
import re
import tomllib
from types import MappingProxyType
from typing import Any, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


RAIZ = Path(__file__).resolve().parents[1]          # implement/ (DEC-024)
DIRETORIO_REGRAS = RAIZ / "config"
ARQUIVO_ENV_PADRAO = RAIZ / ".env"                  # ignorado pelo Git; opcional
PASTA_POSTGRES_DEV = Path("AquaGraph") / "PostgreSQL-17.11-5"   # ao lado do runtime.json (DEC-026)
PGPASS_PROCESSOS = "pgpass-processos.conf"          # nunca o pgpass.conf do superusuário (DEC-026, item 4)

PERFIS = ("dev", "teste", "producao")
PERSISTENCIAS = ("postgres", "memoria", "demo")   # demo: demonstração sem PostgreSQL, worker nem Ollama (DEC-054)
FORMATOS_LOG = ("json", "texto")
NIVEIS_LOG = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
SEVERIDADES = ("informativo", "atencao", "alerta", "critico")   # DEC-042: informativo < atencao < alerta < critico
CATEGORIAS_F07 = ("critica", "alta", "media", "baixa", "insignificante")
TIPOS_TAREFA_COM_LIMITE = ("simulacao", "avaliacao_hipoteses", "deteccao", "priorizacao", "treinamento", "ingestao")
PASSO_AMOSTRA_S = 3600                              # DEC-017: amostras horárias (sample_step_s da preparação)

# Padrões das variáveis sem segredo (cap. 2 §2.7.2; iguais aos de implement/.env.example).
# Ficam fora daqui: AQUAGRAPH_DB_USUARIO e AQUAGRAPH_DB_PAPEL (definidos por processo pelo lançador),
# PGPASSFILE (padrão calculado no perfil dev) e as variáveis do assistente, cujo padrão é a seção
# [f09] das regras (interruptor único, DEC-050).
PADROES = MappingProxyType({
    "AQUAGRAPH_PERFIL": "dev",
    "AQUAGRAPH_PERSISTENCIA": "postgres",
    "AQUAGRAPH_DB_HOST": "127.0.0.1",
    "AQUAGRAPH_DB_PORTA": "55432",
    "AQUAGRAPH_DB_NOME": "aquagraph_dev",
    "AQUAGRAPH_DB_SCHEMA": "aquagraph",
    "AQUAGRAPH_DB_TIMEOUT_CONEXAO_S": "3",
    "AQUAGRAPH_DB_POOL_TAMANHO": "2",
    "AQUAGRAPH_DB_POOL_EXTRA": "2",
    "AQUAGRAPH_TESTE_DB_NOME": "aquagraph_test",
    "AQUAGRAPH_EXIGIR_PG": "0",
    "AQUAGRAPH_DIR_DADOS": r"%LOCALAPPDATA%\AquaGraph\dados",
    "AQUAGRAPH_PREPARACAO": "data/prepared/net3/reference-v1",
    "AQUAGRAPH_TOPOLOGIA": "data/prepared/net3/topologia-v1",
    "AQUAGRAPH_MOCKS": "../mocks",
    "AQUAGRAPH_REGRAS": "regras-v1",
    "AQUAGRAPH_FUSO_EXIBICAO": "UTC",
    "AQUAGRAPH_DEMO_S_POR_AMOSTRA": "60",
    "AQUAGRAPH_MODO_OPERADOR": "0",
    "AQUAGRAPH_WORKER_INTERVALO_S": "1",
    "AQUAGRAPH_WORKER_HEARTBEAT_S": "5",
    "AQUAGRAPH_TAREFA_PRAZO_ABANDONO_S": "30",
    "AQUAGRAPH_LOG_NIVEL": "INFO",
    "AQUAGRAPH_LOG_FORMATO": "json",
})
# Sobrepõem a seção [f09] das regras quando definidas (DEC-050, item 3).
VARIAVEIS_F09 = MappingProxyType({
    "AQUAGRAPH_ASSISTENTE_HABILITADO": "habilitado",
    "AQUAGRAPH_OLLAMA_URL": "url",
    "AQUAGRAPH_OLLAMA_MODELO": "modelo",
    "AQUAGRAPH_OLLAMA_TIMEOUT_S": "timeout_s",
    "AQUAGRAPH_OLLAMA_CONCORRENCIA": "concorrencia",
})
# Sobrepõe [tarefas] limite_tentativas das regras quando definida (cap. 2 §2.7.2).
VARIAVEL_TENTATIVAS = "AQUAGRAPH_TAREFA_TENTATIVAS"
# Segredo: só do ambiente do processo, nunca do .env nem de arquivo versionado (DEC-019, DEC-050).
VARIAVEL_TOKEN = "AQUAGRAPH_OLLAMA_TOKEN"


# ---------------------------------------------------------------------------------------------
# Regras versionadas (config/regras-vN.toml)
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Tipo:
    """Tipo esperado de um parâmetro das regras e a conversão aplicada na leitura."""

    nome: str
    valores: tuple[Any, ...] = ()       # enum de textos, ou chaves exigidas de uma tabela
    tamanho: int | None = None          # listas de tamanho fixo


INT = Tipo("int")
FLOAT = Tipo("float")                   # aceita inteiro do TOML e devolve float
STR = Tipo("str")
BOOL = Tipo("bool")
DATA_HORA = Tipo("data_hora")           # texto ISO 8601 com fuso → datetime com tzinfo
FAIXA = Tipo("faixa")                   # [min, max] → tuple[float, float], min ≤ max


def enum(*valores: str) -> Tipo:
    return Tipo("enum", valores)


def tabela_int(*chaves: str) -> Tipo:
    return Tipo("tabela_int", chaves)


def tabela_float(*chaves: str) -> Tipo:
    return Tipo("tabela_float", chaves)


def lista_float(tamanho: int) -> Tipo:
    return Tipo("lista_float", tamanho=tamanho)


SEVERIDADE = enum(*SEVERIDADES)

# Esquema de regras-v1 (cap. 1 §1.5). Toda seção e toda chave são obrigatórias, e chave
# desconhecida é erro: um parâmetro novo exige atualizar este esquema e uma nova versão do arquivo.
ESQUEMA_REGRAS: Mapping[str, Mapping[str, Tipo]] = MappingProxyType({
    "meta": {"versao_regras": STR},
    "atualidade": {
        "regra_atualidade": STR, "regra_comunicacao": STR,
        "limiar_desatualizada_h": INT, "limiar_sem_comunicacao_h": INT,
    },
    "validacao_fisica": {
        "regra_id": STR, "pressao_simulada_minima_valida_mca": FLOAT,
        "pressao_real_valida_mca": FAIXA, "pressao_real_suspeita_mca": FAIXA,
        "nivel_tanque_tolerancia_m": FLOAT, "velocidade_valida_ms": FAIXA,
        "velocidade_suspeita_max_ms": FLOAT, "trace_pct": FAIXA, "cota_m": FAIXA,
        "diametro_max_mm": FLOAT, "extensao_max_m": FLOAT, "ano_instalacao_min": INT,
        "profundidade_max_m": FLOAT,
    },
    "discriminacao": {
        "regra_id": STR, "limiar_pressao_mca": FLOAT, "limiar_vazao_ls": FLOAT, "estatistica": STR,
    },
    "tela2": {"horizonte": enum("cursor", "completo")},
    "simulacao": {
        "modo": enum("tarefa", "sincrono"), "timeout_s": INT, "limite_tentativas": INT,
        "referencia_minima_percentual": FLOAT,
    },
    "tarefas": {"limite_s": tabela_int(*TIPOS_TAREFA_COM_LIMITE), "limite_tentativas": INT},
    "operacao": {"worker_sem_sinal_s": INT},
    "severidade": {
        "sensor_sem_comunicacao": SEVERIDADE, "sensor_intermitente": SEVERIDADE,
        "leitura_desatualizada": SEVERIDADE, "pressao_negativa_simulada": SEVERIDADE,
        "leitura_invalida": SEVERIDADE, "ocorrencia_deteccao_experimental": SEVERIDADE,
        "deteccao_experimental": SEVERIDADE, "evento_operacional_minimo": SEVERIDADE,
        "janela_evento_operacional_h": INT, "reproducao_falhou": SEVERIDADE, "banner_minimo": SEVERIDADE,
    },
    "f06": {"prioridade_alta_min": FLOAT},
    "f07": {
        "data_referencia": DATA_HORA, "data_corte_T": DATA_HORA, "primeiro_corte_treino": DATA_HORA,
        "random_state": INT, "n_estimators": INT, "min_samples_leaf": INT, "class_weight": STR,
        "ajuste_por_fator_ausente": FLOAT, "ajuste_maximo": FLOAT,
        "fracoes_categoria": tabela_float(*CATEGORIAS_F07),
        "piso_categoria_incerteza": enum(*CATEGORIAS_F07), "validade_dias": INT,
        "imputacao_idade_quantil": FLOAT, "imputacao_diametro_quantil": FLOAT,
        "imputacao_extensao_quantil": FLOAT, "imputacao_historico_quantil": FLOAT,
        "consequencia_quantil_alta": FLOAT, "consequencia_quantil_media": FLOAT,
    },
    "f08": {"justificativa_min_caracteres": INT},
    "f10": {
        "habilitado": BOOL, "semente_eventos": INT, "n_eventos": INT, "divisao": lista_float(3),
        "janela_amostras": INT, "k_sigma": FLOAT, "m_consecutivas": INT, "similaridade_minima": FLOAT,
        "margem_minima_top2": FLOAT, "top_candidatos": INT,
    },
    "f09": {"habilitado": BOOL, "url": STR, "modelo": STR, "timeout_s": INT, "concorrencia": INT},
})

_PADRAO_VERSAO = re.compile(r"regras-v[1-9][0-9]*")


@dataclass(frozen=True)
class Regras:
    """Regras de uma versão: seções somente leitura, com valores já convertidos e validados.

    Uso: `regras["atualidade"]["limiar_desatualizada_h"]`. Cada análise grava `regras.versao`.
    """

    versao: str
    arquivo: Path
    secoes: Mapping[str, Mapping[str, Any]]

    def __getitem__(self, secao: str) -> Mapping[str, Any]:
        return self.secoes[secao]


def _e_numero(valor: Any) -> bool:
    return isinstance(valor, (int, float)) and not isinstance(valor, bool)


def _converter(secao: str, chave: str, valor: Any, tipo: Tipo) -> Any:
    local = f"[{secao}] {chave}"
    if tipo.nome == "int":
        if type(valor) is not int:
            raise TypeError(f"{local}: esperado inteiro, obtido {type(valor).__name__}")
        return valor
    if tipo.nome == "float":
        if not _e_numero(valor):
            raise TypeError(f"{local}: esperado número, obtido {type(valor).__name__}")
        return float(valor)
    if tipo.nome == "bool":
        if type(valor) is not bool:
            raise TypeError(f"{local}: esperado booleano, obtido {type(valor).__name__}")
        return valor
    if tipo.nome in ("str", "enum", "data_hora"):
        if not isinstance(valor, str) or not valor.strip():
            raise TypeError(f"{local}: esperado texto não vazio, obtido {valor!r}")
        if tipo.nome == "enum" and valor not in tipo.valores:
            raise ValueError(f"{local}: {valor!r} fora de {tipo.valores}")
        if tipo.nome == "data_hora":
            try:
                data = datetime.fromisoformat(valor)
            except ValueError as erro:
                raise ValueError(f"{local}: data ISO 8601 inválida: {valor!r}") from erro
            if data.utcoffset() is None:
                raise ValueError(f"{local}: data sem fuso: {valor!r}")
            return data
        return valor
    if tipo.nome in ("faixa", "lista_float"):
        tamanho = 2 if tipo.nome == "faixa" else tipo.tamanho
        if not isinstance(valor, list) or len(valor) != tamanho or not all(_e_numero(v) for v in valor):
            raise TypeError(f"{local}: esperada lista de {tamanho} números, obtido {valor!r}")
        convertido = tuple(float(v) for v in valor)
        if tipo.nome == "faixa" and convertido[0] > convertido[1]:
            raise ValueError(f"{local}: faixa com mínimo maior que o máximo: {valor!r}")
        return convertido
    if tipo.nome in ("tabela_int", "tabela_float"):
        if not isinstance(valor, dict):
            raise TypeError(f"{local}: esperada tabela, obtido {type(valor).__name__}")
        if set(valor) != set(tipo.valores):
            raise ValueError(f"{local}: chaves {sorted(valor)} diferentes de {sorted(tipo.valores)}")
        item = INT if tipo.nome == "tabela_int" else FLOAT
        return MappingProxyType({k: _converter(secao, f"{chave}.{k}", v, item) for k, v in valor.items()})
    raise AssertionError(f"tipo desconhecido no esquema: {tipo.nome}")


def carregar_regras(versao: str, diretorio: Path) -> Regras:
    """Lê `<diretorio>/<versao>.toml` (tomllib) e valida contra `ESQUEMA_REGRAS` (DEC-019, item 3a)."""
    if not isinstance(versao, str) or not _PADRAO_VERSAO.fullmatch(versao):
        raise ValueError(f"versão de regras inválida: {versao!r} (esperado 'regras-vN')")
    arquivo = Path(diretorio) / f"{versao}.toml"
    if not arquivo.is_file():
        raise FileNotFoundError(f"arquivo de regras não encontrado: {arquivo}")
    with arquivo.open("rb") as fluxo:
        dados = tomllib.load(fluxo)

    faltando = [secao for secao in ESQUEMA_REGRAS if secao not in dados]
    sobrando = [secao for secao in dados if secao not in ESQUEMA_REGRAS]
    if faltando or sobrando:
        raise ValueError(f"{arquivo.name}: seções ausentes {faltando}, desconhecidas {sobrando}")
    secoes: dict[str, Mapping[str, Any]] = {}
    for secao, esquema in ESQUEMA_REGRAS.items():
        conteudo = dados[secao]
        if not isinstance(conteudo, dict):
            raise TypeError(f"{arquivo.name}: [{secao}] deve ser uma tabela")
        faltando = [chave for chave in esquema if chave not in conteudo]
        sobrando = [chave for chave in conteudo if chave not in esquema]
        if faltando or sobrando:
            raise ValueError(f"{arquivo.name}: [{secao}] chaves ausentes {faltando}, desconhecidas {sobrando}")
        secoes[secao] = MappingProxyType(
            {chave: _converter(secao, chave, conteudo[chave], tipo) for chave, tipo in esquema.items()})

    if secoes["meta"]["versao_regras"] != versao:
        raise ValueError(f"{arquivo.name}: [meta] versao_regras = {secoes['meta']['versao_regras']!r}, "
                         f"diferente do nome do arquivo ({versao!r})")
    return Regras(versao=versao, arquivo=arquivo, secoes=MappingProxyType(secoes))


# ---------------------------------------------------------------------------------------------
# Configuração de processo (variáveis de ambiente + .env opcional)
# ---------------------------------------------------------------------------------------------

@dataclass(frozen=True, kw_only=True)
class ConfiguracaoBanco:
    host: str
    porta: int
    nome: str
    usuario: str
    schema: str
    papel: str | None
    timeout_conexao_s: int
    pool_tamanho: int
    pool_extra: int
    sem_pool: bool                       # NullPool em ferramentas e testes (DEC-026, item 6)
    pgpassfile: Path | None              # arquivo de senhas dos processos; o código não guarda senha


@dataclass(frozen=True, kw_only=True)
class ConfiguracaoWorker:
    intervalo_s: float                   # DEC-017: consulta a cada 1 s
    heartbeat_s: float
    prazo_abandono_s: float
    tentativas: int                      # AQUAGRAPH_TAREFA_TENTATIVAS ou [tarefas] limite_tentativas
    limites_s: Mapping[str, int]         # [tarefas] limite_s das regras


@dataclass(frozen=True, kw_only=True)
class ConfiguracaoAssistente:
    habilitado: bool                     # interruptor único (DEC-050)
    url: str
    modelo: str
    timeout_s: int
    concorrencia: int
    token: str | None = field(default=None, repr=False)   # só do ambiente do processo


@dataclass(frozen=True, kw_only=True)
class ConfiguracaoLog:
    nivel: str
    formato: Literal["json", "texto"]


@dataclass(frozen=True, kw_only=True)
class Configuracao:
    perfil: Literal["dev", "teste", "producao"]
    persistencia: Literal["postgres", "memoria", "demo"]
    banco: ConfiguracaoBanco | None
    banco_teste_nome: str                # AQUAGRAPH_TESTE_DB_NOME
    exigir_pg: bool                      # AQUAGRAPH_EXIGIR_PG=1: teste de integração falha em vez de pular
    dir_dados: Path                      # artefatos/, logs/, tmp/ — fora do repositório
    preparacao: Path
    topologia: Path
    mocks: Path
    regras_versao: str                   # "regras-v1"
    fuso_exibicao: str                   # DEC-035
    worker: ConfiguracaoWorker
    assistente: ConfiguracaoAssistente
    log: ConfiguracaoLog
    demo_s_por_amostra: int = 60         # perfil demo (DF-01): segundos reais por amostra; divisor de 3600
    modo_operador: bool = False          # AQUAGRAPH_MODO_OPERADOR=1: painel "Controle da demonstração" (DEC-042)


_PADRAO_VARIAVEL = re.compile(r"%([^%]+)%")


def ler_arquivo_env(arquivo: Path) -> dict[str, str]:
    """Lê `CHAVE=valor` de um `.env`: ignora linhas vazias e `#`; aceita comentário após espaço e aspas."""
    valores: dict[str, str] = {}
    texto = Path(arquivo).read_text(encoding="utf-8-sig")
    for numero, linha in enumerate(texto.splitlines(), start=1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        chave, separador, valor = linha.partition("=")
        chave = chave.strip()
        if not separador or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", chave):
            raise ValueError(f"{arquivo}:{numero}: linha inválida (esperado CHAVE=valor)")
        valor = valor.strip()
        if valor[:1] in ("'", '"'):
            fim = valor.find(valor[0], 1)
            if fim < 0:
                raise ValueError(f"{arquivo}:{numero}: aspas sem fechamento")
            valor = valor[1:fim]
        else:
            valor = re.split(r"\s+#", valor, maxsplit=1)[0].strip()
        valores[chave] = valor
    return valores


def _expandir(valor: str, variaveis: Mapping[str, str], nome: str) -> str:
    """Expande `%VAR%` (como o `os.path.expandvars` no Windows), resolvendo pelo ambiente informado."""
    def substituir(achado: re.Match) -> str:
        resolvido = variaveis.get(achado.group(1))
        if not resolvido:
            raise ValueError(f"{nome}: variável %{achado.group(1)}% não definida no ambiente")
        return resolvido
    return _PADRAO_VARIAVEL.sub(substituir, valor)


def _caminho(valor: str, variaveis: Mapping[str, str], nome: str) -> Path:
    caminho = Path(_expandir(valor, variaveis, nome))
    return caminho if caminho.is_absolute() else (RAIZ / caminho)


def _inteiro(valor: str, nome: str, minimo: int = 0) -> int:
    try:
        numero = int(valor)
    except ValueError as erro:
        raise ValueError(f"{nome}: esperado inteiro, obtido {valor!r}") from erro
    if numero < minimo:
        raise ValueError(f"{nome}: deve ser ≥ {minimo}, obtido {numero}")
    return numero


def _positivo(valor: str, nome: str) -> float:
    try:
        numero = float(valor)
    except ValueError as erro:
        raise ValueError(f"{nome}: esperado número, obtido {valor!r}") from erro
    if not numero > 0:
        raise ValueError(f"{nome}: deve ser > 0, obtido {valor!r}")
    return numero


def _booleano(valor: str, nome: str) -> bool:
    if valor not in ("0", "1"):
        raise ValueError(f"{nome}: esperado 0 ou 1, obtido {valor!r}")
    return valor == "1"


def _opcao(valor: str, nome: str, opcoes: tuple[str, ...]) -> str:
    if valor not in opcoes:
        raise ValueError(f"{nome}: {valor!r} fora de {opcoes}")
    return valor


def carregar_configuracao(ambiente: Mapping[str, str] | None = None,
                          arquivo_env: Path | None = None, *,
                          diretorio_regras: Path | None = None) -> Configuracao:
    """Monta a `Configuracao` do processo (cap. 2 §2.7.2).

    Precedência: variáveis de `ambiente` (padrão: `os.environ`) > `arquivo_env` (padrão:
    `implement/.env`, se existir) > `PADROES`. Uma variável presente com valor vazio conta como
    não definida. Nos campos do assistente, o último nível é a seção `[f09]` das regras
    (`AQUAGRAPH_ASSISTENTE_HABILITADO` sobrepõe `habilitado`; `AQUAGRAPH_OLLAMA_*`, o resto — DEC-050).
    """
    processo = dict(os.environ if ambiente is None else ambiente)
    arquivo = ARQUIVO_ENV_PADRAO if arquivo_env is None else Path(arquivo_env)
    do_arquivo = ler_arquivo_env(arquivo) if arquivo.is_file() else {}
    do_arquivo.pop(VARIAVEL_TOKEN, None)                 # segredo nunca vem de arquivo
    combinado = {**do_arquivo, **processo}

    def valor(nome: str) -> str | None:
        texto = combinado.get(nome)
        if texto is None or not texto.strip():
            return PADROES.get(nome)
        return texto.strip()

    perfil = _opcao(valor("AQUAGRAPH_PERFIL"), "AQUAGRAPH_PERFIL", PERFIS)
    persistencia = _opcao(valor("AQUAGRAPH_PERSISTENCIA"), "AQUAGRAPH_PERSISTENCIA", PERSISTENCIAS)

    regras_versao = valor("AQUAGRAPH_REGRAS")
    regras = carregar_regras(regras_versao, DIRETORIO_REGRAS if diretorio_regras is None else diretorio_regras)

    banco = None
    if persistencia == "postgres":
        ausentes = [nome for nome in ("AQUAGRAPH_DB_HOST", "AQUAGRAPH_DB_NOME", "AQUAGRAPH_DB_USUARIO")
                    if not valor(nome)]
        if ausentes:
            raise ValueError(f"AQUAGRAPH_PERSISTENCIA=postgres sem banco configurado: defina {', '.join(ausentes)} "
                             "(veja implement/.env.example) ou use AQUAGRAPH_PERSISTENCIA=memoria")
        pgpass = valor("PGPASSFILE")
        if pgpass:
            pgpassfile = Path(_expandir(pgpass, combinado, "PGPASSFILE"))
        elif perfil == "dev" and combinado.get("LOCALAPPDATA"):
            pgpassfile = Path(combinado["LOCALAPPDATA"]) / PASTA_POSTGRES_DEV / PGPASS_PROCESSOS
        else:
            pgpassfile = None
        banco = ConfiguracaoBanco(
            host=valor("AQUAGRAPH_DB_HOST"),
            porta=_inteiro(valor("AQUAGRAPH_DB_PORTA"), "AQUAGRAPH_DB_PORTA", 1),
            nome=valor("AQUAGRAPH_DB_NOME"),
            usuario=valor("AQUAGRAPH_DB_USUARIO"),
            schema=valor("AQUAGRAPH_DB_SCHEMA"),
            papel=valor("AQUAGRAPH_DB_PAPEL"),
            timeout_conexao_s=_inteiro(valor("AQUAGRAPH_DB_TIMEOUT_CONEXAO_S"), "AQUAGRAPH_DB_TIMEOUT_CONEXAO_S", 1),
            pool_tamanho=_inteiro(valor("AQUAGRAPH_DB_POOL_TAMANHO"), "AQUAGRAPH_DB_POOL_TAMANHO", 1),
            pool_extra=_inteiro(valor("AQUAGRAPH_DB_POOL_EXTRA"), "AQUAGRAPH_DB_POOL_EXTRA"),
            sem_pool=perfil == "teste",
            pgpassfile=pgpassfile,
        )

    demo_s_por_amostra = int(PADROES["AQUAGRAPH_DEMO_S_POR_AMOSTRA"])
    if persistencia == "demo":                       # só o perfil demo usa (e valida) a velocidade (DF-02, nota d)
        demo_s_por_amostra = _inteiro(valor("AQUAGRAPH_DEMO_S_POR_AMOSTRA"), "AQUAGRAPH_DEMO_S_POR_AMOSTRA", 1)
        if PASSO_AMOSTRA_S % demo_s_por_amostra:
            raise ValueError(f"AQUAGRAPH_DEMO_S_POR_AMOSTRA: deve dividir {PASSO_AMOSTRA_S} s (1 h simulada) sem "
                             f"resto, obtido {demo_s_por_amostra} (ex.: 60, 30, 15, 10, 5, 1)")
    modo_operador = _booleano(valor("AQUAGRAPH_MODO_OPERADOR"), "AQUAGRAPH_MODO_OPERADOR")

    fuso = valor("AQUAGRAPH_FUSO_EXIBICAO")
    try:
        ZoneInfo(fuso)
    except (ZoneInfoNotFoundError, ValueError) as erro:
        raise ValueError(f"AQUAGRAPH_FUSO_EXIBICAO: fuso desconhecido {fuso!r}") from erro

    tarefas = regras["tarefas"]
    tentativas = valor(VARIAVEL_TENTATIVAS)
    worker = ConfiguracaoWorker(
        intervalo_s=_positivo(valor("AQUAGRAPH_WORKER_INTERVALO_S"), "AQUAGRAPH_WORKER_INTERVALO_S"),
        heartbeat_s=_positivo(valor("AQUAGRAPH_WORKER_HEARTBEAT_S"), "AQUAGRAPH_WORKER_HEARTBEAT_S"),
        prazo_abandono_s=_positivo(valor("AQUAGRAPH_TAREFA_PRAZO_ABANDONO_S"), "AQUAGRAPH_TAREFA_PRAZO_ABANDONO_S"),
        tentativas=(_inteiro(tentativas, VARIAVEL_TENTATIVAS, 1) if tentativas
                    else tarefas["limite_tentativas"]),
        limites_s=tarefas["limite_s"],
    )

    f09 = dict(regras["f09"])
    for nome, chave in VARIAVEIS_F09.items():
        texto = valor(nome)
        if texto is None:
            continue
        if chave == "habilitado":
            f09[chave] = _booleano(texto, nome)
        elif chave in ("timeout_s", "concorrencia"):
            f09[chave] = _inteiro(texto, nome, 1)
        else:
            f09[chave] = texto
    token = processo.get(VARIAVEL_TOKEN) or None
    assistente = ConfiguracaoAssistente(**f09, token=token)

    log = ConfiguracaoLog(
        nivel=_opcao(valor("AQUAGRAPH_LOG_NIVEL").upper(), "AQUAGRAPH_LOG_NIVEL", NIVEIS_LOG),
        formato=_opcao(valor("AQUAGRAPH_LOG_FORMATO"), "AQUAGRAPH_LOG_FORMATO", FORMATOS_LOG),
    )

    return Configuracao(
        perfil=perfil,
        persistencia=persistencia,
        banco=banco,
        banco_teste_nome=valor("AQUAGRAPH_TESTE_DB_NOME"),
        exigir_pg=_booleano(valor("AQUAGRAPH_EXIGIR_PG"), "AQUAGRAPH_EXIGIR_PG"),
        dir_dados=_caminho(valor("AQUAGRAPH_DIR_DADOS"), combinado, "AQUAGRAPH_DIR_DADOS"),
        preparacao=_caminho(valor("AQUAGRAPH_PREPARACAO"), combinado, "AQUAGRAPH_PREPARACAO"),
        topologia=_caminho(valor("AQUAGRAPH_TOPOLOGIA"), combinado, "AQUAGRAPH_TOPOLOGIA"),
        mocks=_caminho(valor("AQUAGRAPH_MOCKS"), combinado, "AQUAGRAPH_MOCKS"),
        regras_versao=regras_versao,
        fuso_exibicao=fuso,
        worker=worker,
        assistente=assistente,
        log=log,
        demo_s_por_amostra=demo_s_por_amostra,
        modo_operador=modo_operador,
    )
