"""T01-09: armazenamento local de entidades já validadas pela integração.

Cada instância possui dicionários próprios por tipo, indexados pelo ID canônico.
Não carrega arquivos, resolve conflitos, valida FKs ou aplica cenários.
"""

from copy import deepcopy
from typing import TypeVar, cast

from src.domain.models import (
    AvaliacaoPrioridade, Cenario, EventoOperacional, Inspecao, Intervencao,
    Leitura, No, Ocorrencia, RecomendacaoSensor, ResultadoSimulacao, Sensor,
    Setor, Trecho,
)


DomainEntity = (
    Setor | No | Trecho | Sensor | Leitura | EventoOperacional | Ocorrencia
    | Inspecao | Intervencao | Cenario | ResultadoSimulacao
    | RecomendacaoSensor | AvaliacaoPrioridade
)
EntityT = TypeVar("EntityT", bound=DomainEntity)

_ENTITY_TYPES = (
    Setor, No, Trecho, Sensor, Leitura, EventoOperacional, Ocorrencia,
    Inspecao, Intervencao, Cenario, ResultadoSimulacao, RecomendacaoSensor,
    AvaliacaoPrioridade,
)


class DataStore:
    """Repositório em memória, sem estado global ou sobrescrita implícita.

    IDs são únicos entre as entidades desta instância. Duplicatas geram
    ValueError, inclusive reenvios idênticos; a integração decidirá o tratamento.
    Entradas e saídas são cópias profundas. Consulta ausente retorna None.
    Não oferece atualização, exclusão, persistência em disco ou concorrência.
    """

    def __init__(self) -> None:
        self._entities: dict[type[DomainEntity], dict[str, DomainEntity]] = {
            entity_type: {} for entity_type in _ENTITY_TYPES
        }

    def _collection(self, entity_type: type[EntityT]) -> dict[str, DomainEntity]:
        if entity_type not in self._entities:
            raise TypeError("tipo de entidade não suportado pelo DataStore")
        return self._entities[entity_type]

    def add(self, entity: DomainEntity) -> None:
        """Insere uma cópia; falhas não alteram o conteúdo do repositório.

        Revalida invariantes locais do modelo, pois dataclasses são mutáveis.
        A validação contextual de FKs/unidades entre entidades cabe à integração.
        """
        collection = self._collection(type(entity))
        snapshot = deepcopy(entity)
        snapshot.__post_init__()
        if any(snapshot.id in bucket for bucket in self._entities.values()):
            raise ValueError(f"id já armazenado: {snapshot.id}")
        collection[snapshot.id] = snapshot

    def get(self, entity_type: type[EntityT], entity_id: str) -> EntityT | None:
        """Consulta por classe de domínio e ID, sem expor o objeto interno."""
        collection = self._collection(entity_type)
        if not isinstance(entity_id, str):
            raise TypeError("entity_id deve ser string")
        return cast(EntityT | None, deepcopy(collection.get(entity_id)))

    def list_entities(self, entity_type: type[EntityT]) -> list[EntityT]:
        """Lista cópias do tipo solicitado em ordem de inserção."""
        return cast(list[EntityT], deepcopy(list(self._collection(entity_type).values())))
