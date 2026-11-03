"""TOP-01 (cap. 2 §2.5.6, §2.6.3, §2.6.4 e §2.6.5; `contracts/README.md` §5.4/§5.5 v2; CA-037, CA-039 parcial,
CA-041; RNF-009, RNF-010): fila persistente no PostgreSQL (`aquagraph_test`, schema temporário por classe).

- Os **mesmos** mixins de `test_task_queue.py` (que também rodam contra a memória): `ContratoFilaTarefas` contra
  `TarefasPostgres` (papel `aquagraph_worker`; cada `criar_repos` abre um engine novo, isto é, outra conexão, como
  outro processo), `ContratoArtefatos` contra `ArtefatosPostgres` e `ContratoPonteReplay` contra `ReplayPostgres` +
  `TarefasPostgres` (preparação de teste importada com `aquagraph_prep`).
- O que é do banco: `FOR UPDATE SKIP LOCKED` (uma tarefa bloqueada por outra transação é pulada, sem espera);
  registros simultâneos com a mesma chave → uma tarefa (UNIQUE `chave_idempotencia`); restrições CHECK das
  invariantes de estado; eventos e artefatos append-only (gatilhos); `limite_execucao_s` gravado; a revisão 0002
  sobre a 0001a (`down_revision`, cabeça única) e o espelho; privilégios por papel (o Web App registra e consulta
  pelo login `aquagraph_app_login`, mas não reivindica nem lê artefatos).
- Revisão `0002b` (REV-M2.a, achados A2 e A3): o login do Web App não grava em `analytical_task_events` (o evento de
  registro vem do gatilho, com a função `SECURITY DEFINER` e `search_path` fixo); pela RLS, ele só registra o pedido
  `controle_replay` que a UI faz (`ReplayService.pedir`); os CHECKs de textos e de segredos em `parametros` são iguais
  às invariantes de `AnalyticalTask` (conferidos código a código); e o claim leva a `falhou` a linha que não vira
  `AnalyticalTask` ou não pode ser reivindicada, sem travar a fila, enquanto `list_recent` a pula.
- `tools/tarefa.py` apontada para o schema temporário: enfileirar (idempotente), estado e listar; tipos do replay,
  parâmetros inválidos e tarefa inexistente recusados (saída 1); schema sem a 0002 e erro do banco (saída 2).

Nada é criado no `aquagraph_dev`; os schemas temporários são removidos com `DROP SCHEMA … CASCADE`.
"""

import contextlib
import dataclasses
from datetime import timedelta
import importlib.util
import io
import json
import logging
from pathlib import Path
import re
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock
import uuid

from alembic.script import ScriptDirectory
import sqlalchemy as sa

from apoio import IMPLEMENT, SEM_ENV, CasoPostgres, banco_pg, config_alembic, rastreia, remover_schema
from src.domain import tarefas as fila
from src.domain.tarefas import CHAVES_SECRETAS, conferir_parametros, nova_tarefa
from src.persistence.postgres.engine import criar_engine
from src.persistence.postgres.replay import PreparacoesPostgres, ReplayLeituraPostgres, ReplayPostgres
from src.persistence.postgres.tarefas import ArtefatosPostgres, TarefasPostgres
from test_replay_service import preparacao_de_teste
from test_task_queue import ContratoArtefatos, ContratoFilaTarefas, ContratoPonteReplay, artefato, instante_base


PAPEL_WORKER = "aquagraph_worker"
LOGIN_APP = "aquagraph_app_login"
SEM_PRIVILEGIO = "42501"                       # também a recusa da RLS ("new row violates row-level security policy")
VIOLACAO_CHECK = "23514"
VIOLACAO_UNICIDADE = "23505"
TABELAS_0002 = ("analytical_tasks", "analytical_task_events", "analysis_artifacts", "process_heartbeats")
COLUNAS_INSERT = ("id", "tipo", "origem", "parametros", "prioridade", "chave_idempotencia", "estado", "criada_em",
                  "tentativas", "limite_tentativas", "proxima_tentativa_em", "erro_resumido", "executor_id")


def carregar_ferramenta():
    especificacao = importlib.util.spec_from_file_location("aquagraph_tarefa", IMPLEMENT / "tools" / "tarefa.py")
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def carregar_revisao_0002b():
    """O módulo da revisão `0002b` (constantes `ESPACOS`, `NAO_BRANCO`, `CAMINHO_SEGREDO`), lido do arquivo."""
    [arquivo] = (IMPLEMENT / "migrations" / "versions").glob("0002b_*.py")
    especificacao = importlib.util.spec_from_file_location("aquagraph_revisao_0002b", arquivo)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def inserir_linha(conexao, **valores) -> None:
    """INSERT direto em `analytical_tasks` (sem o domínio), com os padrões de uma tarefa `pendente` válida."""
    linha = {"id": f"tarefa-{uuid.uuid4().hex}", "tipo": "simulacao", "origem": "interface",
             "parametros": "{}", "prioridade": 5, "chave_idempotencia": f"direta:{uuid.uuid4().hex}",
             "estado": "pendente", "criada_em": instante_base(), "tentativas": 0, "limite_tentativas": 3,
             "proxima_tentativa_em": None, "erro_resumido": None, "executor_id": None, **valores}
    conexao.execute(sa.text(
        f"INSERT INTO analytical_tasks ({', '.join(COLUNAS_INSERT)}) VALUES "
        f"({', '.join(f'CAST(:{c} AS jsonb)' if c == 'parametros' else f':{c}' for c in COLUNAS_INSERT)})"), linha)


def pedido_da_ui(replay_id: str = "replay-x", acao: str = "iniciar", *, agora=None):
    """A tarefa que `ReplayService.pedir` registra (a única que a RLS deixa o login do Web App inserir), com uma
    `revision` aleatória para a chave não se repetir entre testes."""
    from src.services.replay_service import chave_controle

    return nova_tarefa("controle_replay", "interface",
                       {"replay_id": replay_id, "acao": acao, "solicitado_por": "painel-operador"},
                       chave_idempotencia=chave_controle(replay_id, acao, uuid.uuid4().int % 10 ** 9),
                       agora=agora or instante_base(), prioridade=fila.PRIORIDADE_REPLAY)


def erro_do_banco(funcao):
    """Executa `funcao()` e devolve o erro do driver (psycopg) que ela levantou."""
    try:
        funcao()
    except sa.exc.DBAPIError as erro:
        return erro.orig
    raise AssertionError("o banco deveria ter recusado o comando")


class FilaTarefasPostgresTests(ContratoFilaTarefas, CasoPostgres):
    """`ContratoFilaTarefas` contra `TarefasPostgres` (papel `aquagraph_worker`)."""

    def criar_repos(self):
        engine = self.novo_engine(papel=PAPEL_WORKER)
        return SimpleNamespace(tarefas=TarefasPostgres(engine), artefatos=ArtefatosPostgres(engine))

    @rastreia("CA-037", "TOP-01")
    def test_pg_skip_locked_tarefa_bloqueada_por_outra_transacao_e_pulada_sem_espera(self):
        primeira = self.registrar("skip-primeira", prioridade=9)
        segunda = self.registrar("skip-segunda", prioridade=1)
        agora = self.em(seconds=5)
        bloqueio = self.novo_engine(papel=PAPEL_WORKER).connect()
        transacao = bloqueio.begin()
        bloqueio.execute(sa.text("SELECT id FROM analytical_tasks WHERE id = :id FOR UPDATE"), {"id": primeira.id})
        resultado = {}
        linha = threading.Thread(target=lambda: resultado.update(tarefa=self.fila.claim("w-1", agora)))
        linha.start()
        linha.join(10)
        try:
            self.assertFalse(linha.is_alive(), "a reivindicação esperou o bloqueio em vez de pulá-lo")
            self.assertEqual(resultado["tarefa"].id, segunda.id)
        finally:
            transacao.rollback()
            bloqueio.close()
        self.assertEqual(self.fila.claim("w-2", agora).id, primeira.id)      # liberada: é reivindicada

    @rastreia("CA-037", "TOP-01")
    def test_pg_registros_simultaneos_com_a_mesma_chave_criam_uma_tarefa(self):
        candidatas = [self.nova("simultanea") for _ in range(4)]
        resultados, barreira = [], threading.Barrier(len(candidatas))

        def registrar(tarefa):
            repositorio = self.criar_repos().tarefas
            barreira.wait()
            resultados.append(repositorio.enqueue(tarefa))

        linhas = [threading.Thread(target=registrar, args=(tarefa,)) for tarefa in candidatas]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join(30)
        self.assertEqual(sorted(criada for _, criada in resultados), [False, False, False, True])
        self.assertEqual(len({tarefa.id for tarefa, _ in resultados}), 1)
        with self.novo_engine().connect() as conexao:
            self.assertEqual(conexao.execute(sa.text(
                "SELECT count(*) FROM analytical_tasks WHERE chave_idempotencia = :c"),
                {"c": candidatas[0].chave_idempotencia}).scalar_one(), 1)

    def test_pg_restricoes_check_e_unicidade_no_proprio_banco(self):
        tarefa = self.registrar("restricoes")
        with self.novo_engine().connect() as conexao:
            casos = {
                "executando sem executor": "UPDATE analytical_tasks SET estado = 'executando', tentativas = 1, "
                                           "iniciada_em = criada_em WHERE id = :id",
                "tipo fora do contrato": "UPDATE analytical_tasks SET tipo = 'reconciliar' WHERE id = :id",
                "aguardando sem próxima tentativa": "UPDATE analytical_tasks SET estado = 'aguardando_nova_tentativa', "
                                                    "erro_resumido = 'x' WHERE id = :id",
                "parâmetros que não são objeto": "UPDATE analytical_tasks SET parametros = CAST('[]' AS jsonb) "
                                                 "WHERE id = :id",
                "limite de execução zero": "UPDATE analytical_tasks SET limite_execucao_s = 0 WHERE id = :id",
            }
            for nome, comando in casos.items():
                with self.subTest(caso=nome):
                    ponto = conexao.begin_nested() if conexao.in_transaction() else conexao.begin()
                    erro = erro_do_banco(lambda: conexao.execute(sa.text(comando), {"id": tarefa.id}))
                    ponto.rollback()
                    self.assertEqual(erro.sqlstate, VIOLACAO_CHECK, nome)
            conexao.rollback()
        self.assertEqual(self.fila.get(tarefa.id), tarefa)

    @rastreia("RNF-009", "TOP-01")
    def test_pg_checks_de_textos_e_segredos_iguais_as_invariantes_do_dominio(self):
        """A3 (0002b): o banco recusa o que `AnalyticalTask` recusa. Espaços: a classe `ESPACOS` da revisão é igual,
        código a código (U+0001…U+10FFFF), ao `str.isspace()` do Python; segredos: o caminho SQL/JSON acha em
        qualquer nível as mesmas chaves que `CHAVES_SECRETAS` (com as variantes Unicode do `re.IGNORECASE`)."""
        revisao = carregar_revisao_0002b()
        with self.novo_engine().connect() as conexao:
            brancos_pg = conexao.execute(sa.text(
                "SELECT i FROM generate_series(1, 1114111) AS g(i) WHERE (i < 55296 OR i > 57343) "
                f"AND NOT (chr(i) ~ {revisao.NAO_BRANCO})")).scalars().all()
        self.assertEqual(brancos_pg, [i for i in range(1, 0x110000) if chr(i).isspace()])
        letras = "acdeghiknoprstwy"                                     # as das palavras de CHAVES_SECRETAS
        candidata = re.compile(f"[{letras}]", re.IGNORECASE)
        variantes: dict[str, set[str]] = {}
        for codigo in range(1, 0x110000):
            if not 0xD800 <= codigo <= 0xDFFF and candidata.fullmatch(chr(codigo)):
                for letra in letras:
                    if re.fullmatch(letra, chr(codigo), re.IGNORECASE):
                        variantes.setdefault(letra, set()).add(chr(codigo))
        self.assertLessEqual({"ſ", "K", "İ", "ı"}, set().union(*variantes.values()))
        chaves = {"replay_id", "acao", "x", "tokn", "api__key", "senh", "segred", "credenci"}
        for palavra in ("senha", "password", "passwd", "secret", "segredo", "token", "apikey", "api_key", "credencia"):
            chaves |= {palavra.upper(), f"x{palavra}y"}
            for posicao, letra in enumerate(palavra):
                chaves |= {palavra[:posicao] + variante + palavra[posicao + 1:]
                           for variante in variantes.get(letra, {letra})}

        def segredo_no_dominio(parametros) -> bool:
            try:
                conferir_parametros(parametros)
            except ValueError:
                return True
            return False

        with self.novo_engine().connect() as conexao:
            for chave in sorted(chaves):
                parametros = {"a": [{"b": {chave: 1}}]}                       # em qualquer nível
                no_banco = conexao.execute(sa.text("SELECT jsonb_path_exists(CAST(:j AS jsonb), CAST(:p AS jsonpath))"),
                                           {"j": json.dumps(parametros), "p": revisao.CAMINHO_SEGREDO}).scalar_one()
                self.assertEqual(no_banco, segredo_no_dominio(parametros), chave)
                self.assertEqual(no_banco, bool(CHAVES_SECRETAS.search(chave)), chave)
        casos = {
            "chave só com espaço": {"chave_idempotencia": " \t"},
            "ID só com espaço Unicode": {"id": "　 "},
            "janela só com espaço": {"janela_id": " "},
            "segredo aninhado": {"parametros": json.dumps({"x": [{"Token": 1}]})},
            "segredo com ſ": {"parametros": json.dumps({"ſenha": 1})},
            "falhou com erro em branco": {"estado": "falhou", "erro_resumido": " ", "concluida_em": "agora"},
        }
        with self.novo_engine(papel=PAPEL_WORKER).connect() as conexao:
            for nome, ajuste in casos.items():
                with self.subTest(caso=nome):
                    valores = dict(ajuste)
                    if valores.pop("concluida_em", None):
                        comando = lambda: conexao.execute(sa.text(        # noqa: E731
                            "UPDATE analytical_tasks SET estado = 'falhou', erro_resumido = :e, "
                            "concluida_em = criada_em WHERE id = :id"),
                            {"e": valores["erro_resumido"], "id": self.registrar(f"branco-{uuid.uuid4().hex}").id})
                    elif "janela_id" in valores:
                        comando = lambda: conexao.execute(sa.text(        # noqa: E731
                            "UPDATE analytical_tasks SET janela_id = :j WHERE id = :id"),
                            {"j": valores["janela_id"], "id": self.registrar(f"janela-{uuid.uuid4().hex}").id})
                    else:
                        comando = lambda: inserir_linha(conexao, **valores)  # noqa: E731
                    erro = erro_do_banco(comando)
                    conexao.rollback()
                    self.assertEqual(erro.sqlstate, VIOLACAO_CHECK, nome)

    @rastreia("CA-037", "TOP-01")
    def test_pg_claim_registro_invalido_vai_para_falhou_sem_travar_a_fila(self):
        """A3: uma linha que não pode ser reivindicada (aguardando sem tentativas restantes) e uma que o domínio passa a
        recusar (divergência simulada no padrão de segredos) vão para `falhou`, com evento e log; a reivindicação segue
        para a tarefa válida, e `list_recent` pula a linha que não vira `AnalyticalTask`."""
        valida = self.registrar("valida", prioridade=1)
        sem_tentativas = f"tarefa-{uuid.uuid4().hex}"
        divergente = f"tarefa-{uuid.uuid4().hex}"
        with self.novo_engine(papel=PAPEL_WORKER).connect() as conexao:
            inserir_linha(conexao, id=sem_tentativas, prioridade=9, estado="aguardando_nova_tentativa", tentativas=3,
                          limite_tentativas=3, proxima_tentativa_em=self.agora, erro_resumido="anterior")
            inserir_linha(conexao, id=divergente, prioridade=8, parametros=json.dumps({"marca": "x"}))
            conexao.commit()
        registros = logging.getLogger("aquagraph.fila")
        with mock.patch.object(fila, "CHAVES_SECRETAS", re.compile("marca")), \
                self.assertLogs(registros, level="WARNING") as capturados:
            self.assertNotIn(divergente, [tarefa.id for tarefa in self.fila.list_recent(limite=1000)])
            reivindicada = self.fila.claim("w-1", self.em(seconds=5))
        self.assertEqual(reivindicada.id, valida.id)
        self.assertEqual([getattr(r, "evento", None) for r in capturados.records], ["tarefa.registro_invalido"] * 3)
        with self.novo_engine().connect() as conexao:
            linhas = {linha.id: linha for linha in conexao.execute(sa.text(
                "SELECT id, estado, erro_resumido, concluida_em, proxima_tentativa_em FROM analytical_tasks "
                "WHERE id IN (:a, :b)"), {"a": sem_tentativas, "b": divergente})}
        for tarefa_id, de, causa in ((sem_tentativas, "aguardando_nova_tentativa", "TransicaoTarefaInvalida"),
                                     (divergente, "pendente", "ValueError")):
            with self.subTest(tarefa=tarefa_id):
                linha = linhas[tarefa_id]
                self.assertEqual((linha.estado, linha.concluida_em, linha.proxima_tentativa_em),
                                 ("falhou", self.em(seconds=5), None))
                self.assertTrue(linha.erro_resumido.startswith(f"registro inválido: {causa}"), linha.erro_resumido)
                ultimo = self.fila.eventos(tarefa_id)[-1]
                self.assertEqual((ultimo.de, ultimo.para, ultimo.executor_id, ultimo.detalhe),
                                 (de, "falhou", None, linha.erro_resumido))
        self.assertIsNone(self.fila.claim("w-1", self.em(seconds=6)))      # nada reivindicável sobrou

    def test_pg_eventos_e_artefatos_append_only(self):
        tarefa = self.registrar("append-only")
        artefatos = self.criar_repos().artefatos
        registro = artefato(id=f"artefato-{uuid.uuid4().hex}", localizacao=f"artefatos/{uuid.uuid4().hex}.json")
        artefatos.register(registro)
        comandos = (
            ("analytical_task_events", "UPDATE analytical_task_events SET detalhe = detalhe WHERE tarefa_id = :id"),
            ("analytical_task_events", "DELETE FROM analytical_task_events WHERE tarefa_id = :id"),
            ("analysis_artifacts", "UPDATE analysis_artifacts SET versao = versao WHERE id = :artefato"),
            ("analysis_artifacts", "DELETE FROM analysis_artifacts WHERE id = :artefato"),
            ("analysis_artifacts", "TRUNCATE analysis_artifacts"),
        )
        with self.novo_engine().connect() as conexao:            # o dono também é barrado pelos gatilhos
            for tabela, comando in comandos:
                with self.subTest(comando=comando):
                    ponto = conexao.begin_nested() if conexao.in_transaction() else conexao.begin()
                    erro = erro_do_banco(lambda: conexao.execute(sa.text(comando),
                                                                 {"id": tarefa.id, "artefato": registro.id}))
                    ponto.rollback()
                    self.assertIn(f"tabela {tabela} é append-only", str(erro))
            conexao.rollback()
        self.assertEqual(len(self.fila.eventos(tarefa.id)), 1)
        self.assertEqual(artefatos.get(registro.id), registro)

    @rastreia("RNF-009", "TOP-01")
    def test_pg_revisao_0002_sobre_a_0001a_cabeca_unica_e_objetos_criados(self):
        scripts = ScriptDirectory.from_config(config_alembic(self.banco, self.schema))
        cabecas = scripts.get_heads()
        revisao = scripts.get_revision("0002")
        self.assertEqual((len(cabecas), revisao.down_revision), (1, "0001a"))
        # Desde a TOP-15 a cabeça é a 0002a (v_status_sistema), que revisa a 0002.
        self.assertIn("0002", {r.revision for r in scripts.iterate_revisions(cabecas[0], "base")})
        with self.novo_engine().connect() as conexao:
            versao = conexao.execute(sa.text(f'SELECT version_num FROM "{self.schema}".alembic_version')).scalars().all()
            tabelas = set(conexao.execute(sa.text(
                "SELECT tablename FROM pg_tables WHERE schemaname = current_schema()")).scalars())
            indices = set(conexao.execute(sa.text(
                "SELECT indexname FROM pg_indexes WHERE schemaname = current_schema() "
                "AND tablename = ANY(:t)"), {"t": list(TABELAS_0002)}).scalars())
        self.assertEqual(versao, cabecas)
        self.assertLessEqual(set(TABELAS_0002), tabelas)
        self.assertLessEqual({"analytical_tasks_fila", "analytical_tasks_executando", "analysis_artifacts_execucao",
                              "analytical_tasks_chave_idempotencia_key"}, indices)


class PrivilegiosFilaPostgresTests(CasoPostgres):
    """Privilégios da 0002 (cap. 2 §2.6.4): o Web App registra e consulta, o worker opera a fila."""

    def setUp(self):
        super().setUp()
        self.agora = instante_base()

    def tearDown(self):
        try:                                           # o schema é da classe: nada reivindicável sobra para o próximo
            trabalhador = TarefasPostgres(self.novo_engine(papel=PAPEL_WORKER))
            for tarefa in trabalhador.list_recent(limite=1000):
                if tarefa.estado in fila.ESTADOS_REIVINDICAVEIS:
                    trabalhador.cancel(tarefa.id, tarefa.criada_em + timedelta(hours=1), "limpeza do teste")
        finally:
            super().tearDown()

    def engine_login_app(self):
        engine = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(engine)
        return engine

    def nova(self, acao="iniciar"):
        return pedido_da_ui(acao=acao, agora=self.agora)

    @rastreia("CA-037", "TOP-01")
    def test_pg_login_do_web_app_registra_e_consulta_mas_nao_reivindica(self):
        app = TarefasPostgres(self.engine_login_app())
        tarefa, criada = app.enqueue(self.nova())
        self.assertTrue(criada)
        self.assertEqual(app.enqueue(tarefa)[0], tarefa)            # o RETURNING e a releitura exigem SELECT
        self.assertEqual(app.get(tarefa.id), tarefa)
        erro = erro_do_banco(lambda: app.claim("web-app", self.agora + timedelta(seconds=1)))
        self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)
        trabalhador = TarefasPostgres(self.novo_engine(papel=PAPEL_WORKER))
        self.assertEqual(trabalhador.eventos(tarefa.id)[0].para, "pendente")
        self.assertEqual(trabalhador.claim("w-1", self.agora + timedelta(seconds=1)).id, tarefa.id)
        with self.engine_login_app().connect() as conexao:
            for tabela in ("analysis_artifacts", "process_heartbeats", "analytical_task_events"):
                with self.subTest(tabela=tabela):
                    erro = erro_do_banco(lambda: conexao.execute(sa.text(f'SELECT 1 FROM "{tabela}" LIMIT 1')))
                    conexao.rollback()
                    self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)

    def test_pg_papeis_seguem_a_tabela_da_arquitetura(self):
        esperado = {                                   # desde a 0002b, o Web App não tem nada nos eventos (A2)
            ("aquagraph_app", "analytical_tasks"): {"SELECT", "INSERT"},
            ("aquagraph_worker", "analytical_tasks"): {"SELECT", "INSERT", "UPDATE"},
            ("aquagraph_worker", "analytical_task_events"): {"SELECT", "INSERT"},
            ("aquagraph_worker", "analysis_artifacts"): {"SELECT", "INSERT"},
            ("aquagraph_worker", "process_heartbeats"): {"SELECT", "INSERT", "UPDATE"},
            ("aquagraph_prep", "analytical_tasks"): {"SELECT", "INSERT"},
            ("aquagraph_prep", "analytical_task_events"): {"SELECT", "INSERT"},
            ("aquagraph_prep", "analysis_artifacts"): {"SELECT", "INSERT"},
            ("aquagraph_prep", "process_heartbeats"): {"SELECT", "INSERT"},
        }
        with self.novo_engine().connect() as conexao:
            for papel in ("aquagraph_app", "aquagraph_worker", "aquagraph_prep"):
                for tabela in TABELAS_0002:
                    with self.subTest(papel=papel, tabela=tabela):
                        concedidos = {privilegio for privilegio in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE")
                                      if conexao.execute(sa.text("SELECT has_table_privilege(:p, :t, :x)"),
                                                         {"p": papel, "t": tabela, "x": privilegio}).scalar_one()}
                        self.assertEqual(concedidos, esperado.get((papel, tabela), set()))

    # -- revisão 0002b (REV-M2.a) --------------------------------------------------------------

    @rastreia("RNF-009", "TOP-01")
    def test_pg_login_do_web_app_nao_grava_eventos_e_o_registro_vem_do_gatilho(self):
        """A2: o login do Web App não forja o histórico (sem INSERT em `analytical_task_events`); o evento de registro
        do pedido dele vem do gatilho (`SECURITY DEFINER`, `search_path` fixo), e a fila segue reivindicável."""
        app = TarefasPostgres(self.engine_login_app())
        tarefa, _ = app.enqueue(self.nova())
        with self.engine_login_app().connect() as conexao:
            erro = erro_do_banco(lambda: conexao.execute(sa.text(
                "INSERT INTO analytical_task_events (tarefa_id, seq, de, para, em) "
                "VALUES (:id, 2147483647, NULL, 'pendente', now())"), {"id": tarefa.id}))
            conexao.rollback()
        self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO)
        trabalhador = TarefasPostgres(self.novo_engine(papel=PAPEL_WORKER))
        [registro] = trabalhador.eventos(tarefa.id)
        self.assertEqual((registro.seq, registro.de, registro.para, registro.em, registro.executor_id, registro.detalhe),
                         (1, None, "pendente", tarefa.criada_em, None, "registrada (origem interface)"))
        self.assertEqual(trabalhador.claim("w-1", self.agora + timedelta(seconds=1)).id, tarefa.id)
        self.assertEqual([e.seq for e in trabalhador.eventos(tarefa.id)], [1, 2])
        with self.novo_engine().connect() as conexao:
            definidor, configuracao, publico = conexao.execute(sa.text(
                "SELECT p.prosecdef, p.proconfig, has_function_privilege('public', p.oid, 'EXECUTE') "
                "FROM pg_proc p WHERE p.proname = 'registrar_evento_de_registro' "
                "AND p.pronamespace = CAST(current_schema() AS regnamespace)")).one()
        self.assertTrue(definidor)
        self.assertEqual(configuracao, [f"search_path={self.schema}, pg_temp"])
        self.assertFalse(publico)

    @rastreia("RNF-008", "TOP-01")
    def test_pg_login_do_web_app_so_registra_o_pedido_de_controle_da_ui(self):
        """A3: pela RLS, o login do Web App insere só o pedido que a UI faz (`ReplayService.pedir`): nada de outro tipo,
        prioridade acima de 10, parâmetros a mais (segredo), chave fora de `controle:{id}:{acao}:{revision}`, ID fora
        de `tarefa-<uuid4 hex>` nem campos de execução preenchidos."""
        app = TarefasPostgres(self.engine_login_app())
        self.assertTrue(app.enqueue(self.nova("pausar"))[1])                 # o pedido da UI passa
        base = self.nova()
        casos = {
            "outro tipo": {"tipo": "simulacao", "parametros": json.dumps(base.parametros)},
            "prioridade máxima": {"prioridade": 2147483647},
            "parâmetro a mais (segredo)": {"parametros": json.dumps({**base.parametros, "senha": "x"})},
            "parâmetro a menos": {"parametros": json.dumps({"replay_id": "replay-x", "acao": "iniciar"})},
            "ação desconhecida": {"parametros": json.dumps({**base.parametros, "acao": "reiniciar"})},
            "chave de outra ação": {"chave_idempotencia": "controle:replay-x:pausar:7"},
            "chave sem revision": {"chave_idempotencia": "controle:replay-x:iniciar:"},
            "ID fora do padrão": {"id": "tarefa-veneno"},
            "origem agendador": {"origem": "agendador"},
            "executor preenchido": {"executor_id": "web-app"},
        }
        with self.engine_login_app().connect() as conexao:
            for nome, ajuste in casos.items():
                with self.subTest(caso=nome):
                    valores = {"tipo": base.tipo, "parametros": json.dumps(base.parametros),
                               "prioridade": base.prioridade, "origem": base.origem,
                               "chave_idempotencia": f"controle:replay-x:iniciar:{uuid.uuid4().int % 10 ** 9}",
                               **ajuste}
                    erro = erro_do_banco(lambda: inserir_linha(conexao, **valores))
                    conexao.rollback()
                    self.assertEqual(erro.sqlstate, SEM_PRIVILEGIO, nome)
                    self.assertIn("row-level security", str(erro))
            inserir_linha(conexao, tipo=base.tipo, parametros=json.dumps(base.parametros), prioridade=10,
                          chave_idempotencia=f"controle:replay-x:iniciar:{uuid.uuid4().int % 10 ** 9}")
            conexao.commit()                                                  # a mesma forma, direto: aceita


class ArtefatosPostgresTests(ContratoArtefatos, CasoPostgres):
    def criar_repos(self):
        return SimpleNamespace(artefatos=ArtefatosPostgres(self.novo_engine(papel=PAPEL_WORKER)))


class PonteReplayPostgresTests(ContratoPonteReplay, CasoPostgres):
    """`ContratoPonteReplay` contra o PostgreSQL: replay e fila com o papel do worker (outra conexão por
    `criar_repos`), leitura pelas views. A preparação de teste é importada uma vez, com `aquagraph_prep`."""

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
        engine = self.novo_engine(papel=PAPEL_WORKER)
        return SimpleNamespace(replay=ReplayPostgres(engine), replay_leitura=ReplayLeituraPostgres(engine),
                               tarefas=TarefasPostgres(engine))

    def test_pg_ponte_pedido_pelo_login_do_web_app_em_modo_operador(self):
        """DEC-042: o painel do operador só lê as views e registra a tarefa; quem aplica é o worker."""
        from src.services.replay_service import ReplayService, chave_controle

        replay_id = self.criar()
        login = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(login)
        web_app = ReplayService(SimpleNamespace(replay_leitura=ReplayLeituraPostgres(login),
                                                tarefas=TarefasPostgres(login)), relogio=self.relogio)
        pedido = web_app.pedir(replay_id, "iniciar", solicitado_por="painel-operador")
        self.assertEqual(pedido.chave_idempotencia, chave_controle(replay_id, "iniciar", 0))
        self.assertEqual(self.repos.tarefas.get(pedido.id), pedido)
        self.assertEqual(self.estado(replay_id).state, "pendente")


class FerramentaTarefaTests(CasoPostgres):
    """`tools/tarefa.py` apontada para o schema temporário do `aquagraph_test`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ferramenta = carregar_ferramenta()

    def ambiente(self, **ajustes):
        return {
            "AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "postgres",
            "AQUAGRAPH_DB_HOST": self.banco.host, "AQUAGRAPH_DB_PORTA": str(self.banco.porta),
            "AQUAGRAPH_DB_NOME": self.banco.nome, "AQUAGRAPH_DB_USUARIO": self.banco.usuario,
            "AQUAGRAPH_DB_SCHEMA": self.schema, "PGPASSFILE": str(self.banco.pgpassfile),
            "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
            **ajustes,
        }

    def executar(self, *argv, **ajustes) -> tuple[int, str, str, dict]:
        saida, erros = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
            codigo = self.ferramenta.main(list(argv), ambiente=self.ambiente(**ajustes), arquivo_env=SEM_ENV)
        return codigo, saida.getvalue(), erros.getvalue(), json.loads(saida.getvalue().strip().splitlines()[-1])

    @rastreia("CA-037", "TOP-01")
    def test_ferramenta_enfileira_de_forma_idempotente_e_mostra_estado_e_lista(self):
        chave = f"ingestao:manual:{uuid.uuid4().hex}"
        codigo, saida, erros, resultado = self.executar(
            "enfileirar", "--tipo", "ingestao", "--chave", chave, "--parametros", '{"lote": "mocks-net3"}')
        self.assertEqual(codigo, 0, erros)
        self.assertEqual((resultado["resultado"], resultado["papel"]), ("registrada", PAPEL_WORKER))
        tarefa = resultado["tarefa"]
        self.assertEqual((tarefa["tipo"], tarefa["origem"], tarefa["estado"], tarefa["parametros"]),
                         ("ingestao", "interface", "pendente", {"lote": "mocks-net3"}))
        self.assertIn(f"registrada: {tarefa['id']}", saida)
        codigo, _, _, repetida = self.executar("enfileirar", "--tipo", "ingestao", "--chave", chave)
        self.assertEqual((codigo, repetida["resultado"], repetida["tarefa"]["id"]), (0, "existente", tarefa["id"]))
        codigo, _, _, estado = self.executar("estado", tarefa["id"])
        self.assertEqual((codigo, estado["tarefa"]["id"], [e["para"] for e in estado["eventos"]]),
                         (0, tarefa["id"], ["pendente"]))
        codigo, saida, _, lista = self.executar("listar", "--limite", "5")
        self.assertEqual(codigo, 0)
        self.assertIn(tarefa["id"], [t["id"] for t in lista["tarefas"]])
        self.assertIn(tarefa["id"], saida)
        engine = self.novo_engine(papel=PAPEL_WORKER)
        self.assertEqual(TarefasPostgres(engine).limite_execucao_s(tarefa["id"]), 300)   # [tarefas] limite_s

    def test_ferramenta_recusas_com_saida_1_sem_gravar(self):
        codigo, _, erros, resultado = self.executar("estado", "tarefa-inexistente")
        self.assertEqual((codigo, resultado["resultado"]), (1, "inexistente"))
        for parametros in ('{"senha": "x"}', "não é json", "[1, 2]"):
            with self.subTest(parametros=parametros):
                chave = f"recusa:{uuid.uuid4().hex}"
                codigo, _, erros, resultado = self.executar("enfileirar", "--tipo", "simulacao", "--chave", chave,
                                                            "--parametros", parametros)
                self.assertEqual((codigo, resultado["resultado"]), (1, "recusada"), erros)
                with self.novo_engine().connect() as conexao:
                    self.assertEqual(conexao.execute(sa.text(
                        "SELECT count(*) FROM analytical_tasks WHERE chave_idempotencia = :c"),
                        {"c": chave}).scalar_one(), 0)
        with self.assertRaises(SystemExit):                          # tipo do replay: só agendador e replay_ctl
            with contextlib.redirect_stderr(io.StringIO()):
                self.ferramenta.main(["enfileirar", "--tipo", "controle_replay", "--chave", "x"],
                                     ambiente=self.ambiente(), arquivo_env=SEM_ENV)

    def test_ferramenta_schema_sem_0002_superusuario_e_erro_do_banco_saem_com_2(self):
        codigo, _, erros, resultado = self.executar("listar", AQUAGRAPH_DB_SCHEMA=f"t_sem_0002_{uuid.uuid4().hex[:8]}")
        self.assertEqual((codigo, resultado["resultado"]), (2, "erro"))
        self.assertIn("não tem a revisão 0002_tarefas_artefatos", erros)
        codigo, _, erros, _ = self.executar("listar", AQUAGRAPH_DB_USUARIO="aquagraph_admin")
        self.assertEqual(codigo, 2)
        self.assertIn("superusuário", erros)
        codigo, _, erros, resultado = self.executar("listar", AQUAGRAPH_DB_PAPEL="papel_inexistente_top_01")
        self.assertEqual((codigo, resultado["resultado"]), (2, "erro"))
        self.assertEqual(resultado["banco_erro"]["sqlstate"], "22023")
        self.assertNotIn("Traceback", erros)
        codigo, _, erros, _ = self.executar("listar", AQUAGRAPH_PERSISTENCIA="memoria")
        self.assertEqual(codigo, 2)
        self.assertIn("AQUAGRAPH_PERSISTENCIA=postgres", erros)


if __name__ == "__main__":
    unittest.main()
