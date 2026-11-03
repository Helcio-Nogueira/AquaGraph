"""TNET3-07 (cap. 2 §2.6.2, §2.6.4 e §2.6.5; DEC-041, itens 4 e 7; DEC-030, item 5): esquema do replay no PostgreSQL.

A revisão `migrations/versions/0001_replay_temporal.py` (com a `0001a_replay_ativo_pendente.py` da REV-M1)
é aplicada pelo `CasoPostgres` (`alembic upgrade head`) num schema temporário do `aquagraph_test`. O `setUpClass` carrega uma preparação **sintética de
teste** com as 3 primeiras amostras de `data/prepared/net3/reference-v1` (os 97 nós e as 119 ligações
da Net3, valores simulados reais do artefato) e uma reprodução com o cursor em 0 e liberações das
amostras 0 e 1 — a liberação 1, além do cursor, é um estado inconsistente plantado de propósito para
exercitar a defesa redundante das views; a amostra 2 nunca é liberada. As escritas usam os papéis do
bootstrap (`SET ROLE aquagraph_prep` nas `hydraulic_*`, `SET ROLE aquagraph_worker` no replay), o que
também valida os GRANTs de escrita.

Prova (cap. 2 §2.6.1, item 5, terceira camada; RNF-014):
- o papel de aplicação — por `SET ROLE aquagraph_app` e pelo login `aquagraph_app_login`, a fronteira
  real do Web App — não lê nenhuma das 7 tabelas-base (`permission denied`, SQLSTATE 42501) e lê as
  5 views; os grants de cada papel seguem a tabela do cap. 2 §2.6.4;
- as views (`security_barrier`) não devolvem amostra além do cursor, nem a uma função "vazante" do
  usuário com custo mínimo (o ataque do `exp05`);
- `id_canonico(tipo, nativo)` coincide com a regra da DEC-030 nos 216 elementos da Net3 (97 nós + 119
  ligações; 72 IDs nativos colidem entre nó e ligação e ficam distintos pelo prefixo). A referência é
  `src/domain/ids.py` (`id_no`/`id_ligacao`) quando o módulo existir (TCV-02.a, M3); até lá, a tabela de
  prefixos da DEC-030 (cap. 3 §3.4.2), declarada abaixo;
- os gatilhos append-only rejeitam UPDATE, DELETE e TRUNCATE; `replay_runs` aceita os 6 estados da v2
  (com `encerrada`) e uma única execução ativa;
- `v_replay_ativo` (0001a, REV-M1) devolve a execução ativa, inclusive a `pendente` sem `started_at`, e,
  sem ativa, a mais recente por `COALESCE(started_at, created_at)`, com desempate determinístico.

TNET3-10 (cap. 2 §2.5.1, §2.5.3 e §2.6.1, item 5; DEC-041, item 7; RNF-014): a leitura restrita ao cursor.
- `ReplayLeituraPostgres` (`ReplayReadRepository` sobre as 5 views) e `ReplayService.estado_ativo`, pelo login do
  Web App, sobre os mesmos dados plantados: a liberação 1, além do cursor, não aparece nem pelo repositório nem
  pelo serviço (`ReplayEsquemaTests`);
- o mesmo mixin `ContratoReplayLeitura` da memória (`test_replay_service.py`) contra o PostgreSQL
  (`ReplayLeituraPostgresTests`): o worker (`ReplayPostgres`, papel `aquagraph_worker`) escreve, e a porta lê pelo
  login `aquagraph_app_login`, que não tem nenhum privilégio nas tabelas-base.

Nada é criado no `aquagraph_dev`; o schema temporário é removido com `DROP SCHEMA … CASCADE`.
"""

import csv
import dataclasses
from datetime import datetime
import hashlib
import importlib.util
import json
from types import SimpleNamespace
import unittest

import sqlalchemy as sa

from apoio import IMPLEMENT, CasoPostgres, aguardar_conexoes, banco_pg, contar_conexoes, rastreia, remover_schema
from src.persistence.postgres import tabelas
from src.persistence.postgres.engine import criar_engine
from src.persistence.postgres.replay import PreparacoesPostgres, ReplayLeituraPostgres, ReplayPostgres
from src.services.replay_service import ReplayService
from test_replay_service import ContratoReplayLeitura, preparacao_de_teste


PREPARACAO_NET3 = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"
LOGIN_APP = "aquagraph_app_login"
PAPEIS = ("aquagraph_app", "aquagraph_worker", "aquagraph_prep")
TABELAS_BASE = (
    "hydraulic_preparations", "hydraulic_samples", "hydraulic_node_results", "hydraulic_link_results",
    "replay_runs", "replay_releases", "replay_transitions",
)
TABELAS_APPEND_ONLY = TABELAS_BASE[:4] + ("replay_transitions",)
TABELAS_DE_OUTRAS_REVISOES = (    # 0002_tarefas_artefatos (TOP-01): conferidas no test_pg_task_queue e no test_pg_migracoes
    "analytical_tasks", "analytical_task_events", "analysis_artifacts", "process_heartbeats",
)
VIEWS = (
    "v_replay_estado", "v_replay_ativo", "v_amostras_liberadas", "v_resultados_nos_liberados",
    "v_resultados_ligacoes_liberados",
)
VIEWS_DE_OUTRAS_REVISOES = ("v_status_sistema",)   # 0002a (TOP-15): conferida no test_observabilidade
PRIVILEGIOS = ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE", "REFERENCES", "TRIGGER")
SEM_PRIVILEGIO = "42501"          # insufficient_privilege
COLUNA_NEUTRA = {                 # coluna do UPDATE "sem mudança" que o gatilho append-only deve barrar
    "hydraulic_preparations": "scenario_id", "hydraulic_samples": "elapsed_s",
    "hydraulic_node_results": "pressao_mca", "hydraulic_link_results": "vazao_ls", "replay_transitions": "motivo",
}

# DEC-030 (cap. 3 §3.4.2): prefixo por tipo WNTR. Referência até existir `src/domain/ids.py` (TCV-02.a).
PREFIXOS_DEC030 = {"Junction": "N-", "Tank": "TQ-", "Reservoir": "RSV-", "Pipe": "T-", "Pump": "B-", "Valve": "V-"}
TIPOS_NO = ("Junction", "Tank", "Reservoir")

AMOSTRAS_CARREGADAS = 3           # índices 0, 1 e 2 de reference-v1
CURSOR = 0
LIBERADAS = (0, 1)                # 1 está além do cursor: estado plantado para a defesa redundante
PREPARACAO_ID = "net3-preparation-tnet3-07-teste"
REPLAY_ID = "replay-tnet3-07-teste"


def ler_csv(nome: str) -> list[dict]:
    with open(PREPARACAO_NET3 / nome, encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo))


def elementos_net3() -> list[tuple[str, str]]:
    """(tipo WNTR, ID nativo) dos 216 elementos: nós e ligações da amostra 0 de `reference-v1`."""
    nos = [(linha["no_tipo"], linha["no_id"]) for linha in ler_csv("nodes.csv") if linha["indice_amostra"] == "0"]
    ligacoes = [(linha["ligacao_tipo"], linha["ligacao_id"]) for linha in ler_csv("links.csv")
                if linha["indice_amostra"] == "0"]
    return nos + ligacoes


def referencia_id_canonico():
    """Função (tipo, nativo) → ID canônico: `src/domain/ids.py` se existir (TCV-02.a), senão a DEC-030."""
    if importlib.util.find_spec("src.domain.ids") is not None:
        from src.domain import ids

        def pelo_modulo(tipo, nativo):
            return ids.id_no(tipo, nativo) if tipo in TIPOS_NO else ids.id_ligacao(tipo, nativo)

        return pelo_modulo, "src/domain/ids.py"
    return (lambda tipo, nativo: PREFIXOS_DEC030[tipo] + nativo), "tabela de prefixos da DEC-030"


def carregar_dados(banco) -> None:
    """Preparação sintética de teste (3 amostras de reference-v1) e uma reprodução com o cursor em 0."""
    manifesto = json.loads((PREPARACAO_NET3 / "manifest.json").read_text(encoding="utf-8"))
    amostras = [linha for linha in ler_csv("samples.csv") if int(linha["indice_amostra"]) < AMOSTRAS_CARREGADAS]
    nos = [linha for linha in ler_csv("nodes.csv") if int(linha["indice_amostra"]) < AMOSTRAS_CARREGADAS]
    ligacoes = [linha for linha in ler_csv("links.csv") if int(linha["indice_amostra"]) < AMOSTRAS_CARREGADAS]

    preparo = criar_engine(dataclasses.replace(banco, papel="aquagraph_prep"))
    try:
        with preparo.begin() as conexao:
            conexao.execute(sa.insert(tabelas.hydraulic_preparations).values(
                id=PREPARACAO_ID, scenario_id="net3-reference-v1-teste-tnet3-07",
                network_sha256=manifesto["network_sha256"],
                manifest_sha256=hashlib.sha256(b"teste TNET3-07: preparacao sintetica").hexdigest(),
                simulated_start=datetime.fromisoformat(manifesto["simulated_start"]), sample_step_s=3600,
                sample_count=AMOSTRAS_CARREGADAS, source="simulado", contract_version=1,
                manifest={"teste": "TNET3-07", "origem": "reference-v1, amostras 0-2"}))
            conexao.execute(sa.insert(tabelas.hydraulic_samples), [
                {"preparation_id": PREPARACAO_ID, "sample_index": int(linha["indice_amostra"]),
                 "elapsed_s": int(linha["instante_relativo_s"]),
                 "simulated_at": datetime.fromisoformat(linha["data_hora_simulada"])} for linha in amostras])
            conexao.execute(sa.insert(tabelas.hydraulic_node_results), [
                {"preparation_id": PREPARACAO_ID, "sample_index": int(linha["indice_amostra"]),
                 "node_id": linha["no_id"], "node_type": linha["no_tipo"], "pressao_mca": float(linha["pressao_mca"]),
                 "carga_hidraulica_m": float(linha["carga_hidraulica_m"]), "demanda_ls": float(linha["demanda_ls"]),
                 "qualidade_trace_pct": float(linha["qualidade_trace_pct"])} for linha in nos])
            conexao.execute(sa.insert(tabelas.hydraulic_link_results), [
                {"preparation_id": PREPARACAO_ID, "sample_index": int(linha["indice_amostra"]),
                 "link_id": linha["ligacao_id"], "link_type": linha["ligacao_tipo"],
                 "no_montante_id": linha["no_montante_id"], "no_jusante_id": linha["no_jusante_id"],
                 "vazao_ls": float(linha["vazao_ls"]),
                 "velocidade_ms": float(linha["velocidade_ms"]) if linha["velocidade_ms"] else None,
                 "perda_carga_m": float(linha["perda_carga_m"]), "estado_codigo": int(linha["estado_codigo"])}
                for linha in ligacoes])
    finally:
        preparo.dispose()

    trabalhador = criar_engine(dataclasses.replace(banco, papel="aquagraph_worker"))
    try:
        with trabalhador.begin() as conexao:
            conexao.execute(sa.insert(tabelas.replay_runs).values(
                id=REPLAY_ID, preparation_id=PREPARACAO_ID, state="executando", cursor=CURSOR, revision=1,
                started_at=sa.func.clock_timestamp(), last_real_at=sa.func.clock_timestamp()))
            conexao.execute(sa.insert(tabelas.replay_releases).values([
                {"replay_id": REPLAY_ID, "sample_index": indice, "preparation_id": PREPARACAO_ID,
                 "available_at": sa.func.clock_timestamp()} for indice in LIBERADAS]))
            conexao.execute(sa.insert(tabelas.replay_transitions).values(
                replay_id=REPLAY_ID, revision=1, de="pendente", para="executando",
                em=sa.func.clock_timestamp(), motivo="teste TNET3-07"))
    finally:
        trabalhador.dispose()


class ReplayEsquemaTests(CasoPostgres):
    """Revisão 0001 aplicada do zero (`CasoPostgres`) e dados de teste carregados pelos papéis do bootstrap."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            carregar_dados(cls.banco)
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise
        cls.elementos = elementos_net3()

    # ---------------------------------------------------------------------------------------------
    # auxiliares

    def conectar(self, papel=None):
        return self.novo_engine(papel=papel).connect()

    def engine_login_app(self):
        """Engine do Web App: login `aquagraph_app_login`, sem `SET ROLE`, no schema temporário."""
        engine = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(engine)
        return engine

    def falha_com(self, conexao, comando, parametros=None):
        """Executa `comando` num savepoint que é desfeito e devolve a exceção do driver (ou None)."""
        ponto = conexao.begin_nested()
        try:
            conexao.execute(sa.text(comando), parametros or {})
        except sa.exc.DBAPIError as erro:
            ponto.rollback()
            return erro.orig
        ponto.rollback()
        return None

    def conferir_acesso_do_app(self, conexao):
        for tabela in TABELAS_BASE:
            with self.subTest(tabela=tabela):
                erro = self.falha_com(conexao, f'SELECT 1 FROM "{tabela}" LIMIT 1')
                self.assertIsNotNone(erro, f"o papel de aplicação leu a tabela-base {tabela}")
                self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO, str(erro))
                self.assertIn("permission denied", str(erro))
        for view in VIEWS:
            with self.subTest(view=view):
                self.assertGreater(conexao.execute(sa.text(f'SELECT count(*) FROM "{view}"')).scalar_one(), 0)

    # ---------------------------------------------------------------------------------------------
    # objetos criados pela 0001

    def test_replay_esquema_sete_tabelas_cinco_views_security_barrier_e_funcao_imutavel(self):
        with self.conectar() as conexao:
            relacoes = dict(conexao.execute(sa.text(
                "SELECT c.relname, c.relkind FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = current_schema() AND c.relkind IN ('r', 'v') "
                "AND c.relname <> 'alembic_version'")).all())
            opcoes = dict(conexao.execute(sa.text(
                "SELECT c.relname, coalesce(c.reloptions, CAST(ARRAY[] AS text[])) FROM pg_class c "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = current_schema() AND c.relkind = 'v'")).all())
            funcao = conexao.execute(sa.text(
                "SELECT p.provolatile, p.proisstrict, p.proparallel FROM pg_proc p "
                "JOIN pg_namespace n ON n.oid = p.pronamespace "
                "WHERE n.nspname = current_schema() AND p.proname = 'id_canonico'")).all()
        self.assertEqual({nome for nome, tipo in relacoes.items() if tipo == "r"} - set(TABELAS_DE_OUTRAS_REVISOES),
                         set(TABELAS_BASE))
        self.assertEqual({nome for nome, tipo in relacoes.items() if tipo == "v"} - set(VIEWS_DE_OUTRAS_REVISOES),
                         set(VIEWS))
        for view in VIEWS:
            with self.subTest(view=view):
                self.assertIn("security_barrier=true", opcoes[view])
        self.assertEqual([tuple(linha) for linha in funcao], [("i", True, "s")])   # IMMUTABLE STRICT PARALLEL SAFE

    # ---------------------------------------------------------------------------------------------
    # privilégios (cap. 2 §2.6.4)

    @rastreia("RNF-014", "TNET3-07")
    def test_replay_app_por_set_role_nao_le_tabelas_base_e_le_as_views(self):
        with self.conectar(papel="aquagraph_app") as conexao:
            self.assertEqual(conexao.execute(sa.text("SELECT current_user")).scalar_one(), "aquagraph_app")
            self.conferir_acesso_do_app(conexao)
            conexao.rollback()

    @rastreia("RNF-014", "TNET3-07")
    def test_replay_login_do_app_nao_le_tabelas_base_e_le_as_views(self):
        banco_login = banco_pg(usuario=LOGIN_APP)
        iniciais = contar_conexoes(banco_login)
        engine = self.engine_login_app()
        with engine.connect() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT session_user, current_user, current_setting('role'), current_schema()")).one()
            self.assertEqual(tuple(linha), (LOGIN_APP, LOGIN_APP, "none", self.schema))
            self.conferir_acesso_do_app(conexao)
            conexao.rollback()
        engine.dispose()
        self.assertEqual(aguardar_conexoes(banco_login, iniciais), iniciais)

    def test_replay_grants_por_papel_seguem_a_tabela_da_arquitetura(self):
        hidraulicas = TABELAS_BASE[:4]
        esperado = {papel: {objeto: set() for objeto in TABELAS_BASE + VIEWS} for papel in PAPEIS}
        for papel in PAPEIS:
            for view in VIEWS:
                esperado[papel][view] = {"SELECT"}
        for tabela in hidraulicas:
            esperado["aquagraph_worker"][tabela] = {"SELECT"}
            esperado["aquagraph_prep"][tabela] = {"SELECT", "INSERT"}
        esperado["aquagraph_worker"]["replay_runs"] = {"SELECT", "INSERT", "UPDATE"}
        esperado["aquagraph_worker"]["replay_releases"] = {"SELECT", "INSERT"}          # + UPDATE de 2 colunas
        esperado["aquagraph_worker"]["replay_transitions"] = {"SELECT", "INSERT"}

        with self.conectar() as conexao:
            linhas = conexao.execute(sa.text(
                "SELECT p.papel, o.objeto, v.privilegio, has_table_privilege(p.papel, o.objeto, v.privilegio) "
                "FROM unnest(CAST(:papeis AS text[])) AS p(papel), unnest(CAST(:objetos AS text[])) AS o(objeto), "
                "unnest(CAST(:privilegios AS text[])) AS v(privilegio)"),
                {"papeis": list(PAPEIS), "objetos": list(TABELAS_BASE + VIEWS), "privilegios": list(PRIVILEGIOS)}).all()
            colunas_update = set(conexao.execute(sa.text(
                "SELECT a.attname FROM pg_attribute a WHERE a.attrelid = CAST('replay_releases' AS regclass) "
                "AND a.attnum > 0 AND NOT a.attisdropped "
                "AND has_column_privilege('aquagraph_worker', a.attrelid, a.attnum, 'UPDATE')")).scalars())
            app_em_coluna = conexao.execute(sa.text(
                "SELECT o.objeto, v.privilegio FROM unnest(CAST(:objetos AS text[])) AS o(objeto), "
                "unnest(CAST(ARRAY['SELECT', 'INSERT', 'UPDATE', 'REFERENCES'] AS text[])) AS v(privilegio) "
                "WHERE has_any_column_privilege('aquagraph_app', o.objeto, v.privilegio)"),
                {"objetos": list(TABELAS_BASE)}).all()
            esquema = conexao.execute(sa.text(
                "SELECT p.papel, has_schema_privilege(p.papel, current_schema(), 'USAGE'), "
                "has_schema_privilege(p.papel, current_schema(), 'CREATE'), "
                "has_function_privilege(p.papel, 'id_canonico(text, text)', 'EXECUTE') "
                "FROM unnest(CAST(:papeis AS text[])) AS p(papel) ORDER BY 1"), {"papeis": list(PAPEIS)}).all()

        obtido = {papel: {objeto: set() for objeto in TABELAS_BASE + VIEWS} for papel in PAPEIS}
        for papel, objeto, privilegio, tem in linhas:
            if tem:
                obtido[papel][objeto].add(privilegio)
        self.assertEqual(obtido, esperado)
        self.assertEqual(colunas_update, {"ingested_at", "analyzed_at"})
        self.assertEqual(app_em_coluna, [])                       # nem por coluna o app chega às tabelas-base
        self.assertEqual([tuple(linha) for linha in esquema],
                         [(papel, True, False, True) for papel in sorted(PAPEIS)])

    def test_replay_worker_atualiza_so_as_colunas_de_processamento_das_liberacoes(self):
        with self.conectar(papel="aquagraph_worker") as conexao:
            resultado = conexao.execute(sa.text(
                "UPDATE replay_releases SET ingested_at = clock_timestamp(), analyzed_at = clock_timestamp() "
                "WHERE replay_id = :r AND sample_index = 0"), {"r": REPLAY_ID})
            self.assertEqual(resultado.rowcount, 1)
            erro = self.falha_com(conexao, "UPDATE replay_releases SET available_at = clock_timestamp() "
                                           "WHERE replay_id = :r", {"r": REPLAY_ID})
            self.assertIsNotNone(erro)
            self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)
            erro = self.falha_com(conexao, "DELETE FROM replay_releases WHERE replay_id = :r", {"r": REPLAY_ID})
            self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)
            conexao.rollback()

    # ---------------------------------------------------------------------------------------------
    # não-futuro pelas views (DEC-041, item 7; RNF-014)

    @rastreia("RNF-014", "TNET3-07")
    def test_replay_views_nao_devolvem_amostra_alem_do_cursor(self):
        with self.engine_login_app().connect() as conexao:
            liberadas = conexao.execute(sa.text(
                "SELECT sample_index FROM v_amostras_liberadas WHERE replay_id = :r ORDER BY 1"),
                {"r": REPLAY_ID}).scalars().all()
            indices_nos = set(conexao.execute(sa.text(
                "SELECT DISTINCT sample_index FROM v_resultados_nos_liberados")).scalars())
            indices_ligacoes = set(conexao.execute(sa.text(
                "SELECT DISTINCT sample_index FROM v_resultados_ligacoes_liberados")).scalars())
            futuras = {
                view: conexao.execute(sa.text(f"SELECT count(*) FROM {view} WHERE sample_index > :c"),
                                      {"c": CURSOR}).scalar_one()
                for view in ("v_amostras_liberadas", "v_resultados_nos_liberados", "v_resultados_ligacoes_liberados")}
            estado = conexao.execute(sa.text(
                "SELECT replay_id, state, cursor, sample_count, instante_simulado_cursor, rede_versao "
                "FROM v_replay_ativo")).all()
            conexao.rollback()
        primeira = ler_csv("samples.csv")[0]
        self.assertEqual(liberadas, [CURSOR])                     # a liberação 1 (além do cursor) não aparece
        self.assertEqual(indices_nos, {CURSOR})
        self.assertEqual(indices_ligacoes, {CURSOR})
        self.assertEqual(futuras, {view: 0 for view in futuras})
        self.assertEqual(len(estado), 1)
        replay_id, situacao, cursor, total, instante, rede = estado[0]
        self.assertEqual((replay_id, situacao, cursor, total), (REPLAY_ID, "executando", CURSOR, AMOSTRAS_CARREGADAS))
        self.assertEqual(instante, datetime.fromisoformat(primeira["data_hora_simulada"]))
        self.assertEqual(len(rede), 64)

    @rastreia("RNF-014", "TNET3-07")
    def test_replay_views_funcao_vazante_do_usuario_nao_ve_linhas_futuras(self):
        """Ataque do `exp05`: função barata do usuário no WHERE; com `security_barrier`, só vê o liberado."""
        vistos = []
        with self.conectar(papel="aquagraph_app") as conexao:
            conexao.connection.dbapi_connection.add_notice_handler(
                lambda diagnostico: vistos.append(diagnostico.message_primary))
            conexao.execute(sa.text(
                "CREATE FUNCTION pg_temp.vaza(indice integer, origem text) RETURNS boolean "
                "LANGUAGE plpgsql COST 0.0000001 AS $$ BEGIN RAISE NOTICE 'vazou % %', origem, indice; "
                "RETURN true; END $$"))
            for view in ("v_amostras_liberadas", "v_resultados_nos_liberados", "v_resultados_ligacoes_liberados"):
                conexao.execute(sa.text(f"SELECT count(*) FROM {view} WHERE pg_temp.vaza(sample_index, '{view}')"))
            conexao.rollback()
        self.assertTrue(vistos, "a função do usuário não chegou a rodar")
        indices = {int(aviso.rsplit(" ", 1)[1]) for aviso in vistos}
        self.assertEqual(indices, {CURSOR}, f"a função do usuário viu índices além do cursor: {sorted(indices)}")
        self.assertEqual({aviso.split(" ")[1] for aviso in vistos},
                         {"v_amostras_liberadas", "v_resultados_nos_liberados", "v_resultados_ligacoes_liberados"})

    # ---------------------------------------------------------------------------------------------
    # ID canônico (DEC-030, item 5)

    def test_replay_id_canonico_coincide_com_a_referencia_nos_216_elementos(self):
        referencia, fonte = referencia_id_canonico()
        tipos = [tipo for tipo, _ in self.elementos]
        nativos = [nativo for _, nativo in self.elementos]
        with self.conectar(papel="aquagraph_app") as conexao:
            linhas = conexao.execute(sa.text(
                "SELECT e.tipo, e.nativo, id_canonico(e.tipo, e.nativo) "
                "FROM unnest(CAST(:tipos AS text[]), CAST(:nativos AS text[])) AS e(tipo, nativo)"),
                {"tipos": tipos, "nativos": nativos}).all()
            conexao.rollback()
        self.assertEqual(len(linhas), 216)
        self.assertEqual(sum(1 for tipo in tipos if tipo in TIPOS_NO), 97)
        divergentes = [(tipo, nativo, banco, referencia(tipo, nativo)) for tipo, nativo, banco in linhas
                       if banco != referencia(tipo, nativo)]
        self.assertEqual(divergentes, [], f"id_canonico diverge de {fonte}")
        self.assertEqual(len({linha[2] for linha in linhas}), 216)     # todos distintos
        self.assertEqual(len(set(nativos)), 216 - 72)                  # 72 colisões nó × ligação resolvidas

    def test_replay_id_canonico_tipo_desconhecido_ou_nulo_devolve_nulo(self):
        with self.conectar() as conexao:
            linha = conexao.execute(sa.text(
                "SELECT id_canonico('Tubo', '10'), id_canonico(NULL, '10'), id_canonico('Junction', NULL), "
                "id_canonico('Valve', 'V1'), id_canonico('Reservoir', 'Lake')")).one()
        self.assertEqual(tuple(linha), (None, None, None, "V-V1", "RSV-Lake"))

    def test_replay_views_de_resultados_expoem_id_canonico_e_nativo(self):
        referencia, fonte = referencia_id_canonico()
        with self.engine_login_app().connect() as conexao:
            nos = conexao.execute(sa.text(
                "SELECT node_type, no_id_nativo, no_id FROM v_resultados_nos_liberados")).all()
            ligacoes = conexao.execute(sa.text(
                "SELECT link_type, ligacao_id_nativo, ligacao_id, velocidade_ms FROM v_resultados_ligacoes_liberados"
            )).all()
            conexao.rollback()
        self.assertEqual(len(nos), 97)
        self.assertEqual(len(ligacoes), 119)
        esperados = {(tipo, nativo, referencia(tipo, nativo)) for tipo, nativo in self.elementos}
        self.assertEqual({tuple(linha) for linha in nos} | {tuple(linha[:3]) for linha in ligacoes}, esperados, fonte)
        self.assertEqual({linha[3] for linha in ligacoes if linha[0] == "Pump"}, {None})   # bomba sem velocidade

    # ---------------------------------------------------------------------------------------------
    # append-only (cap. 2 §2.6.5) e restrições do replay

    def test_replay_tabelas_append_only_rejeitam_update_delete_e_truncate(self):
        with self.conectar() as conexao:                          # o dono também é barrado pelos gatilhos
            gatilhos = set(conexao.execute(sa.text(
                "SELECT t.tgname FROM pg_trigger t JOIN pg_class c ON c.oid = t.tgrelid "
                "JOIN pg_namespace n ON n.oid = c.relnamespace "
                "WHERE n.nspname = current_schema() AND NOT t.tgisinternal "
                "AND NOT (c.relname = ANY(:outras))"), {"outras": list(TABELAS_DE_OUTRAS_REVISOES)}).scalars())
            self.assertEqual(gatilhos, {f"{tabela}_sem_{acao}" for tabela in TABELAS_APPEND_ONLY
                                        for acao in ("update_delete", "truncate")})
            comandos = []
            for tabela in TABELAS_APPEND_ONLY:
                coluna = COLUNA_NEUTRA[tabela]
                comandos += [(tabela, "UPDATE", f"UPDATE {tabela} SET {coluna} = {coluna}"),
                             (tabela, "DELETE", f"DELETE FROM {tabela}")]
            for tabela in ("hydraulic_node_results", "hydraulic_link_results", "replay_transitions"):
                comandos.append((tabela, "TRUNCATE", f"TRUNCATE {tabela}"))   # sem FK apontando para elas
            for tabela, operacao, comando in comandos:
                with self.subTest(tabela=tabela, operacao=operacao):
                    erro = self.falha_com(conexao, comando)
                    self.assertIsNotNone(erro)
                    self.assertIn(f"tabela {tabela} é append-only: {operacao} não permitido", str(erro))
            conexao.rollback()

    def test_replay_runs_aceita_estados_da_v2_e_uma_unica_execucao_ativa(self):
        def nova(identificador, estado):
            return ("INSERT INTO replay_runs (id, preparation_id, state) VALUES (:id, :p, :s)",
                    {"id": identificador, "p": PREPARACAO_ID, "s": estado})

        with self.conectar(papel="aquagraph_worker") as conexao:
            for estado in ("concluida", "encerrada", "falhou"):            # terminais convivem com a ativa
                comando, parametros = nova(f"terminal-{estado}", estado)
                conexao.execute(sa.text(comando), parametros)
            for estado in ("pendente", "executando", "pausada"):            # segunda ativa: índice único parcial
                with self.subTest(estado=estado):
                    self.assertEqual(self.falha_com(conexao, *nova(f"ativa-{estado}", estado)).sqlstate, "23505")
            self.assertEqual(self.falha_com(conexao, *nova("invalida", "cancelada")).sqlstate, "23514")
            conexao.execute(sa.text("UPDATE replay_runs SET state = 'encerrada' WHERE id = :id"), {"id": REPLAY_ID})
            self.assertIsNone(self.falha_com(conexao, *nova("nova-pendente", "pendente")))   # depois de encerrar
            conexao.rollback()

    def ativo_depois_de(self, conexao, comandos):
        for comando, parametros in comandos:
            conexao.execute(sa.text(comando), parametros)
        return tuple(conexao.execute(sa.text("SELECT replay_id, state FROM v_replay_ativo")).one())

    def test_replay_ativo_pendente_recente_vence_execucao_antiga_terminada(self):
        """REV-M1 (revisão 0001a): a `pendente` é a ativa (índice `replay_runs_um_ativo`) e tem `started_at`
        NULL; a view a devolve, e não uma execução antiga concluída com `started_at` preenchido."""
        inserir = ("INSERT INTO replay_runs (id, preparation_id, state, started_at) "
                   "VALUES (:id, :p, :s, now() - CAST(:atraso AS interval))")
        with self.conectar(papel="aquagraph_worker") as conexao:
            ativo = self.ativo_depois_de(conexao, [
                ("UPDATE replay_runs SET state = 'encerrada' WHERE id = :id", {"id": REPLAY_ID}),
                (inserir, {"id": "antiga", "p": PREPARACAO_ID, "s": "concluida", "atraso": "1 day"}),
                ("INSERT INTO replay_runs (id, preparation_id, state) VALUES ('nova', :p, 'pendente')",
                 {"p": PREPARACAO_ID}),
            ])
            conexao.rollback()
        self.assertEqual(ativo, ("nova", "pendente"))

    def test_replay_ativo_sem_execucao_ativa_devolve_a_mais_recente_com_desempate_deterministico(self):
        """REV-M1: sem ativa, a mais recente por `COALESCE(started_at, created_at)`; sem `started_at` e com o
        mesmo `created_at` (mesma transação), o desempate é pelo ID — o resultado não depende do plano."""
        with self.conectar(papel="aquagraph_worker") as conexao:
            mais_recente = self.ativo_depois_de(conexao, [
                ("UPDATE replay_runs SET state = 'concluida', started_at = now() - interval '2 days' "
                 "WHERE id = :id", {"id": REPLAY_ID}),
                ("INSERT INTO replay_runs (id, preparation_id, state, started_at) "
                 "VALUES ('antiga', :p, 'concluida', now() - interval '1 day')", {"p": PREPARACAO_ID}),
            ])
            empatadas = self.ativo_depois_de(conexao, [
                ("INSERT INTO replay_runs (id, preparation_id, state) VALUES ('falhou-a', :p, 'falhou'), "
                 "('falhou-b', :p, 'falhou')", {"p": PREPARACAO_ID}),
            ])
            conexao.rollback()
        self.assertEqual(mais_recente, ("antiga", "concluida"))
        self.assertEqual(empatadas, ("falhou-b", "falhou"))      # created_at = now() > started_at das outras

    # ---------------------------------------------------------------------------------------------
    # ReplayReadRepository e ReplayService.estado_ativo (TNET3-10) sobre os dados plantados

    @rastreia("RNF-014", "TNET3-10")
    def test_replay_leitura_repositorio_e_servico_nao_devolvem_alem_do_cursor(self):
        """A liberação 1 (além do cursor 0) foi plantada de propósito: nem o `ReplayLeituraPostgres` nem o
        `ReplayService.estado_ativo`, pelo login do Web App, a devolvem."""
        leitura = ReplayLeituraPostgres(self.engine_login_app())
        servico = ReplayService(SimpleNamespace(replay_leitura=leitura))
        primeira = ler_csv("samples.csv")[0]
        self.assertEqual([a.sample_index for a in leitura.amostras_liberadas(REPLAY_ID)], [CURSOR])
        self.assertEqual({r.sample_index for r in leitura.resultados_nos(REPLAY_ID)}, {CURSOR})
        self.assertEqual({r.sample_index for r in leitura.resultados_ligacoes(REPLAY_ID)}, {CURSOR})
        for indices in ([0, 1, 2], [1], [2]):
            with self.subTest(indices=indices):
                self.assertTrue(all(r.sample_index <= CURSOR for r in leitura.resultados_nos(REPLAY_ID, indices=indices)))
                self.assertTrue(all(r.sample_index <= CURSOR
                                    for r in leitura.resultados_ligacoes(REPLAY_ID, indices=indices)))
        self.assertEqual(leitura.resultados_nos(REPLAY_ID, indices=[1, 2]), [])
        self.assertEqual((len(leitura.resultados_nos(REPLAY_ID)), len(leitura.resultados_ligacoes(REPLAY_ID))),
                         (97, 119))
        for estado in (servico.estado_ativo(), leitura.estado(REPLAY_ID), leitura.ativo()):
            with self.subTest(estado=estado.replay_id):
                self.assertEqual((estado.replay_id, estado.state, estado.cursor, estado.sample_count),
                                 (REPLAY_ID, "executando", CURSOR, AMOSTRAS_CARREGADAS))
                self.assertEqual(estado.instante_simulado_cursor, datetime.fromisoformat(primeira["data_hora_simulada"]))
                self.assertIsNotNone(estado.last_real_at)

    def test_replay_leitura_login_do_app_nao_le_tabelas_base_mas_le_pela_porta(self):
        """O repositório de leitura funciona com o login do Web App, que não alcança as tabelas-base: a leitura
        passa só pelas views (terceira camada da defesa, cap. 2 §2.6.1, item 5)."""
        engine = self.engine_login_app()
        with engine.connect() as conexao:
            self.assertEqual(conexao.execute(sa.text("SELECT current_user")).scalar_one(), LOGIN_APP)
            erro = self.falha_com(conexao, "SELECT 1 FROM replay_releases LIMIT 1")
            self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)
            conexao.rollback()
        self.assertEqual(ReplayLeituraPostgres(engine).estado(REPLAY_ID).cursor, CURSOR)

    def test_replay_ligacao_bomba_com_velocidade_recusada(self):
        with self.conectar(papel="aquagraph_prep") as conexao:
            erro = self.falha_com(conexao, (
                "INSERT INTO hydraulic_link_results (preparation_id, sample_index, link_id, link_type, "
                "no_montante_id, no_jusante_id, vazao_ls, velocidade_ms, perda_carga_m, estado_codigo) "
                "VALUES (:p, 2, 'bomba-teste', 'Pump', '10', '15', 1.0, 0.0, -1.0, 1)"), {"p": PREPARACAO_ID})
            conexao.rollback()
        self.assertEqual(erro.sqlstate, "23514")                  # bomba sem velocidade: vazio, nunca zero


# --------------------------------------------------------------------------------------------------
# TNET3-10: o mixin da leitura restrita ao cursor contra o PostgreSQL


class ReplayLeituraPostgresTests(ContratoReplayLeitura, CasoPostgres):
    """`ContratoReplayLeitura` contra `ReplayLeituraPostgres`: o worker (`ReplayPostgres`, papel `aquagraph_worker`)
    escreve e a porta de leitura consulta as views pelo login `aquagraph_app_login` (a fronteira real do Web App).
    A preparação de teste (4 amostras de `reference-v1`) é importada uma vez, com o papel `aquagraph_prep`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            cls.preparacao = preparacao_de_teste()
            engine = criar_engine(dataclasses.replace(cls.banco, papel="aquagraph_prep"))
            try:
                PreparacoesPostgres(engine).importar(cls.preparacao)
            finally:
                engine.dispose()
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise

    def criar_repos(self):
        login_app = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(login_app)
        return SimpleNamespace(replay=ReplayPostgres(self.novo_engine(papel="aquagraph_worker")),
                               replay_leitura=ReplayLeituraPostgres(login_app))

    def test_pg_leitura_porta_usa_o_login_do_web_app(self):
        with self.repos.replay_leitura._engine.connect() as conexao:
            linha = conexao.execute(sa.text("SELECT session_user, current_user, current_setting('role')")).one()
            conexao.rollback()
        self.assertEqual(tuple(linha), (LOGIN_APP, LOGIN_APP, "none"))


if __name__ == "__main__":
    unittest.main()
