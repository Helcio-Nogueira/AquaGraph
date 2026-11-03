"""TOP-15 (cap. 2 §2.7.3, §2.5.6, §2.6.3 e §2.6.4; DEC-026, item 4; CA-042): observabilidade mínima.

- `src/observabilidade.py`: uma linha JSON por registro com os campos do cap. 2 §2.7.3 (`ts` em UTC), um arquivo por
  processo (`<componente>-<pid>.log`, `RotatingFileHandler` 5 MB × 3, limpeza dos arquivos do componente com mais de
  7 dias), sem segredos (DSN, `password=`, `PGPASSWORD`, linha do pgpass, chaves sensíveis em `parametros`), e
  **dois processos escrevendo ao mesmo tempo sem nenhum "Logging error"** (subprocessos reais, com rotação).
- Eventos obrigatórios do cap. 2 §2.7.3 registrados pelo fluxo real (serviço do replay, worker, agendador e
  `SubprocessExecutor`), com os dois que dependem de fatias futuras (`importacao.lote`, `assistente.indisponivel`)
  declarados como pendentes no catálogo `EVENTOS_OBRIGATORIOS`.
- `main()` do worker e do agendador com `configurar_log=True`: JSON no arquivo do processo e no stdout.
- Sinais de vida: `HeartbeatRepository` (mixin `ContratoSinaisDeVida`, contra a memória e contra o PostgreSQL), o
  heartbeat do worker no passo 1 do `run_once` (no primeiro ciclo e a cada 5 s) e a rotina `sinal_de_vida` do
  agendador; `ReplayService.estado_operacional()` devolve `processamento = "indisponivel"` quando o heartbeat do
  worker tem mais de `[operacao] worker_sem_sinal_s` (10 s) (CA-042).
- PostgreSQL (`aquagraph_test`, schema temporário; mesmo precedente do `test_scheduler`/`test_worker`, porque o nome
  do arquivo é o do "Pronto quando"): revisão `0002a` com a view `v_status_sistema`, lida pelo login do Web App, que
  não lê a tabela-base nem grava sinais.
"""

import contextlib
import dataclasses
from datetime import datetime, timedelta, timezone
import io
import json
import logging
import logging.handlers
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
import uuid

from apoio import IMPLEMENT, SEM_ENV, CasoPostgres, banco_pg, config_alembic, contexto_memoria, rastreia, remover_schema
from src.bootstrap import ContextoAplicacao
from src.domain.replay import EstadoOperacionalDTO
from src.domain.tarefas import nova_tarefa
from src.observabilidade import (
    EVENTOS_OBRIGATORIOS, configurar_logs, desligar_logs, limpar_logs_antigos, remover_segredos, sanitizar,
)
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import HeartbeatRepository, Repositorios, SinalProcesso
from src.services.replay_service import ReplayService
from src.tasks import scheduler, worker as modulo_worker
from src.tasks.executor import EstadoExecucao, InlineExecutor, SubprocessExecutor
from src.tasks.handlers import HANDLERS, ErroDefinitivo, RecursosTarefas, montar_recursos
from src.tasks.scheduler import (
    ROTINAS, executar_rotina, identificador_agendador, montar_recursos_agendador, registrar_sinal_de_vida,
)
from src.tasks.worker import Worker
from test_replay_service import INICIO, OPERADOR, RelogioFalso, preparacao_de_teste


SEGREDO = "Segredo-TOP15-x9"
LIMITE_S = 10                                     # [operacao] worker_sem_sinal_s de regras-v1
LOGIN_APP = "aquagraph_app_login"
SEM_PRIVILEGIO = "42501"
EVENTOS_DO_CAP2 = (
    "replay.pedido", "replay.tick", "replay.falhou", "tarefa.enfileirada", "tarefa.iniciada", "tarefa.concluida",
    "tarefa.falhou", "tarefa.abandonada", "executor.filho_reiniciado", "importacao.lote", "agendador.rotina",
    "assistente.indisponivel",
)

ESCRITOR = r"""
import logging, sys, time
from pathlib import Path
from src.observabilidade import configurar_logs
diretorio, linhas, sinal = Path(sys.argv[1]), int(sys.argv[2]), Path(sys.argv[3])
configurar_logs("worker", diretorio_logs=diretorio, max_bytes=4096, reservas=3, stdout=True)
limite = time.monotonic() + 30
while not sinal.exists() and time.monotonic() < limite:
    time.sleep(0.01)
log = logging.getLogger("aquagraph.teste")
for numero in range(linhas):
    log.info("linha %d", numero, extra={"evento": "teste.linha", "tarefa_id": f"tarefa-{numero}",
                                        "parametros": {"senha": "Segredo-TOP15-x9", "n": numero}})
"""


def ler_linhas(arquivo: Path) -> list[dict]:
    return [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines() if linha.strip()]


def fabrica_minima():
    """Fábrica do filho do `SubprocessExecutor` (serializável): sem fila; a tarefa enviada falha no filho."""
    contexto = SimpleNamespace(repos=SimpleNamespace(tarefas=None))
    return RecursosTarefas(contexto=contexto, replay=None), HANDLERS


class ExecutorParado:
    """Executor que fica `executando` para sempre: a tarefa fica sem heartbeat e o agendador a reconcilia."""

    def __init__(self) -> None:
        self.estado = EstadoExecucao(situacao="ocioso")

    def iniciar(self, tarefa):
        self.estado = EstadoExecucao(situacao="executando", tarefa_id=tarefa.id)

    def consultar(self):
        return self.estado

    def interromper(self):
        self.estado = EstadoExecucao(situacao="ocioso")


class SinaisQueFalham:
    """`HeartbeatRepository` com banco indisponível (simulado)."""

    def __init__(self) -> None:
        self.tentativas = 0

    def beat(self, *args, **kwargs):
        self.tentativas += 1
        raise ConnectionError("banco indisponível (simulado)")

    def status(self):
        return []


class LogEmArquivo:
    """`configurar_logs` num logger próprio do teste e numa pasta temporária; desfaz tudo ao sair."""

    def __init__(self, caso, componente="worker", nome_logger="aquagraph", **opcoes) -> None:
        self.caso, self.componente, self.nome_logger, self.opcoes = caso, componente, nome_logger, opcoes

    def __enter__(self):
        self.pasta = tempfile.TemporaryDirectory(prefix="aquagraph-top15-")
        self.diretorio = Path(self.pasta.name) / "logs"
        logger = logging.getLogger(self.nome_logger)
        self.antes = (logger.level, logger.propagate, list(logger.handlers))
        for manipulador in self.antes[2]:
            logger.removeHandler(manipulador)
        self.arquivo = configurar_logs(self.componente, diretorio_logs=self.diretorio, stdout=False,
                                       nome_logger=self.nome_logger, **self.opcoes)
        return self

    def linhas(self) -> list[dict]:
        for manipulador in logging.getLogger(self.nome_logger).handlers:
            manipulador.flush()
        return ler_linhas(self.arquivo)

    def __exit__(self, *_):
        desligar_logs(self.nome_logger)
        logger = logging.getLogger(self.nome_logger)
        logger.level, logger.propagate = self.antes[0], self.antes[1]
        for manipulador in self.antes[2]:
            logger.addHandler(manipulador)
        self.pasta.cleanup()
        return False


# --------------------------------------------------------------------------------------------------
# Logs JSON por processo, sem segredos


class LogsJsonTests(unittest.TestCase):

    def test_observabilidade_linha_json_com_campos_do_cap2_ts_utc_e_pid(self):
        with LogEmArquivo(self) as log:
            self.assertEqual(log.arquivo.name, f"worker-{os.getpid()}.log")
            logging.getLogger("aquagraph.replay").info("amostras liberadas", extra={
                "evento": "replay.tick", "replay_id": "replay-1", "tarefa_id": "tarefa-1", "cenario_id": "C-1",
                "duracao_ms": 8, "liberadas": [12], "cursor": 12})
            [linha] = log.linhas()
        self.assertEqual(list(linha)[:10], ["ts", "nivel", "componente", "pid", "evento", "tarefa_id", "replay_id",
                                            "cenario_id", "duracao_ms", "mensagem"])
        self.assertEqual((linha["nivel"], linha["componente"], linha["pid"], linha["evento"], linha["mensagem"]),
                         ("INFO", "worker", os.getpid(), "replay.tick", "amostras liberadas"))
        self.assertEqual((linha["liberadas"], linha["cursor"], linha["duracao_ms"]), ([12], 12, 8))
        self.assertTrue(linha["ts"].endswith("Z"))
        instante = datetime.fromisoformat(linha["ts"].replace("Z", "+00:00"))
        self.assertLess(abs((datetime.now(timezone.utc) - instante).total_seconds()), 60)

    def test_observabilidade_dsn_sem_senha_nos_logs(self):
        dsn_url = f"postgresql+psycopg://aquagraph_dev:{SEGREDO}@127.0.0.1:55432/aquagraph_dev"
        dsn_libpq = f"host=127.0.0.1 port=55432 user=aquagraph_dev password={SEGREDO} dbname=aquagraph_dev"
        pgpass = f"127.0.0.1:55432:aquagraph_test:aquagraph_dev:{SEGREDO}"
        with LogEmArquivo(self) as log:
            registro = logging.getLogger("aquagraph.teste")
            registro.info("conectando em %s", dsn_url, extra={"evento": "teste.dsn"})
            registro.info(f"libpq: {dsn_libpq}; ambiente PGPASSWORD={SEGREDO}; linha do pgpass: {pgpass}")
            registro.info("tarefa", extra={"evento": "tarefa.enfileirada", "parametros": {
                "cenario_id": "C-1", "senha": SEGREDO, "aninhado": {"api_key": SEGREDO, "dsn": [dsn_url]}},
                "token": SEGREDO, "erro": f"OperationalError: falha em {dsn_url}"})
            try:
                raise ConnectionError(f"sem conexão: {dsn_url} ({dsn_libpq})")
            except ConnectionError:
                registro.exception("falhou", extra={"evento": "teste.excecao"})
            linhas = log.linhas()
            texto = log.arquivo.read_text(encoding="utf-8")
        self.assertEqual(len(linhas), 4)
        self.assertNotIn(SEGREDO, texto)
        self.assertIn("postgresql+psycopg://aquagraph_dev:***@127.0.0.1:55432/aquagraph_dev", linhas[0]["mensagem"])
        self.assertIn("password=***", linhas[1]["mensagem"])
        self.assertIn("PGPASSWORD=***", linhas[1]["mensagem"])
        self.assertIn("127.0.0.1:55432:aquagraph_test:aquagraph_dev:***", linhas[1]["mensagem"])
        self.assertEqual(linhas[2]["parametros"], {"cenario_id": "C-1", "senha": "***", "aninhado": {
            "api_key": "***", "dsn": ["postgresql+psycopg://aquagraph_dev:***@127.0.0.1:55432/aquagraph_dev"]}})
        self.assertEqual(linhas[2]["token"], "***")
        self.assertIn("ConnectionError: sem conexão: postgresql+psycopg://aquagraph_dev:***@", linhas[3]["excecao"])

    def test_observabilidade_texto_e_sanitizacao_preservam_o_que_nao_e_segredo(self):
        self.assertEqual(remover_segredos("http://127.0.0.1:11434/api às 2026-11-03T12:00:00+00:00"),
                         "http://127.0.0.1:11434/api às 2026-11-03T12:00:00+00:00")
        self.assertEqual(sanitizar({"tarefa_id": "t-1", "chave_idempotencia": "replay:r:3", "n": 2.5,
                                    "quando": INICIO, "itens": (1, "a"), "senha": None}),
                         {"tarefa_id": "t-1", "chave_idempotencia": "replay:r:3", "n": 2.5,
                          "quando": INICIO.isoformat(), "itens": [1, "a"], "senha": None})
        with LogEmArquivo(self, componente="agendador", formato="texto") as log:
            logging.getLogger("aquagraph.teste").warning(f"dsn postgresql://u:{SEGREDO}@h/db", extra={
                "evento": "agendador.rotina", "rotina": "x", "password": SEGREDO})
            [linha] = log.arquivo.read_text(encoding="utf-8").splitlines()
        self.assertNotIn(SEGREDO, linha)
        self.assertIn(f"WARNING agendador[{os.getpid()}] agendador.rotina: dsn postgresql://u:***@h/db", linha)

    def test_observabilidade_um_arquivo_por_processo_rotacao_5mb_x3_e_limpeza_de_7_dias(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-top15-") as pasta:
            diretorio = Path(pasta)
            antigo = time.time() - 8 * 86400
            for nome, idade in (("worker-111.log", antigo), ("worker-111.log.2", antigo),
                                ("worker-222.log", time.time() - 86400), ("worker-filho-333.log", antigo),
                                ("agendador-444.log", antigo), ("worker-abc.log", antigo)):
                (diretorio / nome).write_text("{}\n", encoding="utf-8")
                os.utime(diretorio / nome, (idade, idade))
            nome_logger = f"aquagraph.teste.{uuid.uuid4().hex}"
            try:
                arquivo = configurar_logs("worker", diretorio_logs=diretorio, stdout=False, nome_logger=nome_logger)
                [manipulador] = logging.getLogger(nome_logger).handlers
                self.assertIsInstance(manipulador, logging.handlers.RotatingFileHandler)
                self.assertEqual((manipulador.maxBytes, manipulador.backupCount), (5 * 1024 * 1024, 3))
                self.assertEqual(sorted(p.name for p in diretorio.iterdir()), sorted([
                    "worker-222.log", "worker-filho-333.log", "agendador-444.log", "worker-abc.log",
                    arquivo.name]))
                # Rotação: com um limite pequeno, ficam o atual e 3 reservas.
                configurar_logs("worker", diretorio_logs=diretorio, stdout=False, nome_logger=nome_logger,
                                max_bytes=2048, reservas=3)
                for numero in range(200):
                    logging.getLogger(nome_logger).info("linha %d %s", numero, "x" * 60)
                desligar_logs(nome_logger)
                self.assertEqual(sorted(p.name for p in diretorio.glob(f"worker-{os.getpid()}.log*")),
                                 [f"worker-{os.getpid()}.log"] + [f"worker-{os.getpid()}.log.{n}" for n in (1, 2, 3)])
                # Ferramentas: sem rotação.
                configurar_logs("ferramenta-tarefa", diretorio_logs=diretorio, stdout=False, nome_logger=nome_logger,
                                rotacao=False)
                [manipulador] = logging.getLogger(nome_logger).handlers
                self.assertIs(type(manipulador), logging.FileHandler)
                self.assertTrue(manipulador.baseFilename.endswith(f"ferramenta-tarefa-{os.getpid()}.log"))
            finally:
                desligar_logs(nome_logger)
            self.assertEqual(limpar_logs_antigos(diretorio, "agendador"), [diretorio / "agendador-444.log"])

    def test_observabilidade_argumentos_invalidos_recusados(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-top15-") as pasta:
            for componente in ("Worker", "worker_x", "", "-worker", None):
                with self.subTest(componente=componente), self.assertRaises(ValueError):
                    configurar_logs(componente, diretorio_logs=pasta, nome_logger="aquagraph.teste.invalido")
            for opcoes in ({"formato": "xml"}, {"nivel": "MUITO"}, {"max_bytes": 0}, {"reservas": 0}):
                with self.subTest(opcoes=opcoes), self.assertRaises(ValueError):
                    configurar_logs("worker", diretorio_logs=pasta, nome_logger="aquagraph.teste.invalido", **opcoes)
            self.assertEqual(logging.getLogger("aquagraph.teste.invalido").handlers, [])
        with self.assertRaises(TypeError):
            remover_segredos(b"bytes")

    def test_observabilidade_dois_processos_ao_mesmo_tempo_sem_logging_error(self):
        """Cap. 2 §2.7.3: dois processos do mesmo componente, cada um no seu arquivo, com rotação frequente (4 KB ×
        3), escrevendo ao mesmo tempo: nenhum "Logging error" no stderr de nenhum dos dois."""
        with tempfile.TemporaryDirectory(prefix="aquagraph-top15-") as pasta:
            diretorio, sinal = Path(pasta) / "logs", Path(pasta) / "comecar"
            ambiente = {**os.environ, "PYTHONUTF8": "1"}
            processos = [subprocess.Popen([sys.executable, "-B", "-c", ESCRITOR, str(diretorio), "1500", str(sinal)],
                                          cwd=IMPLEMENT, env=ambiente, stdout=subprocess.PIPE,
                                          stderr=subprocess.PIPE) for _ in range(2)]
            time.sleep(0.5)
            sinal.write_text("ok", encoding="utf-8")
            saidas = [processo.communicate(timeout=120) for processo in processos]
            for processo, (saida, erro) in zip(processos, saidas):
                texto_erro = erro.decode("utf-8", "replace")
                with self.subTest(pid=processo.pid):
                    self.assertEqual(processo.returncode, 0, texto_erro)
                    self.assertNotIn("Logging error", texto_erro)
                    self.assertEqual(texto_erro.strip(), "")
                    self.assertEqual(len(saida.decode("utf-8").splitlines()), 1500)        # stdout: todas
                    self.assertNotIn(SEGREDO, saida.decode("utf-8"))
            nomes = sorted(p.name for p in diretorio.iterdir())
            # O pid vem do nome do arquivo: no Windows, o python.exe do venv é um lançador e o Popen.pid é o dele.
            pids = sorted({int(nome.split("-")[1].split(".")[0]) for nome in nomes})
            self.assertEqual(len(pids), 2, nomes)
            for pid in pids:
                self.assertEqual([n for n in nomes if n.startswith(f"worker-{pid}.log")],
                                 [f"worker-{pid}.log"] + [f"worker-{pid}.log.{n}" for n in (1, 2, 3)])
                linhas = [linha for nome in nomes if nome.startswith(f"worker-{pid}.")
                          for linha in ler_linhas(diretorio / nome)]
                self.assertTrue(linhas)
                self.assertTrue(all(linha["pid"] == pid and linha["componente"] == "worker" for linha in linhas))
                self.assertTrue(all(linha["parametros"]["senha"] == "***" for linha in linhas))


class FilhoDoExecutorTests(unittest.TestCase):
    """O filho do `SubprocessExecutor` grava pelo `configurar_logs` (componente `worker-filho`) e monta o contexto com
    o pool 1/1 e o `application_name` próprio (DEC-026, item 6; pendência "Pool do filho (TOP-06.d)")."""

    def test_observabilidade_filho_do_executor_pool_1_1_nome_e_arquivo_de_log_proprios(self):
        from unittest import mock
        from src.tasks import executor as modulo_executor

        capturado, pronto = {}, contexto_memoria()

        def criar_contexto(config, **opcoes):
            capturado.update(banco=config.banco, **opcoes)
            return pronto

        ambiente = {"AQUAGRAPH_PERFIL": "producao", "AQUAGRAPH_PERSISTENCIA": "postgres",
                    "AQUAGRAPH_DB_USUARIO": "aquagraph_dev", "AQUAGRAPH_DB_POOL_TAMANHO": "2", "AQUAGRAPH_DB_POOL_EXTRA": "2",
                    "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes")}
        with mock.patch("src.bootstrap.criar_contexto", criar_contexto):
            recursos, handlers = modulo_executor.recursos_do_filho(ambiente, SEM_ENV)
        self.assertIs(handlers, HANDLERS)
        self.assertIsInstance(recursos, RecursosTarefas)
        self.assertEqual((capturado["banco"].pool_tamanho, capturado["banco"].pool_extra), (1, 1))
        self.assertEqual((capturado["papel"], capturado["aplicacao"]), ("aquagraph_worker", "aquagraph-worker-filho"))
        self.assertEqual(modulo_executor.arquivo_log_do_filho("logs", 42), Path("logs") / "worker-filho-42.log")


# --------------------------------------------------------------------------------------------------
# Eventos obrigatórios (cap. 2 §2.7.3) pelo fluxo real


class EventosObrigatoriosTests(unittest.TestCase):

    def test_observabilidade_catalogo_e_o_do_cap2_com_pendentes_declarados(self):
        self.assertEqual(tuple(EVENTOS_OBRIGATORIOS), EVENTOS_DO_CAP2)
        pendentes = {evento for evento, produtor in EVENTOS_OBRIGATORIOS.items() if produtor.startswith("pendente:")}
        self.assertEqual(pendentes, {"importacao.lote", "assistente.indisponivel"})

    def test_observabilidade_eventos_obrigatorios_do_cap2_registrados(self):
        relogio = RelogioFalso(INICIO)
        base = contexto_memoria()
        repos = RepositoriosMemoria(relogio=relogio)
        preparacao = preparacao_de_teste()
        repos.preparacoes.importar(preparacao)
        contexto = ContextoAplicacao(config=base.config, regras=base.regras, repos=repos, relogio=relogio)
        servico = ReplayService(repos, relogio=relogio, regras=base.regras)

        def simulacao_definitiva(recursos, tarefa):
            raise ErroDefinitivo("cenário inválido (teste)")

        handlers = {**HANDLERS, "simulacao": simulacao_definitiva}
        with LogEmArquivo(self) as log, tempfile.TemporaryDirectory(prefix="aquagraph-top15-filho-") as pasta_filho:
            recursos = montar_recursos(contexto, relogio_replay=relogio)
            worker = Worker(contexto, InlineExecutor(recursos, handlers), executor_id="worker-eventos",
                            relogio=relogio, recursos=recursos, handlers=handlers)
            replay_id = servico.criar(preparacao.id, solicitado_por=OPERADOR)
            servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)                    # replay.pedido
            worker.run_once()                                                                # tarefa.concluida
            relogio.avancar(seconds=60)
            servico.registrar_liberacoes_devidas()                                           # tarefa.enfileirada
            worker.run_once()                                                                # replay.tick
            registrar = lambda marca: repos.tarefas.enqueue(nova_tarefa(
                "simulacao", "interface", {"cenario_id": "C-1"}, chave_idempotencia=f"sim:{marca}",
                agora=relogio()))
            registrar("definitiva")
            worker.run_once()                                                                # tarefa.iniciada
            worker.run_once()                                                                # tarefa.falhou
            registrar("parada")
            parado = Worker(contexto, ExecutorParado(), executor_id="worker-parado", relogio=relogio,
                            recursos=recursos, handlers=handlers)
            parado.run_once()
            relogio.avancar(seconds=31)
            agendador = montar_recursos_agendador(contexto, relogio_replay=relogio)
            [reconciliar] = [rotina for rotina in ROTINAS if rotina.nome == "reconciliar_tarefas"]
            self.assertEqual(len(executar_rotina(reconciliar, agendador)), 1)  # tarefa.abandonada, agendador.rotina
            servico.falhar(replay_id, "falha de dados (teste)")                              # replay.falhou
            with SubprocessExecutor(diretorio_logs=pasta_filho, fabrica=fabrica_minima) as executor:
                executor.iniciar(nova_tarefa("simulacao", "interface", {"cenario_id": "C-1"},
                                             chave_idempotencia="sim:filho", agora=relogio()))
                executor.interromper()                                                   # executor.filho_reiniciado
            linhas = log.linhas()
        registrados = {linha.get("evento") for linha in linhas}
        exigidos = {evento for evento, produtor in EVENTOS_OBRIGATORIOS.items() if not produtor.startswith("pendente:")}
        self.assertEqual(exigidos - registrados, set())
        self.assertEqual(len(exigidos), 10)
        self.assertTrue(all(linha["componente"] == "worker" and linha["pid"] == os.getpid() for linha in linhas))
        [abandonada] = [linha for linha in linhas if linha.get("evento") == "tarefa.abandonada"]
        self.assertEqual(abandonada["nivel"], "WARNING")
        [pedido] = [linha for linha in linhas if linha.get("evento") == "replay.pedido"]
        self.assertEqual((pedido["replay_id"], pedido["acao"]), (replay_id, "iniciar"))

    def test_observabilidade_main_do_worker_e_do_agendador_gravam_json_no_arquivo_do_processo(self):
        raiz = logging.getLogger()
        antes = (raiz.level, list(raiz.handlers))
        with tempfile.TemporaryDirectory(prefix="aquagraph-top15-main-") as pasta:
            ambiente = {"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "memoria",
                        "AQUAGRAPH_DIR_DADOS": pasta, "AQUAGRAPH_LOG_NIVEL": "INFO"}
            contexto = contexto_memoria()
            worker = Worker(contexto, InlineExecutor(montar_recursos(contexto), HANDLERS),
                            executor_id="worker-main", relogio=contexto.relogio)
            parar = threading.Event()
            parar.set()

            class TravaOcupada:
                schema = "aquagraph"

                def adquirir(self):
                    return False

                def conferir(self):                     # REV-M2.a: o protocolo TravaInstancia confere a posse
                    return False

                def liberar(self):
                    pass

            saida = io.StringIO()
            try:
                for manipulador in antes[1]:
                    raiz.removeHandler(manipulador)
                with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
                    codigo_worker = modulo_worker.main(ambiente=ambiente, arquivo_env=SEM_ENV, parar=parar,
                                                       montar=lambda config: (worker, lambda: None),
                                                       configurar_log=True)
                    codigo_agendador = scheduler.main(ambiente=ambiente, arquivo_env=SEM_ENV, configurar_log=True,
                                                      montar=lambda config: (TravaOcupada(), lambda: None))
            finally:
                desligar_logs()
                raiz.setLevel(antes[0])
                for manipulador in antes[1]:
                    raiz.addHandler(manipulador)
                logging.getLogger("apscheduler").setLevel(logging.NOTSET)
            self.assertEqual((codigo_worker, codigo_agendador), (0, 2))
            logs = Path(pasta) / "logs"
            do_worker = ler_linhas(logs / f"worker-{os.getpid()}.log")
            do_agendador = ler_linhas(logs / f"agendador-{os.getpid()}.log")
        self.assertEqual([linha["evento"] for linha in do_worker], ["worker.iniciado", "worker.parado"])
        self.assertTrue(all(linha["componente"] == "worker" for linha in do_worker))
        self.assertEqual([linha["evento"] for linha in do_agendador], ["agendador.outra_instancia"])
        self.assertEqual(do_agendador[0]["componente"], "agendador")
        no_stdout = [json.loads(linha) for linha in saida.getvalue().splitlines()]
        self.assertEqual([linha["evento"] for linha in no_stdout],
                         ["worker.iniciado", "worker.parado", "agendador.outra_instancia"])


# --------------------------------------------------------------------------------------------------
# Sinais de vida e estado operacional (CA-042): mixin contra a memória e o PostgreSQL


class ContratoSinaisDeVida:
    """A subclasse define `preparacao` (importada) e `criar_repos()` com `heartbeats`, `replay`, `replay_leitura` e
    `tarefas` sobre o mesmo armazenamento; `limpar_sinais()` zera os sinais entre os testes."""

    preparacao = None

    def criar_repos(self):
        raise NotImplementedError

    def limpar_sinais(self) -> None:
        pass

    def setUp(self):
        super().setUp()
        self.limpar_sinais()
        self.relogio = RelogioFalso(INICIO)
        self.repos = self.criar_repos()
        self.regras = contexto_memoria().regras
        self.servico = ReplayService(self.repos, relogio=self.relogio, regras=self.regras)
        self.criados: list[str] = []

    def tearDown(self):
        try:
            for replay_id in self.criados:
                estado = self.repos.replay.obter(replay_id)
                if estado is not None and estado.state in ("pendente", "executando", "pausada"):
                    self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por="limpeza-do-teste")
        finally:
            super().tearDown()

    def beat(self, componente="worker", instancia="worker-a", agora=None, **ajustes):
        valores = {"pid": 4321, "host": "maquina-teste", "iniciado_em": INICIO, **ajustes}
        self.repos.heartbeats.beat(componente, instancia, agora or self.relogio(), **valores)

    # -- porta ---------------------------------------------------------------------------------

    def test_sinais_beat_uma_linha_por_instancia_atualizada_e_status_ordenado(self):
        self.assertIsInstance(self.repos.heartbeats, HeartbeatRepository)
        self.assertEqual(self.repos.heartbeats.status(), [])
        self.beat("worker", "worker-b")
        self.beat("agendador", "agendador-a", versao_codigo="abc1234")
        self.beat("worker", "worker-a", pid=11)
        self.relogio.avancar(seconds=5)
        self.beat("worker", "worker-a", pid=11)
        status = self.criar_repos().heartbeats.status()             # outra conexão vê o mesmo
        self.assertEqual([(s.componente, s.instancia) for s in status],
                         [("agendador", "agendador-a"), ("worker", "worker-a"), ("worker", "worker-b")])
        self.assertEqual(status[1], SinalProcesso(componente="worker", instancia="worker-a", pid=11,
                                                  host="maquina-teste", iniciado_em=INICIO,
                                                  visto_em=INICIO + timedelta(seconds=5)))
        self.assertEqual(status[0].versao_codigo, "abc1234")

    def test_sinais_valores_invalidos_recusados_sem_efeito(self):
        casos = ({"componente": ""}, {"instancia": " "}, {"pid": 0}, {"pid": True}, {"host": ""},
                 {"agora": datetime(2026, 11, 3, 12, 0)}, {"iniciado_em": datetime(2026, 11, 3, 12, 0)},
                 {"versao_codigo": ""})
        for ajuste in casos:
            with self.subTest(ajuste=ajuste), self.assertRaises(ValueError):
                valores = {"componente": "worker", "instancia": "worker-x", "agora": INICIO, "pid": 1, "host": "h",
                           "iniciado_em": INICIO, **ajuste}
                self.repos.heartbeats.beat(valores.pop("componente"), valores.pop("instancia"),
                                           valores.pop("agora"), **valores)
        self.assertEqual(self.repos.heartbeats.status(), [])

    # -- estado operacional (CA-042) -----------------------------------------------------------

    @rastreia("CA-042", "TOP-15")
    def test_estado_operacional_heartbeat_do_worker_mais_antigo_que_10s_indisponivel(self):
        self.beat()
        self.relogio.avancar(seconds=LIMITE_S)
        no_limite = self.servico.estado_operacional()
        self.assertEqual((no_limite.processamento, no_limite.segundos_sem_sinal, no_limite.limite_sem_sinal_s),
                         ("ativo", 10.0, 10.0))
        self.relogio.avancar(milliseconds=500)
        atrasado = self.servico.estado_operacional()
        self.assertEqual((atrasado.processamento, atrasado.segundos_sem_sinal), ("indisponivel", 10.5))
        self.assertEqual(atrasado.consultado_em, self.relogio())
        self.beat()                                                 # o worker voltou: ativo de novo
        self.assertEqual(self.servico.estado_operacional().processamento, "ativo")

    @rastreia("CA-042", "TOP-15")
    def test_estado_operacional_sem_worker_ou_so_com_agendador_indisponivel(self):
        sem_sinal = self.servico.estado_operacional()
        self.assertEqual((sem_sinal.processamento, sem_sinal.segundos_sem_sinal), ("indisponivel", None))
        self.beat("agendador", "agendador-a")                        # o agendador não processa tarefas
        self.assertEqual(self.servico.estado_operacional().processamento, "indisponivel")
        self.beat("worker", "worker-antigo", agora=INICIO - timedelta(minutes=5))
        self.beat("worker", "worker-novo", agora=INICIO - timedelta(seconds=2))   # vale o sinal mais recente
        estado = self.servico.estado_operacional()
        self.assertEqual((estado.processamento, estado.segundos_sem_sinal), ("ativo", 2.0))
        self.beat("worker", "worker-adiantado", agora=INICIO + timedelta(seconds=3))   # relógio adiantado: idade 0
        self.assertEqual(self.servico.estado_operacional().segundos_sem_sinal, 0.0)

    def test_estado_operacional_traz_a_reproducao_ativa_e_so_consulta(self):
        self.assertIsNone(self.servico.estado_operacional().replay)
        replay_id = self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.beat()
        revisao = self.repos.replay.obter(replay_id).revision
        estado = self.servico.estado_operacional()
        self.assertIsInstance(estado, EstadoOperacionalDTO)
        self.assertEqual((estado.replay.replay_id, estado.estado_replay, estado.cursor, estado.total),
                         (replay_id, "executando", 0, self.preparacao.sample_count))
        self.assertEqual(estado.instante_simulado, self.repos.replay_leitura.ativo().instante_simulado_cursor)
        self.assertEqual(estado.processamento, "ativo")
        self.relogio.avancar(minutes=5)                             # devido, mas só o worker libera
        self.assertEqual(self.servico.estado_operacional().cursor, 0)
        self.assertEqual(self.repos.replay.obter(replay_id).revision, revisao)

    # -- heartbeat do worker e do agendador ----------------------------------------------------

    def novo_worker(self, repos=None) -> Worker:
        base = contexto_memoria()
        contexto = ContextoAplicacao(config=base.config, regras=base.regras, repos=repos or self.repos,
                                     relogio=self.relogio)
        recursos = montar_recursos(contexto, relogio_replay=self.relogio)
        return Worker(contexto, InlineExecutor(recursos, HANDLERS), executor_id="worker-sinal", relogio=self.relogio,
                      recursos=recursos)

    @rastreia("CA-042", "TOP-15")
    def test_sinais_worker_no_primeiro_ciclo_e_a_cada_5s_e_parado_vira_indisponivel(self):
        worker = self.novo_worker()
        self.assertTrue(worker.run_once().ocioso)
        [sinal] = self.repos.heartbeats.status()
        self.assertEqual((sinal.componente, sinal.instancia, sinal.pid, sinal.host, sinal.iniciado_em, sinal.visto_em),
                         ("worker", "worker-sinal", os.getpid(), socket.gethostname(), INICIO, INICIO))
        self.relogio.avancar(seconds=4)
        worker.run_once()
        self.assertEqual(self.repos.heartbeats.status()[0].visto_em, INICIO)      # antes de 5 s: nada
        self.relogio.avancar(seconds=1)
        worker.run_once()
        self.assertEqual(self.repos.heartbeats.status()[0].visto_em, INICIO + timedelta(seconds=5))
        self.assertEqual(self.servico.estado_operacional().processamento, "ativo")
        self.relogio.avancar(seconds=11)                            # worker parado (sem ciclos) por 11 s
        self.assertEqual(self.servico.estado_operacional().processamento, "indisponivel")
        worker.run_once()
        self.assertEqual(self.servico.estado_operacional().processamento, "ativo")

    def test_sinais_agendador_rotina_sinal_de_vida_a_cada_5s(self):
        base = contexto_memoria()
        contexto = ContextoAplicacao(config=base.config, regras=base.regras, repos=self.repos, relogio=self.relogio)
        recursos = montar_recursos_agendador(contexto, relogio_replay=self.relogio)
        [rotina] = [rotina for rotina in ROTINAS if rotina.nome == "sinal_de_vida"]
        self.assertEqual(rotina.intervalo, timedelta(seconds=5))
        self.relogio.avancar(seconds=2)
        self.assertEqual(executar_rotina(rotina, recursos), [])     # não registra tarefa
        [sinal] = self.repos.heartbeats.status()
        self.assertEqual((sinal.componente, sinal.instancia, sinal.pid, sinal.iniciado_em, sinal.visto_em),
                         ("agendador", identificador_agendador(), os.getpid(), INICIO, INICIO + timedelta(seconds=2)))
        self.assertEqual(self.servico.estado_operacional().processamento, "indisponivel")   # só o worker conta


class SinaisDeVidaMemoriaTests(ContratoSinaisDeVida, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        if getattr(self, "_repos_memoria", None) is None:
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.relogio())
            self._repos_memoria.preparacoes.importar(self.preparacao)
        return self._repos_memoria

    def setUp(self):
        self._repos_memoria = None
        super().setUp()

    def test_memoria_repositorios_tem_a_porta_e_transacao_desfaz_o_sinal(self):
        self.assertIsInstance(self.repos, Repositorios)
        with self.assertRaises(RuntimeError), self.repos.transacao():
            self.beat()
            raise RuntimeError("desfaz")
        self.assertEqual(self.repos.heartbeats.status(), [])

    def test_memoria_sinal_que_falha_nao_impede_o_ciclo_e_e_tentado_de_novo(self):
        sinais = SinaisQueFalham()
        repos = SimpleNamespace(replay=self.repos.replay, replay_leitura=self.repos.replay_leitura,
                                tarefas=self.repos.tarefas, heartbeats=sinais)
        worker = self.novo_worker(repos)
        replay_id = self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        registros = []
        captura = logging.Handler()
        captura.emit = registros.append
        logger = logging.getLogger("aquagraph.worker")
        logger.addHandler(captura)
        try:
            [processada] = worker.run_once().leves                  # o controle é aplicado mesmo sem o sinal
            worker.run_once()
        finally:
            logger.removeHandler(captura)
        self.assertEqual(processada.estado, "concluida")
        self.assertEqual(sinais.tentativas, 2)                      # tentado de novo no ciclo seguinte
        self.assertEqual([getattr(r, "evento", None) for r in registros].count("processo.sinal_falhou"), 2)
        sem_sinais = self.novo_worker(SimpleNamespace(replay=self.repos.replay, replay_leitura=self.repos.replay_leitura,
                                                      tarefas=self.repos.tarefas))
        self.assertTrue(sem_sinais.run_once().ocioso)               # sem a porta: o passo é pulado
        self.assertEqual(registrar_sinal_de_vida(SimpleNamespace(heartbeats=None)), [])

    def test_memoria_estado_operacional_exige_regras_e_a_porta(self):
        self.beat()
        with self.assertRaisesRegex(TypeError, "worker_sem_sinal_s"):
            ReplayService(self.repos, relogio=self.relogio).estado_operacional()
        with self.assertRaisesRegex(TypeError, "HeartbeatRepository"):
            ReplayService(SimpleNamespace(replay_leitura=self.repos.replay_leitura), relogio=self.relogio,
                          regras=self.regras).estado_operacional()
        web_app = ReplayService(SimpleNamespace(replay_leitura=self.repos.replay_leitura,
                                                heartbeats=self.repos.heartbeats), relogio=self.relogio,
                                regras=self.regras)
        self.assertEqual(web_app.estado_operacional().processamento, "ativo")

    def test_memoria_dto_incoerente_recusado(self):
        valores = {"replay": None, "processamento": "ativo", "segundos_sem_sinal": 3.0, "limite_sem_sinal_s": 10,
                   "consultado_em": INICIO}
        self.assertEqual(EstadoOperacionalDTO(**valores).cursor, -1)
        for ajuste in ({"processamento": "indisponivel"}, {"segundos_sem_sinal": 11.0}, {"segundos_sem_sinal": None},
                       {"processamento": "parado"}, {"segundos_sem_sinal": -1.0}, {"limite_sem_sinal_s": 0},
                       {"consultado_em": datetime(2026, 11, 3)}):
            with self.subTest(ajuste=ajuste), self.assertRaises(ValueError):
                EstadoOperacionalDTO(**{**valores, **ajuste})
        with self.assertRaises(TypeError):
            EstadoOperacionalDTO(**{**valores, "replay": "replay-1"})


class SinaisDeVidaPostgresTests(ContratoSinaisDeVida, CasoPostgres):
    """`ContratoSinaisDeVida` contra `HeartbeatsPostgres` (papel `aquagraph_worker`; cada `criar_repos` abre um engine
    novo), mais a revisão `0002a` e os privilégios da `v_status_sistema`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            from src.persistence.postgres.engine import criar_engine
            from src.persistence.postgres.replay import PreparacoesPostgres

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
        from src.persistence.postgres.replay import ReplayLeituraPostgres, ReplayPostgres
        from src.persistence.postgres.tarefas import HeartbeatsPostgres, TarefasPostgres

        engine = self.novo_engine(papel="aquagraph_worker")
        return SimpleNamespace(heartbeats=HeartbeatsPostgres(engine), replay=ReplayPostgres(engine),
                               replay_leitura=ReplayLeituraPostgres(engine), tarefas=TarefasPostgres(engine))

    def limpar_sinais(self) -> None:
        import sqlalchemy as sa

        with self.novo_engine().connect() as conexao:               # o dono: a tabela é mutável
            conexao.execute(sa.text("DELETE FROM process_heartbeats"))
            conexao.commit()

    def engine_login_app(self):
        from src.persistence.postgres.engine import criar_engine

        engine = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(engine)
        return engine

    @rastreia("RNF-009", "TOP-15")
    def test_pg_revisao_0002a_cria_v_status_sistema_sobre_a_0002(self):
        import sqlalchemy as sa
        from alembic.script import ScriptDirectory

        scripts = ScriptDirectory.from_config(config_alembic(self.banco, self.schema))
        cabecas = scripts.get_heads()
        self.assertEqual((len(cabecas), scripts.get_revision("0002a").down_revision), (1, "0002"))
        # Desde a REV-M2.a a cabeça é a 0002b (fila endurecida), que revisa a 0002a.
        self.assertIn("0002a", {r.revision for r in scripts.iterate_revisions(cabecas[0], "base")})
        with self.novo_engine().connect() as conexao:
            versao = conexao.execute(sa.text(f'SELECT version_num FROM "{self.schema}".alembic_version')).scalars().all()
            colunas = conexao.execute(sa.text(
                "SELECT column_name FROM information_schema.columns WHERE table_schema = current_schema() "
                "AND table_name = 'v_status_sistema' ORDER BY ordinal_position")).scalars().all()
            privilegios = conexao.execute(sa.text(
                "SELECT p.papel, has_table_privilege(p.papel, 'v_status_sistema', 'SELECT'), "
                "has_table_privilege(p.papel, 'process_heartbeats', 'SELECT'), "
                "has_table_privilege(p.papel, 'v_status_sistema', 'INSERT') "
                "FROM unnest(CAST(ARRAY['aquagraph_app', 'aquagraph_worker', 'aquagraph_prep'] AS text[])) AS p(papel) "
                "ORDER BY 1")).all()
        self.assertEqual(versao, cabecas)
        self.assertEqual(colunas, ["componente", "instancia", "pid", "host", "iniciado_em", "visto_em",
                                   "versao_codigo"])
        self.assertEqual([tuple(linha) for linha in privilegios], [
            ("aquagraph_app", True, False, False), ("aquagraph_prep", True, True, False),
            ("aquagraph_worker", True, True, False)])

    @rastreia("CA-042", "TOP-15")
    def test_pg_login_do_web_app_le_o_estado_operacional_pela_view_e_nao_le_a_tabela_base(self):
        import sqlalchemy as sa
        from src.persistence.postgres.replay import ReplayLeituraPostgres
        from src.persistence.postgres.tarefas import HeartbeatsPostgres

        self.beat()
        login = self.engine_login_app()
        web_app = ReplayService(SimpleNamespace(replay_leitura=ReplayLeituraPostgres(login),
                                                heartbeats=HeartbeatsPostgres(login)),
                                relogio=self.relogio, regras=self.regras)
        self.relogio.avancar(seconds=3)
        self.assertEqual((web_app.estado_operacional().processamento, web_app.estado_operacional().segundos_sem_sinal),
                         ("ativo", 3.0))
        self.relogio.avancar(seconds=8)
        self.assertEqual(web_app.estado_operacional().processamento, "indisponivel")
        with login.connect() as conexao:
            with self.assertRaises(sa.exc.ProgrammingError) as contexto:
                conexao.execute(sa.text("SELECT * FROM process_heartbeats"))
            self.assertEqual(contexto.exception.orig.sqlstate, SEM_PRIVILEGIO)
        with self.assertRaises(sa.exc.ProgrammingError) as contexto:
            HeartbeatsPostgres(login).beat("worker", "intruso", self.relogio(), pid=1, host="h", iniciado_em=INICIO)
        self.assertEqual(contexto.exception.orig.sqlstate, SEM_PRIVILEGIO)
        self.assertEqual([s.instancia for s in self.repos.heartbeats.status()], ["worker-a"])

    def test_pg_repositorios_da_raiz_de_composicao_montam_os_sinais(self):
        from src.bootstrap import RepositoriosPostgres
        from src.persistence.postgres.tarefas import HeartbeatsPostgres

        repos = RepositoriosPostgres(self.novo_engine(papel="aquagraph_worker"))
        self.assertIsInstance(repos.heartbeats, HeartbeatsPostgres)
        self.assertIsInstance(repos, Repositorios)
        repos.heartbeats.beat("agendador", "agendador-raiz", INICIO, pid=7, host="h", iniciado_em=INICIO)
        self.assertEqual([s.instancia for s in self.repos.heartbeats.status()], ["agendador-raiz"])

