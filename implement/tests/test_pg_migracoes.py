"""TOP-05 (cap. 2 §2.6.4, §2.6.6 e §2.6.7; DEC-026, itens 4 e 5; DEC-027, item 1): bootstrap, migrações e espelho.

- **Bootstrap** (`tools/db_bootstrap.py` + `postgres_dev.ps1 -Action PrepararAcessos`): o estado resultante é
  conferido **pelo catálogo**, sem superusuário — papéis NOLOGIN `aquagraph_app`/`aquagraph_worker`/
  `aquagraph_prep`, membership de `aquagraph_dev` com SET, banco `aquagraph_test` (dono `aquagraph_dev`,
  UTF8) e login `aquagraph_app_login` membro só de `aquagraph_app`. A execução dupla do bootstrap
  (a 2ª relata 0 objetos criados) exige superusuário e fica no relatório do passo, não na suíte.
- **Migrações** (`alembic.ini`, `migrations/env.py`): `CasoPostgres` aplica `upgrade head` do zero num
  schema `t_<classe>_<uuid8>` do `aquagraph_test`; reaplicar não muda o catálogo (mesmos OIDs); a
  tabela de versão fica no próprio schema; no `--sql`, o `CREATE SCHEMA` sai antes dela.
- **Espelho** (`src/persistence/postgres/tabelas.py`): colunas (nome, ordem, tipo, nulabilidade) e chave
  primária do banco = `sa.Table`. Desde a TNET3-07, as 7 tabelas da `0001_replay_temporal`; uma revisão
  sintética, num diretório de scripts temporário com cópias do `env.py` e do `script.py.mako`, prova o
  ciclo completo e que a comparação acusa divergências plantadas.

Nada é criado no `aquagraph_dev`; os schemas temporários são removidos com `DROP SCHEMA … CASCADE`.
"""

import contextlib
import importlib.util
import io
import os
from pathlib import Path
import re
import shutil
import tempfile
import textwrap
import unittest
from unittest import mock

from alembic import command
from alembic.script import ScriptDirectory
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from apoio import (
    IMPLEMENT, CasoPostgres, config_alembic, migrar, rastreia, remover_schema, schema_temporario,
)
from src.config import ConfiguracaoBanco
from src.persistence.postgres import tabelas


MIGRACOES = IMPLEMENT / "migrations"
PAPEIS_NOLOGIN = ("aquagraph_app", "aquagraph_worker", "aquagraph_prep")
LOGIN_APP = "aquagraph_app_login"
BANCO_TESTE = "aquagraph_test"
DIALETO = postgresql.dialect()

REVISAO_AMOSTRA = '''\
"""Amostra sintética da TOP-05 (só existe no diretório temporário do teste)."""
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        CREATE TABLE amostra (
            id integer PRIMARY KEY,
            nome text NOT NULL,
            registrado_em timestamptz NOT NULL DEFAULT now(),
            valor double precision,
            codigo varchar(12)
        )""")
    op.execute("CREATE INDEX amostra_nome ON amostra (nome)")


def downgrade() -> None:
    op.execute("DROP TABLE amostra")
'''


def carregar_ferramenta(nome):
    """Carrega implement/tools/<nome>.py pelo caminho, sem depender de um pacote `tools`."""
    especificacao = importlib.util.spec_from_file_location(f"aquagraph_{nome}", IMPLEMENT / "tools" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def metadata_da_amostra(**trocas) -> sa.MetaData:
    """`sa.Table` que espelha a `REVISAO_AMOSTRA`; `trocas` substituem colunas pelo nome (None remove)."""
    colunas = {
        "id": sa.Column("id", sa.Integer, primary_key=True),
        "nome": sa.Column("nome", sa.Text, nullable=False),
        "registrado_em": sa.Column("registrado_em", sa.DateTime(timezone=True), nullable=False),
        "valor": sa.Column("valor", sa.Double),
        "codigo": sa.Column("codigo", sa.String(12)),
    }
    for nome, coluna in trocas.items():
        if coluna is None:
            colunas.pop(nome)
        else:
            colunas[nome] = coluna
    metadata = sa.MetaData()
    sa.Table("amostra", metadata, *colunas.values())
    return metadata


def _tipo(texto: str) -> str:
    """Grafia única do tipo: `format_type` (banco) e o DDL compilado pelo SQLAlchemy (espelho)."""
    texto = texto.lower().replace("varchar", "character varying")
    return " ".join(re.sub(r"\bchar\(", "character(", texto).split())      # CHAR(64) = character(64)


def divergencias_do_esquema(metadata: sa.MetaData, conexao, schema: str) -> list[str]:
    """Diferenças entre as `sa.Table` de `metadata` e as tabelas do `schema` (sem `alembic_version`)."""
    banco: dict[str, list[tuple[str, str, bool]]] = {}
    for tabela, coluna, tipo, nao_nulo in conexao.execute(sa.text(
            "SELECT c.relname, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull "
            "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
            "JOIN pg_attribute a ON a.attrelid = c.oid "
            "WHERE n.nspname = :schema AND c.relkind IN ('r', 'p') AND a.attnum > 0 AND NOT a.attisdropped "
            "AND c.relname <> :versao ORDER BY c.relname, a.attnum"),
            {"schema": schema, "versao": tabelas.TABELA_VERSAO_ALEMBIC}):
        banco.setdefault(tabela, []).append((coluna, _tipo(tipo), bool(nao_nulo)))
    chaves: dict[str, list[str]] = {}
    for tabela, coluna in conexao.execute(sa.text(
            "SELECT c.relname, a.attname FROM pg_index i JOIN pg_class c ON c.oid = i.indrelid "
            "JOIN pg_namespace n ON n.oid = c.relnamespace "
            "JOIN LATERAL unnest(i.indkey) WITH ORDINALITY AS k(attnum, ordem) ON true "
            "JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = k.attnum "
            "WHERE n.nspname = :schema AND i.indisprimary ORDER BY c.relname, k.ordem"), {"schema": schema}):
        chaves.setdefault(tabela, []).append(coluna)

    esperadas = {tabela.name: tabela for tabela in metadata.sorted_tables}
    divergencias = [f"tabela {nome}: no banco, ausente de tabelas.py" for nome in sorted(set(banco) - set(esperadas))]
    divergencias += [f"tabela {nome}: em tabelas.py, ausente do banco" for nome in sorted(set(esperadas) - set(banco))]
    for nome in sorted(set(banco) & set(esperadas)):
        tabela = esperadas[nome]
        do_espelho = [(coluna.name, _tipo(coluna.type.compile(dialect=DIALETO)), not coluna.nullable)
                      for coluna in tabela.columns]
        if [c[0] for c in banco[nome]] != [c[0] for c in do_espelho]:
            divergencias.append(f"tabela {nome}: colunas {[c[0] for c in banco[nome]]} no banco, "
                                f"{[c[0] for c in do_espelho]} em tabelas.py")
        for (coluna, tipo, nao_nulo), (_, tipo_espelho, nao_nulo_espelho) in zip(
                sorted(banco[nome]), sorted(do_espelho)):
            if tipo != tipo_espelho:
                divergencias.append(f"{nome}.{coluna}: tipo {tipo} no banco, {tipo_espelho} em tabelas.py")
            if nao_nulo != nao_nulo_espelho:
                divergencias.append(f"{nome}.{coluna}: NOT NULL {nao_nulo} no banco, {nao_nulo_espelho} em tabelas.py")
        chave_espelho = [coluna.name for coluna in tabela.primary_key.columns]
        if chaves.get(nome, []) != chave_espelho:
            divergencias.append(f"tabela {nome}: chave primária {chaves.get(nome, [])} no banco, "
                                f"{chave_espelho} em tabelas.py")
    return divergencias


def retrato_do_schema(conexao, schema: str) -> dict:
    """Catálogo do schema (relações com OID, colunas, funções, gatilhos) e o conteúdo de `alembic_version`."""
    relacoes = conexao.execute(sa.text(
        "SELECT c.oid::bigint, c.relname, c.relkind, pg_get_userbyid(c.relowner) FROM pg_class c "
        "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = :schema ORDER BY c.relname"),
        {"schema": schema}).all()
    colunas = conexao.execute(sa.text(
        "SELECT c.relname, a.attnum, a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull "
        "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN pg_attribute a ON a.attrelid = c.oid "
        "WHERE n.nspname = :schema AND a.attnum > 0 AND NOT a.attisdropped ORDER BY 1, 2"), {"schema": schema}).all()
    funcoes = conexao.execute(sa.text(
        "SELECT p.oid::bigint, p.proname FROM pg_proc p JOIN pg_namespace n ON n.oid = p.pronamespace "
        "WHERE n.nspname = :schema ORDER BY 2"), {"schema": schema}).all()
    gatilhos = conexao.execute(sa.text(
        "SELECT t.oid::bigint, t.tgname FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid "
        "JOIN pg_namespace n ON n.oid = c.relnamespace WHERE n.nspname = :schema AND NOT t.tgisinternal ORDER BY 2"),
        {"schema": schema}).all()
    versoes = conexao.execute(sa.text(
        f'SELECT version_num FROM "{schema}".{tabelas.TABELA_VERSAO_ALEMBIC} ORDER BY 1')).scalars().all()
    return {"relacoes": [tuple(r) for r in relacoes], "colunas": [tuple(c) for c in colunas],
            "funcoes": [tuple(f) for f in funcoes], "gatilhos": [tuple(g) for g in gatilhos], "versoes": versoes}


def criar_amostra(raiz: Path) -> Path:
    """Diretório de scripts temporário: cópias do `env.py` e do `script.py.mako` reais + revisão sintética."""
    destino = raiz / "migrations"
    (destino / "versions").mkdir(parents=True)
    shutil.copyfile(MIGRACOES / "env.py", destino / "env.py")
    shutil.copyfile(MIGRACOES / "script.py.mako", destino / "script.py.mako")
    (destino / "versions" / "0001_amostra.py").write_text(REVISAO_AMOSTRA, encoding="utf-8")
    return destino


# --------------------------------------------------------------------------------------------------
# Estado do bootstrap pelo catálogo (sem superusuário)


class BootstrapCatalogoTests(CasoPostgres):
    """Resultado de `db_bootstrap.py` e `PrepararAcessos`, lido do catálogo como `aquagraph_dev`."""

    criar_schema = False

    def consultar(self, sql_texto, **parametros):
        engine = self.novo_engine()
        with engine.connect() as conexao:
            return conexao.execute(sa.text(sql_texto), parametros).all()

    def test_bootstrap_sessao_dos_testes_sem_superusuario_no_banco_de_teste(self):
        linha = self.consultar("SELECT current_user, current_database(), current_setting('is_superuser')")[0]
        self.assertEqual(tuple(linha), (self.runtime["user"], BANCO_TESTE, "off"))

    def test_bootstrap_papeis_nologin_sem_privilegios_de_sistema(self):
        linhas = self.consultar(
            "SELECT rolname, rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls, "
            "rolinherit FROM pg_roles WHERE rolname = ANY(:papeis) ORDER BY rolname", papeis=list(PAPEIS_NOLOGIN))
        self.assertEqual([linha[0] for linha in linhas], sorted(PAPEIS_NOLOGIN))
        for linha in linhas:
            with self.subTest(papel=linha[0]):
                self.assertEqual(tuple(linha[1:7]), (False,) * 6)

    def test_bootstrap_membership_do_dono_com_set_e_set_role_aceito(self):
        linhas = self.consultar(
            "SELECT r.rolname, m.set_option FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid "
            "JOIN pg_roles u ON u.oid = m.member WHERE u.rolname = :dono ORDER BY r.rolname",
            dono=self.runtime["user"])
        self.assertEqual({nome: opcao for nome, opcao in linhas}, {papel: True for papel in PAPEIS_NOLOGIN})
        engine = self.novo_engine()
        with engine.connect() as conexao:
            for papel in PAPEIS_NOLOGIN:
                conexao.execute(sa.text(f'SET ROLE "{papel}"'))
                self.assertEqual(conexao.execute(sa.text("SELECT current_user")).scalar_one(), papel)
                conexao.execute(sa.text("RESET ROLE"))
            conexao.rollback()

    def test_bootstrap_banco_de_teste_com_dono_de_desenvolvimento_e_utf8(self):
        linhas = self.consultar(
            "SELECT datname, pg_get_userbyid(datdba), pg_encoding_to_char(encoding) FROM pg_database "
            "WHERE datname = :nome", nome=BANCO_TESTE)
        self.assertEqual([tuple(linha) for linha in linhas], [(BANCO_TESTE, self.runtime["user"], "UTF8")])

    def test_bootstrap_login_do_app_membro_so_de_aquagraph_app_sem_privilegios(self):
        linha = self.consultar(
            "SELECT rolcanlogin, rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls "
            "FROM pg_roles WHERE rolname = :login", login=LOGIN_APP)
        self.assertEqual([tuple(item) for item in linha], [(True, False, False, False, False, False)])
        grupos = self.consultar(
            "SELECT r.rolname FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.roleid "
            "JOIN pg_roles u ON u.oid = m.member WHERE u.rolname = :login", login=LOGIN_APP)
        self.assertEqual([item[0] for item in grupos], ["aquagraph_app"])
        membros_do_admin = self.consultar("SELECT pg_has_role(:login, :admin, 'MEMBER')",
                                          login=LOGIN_APP, admin=self.runtime["admin_user"])
        self.assertFalse(membros_do_admin[0][0])


# --------------------------------------------------------------------------------------------------
# Migrações reais (implement/migrations) num schema temporário do aquagraph_test


class MigracoesTests(CasoPostgres):
    """`CasoPostgres` aplica `upgrade head` do zero no `setUpClass` (schema `t_migracoestests_<uuid8>`)."""

    def conectar(self):
        return self.novo_engine().connect()

    @rastreia("RNF-009", "TOP-05")
    def test_migracoes_upgrade_do_zero_cria_schema_e_versao_no_proprio_schema(self):
        cabecas = set(ScriptDirectory.from_config(config_alembic(self.banco, self.schema)).get_heads())
        with self.conectar() as conexao:
            dono = conexao.execute(sa.text(
                "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = :s"), {"s": self.schema}).scalar()
            versao = conexao.execute(sa.text(
                "SELECT to_regclass(format('%I.alembic_version', CAST(:s AS text)))::text"), {"s": self.schema}).scalar()
            dono_versao = conexao.execute(sa.text(
                "SELECT tableowner FROM pg_tables WHERE schemaname = :s AND tablename = 'alembic_version'"),
                {"s": self.schema}).scalar()
            no_public = conexao.execute(sa.text("SELECT to_regclass('public.alembic_version')")).scalar()
            gravadas = set(conexao.execute(sa.text(
                f'SELECT version_num FROM "{self.schema}".alembic_version')).scalars())
            caminho = conexao.execute(sa.text("SELECT current_setting('search_path')")).scalar_one()
        self.assertEqual(dono, self.runtime["user"])               # migrações como o dono, sem superusuário
        self.assertIsNotNone(versao)
        self.assertEqual(dono_versao, self.runtime["user"])
        self.assertIsNone(no_public)
        self.assertEqual(gravadas, cabecas)                       # desde a REV-M1: {'0001a'}
        self.assertEqual(caminho, self.schema)

    @rastreia("RNF-009", "TOP-05")
    def test_migracoes_reaplicar_head_sem_efeito_no_catalogo(self):
        with self.conectar() as conexao:
            antes = retrato_do_schema(conexao, self.schema)
        migrar(self.banco, self.schema)
        with self.conectar() as conexao:
            depois = retrato_do_schema(conexao, self.schema)
        self.assertEqual(depois, antes)

    @rastreia("RNF-009", "TOP-05")
    def test_migracoes_tabelas_py_igual_ao_banco(self):
        with self.conectar() as conexao:
            self.assertEqual(divergencias_do_esquema(tabelas.metadata, conexao, self.schema), [])
        for tabela in tabelas.metadata.sorted_tables:          # o schema vem do search_path (cap. 2 §2.6.1)
            self.assertIsNone(tabela.schema, tabela.name)


# --------------------------------------------------------------------------------------------------
# Revisão sintética: ciclo completo e comparação que acusa divergências


class AmostraMigracaoTests(CasoPostgres):
    """Cópias do `env.py`/`script.py.mako` reais com uma revisão sintética, num schema próprio por teste."""

    criar_schema = False

    def setUp(self):
        super().setUp()
        self.pasta = Path(tempfile.mkdtemp(prefix="aquagraph-amostra-alembic-"))
        self.addCleanup(shutil.rmtree, self.pasta, True)
        self.scripts = criar_amostra(self.pasta)
        self.schema_amostra = schema_temporario("amostra")
        self.addCleanup(remover_schema, self.banco, self.schema_amostra)

    def migrar_amostra(self, alvo="head"):
        migrar(self.banco, self.schema_amostra, alvo=alvo, script_location=self.scripts)

    def conectar(self):
        return self.novo_engine(schema=self.schema_amostra).connect()

    def test_migracoes_amostra_aplica_do_zero_e_reaplica_sem_efeito(self):
        self.migrar_amostra()
        with self.conectar() as conexao:
            antes = retrato_do_schema(conexao, self.schema_amostra)
            conexao.execute(sa.text("INSERT INTO amostra (id, nome) VALUES (1, 'sintético')"))
            conexao.commit()
        self.assertEqual(antes["versoes"], ["0001"])
        self.assertIn("amostra", [relacao[1] for relacao in antes["relacoes"]])
        self.migrar_amostra()                                    # reaplicar: nenhum efeito
        with self.conectar() as conexao:
            depois = retrato_do_schema(conexao, self.schema_amostra)
            linhas = conexao.execute(sa.text("SELECT id, nome FROM amostra")).all()
        self.assertEqual(depois, antes)
        self.assertEqual([tuple(linha) for linha in linhas], [(1, "sintético")])

    def test_migracoes_comparacao_detecta_divergencia_entre_espelho_e_banco(self):
        self.migrar_amostra()
        with self.conectar() as conexao:
            self.assertEqual(divergencias_do_esquema(metadata_da_amostra(), conexao, self.schema_amostra), [])
            casos = {
                "coluna ausente do espelho": metadata_da_amostra(codigo=None),
                "tipo": metadata_da_amostra(valor=sa.Column("valor", sa.Float)),
                "tamanho": metadata_da_amostra(codigo=sa.Column("codigo", sa.String(20))),
                "nulabilidade": metadata_da_amostra(valor=sa.Column("valor", sa.Double, nullable=False)),
                "chave primária": metadata_da_amostra(id=sa.Column("id", sa.Integer, primary_key=False)),
                "tabela a mais": sa.MetaData(),
            }
            for nome, metadata in casos.items():
                with self.subTest(caso=nome):
                    self.assertNotEqual(divergencias_do_esquema(metadata, conexao, self.schema_amostra), [])
            extra = metadata_da_amostra()
            sa.Table("outra", extra, sa.Column("id", sa.Integer, primary_key=True))
            self.assertEqual(divergencias_do_esquema(extra, conexao, self.schema_amostra),
                             ["tabela outra: em tabelas.py, ausente do banco"])

    def test_migracoes_amostra_downgrade_base_remove_tabela_e_upgrade_recria(self):
        self.migrar_amostra()
        command.downgrade(config_alembic(self.banco, self.schema_amostra, script_location=self.scripts), "base")
        with self.conectar() as conexao:
            self.assertEqual(retrato_do_schema(conexao, self.schema_amostra)["versoes"], [])
            self.assertIsNone(conexao.execute(sa.text("SELECT to_regclass('amostra')")).scalar())
        self.migrar_amostra()
        with self.conectar() as conexao:
            self.assertEqual(retrato_do_schema(conexao, self.schema_amostra)["versoes"], ["0001"])


# --------------------------------------------------------------------------------------------------
# Sem banco: modo offline, recusa de schema, modelo de revisão e regras do db_bootstrap.py


class MigracoesSemBancoTests(unittest.TestCase):
    """Regras que não precisam do servidor (rodam sempre)."""

    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp(prefix="aquagraph-alembic-sem-banco-"))
        self.addCleanup(shutil.rmtree, self.pasta, True)
        self.banco = ConfiguracaoBanco(host="127.0.0.1", porta=55432, nome=BANCO_TESTE, usuario="aquagraph_dev",
                                       schema="aquagraph", papel="aquagraph_worker", timeout_conexao_s=3,
                                       pool_tamanho=2, pool_extra=2, sem_pool=True, pgpassfile=None)

    def sql_offline(self, schema, script_location=None) -> str:
        configuracao = config_alembic(self.banco, schema, script_location=script_location)
        configuracao.output_buffer = io.StringIO()
        command.upgrade(configuracao, "head", sql=True)
        return configuracao.output_buffer.getvalue()

    def test_migracoes_offline_cria_schema_antes_da_tabela_de_versao(self):
        saida = self.sql_offline("t_offline_0123abcd", script_location=criar_amostra(self.pasta))
        posicao_schema = saida.index('CREATE SCHEMA IF NOT EXISTS "t_offline_0123abcd"')
        posicao_versao = saida.index("CREATE TABLE t_offline_0123abcd.alembic_version")
        posicao_tabela = saida.index("CREATE TABLE amostra")
        self.assertLess(posicao_schema, posicao_versao)
        self.assertLess(saida.index('SET search_path TO "t_offline_0123abcd"'), posicao_tabela)
        self.assertIn("INSERT INTO t_offline_0123abcd.alembic_version (version_num) VALUES ('0001')", saida)
        self.assertNotIn("SET ROLE", saida)                      # migrações como o dono, sem papel

    def test_migracoes_offline_reais_usam_o_schema_configurado(self):
        saida = self.sql_offline("aquagraph")
        self.assertIn('CREATE SCHEMA IF NOT EXISTS "aquagraph"', saida)

    def test_migracoes_schema_invalido_recusado(self):
        for schema in ("Aqua-Graph", "aquagraph;drop", "1abc", "a" * 64):
            with self.subTest(schema=schema), self.assertRaisesRegex(ValueError, "schema inválido"):
                self.sql_offline(schema)

    def test_migracoes_alembic_ini_aponta_migrations_sem_url_nem_senha(self):
        configuracao = config_alembic(self.banco, "aquagraph")
        self.assertEqual(Path(configuracao.get_main_option("script_location")).resolve(), MIGRACOES.resolve())
        self.assertIsNone(configuracao.get_main_option("sqlalchemy.url"))
        self.assertEqual(configuracao.get_main_option("prepend_sys_path"), ".")
        self.assertEqual(ScriptDirectory.from_config(configuracao).dir, str(MIGRACOES))

    def test_migracoes_modelo_de_revisao_gera_arquivo_importavel(self):
        scripts = criar_amostra(self.pasta)
        configuracao = config_alembic(self.banco, "aquagraph", script_location=scripts)
        with contextlib.redirect_stdout(io.StringIO()):
            command.revision(configuracao, message="exemplo de revisao", rev_id="0002")
        gerados = sorted((scripts / "versions").glob("0002_*.py"))
        self.assertEqual([arquivo.name for arquivo in gerados], ["0002_exemplo_de_revisao.py"])
        texto = gerados[0].read_text(encoding="utf-8")
        self.assertIn("down_revision: Union[str, Sequence[str], None] = '0001'", texto)
        self.assertIn("op.execute", texto)                      # regra escrita no modelo
        compile(texto, gerados[0].name, "exec")
        self.assertEqual(ScriptDirectory.from_config(configuracao).get_heads(), ["0002"])


class EnvPadroesSemBancoTests(unittest.TestCase):
    """REV-M1: no `env.py`, o dono padrão (`aquagraph_dev`) não encobre o `AQUAGRAPH_DB_USUARIO` do `.env`."""

    def banco_efetivo(self, linhas_env, **variaveis):
        """`upgrade --sql` das migrações reais (sem conectar) com outro `.env`; devolve a configuração usada."""
        with tempfile.TemporaryDirectory(prefix="aquagraph-rev-m1-env-") as pasta:
            arquivo_env = Path(pasta) / ".env"
            if linhas_env is not None:
                arquivo_env.write_text("\n".join(linhas_env) + "\n", encoding="utf-8")
            configuracao = config_alembic(None, "t_padroes_0123abcd")
            configuracao.attributes["arquivo_env"] = arquivo_env
            configuracao.output_buffer = io.StringIO()
            limpo = {nome: valor for nome, valor in os.environ.items() if not nome.startswith("AQUAGRAPH_")}
            with mock.patch.dict(os.environ, {**limpo, **variaveis}, clear=True):
                command.upgrade(configuracao, "head", sql=True)
        return configuracao.attributes["banco_efetivo"]

    def test_migracoes_env_usuario_do_env_prevalece_sobre_o_dono_padrao(self):
        banco = self.banco_efetivo(["AQUAGRAPH_DB_USUARIO=usuario_do_env", "AQUAGRAPH_DB_PAPEL=papel_do_env"])
        self.assertEqual(banco.usuario, "usuario_do_env")
        self.assertIsNone(banco.papel)                          # migrações sem SET ROLE, como antes

    def test_migracoes_env_ambiente_prevalece_e_padrao_so_sem_definicao(self):
        banco = self.banco_efetivo(["AQUAGRAPH_DB_USUARIO=usuario_do_env"], AQUAGRAPH_DB_USUARIO="usuario_do_ambiente")
        self.assertEqual(banco.usuario, "usuario_do_ambiente")
        for linhas in (None, ["AQUAGRAPH_DB_USUARIO="]):
            with self.subTest(linhas=linhas):
                self.assertEqual(self.banco_efetivo(linhas).usuario, "aquagraph_dev")


class DbBootstrapSemBancoTests(unittest.TestCase):
    """`tools/db_bootstrap.py`: contagem dos objetos criados e recusas antes de conectar."""

    @classmethod
    def setUpClass(cls):
        cls.ferramenta = carregar_ferramenta("db_bootstrap")

    def test_db_bootstrap_objetos_criados_so_os_ausentes_antes(self):
        antes = {("papel", "aquagraph_app")}
        depois = {("papel", "aquagraph_app"), ("papel", "aquagraph_worker"), ("banco", "aquagraph_test")}
        self.assertEqual(self.ferramenta.objetos_criados(antes, depois),
                         ["banco:aquagraph_test", "papel:aquagraph_worker"])
        self.assertEqual(self.ferramenta.objetos_criados(depois, depois), [])
        self.assertEqual(len(self.ferramenta.esperados("aquagraph_test")), 7)

    def test_db_bootstrap_sem_runtime_ou_com_usuario_diferente_recusado(self):
        with tempfile.TemporaryDirectory() as pasta:
            pasta = Path(pasta)
            with self.assertRaises(FileNotFoundError):
                self.ferramenta.ler_runtime(pasta)
            (pasta / "runtime.json").write_text(
                '{"host": "127.0.0.1", "port": 55432, "user": "outro", "admin_user": "adm", "passfile": "x"}',
                encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "aquagraph_dev"):
                self.ferramenta.ler_runtime(pasta)
            with self.assertRaisesRegex(ValueError, "nome de banco inválido"):
                self.ferramenta.executar(pasta, "Banco-Ruim")

    def test_db_bootstrap_papeis_sql_idempotente_e_sem_senha(self):
        texto = self.ferramenta.PAPEIS_SQL.read_text(encoding="utf-8")
        comandos = [linha.strip() for linha in texto.splitlines()
                    if linha.strip().upper().startswith(("CREATE ", "GRANT ", "EXECUTE "))]
        self.assertTrue(comandos)
        self.assertTrue(all(linha.upper().startswith("EXECUTE FORMAT(") for linha in comandos), comandos)
        codigo = [linha for linha in texto.splitlines() if not linha.lstrip().startswith("--")]
        codigo = " ".join(codigo)
        self.assertEqual(codigo.count("IF NOT EXISTS"), 3)       # criar papel, dono ausente, membership
        self.assertNotIn("PASSWORD", texto.upper())
        self.assertNotIn("LOGIN NOSUPERUSER", texto.replace("NOLOGIN", ""))
        self.assertIn("WITH SET TRUE", texto)


if __name__ == "__main__":
    unittest.main()
