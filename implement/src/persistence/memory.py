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

Cada fatia seguinte acrescenta aqui a implementação em memória da porta que criar em `ports.py`.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
import dataclasses
from dataclasses import fields
from datetime import datetime
import threading
from typing import TypeVar, cast

from src.persistence.data_store import DataStore
from src.persistence.ports import PROVENIENCIAS, Relogio, VersaoEntidade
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


class RepositoriosMemoria:
    """`Repositorios` em memória (perfil `memoria`; cap. 2 §2.6.7). Cada instância é independente."""

    def __init__(self, *, relogio: Relogio) -> None:
        self._trava = threading.RLock()
        self.entidades = EntidadesMemoria(relogio, self._trava)
        self.preparacoes = PreparacoesMemoria(self._trava)

    @contextmanager
    def transacao(self) -> Iterator["RepositoriosMemoria"]:
        """Bloco transacional: exceção desfaz as escritas do bloco e é propagada."""
        with self._trava:
            estado = (self.entidades._capturar(), self.preparacoes._capturar())
            try:
                yield self
            except BaseException:
                self.entidades._restaurar(estado[0])
                self.preparacoes._restaurar(estado[1])
                raise
