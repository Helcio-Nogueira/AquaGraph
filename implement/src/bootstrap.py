"""T00-18 (cap. 2 §2.5.8 e §2.3.1; A12): raiz de composição única do AquaGraph.

É o único módulo que conhece as implementações concretas: escolhe os repositórios pelo perfil de
persistência da `Configuracao`, carrega as regras versionadas e entrega tudo num `ContextoAplicacao`.
A UI (`ui/state.py`), o worker, o agendador, o processo filho e as ferramentas recebem o contexto
daqui; nenhum outro módulo de `src/` importa este (teste de arquitetura).

Estado desta fatia (T00-18):
- perfil `memoria` (`AQUAGRAPH_PERSISTENCIA=memoria`): `RepositoriosMemoria`, vazio ao nascer;
- perfil `postgres`: ainda não montado — entra na TOP-04 (engine) e na TOP-05 (papéis e migrações);
  até lá, `criar_contexto` recusa com `NotImplementedError`, sem cair para memória em silêncio;
- serviços, motores (`src/services/motores.py`), adaptador WNTR (import tardio) e assistente
  opcional (desligado por padrão, DEC-050) entram no contexto com a fatia que os cria.
"""

from dataclasses import dataclass
from datetime import datetime, timezone

from src.config import DIRETORIO_REGRAS, Configuracao, Regras, carregar_regras
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import Relogio, Repositorios


def agora_utc() -> datetime:
    """Relógio padrão: instante atual em UTC, com timezone."""
    return datetime.now(timezone.utc)


@dataclass(frozen=True, kw_only=True)
class ContextoAplicacao:
    """Tudo o que um processo do AquaGraph usa, montado uma vez pela raiz de composição."""

    config: Configuracao
    regras: Regras
    repos: Repositorios
    relogio: Relogio


def criar_repositorios(config: Configuracao, *, papel: str | None = None,
                       relogio: Relogio = agora_utc) -> Repositorios:
    """Repositórios do perfil de persistência configurado.

    `papel` (papel PostgreSQL do processo, DEC-026) só vale para o perfil `postgres`; no perfil
    `memoria` não há papéis e o valor não muda nada.
    """
    if papel is not None and (not isinstance(papel, str) or not papel.strip()):
        raise ValueError("papel deve ser None ou texto não vazio")
    if config.persistencia == "memoria":
        return RepositoriosMemoria(relogio=relogio)
    if config.persistencia == "postgres":
        raise NotImplementedError(
            "perfil de persistência postgres ainda não montado: entra na TOP-04/TOP-05 "
            "(docs/plano/05-marcos.md §5.4.3); use AQUAGRAPH_PERSISTENCIA=memoria"
        )
    raise ValueError(f"persistência desconhecida: {config.persistencia!r}")


def criar_contexto(config: Configuracao, *, papel: str | None = None, relogio: Relogio = agora_utc,
                   repos: Repositorios | None = None) -> ContextoAplicacao:
    """Monta o `ContextoAplicacao` (cap. 2 §2.5.8).

    `repos` injeta repositórios prontos (testes); sem ele, `criar_repositorios` escolhe pelo perfil.
    As regras são as da versão `config.regras_versao`, lidas de `implement/config/`.
    """
    if not callable(relogio):
        raise TypeError("relogio deve ser chamável e devolver datetime com timezone")
    regras = carregar_regras(config.regras_versao, DIRETORIO_REGRAS)
    if repos is None:
        repos = criar_repositorios(config, papel=papel, relogio=relogio)
    elif not isinstance(repos, Repositorios):
        raise TypeError("repos deve satisfazer a porta Repositorios (src/persistence/ports.py)")
    return ContextoAplicacao(config=config, regras=regras, repos=repos, relogio=relogio)
