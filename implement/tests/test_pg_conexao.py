"""TOP-04/TOP-05 (cap. 2 §2.2.3, §2.5.8, §2.6.4 e §2.6.7; DEC-026, itens 3, 4 e 6): driver e conexão PostgreSQL.

`src/persistence/postgres/engine.py` contra a instância local 17.11 (127.0.0.1:55432):

- a configuração vem do `runtime.json` da instância e do `pgpass-processos.conf` (gravado por
  `postgres_dev.ps1 -Action PrepararAcessos`, TOP-05), ambos em `%LOCALAPPDATA%\\AquaGraph\\PostgreSQL-17.11-5`,
  fora do repositório; nunca do `pgpass.conf` do setup, que tem a senha do superusuário (DEC-026, item 4);
- desde a TOP-05, as classes herdam `CasoPostgres` (`tests/apoio.py`) sem schema temporário
  (`criar_schema = False`) e usam o banco de teste `aquagraph_test`. O `aquagraph_dev` só aparece em
  `test_conexao_pgpass_processos_conecta_nos_dois_bancos_sem_superusuario`, que conecta nele e só lê
  (`SELECT` de funções de sessão), para provar o acesso pelo arquivo dos processos. Nenhuma tabela é
  criada fora de `pg_temp`, e toda escrita termina em ROLLBACK;
- pulam com motivo explícito quando o servidor está parado e **falham** com `AQUAGRAPH_EXIGIR_PG=1`
  (cap. 2 §2.6.7). Os testes nunca ligam o servidor (DEC-026, item 3);
- depois de cada classe, as conexões de `aquagraph_dev` em `pg_stat_activity` voltam ao número
  inicial (DEC-026, item 6). Outra sessão manual do mesmo usuário aberta ou fechada durante a
  classe muda a contagem: feche-as antes de rodar.

Nenhuma senha é impressa: a busca da senha nos arquivos do repositório roda em memória e só
relata caminhos.

Desde a REV-M1, `PrepararAcessosSigiloTests` (sem banco) confere o `postgres_dev.ps1 -Action PrepararAcessos`:
o SQL do CREATE/ALTER do login leva só o verificador SCRAM-SHA-256 calculado no PowerShell (igual ao do
`hashlib`, RFC 5802/7677), nunca a senha em claro, e a sessão desliga o registro de comandos antes dele.
"""

import base64
import dataclasses
import hashlib
import hmac
from pathlib import Path
import re
import shutil
import socket
import subprocess
import tempfile
import time
import unittest

import sqlalchemy as sa
from sqlalchemy.pool import NullPool, QueuePool

from apoio import (
    CasoPostgres, aguardar_conexoes, banco_pg, contar_conexoes, linhas_pgpass, pasta_postgres, rastreia,
)
from src.config import PGPASS_PROCESSOS, ConfiguracaoBanco
from src.persistence.postgres.engine import (
    CONEXOES_DISPONIVEIS, ORCAMENTO_CONEXOES, POOL_RECYCLE_S, conexoes_maximas, criar_engine,
    diagnosticar_conexao, pg_disponivel, url_conexao,
)


REPOSITORIO = Path(__file__).resolve().parents[2]
SCRIPT_POSTGRES_DEV = REPOSITORIO / "implement" / "tools" / "postgres_dev.ps1"
BANCO_TESTE = "aquagraph_test"
LOGIN_APP = "aquagraph_app_login"
PAPEIS_NOLOGIN = ("aquagraph_app", "aquagraph_worker", "aquagraph_prep")


class CasoConexao(CasoPostgres):
    """Base das classes deste arquivo: `CasoPostgres` (TOP-05) sem schema temporário."""

    criar_schema = False


class ConexaoRuntimeTests(CasoConexao):
    """Conexão pelo `runtime.json` e pelo `pgpass-processos.conf`, sem superusuário."""

    def test_conexao_runtime_e_pgpass_processos_conecta_no_banco_de_teste_como_usuario_de_desenvolvimento(self):
        pasta = pasta_postgres()
        self.assertEqual(
            (self.banco.host, self.banco.porta, self.banco.nome, self.banco.usuario),
            (self.runtime["host"], int(self.runtime["port"]), BANCO_TESTE, self.runtime["user"]))
        self.assertNotEqual(self.banco.nome, self.runtime["database"])   # nunca o aquagraph_dev
        self.assertEqual(self.banco.pgpassfile, pasta / PGPASS_PROCESSOS)
        self.assertTrue(self.banco.sem_pool)                     # perfil teste → NullPool
        self.assertNotIn(REPOSITORIO.resolve(), self.banco.pgpassfile.resolve().parents)
        self.assertIsNone(url_conexao(self.banco).password)

        engine = self.novo_engine()
        with engine.connect() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT current_user, session_user, current_database(), current_setting('server_version'), "
                "current_setting('is_superuser'), host(inet_server_addr()), inet_server_port()")).one()
        self.assertEqual(tuple(linha), (self.runtime["user"], self.runtime["user"], BANCO_TESTE,
                                        "17.11", "off", "127.0.0.1", int(self.runtime["port"])))

    def test_conexao_pgpass_processos_conecta_nos_dois_bancos_sem_superusuario(self):
        """`aquagraph_dev` e `aquagraph_app_login` entram em `aquagraph_test` e `aquagraph_dev` pelo arquivo
        dos processos (TOP-05); no `aquagraph_dev`, só leitura de funções de sessão."""
        bancos = (BANCO_TESTE, self.runtime["database"])
        for usuario in (self.runtime["user"], LOGIN_APP):
            for nome in bancos:
                with self.subTest(usuario=usuario, banco=nome):
                    engine = criar_engine(banco_pg(nome=nome, usuario=usuario))
                    self.engines.append(engine)
                    with engine.connect() as conexao:
                        linha = conexao.execute(sa.text(
                            "SELECT current_user, session_user, current_database(), "
                            "current_setting('is_superuser')")).one()
                    self.assertEqual(tuple(linha), (usuario, usuario, nome, "off"))

    def test_conexao_usuario_sem_superusuario_e_pgpass_sem_linha_do_admin(self):
        linhas = linhas_pgpass(self.banco.pgpassfile)
        usuarios = {campos[3] for campos in linhas}
        self.assertNotIn(self.runtime["admin_user"], usuarios)
        self.assertNotIn("*", usuarios)
        pares = {(campos[2], campos[3]) for campos in linhas}
        exigidos = {(nome, usuario) for nome in (BANCO_TESTE, self.runtime["database"])
                    for usuario in (self.runtime["user"], LOGIN_APP)}
        self.assertLessEqual(exigidos, pares)                 # PrepararAcessos (TOP-05); -Banco pode acrescentar
        self.assertEqual(usuarios, {self.runtime["user"], LOGIN_APP})
        engine = self.novo_engine()
        with engine.connect() as conexao:
            papel = conexao.execute(sa.text(
                "SELECT rolsuper, rolcreatedb, rolcreaterole, rolbypassrls FROM pg_roles "
                "WHERE rolname = session_user")).one()
        self.assertEqual(tuple(papel), (False, False, False, False))

    def test_conexao_perfil_web_app_entra_como_login_do_app_sem_dono_nem_superusuario(self):
        """Web App: `aquagraph_app_login` sem `SET ROLE` (cap. 2 §2.6.4), nunca o dono nem `aquagraph_admin`."""
        banco = banco_pg(usuario=LOGIN_APP)
        iniciais = contar_conexoes(banco)
        engine = criar_engine(banco)
        self.engines.append(engine)
        with engine.connect() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT current_user, session_user, current_setting('role'), current_setting('is_superuser'), "
                "r.rolcanlogin, r.rolsuper, r.rolcreatedb, r.rolcreaterole, r.rolreplication, r.rolbypassrls "
                "FROM pg_roles r WHERE r.rolname = session_user")).one()
            membro_de = set(conexao.execute(sa.text(
                "SELECT g.rolname FROM pg_auth_members m JOIN pg_roles g ON g.oid = m.roleid "
                "JOIN pg_roles u ON u.oid = m.member WHERE u.rolname = session_user")).scalars())
            self.assertFalse(conexao.execute(sa.text(
                "SELECT pg_has_role(session_user, :dono, 'MEMBER')"), {"dono": self.runtime["user"]}).scalar_one())
            with self.assertRaises(sa.exc.DBAPIError):           # não vira o dono
                conexao.execute(sa.text(f'SET ROLE "{self.runtime["user"]}"'))
            conexao.rollback()
        self.assertEqual(tuple(linha), (LOGIN_APP, LOGIN_APP, "none", "off", True, False, False, False, False, False))
        self.assertEqual(membro_de, {"aquagraph_app"})
        self.assertNotIn(self.runtime["admin_user"], (linha[0], linha[1]))
        engine.dispose()
        self.assertEqual(aguardar_conexoes(banco, iniciais), iniciais)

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
        # Desde a TOP-05, os papéis NOLOGIN do bootstrap (aquagraph_dev é membro WITH SET TRUE).
        for papel_esperado in PAPEIS_NOLOGIN:
            with self.subTest(papel=papel_esperado):
                engine = self.novo_engine(sem_pool=False, pool_tamanho=1, pool_extra=0, papel=papel_esperado)
                pids = []
                for _ in range(2):                          # o 2º checkout reaproveita a conexão do pool
                    with engine.connect() as conexao:
                        papel, usuario, sessao, pid = conexao.execute(sa.text(
                            "SELECT current_setting('role'), current_user, session_user, pg_backend_pid()")).one()
                        self.assertEqual((papel, usuario, sessao), (papel_esperado, papel_esperado, self.banco.usuario))
                        conexao.execute(sa.text("SELECT 1"))
                        conexao.rollback()
                        pids.append(pid)
                self.assertEqual(pids[0], pids[1])
                engine.dispose()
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


def verificador_scram_referencia(senha: str, sal: bytes, iteracoes: int = 4096) -> str:
    """Verificador SCRAM-SHA-256 no formato do PostgreSQL (`SCRAM-SHA-256$<iter>:<sal>$<StoredKey>:<ServerKey>`)."""
    salgada = hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), sal, iteracoes)
    cliente = hmac.new(salgada, b"Client Key", hashlib.sha256).digest()
    servidor = hmac.new(salgada, b"Server Key", hashlib.sha256).digest()

    def b64(dados: bytes) -> str:
        return base64.b64encode(dados).decode("ascii")

    return f"SCRAM-SHA-256${iteracoes}:{b64(sal)}${b64(hashlib.sha256(cliente).digest())}:{b64(servidor)}"


class PrepararAcessosSigiloTests(unittest.TestCase):
    """REV-M1: a senha do login do Web App não vai em claro ao servidor nem ao `server.log` (sem banco)."""

    @classmethod
    def setUpClass(cls):
        cls.texto = SCRIPT_POSTGRES_DEV.read_text(encoding="ascii")

    def funcao_scram(self) -> str:
        achado = re.search(r"^function ConvertTo-VerificadorScram\b.*?^\}$", self.texto, re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(achado, "ConvertTo-VerificadorScram ausente do postgres_dev.ps1")
        return achado.group(0)

    def executar_powershell(self, *linhas: str) -> list[str]:
        with tempfile.TemporaryDirectory(prefix="aquagraph-rev-m1-scram-") as pasta:
            script = Path(pasta) / "scram.ps1"
            script.write_text("\n".join((self.funcao_scram(), *linhas)) + "\n", encoding="ascii")
            processo = subprocess.run(
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script)],
                capture_output=True, text=True, timeout=120)
        self.assertEqual(processo.returncode, 0, processo.stderr)
        return processo.stdout.split()

    def test_preparar_acessos_sql_do_login_leva_verificador_e_nunca_a_senha_em_claro(self):
        comandos = re.findall(r'Invoke-PsqlSigiloso "([^"]*)"', self.texto)
        self.assertEqual(len(comandos), 2)                       # CREATE ROLE e ALTER ROLE
        for comando in comandos:
            with self.subTest(comando=comando.split(" PASSWORD")[0]):
                self.assertIn("PASSWORD '$verificador'", comando)
                self.assertNotIn("Password", comando)
        self.assertNotRegex(self.texto, r"PASSWORD '\$(appPassword|devPassword)")
        self.assertIn("$verificador = ConvertTo-VerificadorScram $appPassword", self.texto)

    def test_preparar_acessos_sessao_do_comando_sigiloso_desliga_o_registro_de_comandos(self):
        self.assertIn("$semRegistro = 'SET log_min_error_statement = panic; SET log_statement = none; '", self.texto)
        corpo = re.search(r"function Invoke-PsqlSigiloso.*?\n    \}", self.texto, re.DOTALL).group(0)
        self.assertIn("($semRegistro + $comando) | & $psql @admin", corpo)

    @unittest.skipUnless(shutil.which("powershell.exe"), "powershell.exe ausente: o postgres_dev.ps1 é só do Windows")
    def test_preparar_acessos_verificador_scram_igual_ao_de_referencia(self):
        senha = base64.b64encode(bytes(range(100, 132))).decode("ascii")   # fictícia, no formato da gerada
        sal = bytes(range(16))
        sal_b64 = base64.b64encode(sal).decode("ascii")
        saida = self.executar_powershell(
            f"ConvertTo-VerificadorScram -Senha '{senha}' -Sal ([Convert]::FromBase64String('{sal_b64}'))",
            f"ConvertTo-VerificadorScram -Senha '{senha}'", f"ConvertTo-VerificadorScram -Senha '{senha}'")
        self.assertEqual(saida[0], verificador_scram_referencia(senha, sal))
        formato = re.compile(r"SCRAM-SHA-256\$4096:([A-Za-z0-9+/=]{24})\$[A-Za-z0-9+/=]{44}:[A-Za-z0-9+/=]{44}")
        sais = []
        for verificador in saida[1:]:
            achado = formato.fullmatch(verificador)
            self.assertIsNotNone(achado, verificador)
            sais.append(base64.b64decode(achado.group(1)))
            self.assertEqual(verificador, verificador_scram_referencia(senha, sais[-1]))
        self.assertNotEqual(sais[0], sais[1])                    # salt aleatório de 16 bytes a cada chamada
        self.assertTrue(all(len(sal_aleatorio) == 16 for sal_aleatorio in sais))
        self.assertNotIn(senha, " ".join(saida))


if __name__ == "__main__":
    unittest.main()
