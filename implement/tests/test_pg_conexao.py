"""TOP-04 (cap. 2 §2.2.3, §2.5.8, §2.6.4 e §2.6.7; DEC-026, itens 3, 4 e 6): driver e conexão PostgreSQL.

`src/persistence/postgres/engine.py` contra a instância local 17.11 (127.0.0.1:55432):

- a configuração vem do `runtime.json` da instância e do `pgpass-processos.conf`, ambos em
  `%LOCALAPPDATA%\\AquaGraph\\PostgreSQL-17.11-5`, fora do repositório; nunca do `pgpass.conf` do
  setup, que tem a senha do superusuário (DEC-026, item 4);
- nesta fatia o banco é o `aquagraph_dev`, o único existente: o `aquagraph_test` e o
  `CasoPostgres` (schema temporário por classe) chegam na TOP-05, que passa este arquivo para o
  `aquagraph_test`. Nenhuma tabela é criada fora de `pg_temp`, e toda escrita termina em ROLLBACK;
- `CasoConexao` pula com motivo explícito quando o servidor está parado e **falha** com
  `AQUAGRAPH_EXIGIR_PG=1` (cap. 2 §2.6.7). Os testes nunca ligam o servidor (DEC-026, item 3);
- depois de cada classe, as conexões de `aquagraph_dev` em `pg_stat_activity` voltam ao número
  inicial (DEC-026, item 6). Outra sessão manual do mesmo usuário aberta ou fechada durante a
  classe muda a contagem: feche-as antes de rodar.

Nenhuma senha é impressa: a busca da senha nos arquivos do repositório roda em memória e só
relata caminhos.
"""

import dataclasses
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

import sqlalchemy as sa
from sqlalchemy.pool import NullPool, QueuePool

from apoio import rastreia
from src.config import PASTA_POSTGRES_DEV, PGPASS_PROCESSOS, ConfiguracaoBanco, carregar_configuracao
from src.persistence.postgres.engine import (
    CONEXOES_DISPONIVEIS, ORCAMENTO_CONEXOES, POOL_RECYCLE_S, conexoes_maximas, criar_engine,
    diagnosticar_conexao, pg_disponivel, url_conexao,
)


REPOSITORIO = Path(__file__).resolve().parents[2]
EXIGIR_PG = os.environ.get("AQUAGRAPH_EXIGIR_PG") == "1"
SEM_ENV = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"   # nunca existe
PRAZO_CONEXOES_S = 10.0


def pasta_postgres() -> Path | None:
    local = os.environ.get("LOCALAPPDATA")
    return Path(local) / PASTA_POSTGRES_DEV if local else None


def ler_runtime() -> dict:
    return json.loads((pasta_postgres() / "runtime.json").read_text(encoding="utf-8-sig"))


def linhas_pgpass(caminho: Path) -> list[tuple[str, str, str, str, str]]:
    """Campos de cada linha (host, porta, banco, usuário, senha), com os escapes `\\:` e `\\\\` da libpq."""
    linhas = []
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        campos, atual, escape = [], [], False
        for caractere in linha:
            if escape:
                atual.append(caractere)
                escape = False
            elif caractere == "\\":
                escape = True
            elif caractere == ":" and len(campos) < 4:
                campos.append("".join(atual))
                atual = []
            else:
                atual.append(caractere)
        campos.append("".join(atual))
        if len(campos) != 5:
            raise ValueError(f"{caminho.name}: linha com formato inesperado (conteúdo não exibido)")
        linhas.append(tuple(campos))
    return linhas


def banco_do_runtime(**ajustes) -> ConfiguracaoBanco:
    """`ConfiguracaoBanco` do perfil `teste` (NullPool) montada pelo `carregar_configuracao` real."""
    runtime = ler_runtime()
    variaveis = {
        "AQUAGRAPH_PERFIL": "teste",
        "AQUAGRAPH_PERSISTENCIA": "postgres",
        "AQUAGRAPH_DB_HOST": str(runtime["host"]),
        "AQUAGRAPH_DB_PORTA": str(runtime["port"]),
        "AQUAGRAPH_DB_NOME": str(runtime["database"]),
        "AQUAGRAPH_DB_USUARIO": str(runtime["user"]),
        "PGPASSFILE": str(pasta_postgres() / PGPASS_PROCESSOS),
        "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
    }
    banco = carregar_configuracao(variaveis, SEM_ENV).banco
    return dataclasses.replace(banco, **ajustes)


_MOTIVO: list[str | None] = []


def motivo_indisponivel() -> str | None:
    """Por que o PostgreSQL local não pode ser usado (None = disponível); memorizado no processo."""
    if not _MOTIVO:
        pasta = pasta_postgres()
        if pasta is None:
            motivo = "LOCALAPPDATA não definido"
        elif not (pasta / "runtime.json").is_file():
            motivo = f"runtime.json ausente em {pasta}"
        elif not (pasta / PGPASS_PROCESSOS).is_file():
            motivo = f"{PGPASS_PROCESSOS} ausente em {pasta}"
        else:
            motivo = diagnosticar_conexao(banco_do_runtime())
        _MOTIVO.append(motivo)
    return _MOTIVO[0]


def contar_conexoes(banco: ConfiguracaoBanco) -> int:
    """Conexões de cliente do usuário de login em `pg_stat_activity`, sem contar a do observador."""
    observador = sa.create_engine(url_conexao(banco), poolclass=NullPool,
                                  connect_args={"passfile": str(banco.pgpassfile), "connect_timeout": 3,
                                                "application_name": "aquagraph-observador"})
    try:
        with observador.connect() as conexao:
            return conexao.execute(sa.text(
                "SELECT count(*) FROM pg_stat_activity WHERE usename = session_user "
                "AND backend_type = 'client backend' AND pid <> pg_backend_pid()")).scalar_one()
    finally:
        observador.dispose()


def aguardar_conexoes(banco: ConfiguracaoBanco, esperado: int, prazo_s: float = PRAZO_CONEXOES_S) -> int:
    """Espera a contagem chegar a `esperado` (o backend sai pouco depois do cliente fechar)."""
    limite = time.monotonic() + prazo_s
    while True:
        atual = contar_conexoes(banco)
        if atual == esperado or time.monotonic() >= limite:
            return atual
        time.sleep(0.05)


class CasoConexao(unittest.TestCase):
    """Base das classes que usam o banco: disponibilidade, engines da classe e conexões ao fim."""

    @classmethod
    def setUpClass(cls):
        motivo = motivo_indisponivel()
        if motivo is not None:
            if EXIGIR_PG:
                raise AssertionError(f"PostgreSQL exigido (AQUAGRAPH_EXIGIR_PG=1) e indisponível: {motivo}")
            raise unittest.SkipTest(f"PostgreSQL indisponível em 127.0.0.1:55432: {motivo}")
        cls.runtime = ler_runtime()
        cls.banco = banco_do_runtime()
        cls.conexoes_iniciais = contar_conexoes(cls.banco)

    @classmethod
    def tearDownClass(cls):
        final = aguardar_conexoes(cls.banco, cls.conexoes_iniciais)
        if final != cls.conexoes_iniciais:
            raise AssertionError(f"{cls.__name__}: conexões de {cls.banco.usuario} em pg_stat_activity: "
                                 f"{final}, esperado o número inicial {cls.conexoes_iniciais} (DEC-026, item 6)")

    def setUp(self):
        self.engines = []

    def tearDown(self):
        for engine in self.engines:                         # dispose() de todo engine criado no teste
            engine.dispose()

    def novo_engine(self, **ajustes):
        engine = criar_engine(dataclasses.replace(self.banco, **ajustes))
        self.engines.append(engine)
        return engine


class ConexaoRuntimeTests(CasoConexao):
    """Conexão pelo `runtime.json` e pelo `pgpass-processos.conf`, sem superusuário."""

    def test_conexao_runtime_e_pgpass_processos_conecta_como_usuario_de_desenvolvimento(self):
        pasta = pasta_postgres()
        self.assertEqual(
            (self.banco.host, self.banco.porta, self.banco.nome, self.banco.usuario),
            (self.runtime["host"], int(self.runtime["port"]), self.runtime["database"], self.runtime["user"]))
        self.assertEqual(self.banco.pgpassfile, pasta / PGPASS_PROCESSOS)
        self.assertTrue(self.banco.sem_pool)                     # perfil teste → NullPool
        self.assertNotIn(REPOSITORIO.resolve(), self.banco.pgpassfile.resolve().parents)
        self.assertIsNone(url_conexao(self.banco).password)

        engine = self.novo_engine()
        with engine.connect() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT current_user, session_user, current_database(), current_setting('server_version'), "
                "current_setting('is_superuser'), host(inet_server_addr()), inet_server_port()")).one()
        self.assertEqual(tuple(linha), (self.runtime["user"], self.runtime["user"], self.runtime["database"],
                                        "17.11", "off", "127.0.0.1", int(self.runtime["port"])))

    def test_conexao_usuario_sem_superusuario_e_pgpass_sem_linha_do_admin(self):
        usuarios = {campos[3] for campos in linhas_pgpass(self.banco.pgpassfile)}
        self.assertNotIn(self.runtime["admin_user"], usuarios)
        self.assertNotIn("*", usuarios)
        engine = self.novo_engine()
        with engine.connect() as conexao:
            papel = conexao.execute(sa.text(
                "SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls FROM pg_roles "
                "WHERE rolname = session_user")).one()
        self.assertEqual(tuple(papel), (False, False, False, False))

    def test_conexao_pgpass_do_setup_recusado_antes_de_conectar(self):
        setup = pasta_postgres() / "pgpass.conf"
        with self.assertRaisesRegex(ValueError, "superusuário"):
            criar_engine(dataclasses.replace(self.banco, pgpassfile=setup))
        with self.assertRaisesRegex(ValueError, "superusuário"):
            pg_disponivel(dataclasses.replace(self.banco, pgpassfile=setup))

    def test_conexao_sessao_search_path_utc_e_nome_da_aplicacao_configurados(self):
        engine = self.novo_engine()
        with engine.connect() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT current_setting('search_path'), current_setting('TimeZone'), "
                "current_setting('application_name')")).one()
        self.assertEqual(tuple(linha), (self.banco.schema, "UTC", "aquagraph"))

    @rastreia("CA-048", "TOP-04")
    def test_conexao_servidor_escuta_so_em_loopback_ca048_local(self):
        engine = self.novo_engine()
        with engine.connect() as conexao:
            escuta, porta = conexao.execute(sa.text(
                "SELECT current_setting('listen_addresses'), current_setting('port')")).one()
        self.assertEqual(escuta, "127.0.0.1")
        self.assertEqual(int(porta), int(self.runtime["port"]))

    def test_conexao_transacao_com_rollback_nao_deixa_efeito(self):
        engine = self.novo_engine()
        with engine.connect() as conexao:
            transacao = conexao.begin()
            conexao.execute(sa.text("CREATE TEMP TABLE top04_rollback (id integer PRIMARY KEY)"))
            conexao.execute(sa.text("INSERT INTO top04_rollback VALUES (1), (2)"))
            self.assertEqual(conexao.execute(sa.text("SELECT count(*) FROM top04_rollback")).scalar_one(), 2)
            transacao.rollback()
            self.assertIsNone(conexao.execute(sa.text("SELECT to_regclass('pg_temp.top04_rollback')")).scalar_one())

        class Abortar(Exception):
            pass

        with engine.connect() as conexao:
            with self.assertRaises(Abortar):
                with conexao.begin():
                    conexao.execute(sa.text("CREATE TEMP TABLE top04_excecao (id integer)"))
                    raise Abortar()
            self.assertIsNone(conexao.execute(sa.text("SELECT to_regclass('pg_temp.top04_excecao')")).scalar_one())

    def test_conexao_git_sem_senha_do_pgpass_processos(self):
        """Equivale a `git grep` pela senha, sem passá-la a outro processo nem imprimi-la."""
        git = shutil.which("git")
        if git is None:
            self.fail("git não encontrado no PATH: a verificação de senha no repositório não pode rodar")
        senhas = {campos[4] for campos in linhas_pgpass(self.banco.pgpassfile) if campos[4]}
        self.assertTrue(senhas, "pgpass-processos.conf sem senha")
        saida = subprocess.run([git, "-C", str(REPOSITORIO), "ls-files", "-z", "--cached", "--others",
                                "--exclude-standard"], capture_output=True, check=True).stdout
        arquivos = [nome for nome in saida.decode("utf-8").split("\0") if nome]
        self.assertGreater(len(arquivos), 100)
        alvos = [senha.encode("utf-8") for senha in senhas]
        achados = []
        for nome in arquivos:
            caminho = REPOSITORIO / nome
            if caminho.is_file() and any(alvo in caminho.read_bytes() for alvo in alvos):
                achados.append(nome)
        self.assertEqual(achados, [], "senha do pgpass-processos.conf encontrada no repositório (caminhos acima)")


class PoolTests(CasoConexao):
    """Pool dimensionado, NullPool, `pool_pre_ping`, `SET ROLE` e orçamento (DEC-026, item 6)."""

    def test_engine_sem_pool_usa_nullpool_e_fecha_a_conexao_ao_devolver(self):
        engine = self.novo_engine(sem_pool=True)
        self.assertIsInstance(engine.pool, NullPool)
        self.assertIsNone(conexoes_maximas(self.banco))
        with engine.connect() as conexao:
            conexao.execute(sa.text("SELECT 1"))
            self.assertEqual(contar_conexoes(self.banco), self.conexoes_iniciais + 1)
        self.assertEqual(aguardar_conexoes(self.banco, self.conexoes_iniciais), self.conexoes_iniciais)

    def test_engine_com_pool_dimensionado_mantem_so_o_pool_e_dispose_libera_tudo(self):
        banco = dataclasses.replace(self.banco, sem_pool=False, pool_tamanho=2, pool_extra=1)
        engine = self.novo_engine(sem_pool=False, pool_tamanho=2, pool_extra=1)
        self.assertIsInstance(engine.pool, QueuePool)
        self.assertEqual((engine.pool.size(), engine.pool._max_overflow), (2, 1))
        self.assertTrue(engine.pool._pre_ping)
        self.assertEqual(engine.pool._recycle, POOL_RECYCLE_S)
        self.assertEqual(conexoes_maximas(banco), 3)

        abertas = [engine.connect() for _ in range(3)]          # 2 do pool + 1 extra
        for conexao in abertas:
            conexao.execute(sa.text("SELECT 1"))
        self.assertEqual(contar_conexoes(self.banco), self.conexoes_iniciais + 3)
        for conexao in abertas:
            conexao.close()
        self.assertEqual(aguardar_conexoes(self.banco, self.conexoes_iniciais + 2), self.conexoes_iniciais + 2)
        engine.dispose()
        self.assertEqual(aguardar_conexoes(self.banco, self.conexoes_iniciais), self.conexoes_iniciais)

    def test_engine_pool_pre_ping_substitui_conexao_derrubada_sem_erro(self):
        engine = self.novo_engine(sem_pool=False, pool_tamanho=1, pool_extra=0)
        with engine.connect() as conexao:
            pid = conexao.execute(sa.text("SELECT pg_backend_pid()")).scalar_one()
        derrubador = self.novo_engine(sem_pool=True)
        with derrubador.connect() as conexao:              # mesmo usuário: não exige superusuário
            self.assertTrue(conexao.execute(sa.text("SELECT pg_terminate_backend(:pid, 5000)"),
                                            {"pid": pid}).scalar_one())
        with engine.connect() as conexao:                  # sem pre_ping, este checkout falharia
            novo_pid = conexao.execute(sa.text("SELECT pg_backend_pid()")).scalar_one()
        self.assertNotEqual(novo_pid, pid)

    def test_engine_papel_set_role_sobrevive_ao_reset_do_pool(self):
        # Até a TOP-05 não há papéis NOLOGIN; SET ROLE para o próprio usuário exercita o mecanismo.
        engine = self.novo_engine(sem_pool=False, pool_tamanho=1, pool_extra=0, papel=self.banco.usuario)
        pids = []
        for _ in range(2):                                  # o 2º checkout reaproveita a conexão do pool
            with engine.connect() as conexao:
                papel, pid = conexao.execute(sa.text("SELECT current_setting('role'), pg_backend_pid()")).one()
                self.assertEqual(papel, self.banco.usuario)
                conexao.execute(sa.text("SELECT 1"))
                conexao.rollback()
                pids.append(pid)
        self.assertEqual(pids[0], pids[1])
        sem_papel = self.novo_engine()
        with sem_papel.connect() as conexao:
            self.assertEqual(conexao.execute(sa.text("SELECT current_setting('role')")).scalar_one(), "none")

    def test_engine_papel_inexistente_falha_ao_conectar(self):
        engine = self.novo_engine(papel="aquagraph_papel_inexistente_top04")
        with self.assertRaises(sa.exc.DBAPIError) as contexto:
            with engine.connect():
                pass
        self.assertIn("aquagraph_papel_inexistente_top04", str(contexto.exception))

    def test_orcamento_conexoes_cabe_no_limite_do_servidor(self):
        engine = self.novo_engine()
        with engine.connect() as conexao:
            maximo, reservadas_super, reservadas = conexao.execute(sa.text(
                "SELECT current_setting('max_connections')::int, "
                "current_setting('superuser_reserved_connections')::int, "
                "current_setting('reserved_connections')::int")).one()
        self.assertEqual(maximo - reservadas_super - reservadas, CONEXOES_DISPONIVEIS)
        self.assertLessEqual(sum(ORCAMENTO_CONEXOES.values()), CONEXOES_DISPONIVEIS)


class EngineSemBancoTests(unittest.TestCase):
    """Regras do `engine.py` que não precisam do servidor (rodam sempre)."""

    def banco(self, **ajustes) -> ConfiguracaoBanco:
        padrao = dict(host="127.0.0.1", porta=55432, nome="aquagraph_dev", usuario="aquagraph_dev",
                      schema="aquagraph", papel=None, timeout_conexao_s=3, pool_tamanho=2, pool_extra=2,
                      sem_pool=False, pgpassfile=None)
        return ConfiguracaoBanco(**{**padrao, **ajustes})

    def test_engine_url_sem_senha(self):
        url = url_conexao(self.banco())
        self.assertIsNone(url.password)
        self.assertEqual(url.render_as_string(hide_password=False),
                         "postgresql+psycopg://aquagraph_dev@127.0.0.1:55432/aquagraph_dev")

    def test_engine_criacao_nao_conecta_e_aplica_pool_da_configuracao(self):
        engine = criar_engine(self.banco(porta=1, pool_tamanho=2, pool_extra=2))   # porta fechada: não conecta
        try:
            self.assertIsInstance(engine.pool, QueuePool)
            self.assertEqual((engine.pool.size(), engine.pool._max_overflow), (2, 2))
            self.assertTrue(engine.pool._pre_ping)
            self.assertEqual(engine.pool._recycle, 1800)
        finally:
            engine.dispose()
        engine = criar_engine(self.banco(sem_pool=True))
        try:
            self.assertIsInstance(engine.pool, NullPool)
        finally:
            engine.dispose()

    def test_engine_identificador_invalido_recusado(self):
        for ajuste in ({"papel": "aquagraph_app; DROP ROLE x"}, {"papel": ""}, {"schema": "Aqua-Graph"},
                       {"schema": "aquagraph,public"}):
            with self.subTest(ajuste=ajuste), self.assertRaises(ValueError):
                criar_engine(self.banco(**ajuste))
        with self.assertRaises(TypeError):
            criar_engine({"host": "127.0.0.1"})

    def test_engine_pgpass_do_setup_recusado_e_outro_pgpass_aceito(self):
        with tempfile.TemporaryDirectory() as pasta:
            pasta = Path(pasta)
            (pasta / "runtime.json").write_text("{}", encoding="utf-8")
            (pasta / "pgpass.conf").write_text("", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, PGPASS_PROCESSOS):
                criar_engine(self.banco(pgpassfile=pasta / "pgpass.conf"))
            engine = criar_engine(self.banco(pgpassfile=pasta / PGPASS_PROCESSOS))
            engine.dispose()

    def test_disponibilidade_servidor_ausente_devolve_motivo_sem_ligar(self):
        with socket.socket() as livre:                      # porta livre e fechada em loopback
            livre.bind(("127.0.0.1", 0))
            porta = livre.getsockname()[1]
        banco = self.banco(porta=porta)
        inicio = time.monotonic()
        motivo = diagnosticar_conexao(banco)
        self.assertIsInstance(motivo, str)                 # no Windows: "ConnectionTimeout: …"
        self.assertTrue(motivo.strip())
        self.assertFalse(pg_disponivel(banco))
        self.assertLess(time.monotonic() - inicio, 15)

    def test_orcamento_conexoes_segue_dec026_item6(self):
        self.assertEqual(dict(ORCAMENTO_CONEXOES),
                         {"app": 4, "worker": 4, "filho": 2, "agendador": 2, "ferramentas_e_testes": 5})
        self.assertEqual(CONEXOES_DISPONIVEIS, 17)
        self.assertLessEqual(sum(ORCAMENTO_CONEXOES.values()), CONEXOES_DISPONIVEIS)
        self.assertEqual(conexoes_maximas(self.banco()), ORCAMENTO_CONEXOES["app"])   # padrão 2/2 do Web App


if __name__ == "__main__":
    unittest.main()
