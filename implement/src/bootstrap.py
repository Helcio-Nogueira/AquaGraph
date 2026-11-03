"""T00-18 e TOP-06.d (cap. 2 §2.5.8 e §2.3.1; A12): raiz de composição única do AquaGraph.

É o único módulo que conhece as implementações concretas: escolhe os repositórios pelo perfil de
persistência da `Configuracao`, carrega as regras versionadas e entrega tudo num `ContextoAplicacao`.
A UI (`ui/state.py`), o worker, o agendador, o processo filho e as ferramentas recebem o contexto
daqui; nenhum outro módulo de `src/` importa este (teste de arquitetura).

Estado desta fatia:
- perfil `memoria` (`AQUAGRAPH_PERSISTENCIA=memoria`; T00-18): `RepositoriosMemoria`, vazio ao nascer;
- perfil `postgres` (TOP-06.d; só o que o worker, o agendador e o filho do executor usam): `RepositoriosPostgres`
  com preparações, replay, leitura do replay, fila, artefatos e sinais de vida (TOP-15) sobre **um** engine do processo (`criar_engine` da
  `ConfiguracaoBanco`, com o `papel` do processo e o `application_name` de `aplicacao`). Ainda não há
  `EntityRepository` PostgreSQL nem `transacao()` que abranja vários repositórios (cada repositório PostgreSQL abre
  a própria transação): os dois entram na TOP-08 e, até lá, levantam `NotImplementedError`, sem cair para memória
  em silêncio. Os módulos PostgreSQL (`sqlalchemy`, `psycopg`) só são importados neste perfil;
- perfil `demo` (`AQUAGRAPH_PERSISTENCIA=demo`; DF-01, DEC-054): front-end em modo demonstração, sem PostgreSQL,
  worker nem Ollama. Os repositórios são os de memória, vazios (nenhum serviço da demo os usa); o contexto recebe os
  serviços da base implementados por `src/demo/` (`criar_perfil_demo`, import tardio: os outros perfis não carregam a
  demo) — `consulta`, `alertas`, `hidraulica`, `telemetria` e `replay` (o relógio de demonstração do processo, que
  inicia ao criar o contexto). Este é o único módulo que importa `src.demo` (teste de arquitetura);
- `criar_engine_banco(banco, aplicacao=…)`: engine avulso para quem não pode importar a persistência PostgreSQL
  (cap. 2 §2.3.1), como a conexão dedicada ao lock consultivo do agendador;
- serviços, motores (`src/services/motores.py`), adaptador WNTR (import tardio) e assistente
  opcional (desligado por padrão, DEC-050) entram no contexto com a fatia que os cria.
"""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from typing import Any

from src.config import DIRETORIO_REGRAS, Configuracao, ConfiguracaoBanco, Regras, carregar_regras
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import Relogio, Repositorios
from src.services.alert_service import AlertService
from src.services.hydraulic_data import HydraulicDataService
from src.services.network_query import NetworkQueryService
from src.services.replay_service import LeituraReproducao
from src.services.simulated_telemetry import SimulatedTelemetryService


APLICACAO_PADRAO = "aquagraph"
"""`application_name` padrão das conexões do processo (o worker e o agendador passam o seu)."""


def agora_utc() -> datetime:
    """Relógio padrão: instante atual em UTC, com timezone."""
    return datetime.now(timezone.utc)


@dataclass(frozen=True, kw_only=True)
class ContextoAplicacao:
    """Tudo o que um processo do AquaGraph usa, montado uma vez pela raiz de composição.

    Serviços que a UI consome (cap. 2 §2.5.8; cap. 4 §4.4.2), pelas interfaces de `src/services/` (DF-01): no perfil
    `demo`, as implementações de `src/demo/`; nos perfis `memoria` e `postgres`, None até a fatia que cria a
    implementação real (T02-01, T02-03, T03-02, TNET3-12) — a faixa usa então o `ReplayService` só de leitura
    (`ui/state.leitura_replay`).
    """

    config: Configuracao
    regras: Regras
    repos: Repositorios
    relogio: Relogio
    consulta: NetworkQueryService | None = None
    alertas: AlertService | None = None
    hidraulica: HydraulicDataService | None = None
    telemetria: SimulatedTelemetryService | None = None
    replay: LeituraReproducao | None = None


class _NaoMontado:
    """Porta ainda sem implementação PostgreSQL: qualquer uso levanta `NotImplementedError` com a tarefa que a cria."""

    def __init__(self, porta: str, tarefa: str) -> None:
        self._mensagem = (f"{porta} PostgreSQL ainda não existe: entra na {tarefa} "
                          "(docs/plano/05-marcos.md §5.4.3); use AQUAGRAPH_PERSISTENCIA=memoria para ela")

    def __getattr__(self, nome: str):
        if nome.startswith("__"):                            # protocolos internos (pickle, copy, inspect)
            raise AttributeError(nome)
        raise NotImplementedError(self._mensagem)


class RepositoriosPostgres:
    """`Repositorios` do perfil `postgres` (TOP-06.d): as portas que já têm implementação PostgreSQL, sobre um único
    engine do processo. `entidades` e `transacao()` entram na TOP-08. `fechar()` descarta o engine (e o pool)."""

    def __init__(self, engine: Any) -> None:
        from src.persistence.postgres.replay import PreparacoesPostgres, ReplayLeituraPostgres, ReplayPostgres
        from src.persistence.postgres.tarefas import ArtefatosPostgres, HeartbeatsPostgres, TarefasPostgres

        self.engine = engine
        self.entidades = _NaoMontado("EntityRepository", "TOP-08")
        self.preparacoes = PreparacoesPostgres(engine)
        self.replay = ReplayPostgres(engine)
        self.replay_leitura = ReplayLeituraPostgres(engine)
        self.tarefas = TarefasPostgres(engine)
        self.artefatos = ArtefatosPostgres(engine)
        self.heartbeats = HeartbeatsPostgres(engine)                 # TOP-15: process_heartbeats / v_status_sistema

    def transacao(self):
        raise NotImplementedError("transação entre repositórios PostgreSQL ainda não existe: entra na TOP-08 "
                                  "(cada repositório PostgreSQL abre a própria transação)")

    def fechar(self) -> None:
        self.engine.dispose()


def criar_engine_banco(banco: ConfiguracaoBanco, *, aplicacao: str = APLICACAO_PADRAO):
    """Engine SQLAlchemy de `banco` (`criar_engine`, cap. 2 §2.5.8) para quem não pode importar a persistência
    PostgreSQL (cap. 2 §2.3.1), como a conexão dedicada ao lock consultivo do agendador. Não conecta ao nascer."""
    if not isinstance(aplicacao, str) or not aplicacao.strip():
        raise ValueError("aplicacao deve ser texto não vazio")
    from src.persistence.postgres.engine import criar_engine

    return criar_engine(banco, aplicacao=aplicacao)


def criar_repositorios(config: Configuracao, *, papel: str | None = None,
                       relogio: Relogio = agora_utc, aplicacao: str = APLICACAO_PADRAO) -> Repositorios:
    """Repositórios do perfil de persistência configurado.

    `papel` (papel PostgreSQL do processo, DEC-026) só vale para o perfil `postgres`, onde substitui o
    `AQUAGRAPH_DB_PAPEL` da configuração; sem ele, vale o da configuração (None = sem `SET ROLE`, como no Web App).
    `aplicacao` é o `application_name` das conexões. Nos perfis `memoria` e `demo` não há papéis nem conexões e os
    dois valores não mudam nada (no `demo`, os repositórios em memória ficam vazios: a demo lê os seus serviços). No
    perfil `postgres` o engine não conecta ao nascer: a primeira conexão é a do primeiro uso.
    """
    if papel is not None and (not isinstance(papel, str) or not papel.strip()):
        raise ValueError("papel deve ser None ou texto não vazio")
    if config.persistencia in ("memoria", "demo"):
        return RepositoriosMemoria(relogio=relogio)
    if config.persistencia == "postgres":
        if config.banco is None:
            raise ValueError("AQUAGRAPH_PERSISTENCIA=postgres sem banco configurado (veja implement/.env.example)")
        banco = config.banco if papel is None else replace(config.banco, papel=papel)
        return RepositoriosPostgres(criar_engine_banco(banco, aplicacao=aplicacao))
    raise ValueError(f"persistência desconhecida: {config.persistencia!r}")


def criar_contexto(config: Configuracao, *, papel: str | None = None, relogio: Relogio = agora_utc,
                   repos: Repositorios | None = None, aplicacao: str = APLICACAO_PADRAO) -> ContextoAplicacao:
    """Monta o `ContextoAplicacao` (cap. 2 §2.5.8).

    `repos` injeta repositórios prontos (testes); sem ele, `criar_repositorios` escolhe pelo perfil (com `papel` e
    `aplicacao`). As regras são as da versão `config.regras_versao`, lidas de `implement/config/`. No perfil `demo`,
    os serviços da base vêm de `src/demo/` (`criar_perfil_demo`), com o relógio de demonstração sobre `relogio`.
    """
    if not callable(relogio):
        raise TypeError("relogio deve ser chamável e devolver datetime com timezone")
    regras = carregar_regras(config.regras_versao, DIRETORIO_REGRAS)
    if repos is None:
        repos = criar_repositorios(config, papel=papel, relogio=relogio, aplicacao=aplicacao)
    elif not isinstance(repos, Repositorios):
        raise TypeError("repos deve satisfazer a porta Repositorios (src/persistence/ports.py)")
    if config.persistencia == "demo":
        from src.demo.perfil import criar_perfil_demo

        perfil = criar_perfil_demo(config, regras, relogio=relogio)
        return ContextoAplicacao(config=config, regras=regras, repos=repos, relogio=relogio, consulta=perfil.consulta,
                                 alertas=perfil.alertas, hidraulica=perfil.hidraulica, telemetria=perfil.telemetria,
                                 replay=perfil.replay)
    return ContextoAplicacao(config=config, regras=regras, repos=repos, relogio=relogio)
