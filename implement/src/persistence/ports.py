"""T00-18 (cap. 2 §2.5.1; DEC-040): portas de persistência (Protocolos) usadas por serviços e tarefas.

Camada "Persistência (portas)" do cap. 2 §2.3.1: só biblioteca padrão e `src.domain`/`src.replay`.
Os serviços (`src/services/`) e as tarefas (`src/tasks/`) conhecem a persistência **só** por este
módulo; as implementações (`memory.py`, `postgres/*`) são escolhidas pela raiz de composição
(`src/bootstrap.py`).

Estado: existem `EntityRepository` (entidades contratuais com histórico append-only; T00-18),
`PreparationRepository` (preparações hidráulicas validadas, append-only; TNET3-08) e o agregado
`Repositorios` com `transacao()`. As demais portas do cap. 2 §2.5.1
dependem de tipos que ainda não existem no domínio e entram com a fatia que cria esses tipos,
estendendo este módulo, `memory.py` e o mixin de `tests/test_repositorios_memoria.py`:

| Porta (cap. 2 §2.5.1)        | Atributo em `Repositorios` | Tarefa que a acrescenta                         |
|------------------------------|----------------------------|-------------------------------------------------|
| `PreparationRepository`      | `preparacoes`              | TNET3-08 (`PreparacaoValidada`) — **feita**      |
| `ReplayRepository`           | `replay`                   | TNET3-09 (`ReplayClock.reidratar`, transições)   |
| `ReplayReadRepository`       | `replay_leitura`           | TNET3-09/10 (`src/domain/replay.py`)             |
| `TaskRepository`             | `tarefas`                  | TOP-01 (`src/domain/tarefas.py`)                 |
| `ArtifactRepository`         | `artefatos`                | TOP-01                                           |
| `ImportRepository`           | `importacoes`              | TOP-08.c (`src/domain/integracao.py`, TCV-04)    |
| `MappingRepository`          | `mapeamentos`              | TOP-08.c                                         |
| `NetworkElementRepository`   | `elementos`                | TOP-08.a                                         |
| `ScenarioRunRepository`      | `cenarios`                 | T05-09 (`src/domain/hidraulica.py`, T05-01)      |
| `HeartbeatRepository`        | `heartbeats`               | TOP-15                                           |

Semântica comum (vale para toda implementação; o mixin de contrato verifica):
- Datas são `datetime` **com timezone**. O relógio é injetado (`Relogio`), nunca lido do sistema
  dentro do repositório.
- Entradas e saídas são cópias: alterar o objeto recebido ou devolvido não altera o repositório.
- Nada é sobrescrito nem apagado (imutabilidade do estado observado; DEC-040): uma mudança é uma
  nova versão.
- `Repositorios.transacao()` agrupa operações numa transação: se o bloco levanta exceção, nenhuma
  escrita feita dentro dele permanece.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime
from typing import Generic, Protocol, TypeVar, runtime_checkable

from src.replay.preparacao import PreparacaoValidada


E = TypeVar("E")

Relogio = Callable[[], datetime]
"""Relógio injetado (cap. 2 §2.5): devolve o instante atual **com timezone**."""

PROVENIENCIAS = ("real", "simulado", "sintetico", "ilustrativo")
"""Classes de proveniência do conjunto (DEC-033, eixo b). `real` não ocorre no MVP."""


@dataclass(frozen=True, kw_only=True)
class VersaoEntidade(Generic[E]):
    """Uma versão do histórico append-only de uma entidade contratual (cap. 2 §2.5.1)."""

    entidade: E
    versao: int                  # 1, 2, 3… por ID, sem lacunas
    proveniencia: str            # DEC-033: real | simulado | sintetico | ilustrativo
    motivo: str                  # por que a versão foi registrada (importação, correção de laudo…)
    registrado_por: str          # processo, ferramenta ou pessoa que registrou
    registrado_em: datetime      # instante do relógio injetado, com timezone
    lote_id: str | None          # lote de importação; None em versões que não vêm de lote


@runtime_checkable
class EntityRepository(Protocol):
    """Entidades contratuais (`src/domain/models.py`). IDs globalmente únicos entre todos os tipos.

    Nada é sobrescrito: cada mudança é uma nova versão (`append_version`), e a anterior continua
    consultável em `history`.

    `ate` é o instante simulado do cursor (não-futuro; cap. 2 A9, §2.5.1 e §2.6.3; RNF-014): com ele,
    só ficam visíveis as entidades cuja versão vigente tem instante de referência do evento
    (`instante_referencia`: o carimbo de tempo próprio de cada tipo, como `Leitura.timestamp` ou
    `Ocorrencia.timestamp_deteccao`) nulo ou `<= ate`. **Não** é o instante de registro
    (`registrado_em`, relógio de parede). O mapeamento tipo → campo de referência e o filtro entram
    na TOP-08.b (`entity_versions.instante_referencia`, `conversao.py` e `v_entidades_visiveis`),
    com a extensão de `memory.py` e do mixin; até lá, toda implementação levanta
    `NotImplementedError` para `ate` diferente de None.
    """

    def add(self, entity: object, *, proveniencia: str, motivo: str, registrado_por: str,
            lote_id: str | None = None) -> None:
        """Registra a versão 1. ID repetido (em qualquer tipo) -> ValueError, sem efeito."""
        ...

    def append_version(self, entity: object, *, motivo: str, registrado_por: str) -> int:
        """Registra uma nova versão de uma entidade existente do mesmo tipo e devolve o número dela.

        A proveniência é herdada da versão anterior; `lote_id` fica None. ID inexistente -> ValueError.
        """
        ...

    def get(self, entity_type: type[E], entity_id: str, *, ate: datetime | None = None) -> E | None:
        """Versão vigente (a última); None se o ID não existe nesse tipo. `ate` != None: TOP-08.b."""
        ...

    def list_entities(self, entity_type: type[E], *, setor_id: str | None = None,
                      ate: datetime | None = None) -> list[E]:
        """Versões vigentes do tipo, na ordem de registro da versão 1; `setor_id` filtra pelo campo."""
        ...

    def history(self, entity_type: type[E], entity_id: str) -> list[VersaoEntidade[E]]:
        """Todas as versões, da 1 à última; lista vazia se o ID não existe nesse tipo."""
        ...


@runtime_checkable
class PreparationRepository(Protocol):
    """Preparações hidráulicas validadas (`hydraulic_*`; cap. 2 §2.5.1 e §2.6.2; DEC-041, item 6).

    Append-only: uma preparação registrada nunca é substituída, alterada nem apagada.
    """

    def importar(self, preparacao: PreparacaoValidada) -> str:
        """Registra a preparação e todas as suas linhas numa **única transação** e devolve o ID.

        - Reimportação (mesmo ID ou mesmo `manifest_sha256`, com o mesmo conteúdo ou não) ->
          `PreparacaoJaRegistrada`, **sem nenhum efeito** (CA-040). Desvio registrado do cap. 2 §2.5.1
          ("mesmo hash -> no-op"): a spec F11 §6.1/§8, o M1 e a DEC-041 (item 6) pedem a recusa explícita.
        - Restrição violada (ex.: bomba com velocidade, tipo fora do enum, linha repetida) ->
          `PreparacaoInvalida`; erro no meio -> rollback total: nada da preparação fica registrado.
        - Objeto que não é `PreparacaoValidada` -> TypeError.
        """
        ...

    def obter(self, preparation_id: str) -> PreparacaoValidada | None:
        """A preparação registrada (com as linhas, `diretorio=None`), igual à importada; None se ausente."""
        ...


@runtime_checkable
class Repositorios(Protocol):
    """Agregado de repositórios de um contexto de aplicação (cap. 2 §2.5.1).

    Cada fatia acrescenta aqui o atributo da porta que cria (tabela no topo deste módulo).
    """

    entidades: EntityRepository
    preparacoes: PreparationRepository

    def transacao(self) -> AbstractContextManager["Repositorios"]:
        """Tudo dentro do bloco é uma transação: exceção no bloco desfaz todas as escritas dele."""
        ...
