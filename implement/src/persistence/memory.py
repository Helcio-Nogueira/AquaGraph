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

Cada fatia seguinte acrescenta aqui a implementação em memória da porta que criar em `ports.py`.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import fields
from datetime import datetime
import threading
from typing import TypeVar, cast

from src.persistence.data_store import DataStore
from src.persistence.ports import PROVENIENCIAS, Relogio, VersaoEntidade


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


class RepositoriosMemoria:
    """`Repositorios` em memória (perfil `memoria`; cap. 2 §2.6.7). Cada instância é independente."""

    def __init__(self, *, relogio: Relogio) -> None:
        self._trava = threading.RLock()
        self.entidades = EntidadesMemoria(relogio, self._trava)

    @contextmanager
    def transacao(self) -> Iterator["RepositoriosMemoria"]:
        """Bloco transacional: exceção desfaz as escritas do bloco e é propagada."""
        with self._trava:
            estado = self.entidades._capturar()
            try:
                yield self
            except BaseException:
                self.entidades._restaurar(estado)
                raise
