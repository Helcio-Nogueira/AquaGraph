"""T00-18 (cap. 2 §2.5.1 e §2.6.7; DEC-040): repositórios em memória para testes e AppTest.

Não é persistência operacional: o PostgreSQL é a fonte canônica (DEC-040). Esta implementação
existe para o perfil `memoria` da raiz de composição (testes sem banco) e tem a mesma semântica
das portas de `ports.py`, verificada pelo mixin de contrato de `tests/test_repositorios_memoria.py`
(o mesmo mixin roda contra o PostgreSQL a partir da TNET3-08/TOP-08).

- A versão 1 de cada entidade passa pelo `DataStore` (T01-09, intacto), que garante a unicidade
  global de IDs, a revalidação das invariantes e a ordem de registro. Todas as versões, inclusive a 1,
  ficam num log append-only paralelo, de onde saem as leituras.
- Um `threading.RLock` único emula o `FOR UPDATE`: cada operação e cada `transacao()` o seguram.
- `transacao()` tira um instantâneo do estado e o restaura se o bloco levantar exceção. Blocos
  aninhados se comportam como pontos de salvamento (savepoints).

- `PreparacoesMemoria` (TNET3-08): `PreparationRepository` em memória. Confere as mesmas restrições
  que o PostgreSQL impõe às tabelas `hydraulic_*` (CHECK, chaves e unicidade da 0001; desde a REV-M1,
  também os tipos: faixa de `integer`/`smallint`, texto sem NUL e `manifest` representável em `jsonb`)
  antes de registrar qualquer coisa, e recusa a reimportação (mesmo ID ou mesmo `manifest_sha256`) sem
  efeito (CA-040).

- `ReplayMemoria` (TNET3-09): `ReplayRepository` em memória, com a mesma semântica do PostgreSQL
  (`postgres/replay.py`): a trava faz o papel do `SELECT … FOR UPDATE`; `aplicar` reidrata o
  `ReplayClock`, aplica a transição pura e só então grava liberações, estado, `revision` e transição,
  todos juntos (nada é gravado se a transição ou a conferência falham). Uma execução ativa por vez,
  ID nunca reaproveitado (CA-052) e transições append-only.

- `ReplayLeituraMemoria` (TNET3-10): `ReplayReadRepository` em memória, com a semântica das views
  `security_barrier`: só liberações com `sample_index <= cursor` e resultados dessas amostras, com o ID
  canônico (espelho de `id_canonico`, DEC-030); `ativo` na ordem de `v_replay_ativo` (0001a).

- `TarefasMemoria` e `ArtefatosMemoria` (TOP-01): `TaskRepository` e `ArtifactRepository` em memória. A trava
  única faz o papel do `FOR UPDATE [SKIP LOCKED]`: cada operação aplica a transição pura de `src/domain/tarefas.py`
  e grava a tarefa e o evento juntos; chave de idempotência única; eventos e artefatos append-only.

- `HeartbeatsMemoria` (TOP-15): `HeartbeatRepository` em memória — uma linha por `(componente, instancia)`,
  sobrescrita a cada sinal, como `process_heartbeats` (`INSERT … ON CONFLICT DO UPDATE` no PostgreSQL).

Cada fatia seguinte acrescenta aqui a implementação em memória da porta que criar em `ports.py`.
"""

from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from copy import deepcopy
import dataclasses
from dataclasses import fields
from datetime import datetime, timedelta
import threading
from typing import TypeVar, cast

from src.domain.replay import (
    AmostraLiberada, EstadoReproducao, PreparacaoNaoRegistrada, ReproducaoAtivaExistente, ReproducaoInexistente,
    ReproducaoJaRegistrada, ResultadoLigacaoLiberado, ResultadoNoLiberado, TransicaoReproducao,
)
from src.domain import tarefas as fila
from src.domain.tarefas import (
    AnalysisArtifact, AnalyticalTask, ArtefatoJaRegistrado, EventoTarefa, TarefaInexistente, TarefaJaRegistrada,
)
from src.persistence.data_store import DataStore
from src.persistence.ports import (
    PROVENIENCIAS, Relogio, SinalProcesso, Transicao, VersaoEntidade, conferir_limite_execucao, conferir_tipos,
    conferir_transicao, filtros_leitura, motivo_transicao, tem_efeito,
)
from src.replay.clock import ESTADOS_ATIVOS, ReplayClock
from src.replay.preparacao import (
    FAIXA_INT4, FAIXA_SMALLINT, FONTE, PASSO_AMOSTRAL_S, TIPOS_LIGACAO, TIPOS_NO, PreparacaoInvalida,
    PreparacaoJaRegistrada, PreparacaoValidada, problema_jsonb,
)


E = TypeVar("E")


def _texto_obrigatorio(valor: object, nome: str) -> str:
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"{nome} deve ser texto não vazio")
    return valor


def _recusar_ate(ate: datetime | None) -> None:
    """`ate` (instante simulado, não-futuro) ainda não é suportado: ver o docstring de `ports.py`."""
    if ate is not None:
        raise NotImplementedError(
            "ate (filtro não-futuro pelo instante de referência do evento; cap. 2 §2.5.1 e §2.6.3) "
            "entra na TOP-08.b, com instante_referencia e conversao.py; até lá, use ate=None"
        )


class EntidadesMemoria:
    """`EntityRepository` em memória: `DataStore` para a versão 1 + log append-only de versões."""

    def __init__(self, relogio: Relogio, trava: threading.RLock) -> None:
        self._relogio = relogio
        self._trava = trava
        self._store = DataStore()
        self._versoes: dict[str, list[VersaoEntidade]] = {}

    # -- estado (usado por RepositoriosMemoria.transacao) ------------------------------------

    def _capturar(self) -> tuple[DataStore, dict[str, list[VersaoEntidade]]]:
        return deepcopy((self._store, self._versoes))

    def _restaurar(self, estado: tuple[DataStore, dict[str, list[VersaoEntidade]]]) -> None:
        self._store, self._versoes = estado

    # -- auxiliares ----------------------------------------------------------------------------

    def _agora(self) -> datetime:
        agora = self._relogio()
        if not isinstance(agora, datetime) or agora.tzinfo is None or agora.utcoffset() is None:
            raise ValueError("o relógio injetado deve devolver datetime com timezone")
        return agora

    def _vigente(self, entity_id: str) -> VersaoEntidade | None:
        versoes = self._versoes.get(entity_id, [])
        return versoes[-1] if versoes else None

    # -- porta EntityRepository ---------------------------------------------------------------

    def add(self, entity: object, *, proveniencia: str, motivo: str, registrado_por: str,
            lote_id: str | None = None) -> None:
        if proveniencia not in PROVENIENCIAS:
            raise ValueError(f"proveniencia {proveniencia!r} fora de {PROVENIENCIAS} (DEC-033)")
        _texto_obrigatorio(motivo, "motivo")
        _texto_obrigatorio(registrado_por, "registrado_por")
        if lote_id is not None:
            _texto_obrigatorio(lote_id, "lote_id")
        with self._trava:
            agora = self._agora()
            self._store.add(entity)  # TypeError (tipo), ValueError (invariante ou ID repetido), sem efeito
            copia = self._store.get(type(entity), entity.id)
            self._versoes[entity.id] = [VersaoEntidade(
                entidade=copia, versao=1, proveniencia=proveniencia, motivo=motivo,
                registrado_por=registrado_por, registrado_em=agora, lote_id=lote_id,
            )]

    def append_version(self, entity: object, *, motivo: str, registrado_por: str) -> int:
        _texto_obrigatorio(motivo, "motivo")
        _texto_obrigatorio(registrado_por, "registrado_por")
        with self._trava:
            entity_id = getattr(entity, "id", None)
            if self._store.get(type(entity), entity_id) is None:  # TypeError se tipo ou ID inválido
                raise ValueError(f"entidade inexistente para nova versão: {type(entity).__name__} {entity_id}")
            copia = deepcopy(entity)
            copia.__post_init__()  # revalida as invariantes (dataclasses são mutáveis)
            agora = self._agora()
            anteriores = self._versoes[entity_id]
            nova = VersaoEntidade(
                entidade=copia, versao=len(anteriores) + 1, proveniencia=anteriores[-1].proveniencia,
                motivo=motivo, registrado_por=registrado_por, registrado_em=agora, lote_id=None,
            )
            anteriores.append(nova)
            return nova.versao

    def get(self, entity_type: type[E], entity_id: str, *, ate: datetime | None = None) -> E | None:
        _recusar_ate(ate)
        with self._trava:
            if self._store.get(entity_type, entity_id) is None:
                return None
            vigente = self._vigente(entity_id)
            return None if vigente is None else cast(E, deepcopy(vigente.entidade))

    def list_entities(self, entity_type: type[E], *, setor_id: str | None = None,
                      ate: datetime | None = None) -> list[E]:
        _recusar_ate(ate)
        if setor_id is not None and "setor_id" not in {campo.name for campo in fields(entity_type)}:
            raise TypeError(f"{entity_type.__name__} não tem setor_id")
        with self._trava:
            resultado = []
            for registro in self._store.list_entities(entity_type):  # ordem de registro da versão 1
                vigente = self._vigente(registro.id)
                if vigente is None:
                    continue
                if setor_id is not None and vigente.entidade.setor_id != setor_id:
                    continue
                resultado.append(deepcopy(vigente.entidade))
            return resultado

    def history(self, entity_type: type[E], entity_id: str) -> list[VersaoEntidade[E]]:
        with self._trava:
            if self._store.get(entity_type, entity_id) is None:
                return []
            return deepcopy(self._versoes[entity_id])


def _conferir_restricoes(preparacao: PreparacaoValidada) -> None:
    """As restrições que a 0001 impõe às tabelas `hydraulic_*` (cap. 2 §2.6.2), na mesma ordem de escrita.

    Espelho do banco, não a validação do artefato (essa é de `carregar_preparacao`): a memória recusa o que o
    PostgreSQL recusaria, com `PreparacaoInvalida`, antes de registrar qualquer coisa.
    """
    def exigir(condicao: bool, mensagem: str) -> None:
        if not condicao:
            raise PreparacaoInvalida(f"restrição violada: {mensagem}")

    exigir(preparacao.sample_step_s == PASSO_AMOSTRAL_S, "hydraulic_preparations: sample_step_s = 3600")
    exigir(preparacao.sample_count > 0, "hydraulic_preparations: sample_count > 0")
    exigir(preparacao.source == FONTE, "hydraulic_preparations: source = 'simulado'")
    motivo = problema_jsonb(preparacao.manifest)
    exigir(motivo is None, f"hydraulic_preparations: manifest jsonb ({motivo})")
    indices = set()
    for amostra in preparacao.amostras:
        exigir(amostra.indice >= 0 and amostra.instante_relativo_s >= 0,
               "hydraulic_samples: sample_index >= 0 e elapsed_s >= 0")
        exigir(amostra.indice <= FAIXA_INT4[1] and amostra.instante_relativo_s <= FAIXA_INT4[1],
               "hydraulic_samples: sample_index e elapsed_s na faixa de integer")
        exigir(amostra.indice not in indices, f"hydraulic_samples: chave repetida ({amostra.indice})")
        exigir(isinstance(amostra.simulated_at, datetime) and amostra.simulated_at.utcoffset() is not None,
               "hydraulic_samples: simulated_at timestamptz")
        indices.add(amostra.indice)
    chaves = set()
    for no in preparacao.nos:
        exigir(no.indice in indices, f"hydraulic_node_results: amostra {no.indice} inexistente (FK)")
        exigir(no.no_tipo in TIPOS_NO, f"hydraulic_node_results: node_type {no.no_tipo!r}")
        exigir(None not in no, "hydraulic_node_results: coluna NOT NULL vazia")
        exigir("\x00" not in no.no_id, "hydraulic_node_results: node_id text sem NUL")
        exigir((no.indice, no.no_id) not in chaves, f"hydraulic_node_results: chave repetida ({no.indice}, {no.no_id})")
        chaves.add((no.indice, no.no_id))
    chaves = set()
    for ligacao in preparacao.ligacoes:
        exigir(ligacao.indice in indices, f"hydraulic_link_results: amostra {ligacao.indice} inexistente (FK)")
        exigir(ligacao.ligacao_tipo in TIPOS_LIGACAO, f"hydraulic_link_results: link_type {ligacao.ligacao_tipo!r}")
        exigir(ligacao.ligacao_tipo != "Pump" or ligacao.velocidade_ms is None,
               "hydraulic_link_results: bomba sem velocidade (link_type <> 'Pump' OR velocidade_ms IS NULL)")
        exigir(None not in ligacao[:6] + ligacao[7:], "hydraulic_link_results: coluna NOT NULL vazia")
        exigir(FAIXA_SMALLINT[0] <= ligacao.estado_codigo <= FAIXA_SMALLINT[1],
               f"hydraulic_link_results: estado_codigo {ligacao.estado_codigo} fora da faixa de smallint "
               f"({FAIXA_SMALLINT[0]}..{FAIXA_SMALLINT[1]})")
        exigir(not any("\x00" in texto for texto in ligacao[1:5]), "hydraulic_link_results: text sem NUL")
        exigir((ligacao.indice, ligacao.ligacao_id) not in chaves,
               f"hydraulic_link_results: chave repetida ({ligacao.indice}, {ligacao.ligacao_id})")
        chaves.add((ligacao.indice, ligacao.ligacao_id))


class PreparacoesMemoria:
    """`PreparationRepository` em memória (TNET3-08): append-only, sem reimportação."""

    def __init__(self, trava: threading.RLock) -> None:
        self._trava = trava
        self._registros: dict[str, PreparacaoValidada] = {}

    def _capturar(self) -> dict[str, PreparacaoValidada]:
        return dict(self._registros)            # os valores nunca são alterados depois de registrados

    def _restaurar(self, estado: dict[str, PreparacaoValidada]) -> None:
        self._registros = estado

    def importar(self, preparacao: PreparacaoValidada) -> str:
        if not isinstance(preparacao, PreparacaoValidada):
            raise TypeError("importar recebe uma PreparacaoValidada (src/replay/preparacao.py)")
        with self._trava:
            if preparacao.id in self._registros or any(
                    registrada.manifest_sha256 == preparacao.manifest_sha256 for registrada in self._registros.values()):
                raise PreparacaoJaRegistrada(f"preparação já registrada (append-only): {preparacao.id}")
            _conferir_restricoes(preparacao)
            self._registros[preparacao.id] = dataclasses.replace(
                preparacao, manifest=deepcopy(preparacao.manifest), diretorio=None)
            return preparacao.id

    def obter(self, preparation_id: str) -> PreparacaoValidada | None:
        with self._trava:
            registrada = self._registros.get(preparation_id)
            if registrada is None:
                return None
            return dataclasses.replace(registrada, manifest=deepcopy(registrada.manifest))


def _exigir_instante(agora: datetime) -> datetime:
    if not isinstance(agora, datetime) or agora.utcoffset() is None:
        raise ValueError("agora deve ser datetime com timezone")
    return agora


class ReplayMemoria:
    """`ReplayRepository` em memória (TNET3-09): a trava única emula o `SELECT … FOR UPDATE`."""

    def __init__(self, relogio: Relogio, trava: threading.RLock, preparacoes: PreparacoesMemoria) -> None:
        self._relogio = relogio
        self._trava = trava
        self._preparacoes = preparacoes
        self._execucoes: dict[str, dict] = {}                 # replay_runs: relógio, started_at e revision
        self._liberacoes: dict[str, list[AmostraLiberada]] = {}
        self._transicoes: dict[str, list[TransicaoReproducao]] = {}

    # -- estado (usado por RepositoriosMemoria.transacao) ------------------------------------

    def _capturar(self) -> tuple:
        return deepcopy((self._execucoes, self._liberacoes, self._transicoes))

    def _restaurar(self, estado: tuple) -> None:
        self._execucoes, self._liberacoes, self._transicoes = estado

    # -- auxiliares ----------------------------------------------------------------------------

    def _agora(self, agora: datetime | None) -> datetime:
        return _exigir_instante(self._relogio() if agora is None else agora)

    def _preparacao(self, preparation_id: str) -> PreparacaoValidada:
        preparacao = self._preparacoes._registros.get(preparation_id)
        if preparacao is None:
            raise PreparacaoNaoRegistrada(f"preparação não registrada: {preparation_id}")
        return preparacao

    def _estado(self, execucao: dict) -> EstadoReproducao:
        relogio: ReplayClock = execucao["relogio"]
        preparacao = self._preparacao(relogio.preparation_id)
        return EstadoReproducao(
            replay_id=relogio.replay_id, preparation_id=relogio.preparation_id,
            scenario_id=preparacao.scenario_id, rede_versao=preparacao.network_sha256, state=relogio.state,
            cursor=relogio.cursor, sample_count=relogio.sample_count, started_at=execucao["started_at"],
            last_real_at=relogio.last_real_at, revision=execucao["revision"], erro=relogio.erro,
            instante_simulado_cursor=(preparacao.amostras[relogio.cursor].simulated_at
                                      if relogio.cursor >= 0 else None),
        )

    # -- porta ReplayRepository ---------------------------------------------------------------

    def criar(self, replay_id: str, preparation_id: str, *, solicitado_por: str,
              agora: datetime | None = None) -> EstadoReproducao:
        _texto_obrigatorio(replay_id, "replay_id")
        _texto_obrigatorio(solicitado_por, "solicitado_por")
        with self._trava:
            instante = self._agora(agora)
            if replay_id in self._execucoes:
                raise ReproducaoJaRegistrada(f"reprodução já registrada: {replay_id} (novo início exige novo ID)")
            preparacao = self._preparacao(preparation_id)
            ativa = next((i for i, e in self._execucoes.items() if e["relogio"].state in ESTADOS_ATIVOS), None)
            if ativa is not None:
                raise ReproducaoAtivaExistente(f"já há uma reprodução ativa: {ativa} (DEC-042, item 4)")
            relogio = ReplayClock(replay_id, preparation_id, preparacao.sample_count,
                                  sample_step_s=preparacao.sample_step_s)
            self._execucoes[replay_id] = {"relogio": relogio, "started_at": None, "revision": 0,
                                          "created_at": instante}
            self._liberacoes[replay_id] = []
            self._transicoes[replay_id] = [TransicaoReproducao(
                replay_id=replay_id, revision=0, de=None, para=relogio.state, em=instante,
                motivo=f"criada por {solicitado_por}")]
            return self._estado(self._execucoes[replay_id])

    def aplicar(self, replay_id: str, transicao: Transicao, *, agora: datetime | None = None,
                motivo: str, tarefa_id: str | None = None) -> tuple[ReplayClock, tuple[int, ...]]:
        _texto_obrigatorio(motivo, "motivo")
        with self._trava:                                       # o "FOR UPDATE" da memória
            execucao = self._execucoes.get(replay_id)
            if execucao is None:
                raise ReproducaoInexistente(f"reprodução inexistente: {replay_id}")
            instante = self._agora(agora)
            atual: ReplayClock = execucao["relogio"]
            novo, liberadas = transicao(atual, instante)
            liberadas = tuple(liberadas)
            conferir_transicao(atual, novo, liberadas)
            if not tem_efeito(atual, novo, liberadas):
                return atual, ()                                # sem efeito: nada gravado, revision igual
            # Tudo é montado antes da primeira escrita: um erro aqui não deixa gravação parcial.
            amostras = self._preparacao(atual.preparation_id).amostras
            revisao = execucao["revision"] + 1
            novas = [AmostraLiberada(
                replay_id=replay_id, sample_index=indice, elapsed_s=amostras[indice].instante_relativo_s,
                simulated_at=amostras[indice].simulated_at, available_at=instante,
                ingested_at=None, analyzed_at=None) for indice in liberadas]
            transicao_gravada = None
            if novo.state != atual.state:
                transicao_gravada = TransicaoReproducao(
                    replay_id=replay_id, revision=revisao, de=atual.state, para=novo.state, em=instante,
                    motivo=motivo_transicao(motivo, tarefa_id))
            # "COMMIT" da memória: só atribuições, nada levanta exceção daqui em diante.
            self._liberacoes[replay_id].extend(novas)
            if execucao["started_at"] is None and novo.cursor >= 0:
                execucao["started_at"] = instante
            execucao["relogio"], execucao["revision"] = novo, revisao
            if transicao_gravada is not None:
                self._transicoes[replay_id].append(transicao_gravada)
            return novo, liberadas

    def obter(self, replay_id: str) -> EstadoReproducao | None:
        with self._trava:
            execucao = self._execucoes.get(replay_id)
            return None if execucao is None else self._estado(execucao)

    def liberacoes(self, replay_id: str) -> list[AmostraLiberada]:
        with self._trava:
            return list(self._liberacoes.get(replay_id, []))

    def transicoes(self, replay_id: str) -> list[TransicaoReproducao]:
        with self._trava:
            return list(self._transicoes.get(replay_id, []))

    def em_execucao(self) -> list[str]:
        with self._trava:
            return sorted(i for i, e in self._execucoes.items() if e["relogio"].state == "executando")


PREFIXOS_ID_CANONICO = {"Junction": "N-", "Tank": "TQ-", "Reservoir": "RSV-",
                        "Pipe": "T-", "Pump": "B-", "Valve": "V-"}
"""Espelho da função SQL `id_canonico(tipo, nativo)` da 0001 (DEC-030, item 5). A referência do domínio,
`src/domain/ids.py`, nasce na TCV-02.a (M3); até lá, a memória espelha o banco, como em `_conferir_restricoes`."""


def _id_canonico(tipo: str, nativo: str) -> str:
    return PREFIXOS_ID_CANONICO[tipo] + nativo


class ReplayLeituraMemoria:
    """`ReplayReadRepository` em memória (TNET3-10): a mesma semântica das views (`postgres/replay.py`).

    Lê o estado do `ReplayMemoria` sob a mesma trava e aplica às liberações o filtro `sample_index <= cursor`
    das views (defesa redundante: mesmo uma liberação além do cursor não aparece). Os resultados vêm das linhas
    da preparação registrada, só para os índices liberados até o cursor.
    """

    def __init__(self, trava: threading.RLock, replay: ReplayMemoria, preparacoes: PreparacoesMemoria) -> None:
        self._trava = trava
        self._replay = replay
        self._preparacoes = preparacoes

    def _visiveis(self, replay_id: str) -> list[AmostraLiberada]:
        """Liberações com `sample_index <= cursor` (o JOIN das views com `replay_runs`)."""
        execucao = self._replay._execucoes.get(replay_id)
        if execucao is None:
            return []
        cursor = execucao["relogio"].cursor
        return sorted((amostra for amostra in self._replay._liberacoes.get(replay_id, [])
                       if amostra.sample_index <= cursor), key=lambda amostra: amostra.sample_index)

    def ativo(self) -> EstadoReproducao | None:
        with self._trava:
            if not self._replay._execucoes:
                return None

            def ordem(item):                              # a mesma ordem de `v_replay_ativo` (0001a)
                replay_id, execucao = item
                inicio = execucao["started_at"] or execucao["created_at"]
                return (execucao["relogio"].state in ESTADOS_ATIVOS, inicio, execucao["created_at"], replay_id)

            _, execucao = max(self._replay._execucoes.items(), key=ordem)
            return self._replay._estado(execucao)

    def estado(self, replay_id: str) -> EstadoReproducao:
        with self._trava:
            execucao = self._replay._execucoes.get(replay_id)
            if execucao is None:
                raise ReproducaoInexistente(f"reprodução inexistente: {replay_id}")
            return self._replay._estado(execucao)

    def amostras_liberadas(self, replay_id: str) -> list[AmostraLiberada]:
        with self._trava:
            return self._visiveis(replay_id)

    def resultados_nos(self, replay_id: str, *, indices: Sequence[int] | None = None,
                       nos: Sequence[str] | None = None) -> list[ResultadoNoLiberado]:
        indices, nos = filtros_leitura(indices, nos, nome_ids="nos")
        with self._trava:
            visiveis = {a.sample_index: a for a in self._visiveis(replay_id)
                        if indices is None or a.sample_index in indices}
            if not visiveis:
                return []
            preparacao = self._preparacoes._registros[self._replay._execucoes[replay_id]["relogio"].preparation_id]
            resultado = []
            for linha in preparacao.nos:
                amostra = visiveis.get(linha.indice)
                if amostra is None:
                    continue
                canonico = _id_canonico(linha.no_tipo, linha.no_id)
                if nos is not None and canonico not in nos:
                    continue
                resultado.append(ResultadoNoLiberado(
                    replay_id=replay_id, sample_index=linha.indice, simulated_at=amostra.simulated_at,
                    no_id=canonico, no_id_nativo=linha.no_id, node_type=linha.no_tipo,
                    pressao_mca=linha.pressao_mca, carga_hidraulica_m=linha.carga_hidraulica_m,
                    demanda_ls=linha.demanda_ls, qualidade_trace_pct=linha.qualidade_trace_pct))
            return sorted(resultado, key=lambda r: (r.sample_index, r.no_id))

    def resultados_ligacoes(self, replay_id: str, *, indices: Sequence[int] | None = None,
                            ligacoes: Sequence[str] | None = None) -> list[ResultadoLigacaoLiberado]:
        indices, ligacoes = filtros_leitura(indices, ligacoes, nome_ids="ligacoes")
        with self._trava:
            visiveis = {a.sample_index: a for a in self._visiveis(replay_id)
                        if indices is None or a.sample_index in indices}
            if not visiveis:
                return []
            preparacao = self._preparacoes._registros[self._replay._execucoes[replay_id]["relogio"].preparation_id]
            resultado = []
            for linha in preparacao.ligacoes:
                amostra = visiveis.get(linha.indice)
                if amostra is None:
                    continue
                canonico = _id_canonico(linha.ligacao_tipo, linha.ligacao_id)
                if ligacoes is not None and canonico not in ligacoes:
                    continue
                resultado.append(ResultadoLigacaoLiberado(
                    replay_id=replay_id, sample_index=linha.indice, simulated_at=amostra.simulated_at,
                    ligacao_id=canonico, ligacao_id_nativo=linha.ligacao_id, link_type=linha.ligacao_tipo,
                    no_montante_id_nativo=linha.no_montante_id, no_jusante_id_nativo=linha.no_jusante_id,
                    vazao_ls=linha.vazao_ls, velocidade_ms=linha.velocidade_ms, perda_carga_m=linha.perda_carga_m,
                    estado_codigo=linha.estado_codigo))
            return sorted(resultado, key=lambda r: (r.sample_index, r.ligacao_id))


class TarefasMemoria:
    """`TaskRepository` em memória (TOP-01): a trava única emula o `FOR UPDATE [SKIP LOCKED]`."""

    def __init__(self, trava: threading.RLock) -> None:
        self._trava = trava
        self._tarefas: dict[str, AnalyticalTask] = {}
        self._por_chave: dict[str, str] = {}
        self._eventos: dict[str, list[EventoTarefa]] = {}
        self._limites: dict[str, int | None] = {}            # coluna limite_execucao_s (fora do contrato)

    def _capturar(self) -> tuple:
        return deepcopy((self._tarefas, self._por_chave, self._eventos, self._limites))

    def _restaurar(self, estado: tuple) -> None:
        self._tarefas, self._por_chave, self._eventos, self._limites = estado

    def _gravar(self, antes: AnalyticalTask | None, depois: AnalyticalTask, em: datetime) -> AnalyticalTask:
        """Grava a tarefa e o evento da transição (o "COMMIT" da memória: nada levanta exceção aqui)."""
        eventos = self._eventos.setdefault(depois.id, [])
        eventos.append(EventoTarefa(
            tarefa_id=depois.id, seq=len(eventos) + 1, de=None if antes is None else antes.estado,
            para=depois.estado, em=em, executor_id=depois.executor_id,
            detalhe=fila.detalhe_do_evento(antes, depois)))
        self._tarefas[depois.id] = deepcopy(depois)
        return deepcopy(depois)

    def _bloquear(self, tarefa_id: str) -> AnalyticalTask:
        tarefa = self._tarefas.get(tarefa_id)
        if tarefa is None:
            raise TarefaInexistente(f"tarefa inexistente: {tarefa_id}")
        return tarefa

    def limite_execucao_s(self, tarefa_id: str) -> int | None:
        """Valor gravado na coluna `limite_execucao_s` (fora do contrato; leitura do worker na TOP-06)."""
        with self._trava:
            self._bloquear(tarefa_id)
            return self._limites.get(tarefa_id)

    def enqueue(self, tarefa: AnalyticalTask, *,
                limite_execucao_s: int | None = None) -> tuple[AnalyticalTask, bool]:
        fila.conferir_nova(tarefa)
        conferir_limite_execucao(limite_execucao_s)
        with self._trava:
            existente = self._por_chave.get(tarefa.chave_idempotencia)
            if existente is not None:
                return deepcopy(self._tarefas[existente]), False
            if tarefa.id in self._tarefas:
                raise TarefaJaRegistrada(f"tarefa já registrada com outra chave: {tarefa.id}")
            registrada = self._gravar(None, tarefa, tarefa.criada_em)
            self._por_chave[tarefa.chave_idempotencia] = tarefa.id
            self._limites[tarefa.id] = limite_execucao_s
            return registrada, True

    def claim(self, executor_id: str, agora: datetime,
              tipos: frozenset[str] | None = None) -> AnalyticalTask | None:
        tipos = conferir_tipos(tipos)
        fila.exigir_agora(agora)
        with self._trava:
            candidatas = [t for t in self._tarefas.values()
                          if fila.reivindicavel(t, agora) and (tipos is None or t.tipo in tipos)]
            if not candidatas:
                return None
            atual = min(candidatas, key=fila.ordem_da_fila)
            return self._gravar(atual, fila.reivindicar(atual, executor_id, agora), agora)

    def heartbeat(self, tarefa_id: str, executor_id: str, agora: datetime) -> bool:
        fila.exigir_agora(agora)
        with self._trava:
            tarefa = self._tarefas.get(tarefa_id)
            if tarefa is None or tarefa.estado != "executando" or tarefa.executor_id != executor_id:
                return False
            self._tarefas[tarefa_id] = dataclasses.replace(tarefa, heartbeat_em=agora)
            return True

    def complete(self, tarefa_id: str, executor_id: str, agora: datetime, *,
                 resultado_ref: str | None, artefato_ref: str | None) -> AnalyticalTask:
        with self._trava:
            atual = self._bloquear(tarefa_id)
            nova = fila.concluir(atual, executor_id, agora, resultado_ref=resultado_ref, artefato_ref=artefato_ref)
            return self._gravar(atual, nova, agora)

    def fail(self, tarefa_id: str, executor_id: str, agora: datetime, *, erro_resumido: str,
             log_ref: str | None, nova_tentativa_em: datetime | None) -> AnalyticalTask:
        with self._trava:
            atual = self._bloquear(tarefa_id)
            nova = fila.falhar(atual, executor_id, agora, erro_resumido=erro_resumido, log_ref=log_ref,
                               nova_tentativa_em=nova_tentativa_em)
            return self._gravar(atual, nova, agora)

    def recover_abandoned(self, agora: datetime, prazo: timedelta) -> list[str]:
        fila.exigir_agora(agora)
        fila.exigir_prazo(prazo)
        with self._trava:
            alvos = sorted(i for i, t in self._tarefas.items() if fila.abandonada(t, agora, prazo))
            novas = [(self._tarefas[i], fila.recuperar(self._tarefas[i], agora, prazo)) for i in alvos]
            for atual, nova in novas:                           # tudo validado antes da primeira gravação
                self._gravar(atual, nova, agora)
            return alvos

    def cancel(self, tarefa_id: str, agora: datetime, motivo: str) -> AnalyticalTask:
        with self._trava:
            atual = self._bloquear(tarefa_id)
            return self._gravar(atual, fila.cancelar(atual, agora, motivo), agora)

    def get(self, tarefa_id: str) -> AnalyticalTask | None:
        with self._trava:
            tarefa = self._tarefas.get(tarefa_id)
            return None if tarefa is None else deepcopy(tarefa)

    def list_recent(self, *, limite: int = 50) -> list[AnalyticalTask]:
        fila.exigir_limite(limite)
        with self._trava:
            recentes = sorted(self._tarefas.values(), key=lambda t: (t.criada_em, t.id), reverse=True)
            return deepcopy(recentes[:limite])

    def eventos(self, tarefa_id: str) -> list[EventoTarefa]:
        with self._trava:
            return list(self._eventos.get(tarefa_id, []))


class ArtefatosMemoria:
    """`ArtifactRepository` em memória (TOP-01): append-only; ID e (sha256, localizacao) únicos."""

    def __init__(self, trava: threading.RLock) -> None:
        self._trava = trava
        self._artefatos: dict[str, AnalysisArtifact] = {}

    def _capturar(self) -> dict[str, AnalysisArtifact]:
        return dict(self._artefatos)                        # valores imutáveis (dataclass frozen, só textos)

    def _restaurar(self, estado: dict[str, AnalysisArtifact]) -> None:
        self._artefatos = estado

    def register(self, artefato: AnalysisArtifact) -> None:
        if not isinstance(artefato, AnalysisArtifact):
            raise TypeError("register recebe um AnalysisArtifact (src/domain/tarefas.py)")
        with self._trava:
            if artefato.id in self._artefatos or any(
                    (a.sha256, a.localizacao) == (artefato.sha256, artefato.localizacao)
                    for a in self._artefatos.values()):
                raise ArtefatoJaRegistrado(f"artefato já registrado (append-only): {artefato.id}")
            self._artefatos[artefato.id] = artefato

    def get(self, artefato_id: str) -> AnalysisArtifact | None:
        with self._trava:
            return self._artefatos.get(artefato_id)


class HeartbeatsMemoria:
    """`HeartbeatRepository` em memória (TOP-15): uma linha por `(componente, instancia)`, sobrescrita a cada sinal."""

    def __init__(self, trava: threading.RLock) -> None:
        self._trava = trava
        self._sinais: dict[tuple[str, str], SinalProcesso] = {}

    def _capturar(self) -> dict[tuple[str, str], SinalProcesso]:
        return dict(self._sinais)                           # valores imutáveis (dataclass frozen)

    def _restaurar(self, estado: dict[tuple[str, str], SinalProcesso]) -> None:
        self._sinais = estado

    def beat(self, componente: str, instancia: str, agora: datetime, *, pid: int, host: str,
             iniciado_em: datetime, versao_codigo: str | None = None) -> None:
        sinal = SinalProcesso(componente=componente, instancia=instancia, pid=pid, host=host,
                              iniciado_em=iniciado_em, visto_em=agora, versao_codigo=versao_codigo)
        with self._trava:
            self._sinais[(componente, instancia)] = sinal

    def status(self) -> list[SinalProcesso]:
        with self._trava:
            return [self._sinais[chave] for chave in sorted(self._sinais)]


class RepositoriosMemoria:
    """`Repositorios` em memória (perfil `memoria`; cap. 2 §2.6.7). Cada instância é independente."""

    def __init__(self, *, relogio: Relogio) -> None:
        self._trava = threading.RLock()
        self.entidades = EntidadesMemoria(relogio, self._trava)
        self.preparacoes = PreparacoesMemoria(self._trava)
        self.replay = ReplayMemoria(relogio, self._trava, self.preparacoes)
        self.replay_leitura = ReplayLeituraMemoria(self._trava, self.replay, self.preparacoes)  # sem estado próprio
        self.tarefas = TarefasMemoria(self._trava)
        self.artefatos = ArtefatosMemoria(self._trava)
        self.heartbeats = HeartbeatsMemoria(self._trava)

    @contextmanager
    def transacao(self) -> Iterator["RepositoriosMemoria"]:
        """Bloco transacional: exceção desfaz as escritas do bloco e é propagada."""
        with self._trava:
            partes = (self.entidades, self.preparacoes, self.replay, self.tarefas, self.artefatos,
                      self.heartbeats)
            estado = [parte._capturar() for parte in partes]
            try:
                yield self
            except BaseException:
                for parte, capturado in zip(partes, estado):
                    parte._restaurar(capturado)
                raise
