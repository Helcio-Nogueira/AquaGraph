"""TOP-04 (cap. 2 §2.2.3, §2.5.8 e §2.6.4; DEC-026, itens 4 e 6; DEC-027): engine SQLAlchemy Core.

Camada "persistência (implementações)" (cap. 2 §2.3.1): importa só `src.config`, a biblioteca
padrão, `sqlalchemy` e `psycopg`. Nenhum ORM (DEC-027, itens 2 e 6).

- `criar_engine(banco)`: engine `postgresql+psycopg` sem senha no código. A senha vem do arquivo
  de senhas dos processos (`ConfiguracaoBanco.pgpassfile`, passado à libpq como `passfile`; no
  perfil `dev`, o `pgpass-processos.conf` ao lado do `runtime.json`). O `pgpass.conf` do setup,
  que tem a senha do superusuário, é recusado (DEC-026, item 4).
  - Com pool (`sem_pool=False`): `QueuePool` com `pool_size`/`max_overflow` da configuração,
    `pool_pre_ping=True` e `pool_recycle=1800`, para sobreviver a um `postgres_dev.ps1 -Action
    Stop/Start` (cap. 2 §2.5.8; DEC-026, item 6).
  - Sem pool (`sem_pool=True`, perfil `teste`, ferramentas): `NullPool`; cada conexão é fechada
    ao ser devolvida. Quem cria o engine chama `engine.dispose()` ao terminar.
  - Sessão: `search_path` = schema configurado (o SQL das migrações não qualifica o schema,
    cap. 2 §2.6.1, item 2), `TimeZone=UTC` (item 3), `connect_timeout` e `application_name`.
  - `papel` configurado: `SET ROLE <papel>` no evento `connect`, confirmado com COMMIT para
    sobreviver ao reset do pool (cap. 2 §2.6.4). Em desenvolvimento, `SET ROLE` só valida os
    GRANTs: o dono pode executar `RESET ROLE` (R15).
- `pg_disponivel(banco)` / `diagnosticar_conexao(banco)`: tentativa única de conexão com `NullPool`
  e timeout curto, sem nunca ligar o servidor (DEC-026, item 3); o diagnóstico devolve o motivo
  (mensagem do driver, que não contém senha) ou None.
- `ORCAMENTO_CONEXOES` e `conexoes_maximas(banco)`: orçamento da DEC-026, item 6
  (`implement/tools/POSTGRES-DEV.md`, "Orçamento de conexões").

O perfil `postgres` do `bootstrap.py` continua recusado até a TOP-05 (papéis e migrações).
"""

from collections.abc import Mapping
from pathlib import Path
import re
from types import MappingProxyType

import psycopg
from psycopg import sql
import sqlalchemy as sa
from sqlalchemy.engine import URL, Engine
from sqlalchemy.pool import NullPool

from src.config import PGPASS_PROCESSOS, ConfiguracaoBanco


DRIVER = "postgresql+psycopg"
POOL_RECYCLE_S = 1800                       # cap. 2 §2.5.8; DEC-026, item 6
TIMEOUT_DISPONIBILIDADE_S = 2               # pg_disponivel (cap. 2 §2.6.7)
APLICACAO_PADRAO = "aquagraph"
PGPASS_DO_SETUP = "pgpass.conf"             # tem a senha do superusuário: só ferramentas de administração
_IDENTIFICADOR = re.compile(r"[a-z_][a-z0-9_]{0,62}")

# DEC-026, item 6: max_connections = 20, 3 reservadas ao superusuário → 17 para os processos.
CONEXOES_DISPONIVEIS = 17
ORCAMENTO_CONEXOES: Mapping[str, int] = MappingProxyType({
    "app": 4,                    # Web App: pool 2/2
    "worker": 4,                 # worker: pool 2/2
    "filho": 2,                  # filho do executor: pool 1/1
    "agendador": 2,              # agendador: pool 1/1 (ver POSTGRES-DEV.md sobre o lock consultivo)
    "ferramentas_e_testes": 5,   # NullPool, dispose() ao fim de cada classe de teste
})


def _identificador(valor: str, nome: str) -> str:
    """Nome de schema ou papel PostgreSQL sem aspas: minúsculas, dígitos e `_` (até 63)."""
    if not isinstance(valor, str) or not _IDENTIFICADOR.fullmatch(valor):
        raise ValueError(f"{nome} inválido: {valor!r} (esperado [a-z_][a-z0-9_]*, até 63 caracteres)")
    return valor


def _conferir_pgpassfile(pgpassfile: Path | None) -> None:
    """Recusa o `pgpass.conf` do setup (ao lado do `runtime.json`), que tem a senha do superusuário."""
    if pgpassfile is None:
        return
    caminho = Path(pgpassfile)
    if caminho.name.lower() == PGPASS_DO_SETUP and (caminho.parent / "runtime.json").exists():
        raise ValueError(
            f"PGPASSFILE aponta para o {PGPASS_DO_SETUP} do setup, que tem a senha do superusuário; "
            f"os processos usam {PGPASS_PROCESSOS} (DEC-026, item 4)")


def _argumentos_conexao(banco: ConfiguracaoBanco, aplicacao: str,
                        timeout_s: int | None = None) -> dict[str, object]:
    schema = _identificador(banco.schema, "schema")
    argumentos: dict[str, object] = {
        "connect_timeout": int(timeout_s if timeout_s is not None else banco.timeout_conexao_s),
        "application_name": aplicacao,
        "options": f"-c search_path={schema} -c TimeZone=UTC",
    }
    if banco.pgpassfile is not None:
        argumentos["passfile"] = str(banco.pgpassfile)
    return argumentos


def url_conexao(banco: ConfiguracaoBanco) -> URL:
    """URL `postgresql+psycopg://usuario@host:porta/banco`, sem senha (DEC-026, item 4)."""
    return URL.create(DRIVER, username=banco.usuario, host=banco.host, port=banco.porta, database=banco.nome)


def criar_engine(banco: ConfiguracaoBanco, *, aplicacao: str = APLICACAO_PADRAO) -> Engine:
    """Engine SQLAlchemy Core para `banco` (cap. 2 §2.5.8; DEC-026, item 6).

    Os ajustes por processo (papel, banco de teste, sem pool) vêm da própria `ConfiguracaoBanco`;
    para variar um deles, use `dataclasses.replace(banco, …)`.
    """
    if not isinstance(banco, ConfiguracaoBanco):
        raise TypeError("banco deve ser uma ConfiguracaoBanco (src/config.py)")
    _conferir_pgpassfile(banco.pgpassfile)
    papel = _identificador(banco.papel, "papel") if banco.papel is not None else None
    argumentos = _argumentos_conexao(banco, aplicacao)
    if banco.sem_pool:
        engine = sa.create_engine(url_conexao(banco), poolclass=NullPool, connect_args=argumentos)
    else:
        engine = sa.create_engine(
            url_conexao(banco), connect_args=argumentos,
            pool_size=banco.pool_tamanho, max_overflow=banco.pool_extra,
            pool_pre_ping=True, pool_recycle=POOL_RECYCLE_S,
        )
    if papel is not None:
        comando = sql.SQL("SET ROLE {}").format(sql.Identifier(papel))

        @sa.event.listens_for(engine, "connect")
        def _definir_papel(conexao_dbapi, _registro):
            with conexao_dbapi.cursor() as cursor:
                cursor.execute(comando)
            conexao_dbapi.commit()           # confirmado: sobrevive ao rollback do reset do pool

    return engine


def conexoes_maximas(banco: ConfiguracaoBanco) -> int | None:
    """Conexões simultâneas que o engine de `banco` pode abrir; None no `NullPool` (sem limite próprio)."""
    return None if banco.sem_pool else banco.pool_tamanho + banco.pool_extra


def diagnosticar_conexao(banco: ConfiguracaoBanco, *, timeout_s: int = TIMEOUT_DISPONIBILIDADE_S,
                         aplicacao: str = f"{APLICACAO_PADRAO}-disponibilidade") -> str | None:
    """Tenta uma conexão (NullPool, `SELECT 1`) e devolve None se der certo, ou o motivo da falha.

    Nunca liga o servidor (DEC-026, item 3). O motivo é a mensagem do driver, que não contém senha.
    Erro de configuração (ex.: `pgpass.conf` do setup) não é capturado: é erro, não indisponibilidade.
    """
    _conferir_pgpassfile(banco.pgpassfile)
    engine = sa.create_engine(url_conexao(banco), poolclass=NullPool,
                              connect_args=_argumentos_conexao(banco, aplicacao, timeout_s))
    try:
        with engine.connect() as conexao:
            conexao.execute(sa.text("SELECT 1")).scalar_one()
    except (sa.exc.DBAPIError, psycopg.Error, OSError) as erro:
        motivo = getattr(erro, "orig", None) or erro
        return f"{type(motivo).__name__}: {str(motivo).strip()}"
    finally:
        engine.dispose()
    return None


def pg_disponivel(banco: ConfiguracaoBanco, *, timeout_s: int = TIMEOUT_DISPONIBILIDADE_S) -> bool:
    """True se `banco` aceita conexão agora (cap. 2 §2.6.7); a memorização fica com quem chama."""
    return diagnosticar_conexao(banco, timeout_s=timeout_s) is None
