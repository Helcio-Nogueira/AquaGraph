"""TOP-06.a e TOP-06.b (cap. 2 §2.5.6, §2.5.3, §2.6.7 e §2.7.3; `contracts/README.md` §5.4 v2; DEC-041, itens 3 e
4; DEC-042; CA-019, CA-037, CA-041): handlers, `InlineExecutor` e `Worker.run_once` com as tarefas leves do replay
(TOP-06.a); `SubprocessExecutor` e o limite de execução da tarefa pesada (TOP-06.b).

`ContratoWorker` é o mixin do ciclo do worker sobre as portas (`TaskRepository`, `ReplayRepository`): roda aqui
contra a memória (`RepositoriosMemoria`, `InlineExecutor` e relógio injetado, cap. 2 §2.6.7) e foi escrito para
rodar também contra o PostgreSQL (`criar_repos()` com outra conexão por chamada; limpeza da fila no `tearDown`).
Cobre:
- as tarefas leves (`controle_replay`, `liberacao_replay`) executadas **inline e em ordem** da fila, no mesmo ciclo,
  com `resultado_ref` e a tarefa citada na transição do replay; a liberação acontece só pelo worker (pedir e
  registrar não gravam nada no replay) e um worker parado alcança o devido de forma contígua
  (`count(liberações) = cursor + 1`);
- efeitos sem duplicação: liberação repetida não libera nada de novo; dois workers simultâneos processam cada
  tarefa uma única vez;
- erro temporário -> nova tentativa com backoff (10 s, 20 s); o terceiro tick seguido com falha leva a execução a
  `falhou` (DEC-041, item 4b, contagem no `ReplayService` de instância única do worker); erro definitivo (comando
  incompatível, parâmetros inválidos, reprodução inexistente) -> `falhou` sem nova tentativa;
- a última amostra nunca fica presa (REV-M2.a, achado A4): com dois workers alternando, a terceira tentativa gravada
  na fila leva a execução a `falhou`; se o próprio `falhar` falha e a liberação esgota as tentativas, o agendador a
  leva a `falhou`;
- posse perdida (tarefa reconciliada como abandonada enquanto rodava): o worker registra e segue, e a tarefa é
  reexecutada sem efeito duplicado (pelo menos uma vez);
- a tarefa pesada: sem handler, não é reivindicada; com handler, roda no executor depois das leves, com heartbeat,
  conclusão e falha com backoff; heartbeat recusado interrompe o executor; limite de execução estourado
  (`limite_execucao_s`, relógio do worker) interrompe o executor e falha com backoff (TOP-06.b).

`WorkerSubprocessoTests` (TOP-06.b) roda o `Worker` com o `SubprocessExecutor` **real** (filho `spawn`): a tarefa
pesada executada no filho reutilizado, que lê a tarefa pela porta a partir do `tarefa_id` e grava log no próprio
arquivo; o limite estourado mata o filho e sobe outro; o filho que cai vira falha temporária e é substituído. A fila
do pai fica na memória; o filho lê as tarefas de arquivos `pickle` gravados pelo teste (`TarefasEmArquivo`), porque
a memória do pai não é visível em outro processo.

Mais, só aqui: `InlineExecutor`, `EstadoExecucao`, a tabela `HANDLERS` e a validação dos argumentos.
A preparação é o recorte de 4 amostras de `test_replay_service.py` (dado de teste, não mock do produto).
"""

import contextlib
from dataclasses import replace
from datetime import timedelta
import functools
import io
import json
import logging
import os
from pathlib import Path
import pickle
import socket
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
import uuid

from apoio import SEM_ENV, CasoPostgres, contexto_memoria, rastreia, remover_schema
from src.bootstrap import ContextoAplicacao
from src.domain import tarefas as fila
from src.domain.tarefas import AnalyticalTask, nova_tarefa
from src.persistence.memory import RepositoriosMemoria
from src.services.replay_service import MOTIVO_LIBERACAO, chave_liberacao
from src.tasks.executor import (
    EstadoExecucao, Executor, InlineExecutor, LIMITE_ERRO, SubprocessExecutor, arquivo_log_do_filho,
    recursos_do_filho, resumo_erro,
)
from src.tasks.handlers import (
    HANDLERS, ErroDefinitivo, RecursosTarefas, ResultadoTarefa, conferir_handlers, montar_recursos,
    referencia_replay,
)
from src.tasks.worker import SAIDA_ERRO, SAIDA_OK, CicloWorker, Worker, identificador_executor, main
from test_replay_service import INICIO, OPERADOR, ApoioReplay, RelogioFalso, preparacao_de_teste


PRAZO_ABANDONO = timedelta(seconds=30)            # cap. 2 §2.5.6


class ReplayComFalhas:
    """Envolve um `ReplayRepository`: os próximos `falhas` ticks (`motivo = liberacao_replay`) levantam erro de
    banco simulado antes de qualquer gravação; com `falhar_tambem`, as próximas gravações de `falhou` (`motivo`
    "falhou: …") também; as demais operações (comandos, medição) passam."""

    def __init__(self, replay, falhas: int, *, falhar_tambem: int = 0) -> None:
        self._replay = replay
        self.falhas = falhas
        self.falhar_tambem = falhar_tambem

    def aplicar(self, replay_id, transicao, *, agora=None, motivo, tarefa_id=None):
        if motivo == MOTIVO_LIBERACAO and self.falhas > 0:
            self.falhas -= 1
            raise RuntimeError("conexão perdida (simulada)")
        if motivo.startswith("falhou:") and self.falhar_tambem > 0:
            self.falhar_tambem -= 1
            raise RuntimeError("conexão perdida ao gravar falhou (simulada)")
        return self._replay.aplicar(replay_id, transicao, agora=agora, motivo=motivo, tarefa_id=tarefa_id)

    def __getattr__(self, nome):
        return getattr(self._replay, nome)


class CapturaLog(logging.Handler):
    """Guarda os registros de `aquagraph.*` durante o teste (sem poluir a saída da suíte)."""

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.registros: list[logging.LogRecord] = []

    def emit(self, registro: logging.LogRecord) -> None:
        self.registros.append(registro)

    def eventos(self) -> list[str]:
        return [getattr(registro, "evento", None) for registro in self.registros]


class ExecutorManual:
    """Executor de teste que fica `executando` até o teste decidir o desfecho (simula uma tarefa longa)."""

    def __init__(self) -> None:
        self.estado = EstadoExecucao(situacao="ocioso")
        self.iniciadas: list[str] = []
        self.interrompido = False

    def iniciar(self, tarefa):
        self.iniciadas.append(tarefa.id)
        self.estado = EstadoExecucao(situacao="executando", tarefa_id=tarefa.id)

    def consultar(self):
        return self.estado

    def interromper(self):
        self.interrompido = True
        self.estado = EstadoExecucao(situacao="ocioso")


# --------------------------------------------------------------------------------------------------
# Lado do processo filho (TOP-06.b): funções de módulo, porque o filho nasce por `spawn` e as recebe por `pickle`


class TarefasEmArquivo:
    """`TaskRepository.get` do filho sobre arquivos `pickle` gravados pelo teste (`<tarefa_id>.pickle`): a fila em
    memória do pai não é visível em outro processo (no PostgreSQL, o filho lê a mesma fila do pai)."""

    def __init__(self, diretorio) -> None:
        self._diretorio = Path(diretorio)

    def get(self, tarefa_id):
        caminho = self._diretorio / f"{tarefa_id}.pickle"
        if not caminho.is_file():
            raise fila.TarefaInexistente(tarefa_id)
        return pickle.loads(caminho.read_bytes())


def simulacao_no_filho(recursos, tarefa):
    """Handler `simulacao` de teste, executado no filho conforme `parametros["modo"]`."""
    modo = tarefa.parametros.get("modo", "ok")
    if modo == "dormir":
        time.sleep(tarefa.parametros.get("segundos", 60))
    elif modo == "cair":
        os._exit(3)                                                       # queda do filho, sem resposta
    elif modo == "erro":
        raise OSError("disco cheio (simulado no filho)")
    elif modo == "definitivo":
        raise ErroDefinitivo("cenário inválido (no filho)")
    marca = tarefa.parametros.get("marca", "-")
    return ResultadoTarefa(resultado_ref=f"filho:{os.getpid()}:{marca}")


def fabrica_de_teste(diretorio_tarefas):
    """Fábrica do filho nos testes: tarefas lidas de `diretorio_tarefas` e `simulacao_no_filho` na tabela."""
    contexto = SimpleNamespace(repos=SimpleNamespace(tarefas=TarefasEmArquivo(diretorio_tarefas)))
    return RecursosTarefas(contexto=contexto, replay=None), {**HANDLERS, "simulacao": simulacao_no_filho}


def fabrica_que_falha():
    raise RuntimeError("banco indisponível (simulado)")


# --------------------------------------------------------------------------------------------------
# Mixin do ciclo do worker


class ContratoWorker(ApoioReplay):
    """A subclasse define `preparacao` e `criar_repos()` (com `replay`, `replay_leitura` e `tarefas`)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        base = contexto_memoria()                     # só configuração e regras; os repositórios vêm do teste
        cls.config, cls.regras = base.config, base.regras

    def setUp(self):
        self.log = CapturaLog()
        self._logger = logging.getLogger("aquagraph")
        self._logger_antes = (self._logger.level, self._logger.propagate)
        self._logger.addHandler(self.log)
        self._logger.setLevel(logging.DEBUG)
        self._logger.propagate = False
        super().setUp()

    def tearDown(self):
        try:
            # No PostgreSQL o schema é o mesmo durante a classe: nada reivindicável sobra para o próximo teste.
            tarefas = self.repos.tarefas
            for tarefa in tarefas.list_recent(limite=1000):
                if tarefa.estado in fila.ESTADOS_REIVINDICAVEIS:
                    tarefas.cancel(tarefa.id, self.relogio(), "limpeza do teste")
                elif tarefa.estado == "executando":
                    tarefas.fail(tarefa.id, tarefa.executor_id, self.relogio(), erro_resumido="limpeza do teste",
                                 log_ref=None, nova_tentativa_em=None)
        finally:
            try:
                super().tearDown()
            finally:
                self._logger.removeHandler(self.log)
                self._logger.level, self._logger.propagate = self._logger_antes

    # -- auxiliares ----------------------------------------------------------------------------

    def contexto(self, repos=None) -> ContextoAplicacao:
        return ContextoAplicacao(config=self.config, regras=self.regras, repos=repos or self.repos,
                                 relogio=self.relogio)

    def novo_worker(self, *, executor=None, handlers=HANDLERS, repos=None, executor_id="worker-1") -> Worker:
        contexto = self.contexto(repos)
        recursos = montar_recursos(contexto, relogio_replay=self.relogio)
        executor = executor if executor is not None else InlineExecutor(recursos, handlers)
        return Worker(contexto, executor, executor_id=executor_id, relogio=self.relogio, recursos=recursos,
                      handlers=handlers)

    def repos_com_falhas(self, falhas: int, *, falhar_tambem: int = 0):
        return SimpleNamespace(replay=ReplayComFalhas(self.repos.replay, falhas, falhar_tambem=falhar_tambem),
                               replay_leitura=self.repos.replay_leitura, tarefas=self.repos.tarefas)

    def tarefa(self, tarefa_id) -> AnalyticalTask:
        return self.repos.tarefas.get(tarefa_id)

    def registrar_devida(self) -> AnalyticalTask:
        [tarefa] = self.servico.registrar_liberacoes_devidas()
        return tarefa

    def registrar_pesada(self, tipo="simulacao", limite_execucao_s=None, **parametros) -> AnalyticalTask:
        tarefa = nova_tarefa(tipo, "interface", parametros or {"cenario_id": "CEN-001"},
                             chave_idempotencia=f"{tipo}:teste:{uuid.uuid4().hex}", agora=self.relogio())
        registrada, criada = self.repos.tarefas.enqueue(tarefa, limite_execucao_s=limite_execucao_s)
        self.assertTrue(criada)
        return registrada

    def iniciado_pelo_worker(self, worker) -> str:
        replay_id = self.criar()
        self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        [processada] = worker.run_once().leves
        self.assertEqual(processada.estado, "concluida")
        return replay_id

    def motivos(self, replay_id) -> list[str]:
        return [transicao.motivo for transicao in self.repos.replay.transicoes(replay_id)]

    # -- tarefas leves inline e em ordem -------------------------------------------------------

    @rastreia("CA-037", "TOP-06.a")
    def test_worker_controle_iniciar_aplicado_inline_conclui_com_referencia(self):
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.assertEqual(self.estado(replay_id).state, "pendente")            # pedir não aplica
        ciclo = self.novo_worker().run_once()
        [processada] = ciclo.leves
        self.assertEqual((processada.tarefa_id, processada.tipo, processada.estado, processada.tentativas),
                         (pedido.id, "controle_replay", "concluida", 1))
        self.assertEqual(processada.resultado_ref, referencia_replay(replay_id, (0,), "iniciar"))
        self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:iniciar:liberadas=0..0")
        gravada = self.tarefa(pedido.id)
        self.assertEqual((gravada.estado, gravada.executor_id, gravada.concluida_em, gravada.resultado_ref),
                         ("concluida", "worker-1", self.relogio(), processada.resultado_ref))
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("executando", 0))
        self.assertIn(f"(tarefa {pedido.id})", self.motivos(replay_id)[-1])
        self.assertIsNone(ciclo.pesada)
        self.assertIsNone(ciclo.pesada_iniciada)

    @rastreia("CA-019", "TOP-06.a")
    def test_worker_leves_executadas_em_ordem_da_fila_no_mesmo_ciclo(self):
        replay_id = self.criar()
        iniciar = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=1)
        pausar = self.servico.pedir(replay_id, "pausar", solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=1)
        encerrar = self.servico.pedir(replay_id, "encerrar", solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=90)
        ciclo = self.novo_worker().run_once()
        self.assertEqual([(p.tarefa_id, p.estado) for p in ciclo.leves],
                         [(iniciar.id, "concluida"), (pausar.id, "concluida"), (encerrar.id, "concluida")])
        transicoes = self.repos.replay.transicoes(replay_id)
        self.assertEqual([(t.de, t.para) for t in transicoes],
                         [(None, "pendente"), ("pendente", "executando"), ("executando", "pausada"),
                          ("pausada", "encerrada")])
        for transicao, pedido in zip(transicoes[1:], (iniciar, pausar, encerrar)):
            self.assertIn(f"(tarefa {pedido.id})", transicao.motivo)
        self.assertEqual(self.estado(replay_id).cursor, 0)

    @rastreia("CA-019", "TOP-06.a")
    def test_worker_liberacao_so_pelo_worker_e_atraso_alcancado_de_forma_contigua(self):
        worker = self.novo_worker()
        replay_id = self.iniciado_pelo_worker(worker)
        self.relogio.avancar(seconds=60)
        tarefa = self.registrar_devida()
        self.assertEqual((self.estado(replay_id).cursor, self.indices(replay_id)), (0, [0]))   # registrar não libera
        [processada] = worker.run_once().leves
        self.assertEqual((processada.tarefa_id, processada.estado), (tarefa.id, "concluida"))
        self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:liberadas=1..1")
        self.assertEqual((self.estado(replay_id).cursor, self.indices(replay_id)), (1, [0, 1]))
        self.relogio.avancar(minutes=3)                                     # worker parado por 3 minutos
        atrasada = self.registrar_devida()
        self.assertEqual(atrasada.chave_idempotencia, chave_liberacao(replay_id, 3))
        [processada] = worker.run_once().leves
        self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:liberadas=2..3")
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("concluida", 3))  # última amostra: concluida (CA-051)
        self.assertEqual(self.indices(replay_id), [0, 1, 2, 3])
        self.assertEqual(len(self.indices(replay_id)), estado.cursor + 1)
        self.assertTrue(worker.run_once().ocioso)

    @rastreia("CA-037", "TOP-06.a")
    def test_worker_liberacao_repetida_nao_libera_de_novo(self):
        worker = self.novo_worker()
        replay_id = self.iniciado_pelo_worker(worker)
        self.relogio.avancar(seconds=60)
        primeira = self.registrar_devida()                                   # devida a 1
        self.relogio.avancar(seconds=70)
        segunda = self.registrar_devida()                                    # devida a 2
        ciclo = worker.run_once()
        self.assertEqual([(p.tarefa_id, p.estado, p.resultado_ref) for p in ciclo.leves], [
            (primeira.id, "concluida", f"replay:{replay_id}:liberadas=1..2"),
            (segunda.id, "concluida", f"replay:{replay_id}:liberadas=nenhuma")])
        revisao = self.estado(replay_id).revision
        self.assertEqual(self.indices(replay_id), [0, 1, 2])
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])
        self.assertTrue(worker.run_once().ocioso)
        self.assertEqual(self.estado(replay_id).revision, revisao)

    @rastreia("CA-037", "TOP-06.a")
    def test_worker_dois_workers_simultaneos_processam_cada_tarefa_uma_vez(self):
        worker_a = self.novo_worker(executor_id="worker-a")
        replay_id = self.iniciado_pelo_worker(worker_a)
        registradas = []
        for _ in range(3):                                                   # devidas 1, 2 e 3
            self.relogio.avancar(seconds=60)
            registradas.append(self.registrar_devida())
        worker_b = self.novo_worker(executor_id="worker-b", repos=self.criar_repos())
        ciclos: dict[str, CicloWorker] = {}
        barreira = threading.Barrier(2)

        def rodar(worker):
            barreira.wait()
            ciclos[worker.executor_id] = worker.run_once()

        linhas = [threading.Thread(target=rodar, args=(w,)) for w in (worker_a, worker_b)]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join(30)
        processadas = [p for ciclo in ciclos.values() for p in ciclo.leves]
        self.assertEqual(sorted(p.tarefa_id for p in processadas), sorted(t.id for t in registradas))
        self.assertTrue(all(p.estado == "concluida" and p.tentativas == 1 for p in processadas))
        self.assertEqual(self.indices(replay_id), [0, 1, 2, 3])               # nenhuma liberação duplicada
        self.assertEqual(self.estado(replay_id).state, "concluida")

    # -- erros: temporário com backoff, definitivo sem nova tentativa ---------------------------

    @rastreia("CA-037", "TOP-06.a")
    def test_worker_erro_temporario_nova_tentativa_com_backoff_e_recuperacao(self):
        replay_id = self.iniciado()
        worker = self.novo_worker(repos=self.repos_com_falhas(1))
        self.relogio.avancar(seconds=60)
        tarefa = self.registrar_devida()
        [falha] = worker.run_once().leves
        self.assertEqual((falha.estado, falha.tentativas), ("aguardando_nova_tentativa", 1))
        self.assertEqual(falha.erro, "RuntimeError: conexão perdida (simulada)")
        gravada = self.tarefa(tarefa.id)
        self.assertEqual(gravada.proxima_tentativa_em, self.relogio() + timedelta(seconds=10))
        self.assertEqual(self.indices(replay_id), [0])
        self.relogio.avancar(seconds=9)
        self.assertTrue(worker.run_once().ocioso)                            # backoff ainda não venceu
        self.relogio.avancar(seconds=1)
        [retomada] = worker.run_once().leves
        self.assertEqual((retomada.tarefa_id, retomada.estado, retomada.tentativas), (tarefa.id, "concluida", 2))
        self.assertEqual(self.indices(replay_id), [0, 1])
        self.assertEqual(self.estado(replay_id).state, "executando")

    @rastreia("CA-037", "TOP-06.a")
    def test_worker_tres_ticks_seguidos_com_falha_levam_a_execucao_a_falhou(self):
        replay_id = self.iniciado()
        worker = self.novo_worker(repos=self.repos_com_falhas(10))
        self.relogio.avancar(seconds=60)
        tarefa = self.registrar_devida()
        desfechos = []
        for espera in (0, 10, 20):                                           # backoff 10 s × 2ⁿ⁻¹
            self.relogio.avancar(seconds=espera)
            [processada] = worker.run_once().leves
            desfechos.append((processada.estado, processada.tentativas))
        self.assertEqual(desfechos, [("aguardando_nova_tentativa", 1), ("aguardando_nova_tentativa", 2),
                                     ("concluida", 3)])
        estado = self.estado(replay_id)
        self.assertEqual(estado.state, "falhou")
        self.assertIn("3 ticks seguidos com falha", estado.erro)
        self.assertIn(f"(tarefa {tarefa.id})", self.motivos(replay_id)[-1])
        self.assertEqual(self.indices(replay_id), [0])
        self.assertEqual([e.para for e in self.repos.tarefas.eventos(tarefa.id)],
                         ["pendente", "executando", "aguardando_nova_tentativa", "executando",
                          "aguardando_nova_tentativa", "executando", "concluida"])
        eventos = self.log.eventos()
        self.assertEqual(eventos.count("tarefa.nova_tentativa"), 2)
        self.assertEqual(eventos.count("replay.tick_falhou"), 3)
        self.assertLess(eventos.index("replay.falhou"), len(eventos) - 1 - eventos[::-1].index("tarefa.concluida"))

    def ultima_amostra_devida(self) -> tuple[str, AnalyticalTask]:
        """Execução com o cursor na penúltima amostra e a `liberacao_replay` da última (índice 3) registrada."""
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=120)
        self.assertEqual(self.servico.liberar(replay_id), (1, 2))
        self.relogio.avancar(seconds=60)
        tarefa = self.registrar_devida()
        self.assertEqual(tarefa.parametros["indice_devido"], self.preparacao.sample_count - 1)
        return replay_id, tarefa

    @rastreia("CA-042", "TNET3-09")
    def test_worker_ultima_amostra_com_dois_workers_terceira_tentativa_leva_a_execucao_a_falhou(self):
        """REV-M2.a, achado A4: com dois workers alternando as tentativas da mesma liberação, nenhum chegava a 3 na
        contagem do próprio processo e a execução ficava em `executando` para sempre na última amostra. A contagem
        usa as tentativas gravadas na fila: a terceira, de qualquer worker, leva a execução a `falhou`."""
        replay_id, tarefa = self.ultima_amostra_devida()
        repos = self.repos_com_falhas(10)
        primeiro = self.novo_worker(repos=repos, executor_id="worker-1")
        segundo = self.novo_worker(repos=repos, executor_id="worker-2")
        desfechos = []
        for worker, espera in ((primeiro, 0), (segundo, 10), (primeiro, 20)):
            self.relogio.avancar(seconds=espera)
            [processada] = worker.run_once().leves
            desfechos.append((processada.estado, processada.tentativas))
        self.assertEqual(desfechos, [("aguardando_nova_tentativa", 1), ("aguardando_nova_tentativa", 2),
                                     ("concluida", 3)])
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("falhou", 2))
        self.assertIn("3 ticks seguidos com falha", estado.erro)
        self.assertIn(f"(tarefa {tarefa.id})", self.motivos(replay_id)[-1])
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])  # terminal: nada mais a registrar

    @rastreia("CA-042", "TNET3-09")
    def test_worker_liberacao_esgotada_sem_falhou_o_agendador_leva_a_execucao_a_falhou(self):
        """REV-M2.a, achado A4: se o próprio `falhar` também falha, a liberação da última amostra esgota as tentativas
        e a chave devida não muda; o agendador, ao achar a tarefa dela em `falhou` com o índice ainda devido, leva a
        execução a `falhou` (DEC-041, item 4b) em vez de deixá-la em `executando` para sempre."""
        replay_id, tarefa = self.ultima_amostra_devida()
        worker = self.novo_worker(repos=self.repos_com_falhas(10, falhar_tambem=10))
        for espera in (0, 10, 20):
            self.relogio.avancar(seconds=espera)
            worker.run_once()
        gravada = self.tarefa(tarefa.id)
        self.assertEqual((gravada.estado, gravada.tentativas), ("falhou", 3))
        self.assertEqual(self.estado(replay_id).state, "executando")         # o worker não conseguiu gravar falhou
        self.relogio.avancar(seconds=60)
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])  # nenhuma tarefa nova: a chave é a mesma
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("falhou", 2))
        self.assertIn(f"liberação da amostra 3 terminou em falhou sem liberá-la (tarefa {tarefa.id}", estado.erro)
        self.assertIn(f"(tarefa {tarefa.id})", self.motivos(replay_id)[-1])
        self.assertIn("replay.falhou", self.log.eventos())
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])  # terminal: nada mais

    def test_worker_comando_incompativel_falha_sem_nova_tentativa_e_sem_efeito(self):
        replay_id = self.iniciado()
        revisao = self.estado(replay_id).revision
        pedido = self.servico.pedir(replay_id, "retomar", solicitado_por=OPERADOR)   # executando: não retoma
        [processada] = self.novo_worker().run_once().leves
        self.assertEqual((processada.tarefa_id, processada.estado, processada.tentativas),
                         (pedido.id, "falhou", 1))
        self.assertTrue(processada.erro.startswith("ErroDefinitivo: retomar recusado:"))
        gravada = self.tarefa(pedido.id)
        self.assertIsNone(gravada.proxima_tentativa_em)
        self.assertEqual((self.estado(replay_id).state, self.estado(replay_id).revision), ("executando", revisao))

    def test_worker_parametros_invalidos_ou_reproducao_inexistente_falham_sem_nova_tentativa(self):
        casos = {
            "inexistente": ("liberacao_replay", {"replay_id": "replay-inexistente", "indice_devido": 1},
                            "reprodução inexistente"),
            "sem replay_id": ("liberacao_replay", {"indice_devido": 1}, "'replay_id'"),
            "sem ação": ("controle_replay", {"replay_id": "replay-x", "solicitado_por": OPERADOR}, "'acao'"),
            "ação inválida": ("controle_replay", {"replay_id": "replay-x", "acao": "reiniciar",
                                                  "solicitado_por": OPERADOR}, "ação de controle desconhecida"),
        }
        tarefas = {}
        for nome, (tipo, parametros, _) in casos.items():
            tarefa = nova_tarefa(tipo, "interface", parametros, agora=self.relogio(),
                                 chave_idempotencia=f"teste:{nome}:{uuid.uuid4().hex}",
                                 prioridade=fila.PRIORIDADE_REPLAY)
            tarefas[nome] = self.repos.tarefas.enqueue(tarefa)[0]
        ciclo = self.novo_worker().run_once()
        self.assertEqual(len(ciclo.leves), len(casos))
        for nome, (_, _, trecho) in casos.items():
            with self.subTest(caso=nome):
                gravada = self.tarefa(tarefas[nome].id)
                self.assertEqual((gravada.estado, gravada.tentativas), ("falhou", 1))
                self.assertIn(trecho, gravada.erro_resumido)

    # -- posse perdida e pelo menos uma vez -----------------------------------------------------

    @rastreia("CA-041", "TOP-06.a")
    def test_worker_leve_reconciliada_durante_execucao_reexecutada_sem_efeito_duplicado(self):
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        chamadas = []

        def controle_lento(recursos, tarefa):
            chamadas.append(tarefa.tentativas)
            resultado = HANDLERS["controle_replay"](recursos, tarefa)
            if len(chamadas) == 1:                                           # demora: outro processo reconcilia
                self.relogio.avancar(seconds=31)
                self.assertEqual(self.criar_repos().tarefas.recover_abandoned(self.relogio(), PRAZO_ABANDONO),
                                 [tarefa.id])
            return resultado

        handlers = {**HANDLERS, "controle_replay": controle_lento}
        ciclo = self.novo_worker(handlers=handlers).run_once()
        self.assertEqual([(p.tarefa_id, p.estado, p.resultado_ref) for p in ciclo.leves],
                         [(pedido.id, "posse_perdida", None),
                          (pedido.id, "concluida", f"replay:{replay_id}:iniciar:ja_aplicado")])
        self.assertEqual(chamadas, [1, 2])
        # Reexecutado, o comando já aplicado por esta tarefa não é aplicado de novo: uma só transição de início.
        self.assertEqual([(t.de, t.para) for t in self.repos.replay.transicoes(replay_id)],
                         [(None, "pendente"), ("pendente", "executando")])
        self.assertEqual(self.indices(replay_id), [0])

    @rastreia("CA-041", "TOP-06.a")
    def test_worker_liberacao_reconciliada_durante_execucao_nao_duplica_liberacoes(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        tarefa = self.registrar_devida()
        chamadas = []

        def liberacao_lenta(recursos, tarefa_atual):
            chamadas.append(tarefa_atual.tentativas)
            resultado = HANDLERS["liberacao_replay"](recursos, tarefa_atual)
            if len(chamadas) == 1:
                self.relogio.avancar(seconds=31)
                self.criar_repos().tarefas.recover_abandoned(self.relogio(), PRAZO_ABANDONO)
            return resultado

        ciclo = self.novo_worker(handlers={**HANDLERS, "liberacao_replay": liberacao_lenta}).run_once()
        self.assertEqual([(p.tarefa_id, p.estado, p.resultado_ref) for p in ciclo.leves], [
            (tarefa.id, "posse_perdida", None),
            (tarefa.id, "concluida", f"replay:{replay_id}:liberadas=nenhuma")])
        self.assertEqual(self.indices(replay_id), [0, 1])
        self.assertEqual(self.tarefa(tarefa.id).tentativas, 2)

    # -- tarefa pesada no executor --------------------------------------------------------------

    def test_worker_sem_handler_nao_reivindica_tarefa_pesada(self):
        pesada = self.registrar_pesada()
        ciclo = self.novo_worker().run_once()
        self.assertTrue(ciclo.ocioso)
        self.assertEqual(self.tarefa(pesada.id).estado, "pendente")

    def test_worker_leves_passam_a_frente_e_pesada_roda_no_executor_inline(self):
        pesada = self.registrar_pesada()                                     # mais antiga, prioridade menor
        self.relogio.avancar(seconds=1)
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        vistos = []

        def simulacao(recursos, tarefa):
            vistos.append(self.estado(replay_id).state)
            return ResultadoTarefa(resultado_ref=f"cenario:{tarefa.parametros['cenario_id']}")

        worker = self.novo_worker(handlers={**HANDLERS, "simulacao": simulacao})
        primeiro = worker.run_once()
        self.assertEqual([p.tarefa_id for p in primeiro.leves], [pedido.id])
        self.assertEqual((primeiro.pesada, primeiro.pesada_iniciada), (None, pesada.id))
        self.assertEqual(vistos, ["executando"])                             # a leve rodou antes da pesada
        self.assertEqual(worker.pesada_em_curso, pesada.id)
        segundo = worker.run_once()
        self.assertEqual((segundo.pesada.tarefa_id, segundo.pesada.estado, segundo.pesada.resultado_ref),
                         (pesada.id, "concluida", "cenario:CEN-001"))
        self.assertIsNone(segundo.pesada_iniciada)
        self.assertIsNone(worker.pesada_em_curso)
        self.assertTrue(worker.run_once().ocioso)

    def test_worker_pesada_falha_temporaria_com_backoff_e_definitiva_sem_nova_tentativa(self):
        temporaria = self.registrar_pesada(cenario_id="CEN-T")
        self.relogio.avancar(seconds=1)
        definitiva = self.registrar_pesada(cenario_id="CEN-D")

        def simulacao(recursos, tarefa):
            if tarefa.parametros["cenario_id"] == "CEN-D":
                raise ErroDefinitivo("cenário inválido")
            raise OSError("disco cheio (simulado)")

        worker = self.novo_worker(handlers={**HANDLERS, "simulacao": simulacao})
        self.assertEqual(worker.run_once().pesada_iniciada, temporaria.id)
        ciclo = worker.run_once()
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.erro),
                         ("aguardando_nova_tentativa", "OSError: disco cheio (simulado)"))
        self.assertEqual(self.tarefa(temporaria.id).proxima_tentativa_em, self.relogio() + timedelta(seconds=10))
        self.assertEqual(ciclo.pesada_iniciada, definitiva.id)              # ocioso: inicia a próxima
        ciclo = worker.run_once()
        self.assertEqual((ciclo.pesada.tarefa_id, ciclo.pesada.estado, ciclo.pesada.erro),
                         (definitiva.id, "falhou", "ErroDefinitivo: cenário inválido"))
        self.assertIsNone(self.tarefa(definitiva.id).proxima_tentativa_em)

    @rastreia("CA-041", "TOP-06.a")
    def test_worker_pesada_heartbeat_renovado_e_recusado_interrompe_o_executor(self):
        pesada = self.registrar_pesada()
        executor = ExecutorManual()
        worker = self.novo_worker(executor=executor, handlers={**HANDLERS, "simulacao": lambda r, t: None})
        self.assertEqual(worker.run_once().pesada_iniciada, pesada.id)
        inicio = self.relogio()
        self.relogio.avancar(seconds=4)
        self.assertTrue(worker.run_once().ocioso)
        self.assertEqual(self.tarefa(pesada.id).heartbeat_em, inicio)        # antes de heartbeat_s (5 s)
        self.relogio.avancar(seconds=1)
        worker.run_once()
        self.assertEqual(self.tarefa(pesada.id).heartbeat_em, self.relogio())
        self.relogio.avancar(seconds=31)                                     # o worker "travou"
        self.assertEqual(self.criar_repos().tarefas.recover_abandoned(self.relogio(), PRAZO_ABANDONO), [pesada.id])
        ciclo = worker.run_once()
        self.assertEqual((ciclo.pesada.tarefa_id, ciclo.pesada.estado), (pesada.id, "posse_perdida"))
        self.assertTrue(executor.interrompido)
        self.assertEqual(ciclo.pesada_iniciada, pesada.id)                  # volta à fila e é retomada
        self.assertEqual(executor.iniciadas, [pesada.id, pesada.id])
        self.assertEqual(self.tarefa(pesada.id).tentativas, 2)

    # -- limite de execução da pesada (TOP-06.b) ------------------------------------------------

    def test_worker_pesada_excede_limite_interrompe_executor_e_falha_com_backoff(self):
        pesada = self.registrar_pesada(limite_execucao_s=120)
        executor = ExecutorManual()
        worker = self.novo_worker(executor=executor, handlers={**HANDLERS, "simulacao": lambda r, t: None})
        self.assertEqual(worker.run_once().pesada_iniciada, pesada.id)
        self.relogio.avancar(seconds=120)                                    # no limite: ainda não excedido
        self.assertIsNone(worker.run_once().pesada)
        self.assertFalse(executor.interrompido)
        self.assertEqual(self.tarefa(pesada.id).heartbeat_em, self.relogio())
        self.relogio.avancar(seconds=1)
        ciclo = worker.run_once()
        self.assertTrue(executor.interrompido)                              # kill do filho no SubprocessExecutor
        self.assertEqual((ciclo.pesada.tarefa_id, ciclo.pesada.estado, ciclo.pesada.erro),
                         (pesada.id, "aguardando_nova_tentativa", "limite de execução excedido (120 s)"))
        self.assertIsNone(ciclo.pesada_iniciada)                            # backoff: só depois de 10 s
        self.assertEqual(self.tarefa(pesada.id).proxima_tentativa_em, self.relogio() + timedelta(seconds=10))
        self.assertIn("tarefa.limite_excedido", self.log.eventos())
        self.relogio.avancar(seconds=10)
        self.assertEqual(worker.run_once().pesada_iniciada, pesada.id)      # nova tentativa, limite contado de novo
        self.assertEqual(self.tarefa(pesada.id).tentativas, 2)
        self.relogio.avancar(seconds=120)
        self.assertIsNone(worker.run_once().pesada)

    def test_worker_pesada_sem_limite_nao_e_interrompida(self):
        pesada = self.registrar_pesada()                                     # limite_execucao_s = None
        executor = ExecutorManual()
        worker = self.novo_worker(executor=executor, handlers={**HANDLERS, "simulacao": lambda r, t: None})
        self.assertEqual(worker.run_once().pesada_iniciada, pesada.id)
        for _ in range(3):
            self.relogio.avancar(hours=1)
            self.assertIsNone(worker.run_once().pesada)
        self.assertFalse(executor.interrompido)
        self.assertEqual(self.tarefa(pesada.id).estado, "executando")
        executor.estado = EstadoExecucao(situacao="concluida", tarefa_id=pesada.id,
                                         resultado=ResultadoTarefa(resultado_ref="cenario:longo"))
        self.assertEqual(worker.run_once().pesada.estado, "concluida")


# --------------------------------------------------------------------------------------------------
# Memória


class WorkerMemoriaTests(ContratoWorker, unittest.TestCase):
    """`ContratoWorker` contra `RepositoriosMemoria` (replay e fila no mesmo armazenamento) e `InlineExecutor`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.relogio())
            self._repos_memoria.preparacoes.importar(self.preparacao)
        return self._repos_memoria

    def test_memoria_worker_com_contexto_da_raiz_de_composicao(self):
        """O contexto do perfil `memoria` (`criar_contexto`) serve ao worker; sem `recursos`, o replay usa o
        relógio do repositório (`relogio_replay=None`)."""
        from src.bootstrap import criar_contexto

        contexto = criar_contexto(self.config, relogio=self.relogio, repos=self.repos)
        recursos = montar_recursos(contexto)
        worker = Worker(contexto, InlineExecutor(recursos, HANDLERS), executor_id="worker-raiz",
                        relogio=self.relogio)
        replay_id = self.criar()
        self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        [processada] = worker.run_once().leves
        self.assertEqual(processada.estado, "concluida")
        self.assertEqual(self.estado(replay_id).started_at, self.relogio())


# --------------------------------------------------------------------------------------------------
# SubprocessExecutor real (TOP-06.b)


class WorkerSubprocessoTests(unittest.TestCase):
    """`Worker` com o `SubprocessExecutor` real: filho `spawn`, `Pipe`, limite, kill e filho reiniciado."""

    PRAZO_S = 60.0                     # espera máxima por um filho real (spawn e imports no Windows)

    def setUp(self):
        self.relogio = RelogioFalso(INICIO)
        temporario = tempfile.TemporaryDirectory(prefix="aquagraph-top06b-")
        self.addCleanup(temporario.cleanup)
        base = Path(temporario.name)
        self.dir_tarefas, self.dir_logs = base / "tarefas", base / "logs"
        self.dir_tarefas.mkdir()
        self.contexto = contexto_memoria(relogio=self.relogio)
        self.log = CapturaLog()
        logger = logging.getLogger("aquagraph")
        antes = (logger.level, logger.propagate)
        logger.addHandler(self.log)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False

        def restaurar():
            logger.removeHandler(self.log)
            logger.level, logger.propagate = antes

        self.addCleanup(restaurar)

    # -- auxiliares ----------------------------------------------------------------------------

    def novo_executor(self, fabrica=None) -> SubprocessExecutor:
        executor = SubprocessExecutor(diretorio_logs=self.dir_logs,
                                      fabrica=fabrica or functools.partial(fabrica_de_teste, str(self.dir_tarefas)))
        self.addCleanup(executor.encerrar)              # antes da limpeza do diretório (ordem inversa)
        return executor

    def novo_worker(self, executor) -> Worker:
        return Worker(self.contexto, executor, executor_id="worker-1", relogio=self.relogio,
                      handlers={**HANDLERS, "simulacao": simulacao_no_filho})

    def publicar(self, tarefa) -> None:
        """O que o filho lê pela porta (`get`) para este `tarefa_id`."""
        (self.dir_tarefas / f"{tarefa.id}.pickle").write_bytes(pickle.dumps(tarefa))

    def registrar(self, modo, *, limite_execucao_s=None, **parametros) -> AnalyticalTask:
        tarefa = nova_tarefa("simulacao", "interface", {"modo": modo, **parametros}, agora=self.relogio(),
                             chave_idempotencia=f"simulacao:teste:{uuid.uuid4().hex}")
        registrada, criada = self.contexto.repos.tarefas.enqueue(tarefa, limite_execucao_s=limite_execucao_s)
        self.assertTrue(criada)
        self.publicar(registrada)
        return registrada

    def ate_desfecho(self, worker, tarefa_id) -> CicloWorker:
        """Ciclos do worker (tempo real; o relógio injetado parado) até a pesada `tarefa_id` ter desfecho."""
        prazo = time.monotonic() + self.PRAZO_S
        while time.monotonic() < prazo:
            ciclo = worker.run_once()
            if ciclo.pesada is not None and ciclo.pesada.tarefa_id == tarefa_id:
                return ciclo
            time.sleep(0.05)
        self.fail(f"sem desfecho da tarefa {tarefa_id} em {self.PRAZO_S} s")

    def linhas_do_log(self, pid) -> list[dict]:
        arquivo = arquivo_log_do_filho(self.dir_logs, pid)
        if not arquivo.is_file():
            return []
        return [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines() if linha.strip()]

    def ate_o_filho_receber(self, pid, tarefa_id) -> None:
        prazo = time.monotonic() + self.PRAZO_S
        while time.monotonic() < prazo:
            if any(linha.get("evento") == "tarefa.iniciada" and linha.get("tarefa_id") == tarefa_id
                   for linha in self.linhas_do_log(pid)):
                return
            time.sleep(0.05)
        self.fail(f"o filho {pid} não recebeu a tarefa {tarefa_id} em {self.PRAZO_S} s")

    # -- testes --------------------------------------------------------------------------------

    def test_subprocesso_pesada_executada_no_filho_reutilizado_com_log_proprio(self):
        executor = self.novo_executor()
        self.assertIsInstance(executor, Executor)
        pid_filho = executor.pid
        self.assertNotEqual(pid_filho, os.getpid())
        worker = self.novo_worker(executor)
        primeira = self.registrar("ok", marca="da-fila")
        # Pelo Pipe vai só o ID: o filho lê a tarefa pela porta e vê o que está lá, não o que o pai reivindicou.
        self.publicar(replace(primeira, parametros={"modo": "ok", "marca": "lida-pelo-filho"}))
        self.assertEqual(worker.run_once().pesada_iniciada, primeira.id)
        ciclo = self.ate_desfecho(worker, primeira.id)
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.resultado_ref),
                         ("concluida", f"filho:{pid_filho}:lida-pelo-filho"))
        segunda = self.registrar("ok", marca="segunda")
        ciclo = self.ate_desfecho(worker, segunda.id)
        self.assertEqual(ciclo.pesada.resultado_ref, f"filho:{pid_filho}:segunda")   # o mesmo filho, reutilizado
        self.assertEqual((executor.pid, executor.reinicios), (pid_filho, 0))
        for tarefa in (primeira, segunda):
            self.assertEqual(self.contexto.repos.tarefas.get(tarefa.id).estado, "concluida")
        # Log próprio do filho: um arquivo com o pid dele, com as duas tarefas; nenhum arquivo do pai.
        self.assertEqual(sorted(p.name for p in self.dir_logs.iterdir()), [f"worker-filho-{pid_filho}.log"])
        executadas = [(linha["tarefa_id"], linha["situacao"]) for linha in self.linhas_do_log(pid_filho)
                      if linha.get("evento") == "tarefa.executada"]
        self.assertEqual(executadas, [(primeira.id, "concluida"), (segunda.id, "concluida")])
        self.assertTrue(all(linha["pid"] == pid_filho and linha["componente"] == "worker-filho"
                            for linha in self.linhas_do_log(pid_filho)))

    def test_subprocesso_pesada_excede_limite_filho_morto_e_reiniciado(self):
        executor = self.novo_executor()
        worker = self.novo_worker(executor)
        longa = self.registrar("dormir", segundos=300, limite_execucao_s=120)
        self.assertEqual(worker.run_once().pesada_iniciada, longa.id)
        antigo, pid_antigo = executor.processo, executor.pid
        self.ate_o_filho_receber(pid_antigo, longa.id)                     # o filho está executando a tarefa
        self.relogio.avancar(seconds=120)
        self.assertIsNone(worker.run_once().pesada)                        # no limite: segue
        self.assertTrue(antigo.is_alive())
        self.relogio.avancar(seconds=1)
        ciclo = worker.run_once()
        self.assertEqual((ciclo.pesada.tarefa_id, ciclo.pesada.estado, ciclo.pesada.erro),
                         (longa.id, "aguardando_nova_tentativa", "limite de execução excedido (120 s)"))
        self.assertFalse(antigo.is_alive())                                 # terminate()/kill do filho
        self.assertIsNotNone(antigo.exitcode)
        self.assertNotEqual(antigo.exitcode, 0)
        self.assertNotEqual(executor.pid, pid_antigo)                       # filho novo
        self.assertTrue(executor.processo.is_alive())
        self.assertEqual(executor.reinicios, 1)
        self.assertEqual(self.contexto.repos.tarefas.get(longa.id).proxima_tentativa_em,
                         self.relogio() + timedelta(seconds=10))
        eventos = self.log.eventos()
        self.assertIn("tarefa.limite_excedido", eventos)
        self.assertIn("executor.filho_reiniciado", eventos)
        self.assertNotIn(longa.id, [linha.get("tarefa_id") for linha in self.linhas_do_log(pid_antigo)
                                    if linha.get("evento") == "tarefa.executada"])   # não terminou no filho
        depois = self.registrar("ok", marca="depois-do-kill")
        ciclo = self.ate_desfecho(worker, depois.id)
        self.assertEqual(ciclo.pesada.resultado_ref, f"filho:{executor.pid}:depois-do-kill")

    @rastreia("CA-041", "TOP-06.b")
    def test_subprocesso_filho_que_cai_falha_com_backoff_e_e_reiniciado(self):
        executor = self.novo_executor()
        worker = self.novo_worker(executor)
        pid_antigo = executor.pid
        tarefa = self.registrar("cair")
        ciclo = self.ate_desfecho(worker, tarefa.id)
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.tentativas), ("aguardando_nova_tentativa", 1))
        self.assertEqual(ciclo.pesada.erro, "processo filho terminou inesperadamente (exitcode 3)")
        self.assertNotEqual(executor.pid, pid_antigo)
        self.assertEqual(executor.reinicios, 1)
        self.assertIn("executor.filho_reiniciado", self.log.eventos())
        # Corrigida a causa, a nova tentativa (depois do backoff) roda no filho novo.
        self.publicar(replace(tarefa, parametros={"modo": "ok", "marca": "nova-tentativa"}))
        self.relogio.avancar(seconds=10)
        ciclo = self.ate_desfecho(worker, tarefa.id)
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.tentativas, ciclo.pesada.resultado_ref),
                         ("concluida", 2, f"filho:{executor.pid}:nova-tentativa"))

    def test_subprocesso_erros_do_handler_no_filho_temporario_e_definitivo_sem_reiniciar(self):
        executor = self.novo_executor()
        worker = self.novo_worker(executor)
        temporaria = self.registrar("erro")
        self.relogio.avancar(seconds=1)
        definitiva = self.registrar("definitivo")
        ciclo = self.ate_desfecho(worker, temporaria.id)
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.erro),
                         ("aguardando_nova_tentativa", "OSError: disco cheio (simulado no filho)"))
        ciclo = self.ate_desfecho(worker, definitiva.id)
        self.assertEqual((ciclo.pesada.estado, ciclo.pesada.erro),
                         ("falhou", "ErroDefinitivo: cenário inválido (no filho)"))
        self.assertIsNone(self.contexto.repos.tarefas.get(definitiva.id).proxima_tentativa_em)
        self.assertEqual(executor.reinicios, 0)                             # exceção do handler não derruba o filho

    def test_subprocesso_fabrica_que_falha_vira_falha_temporaria_e_o_filho_sai(self):
        executor = self.novo_executor(fabrica=fabrica_que_falha)
        worker = self.novo_worker(executor)
        antigo = executor.processo
        tarefa = self.registrar("ok")
        ciclo = self.ate_desfecho(worker, tarefa.id)
        self.assertEqual(ciclo.pesada.estado, "aguardando_nova_tentativa")
        self.assertEqual(ciclo.pesada.erro,
                         "contexto do filho indisponível: RuntimeError: banco indisponível (simulado)")
        antigo.join(self.PRAZO_S)
        self.assertEqual(antigo.exitcode, 0)                                # sai para o pai subir outro
        self.relogio.avancar(seconds=10)
        ciclo = self.ate_desfecho(worker, tarefa.id)                        # nova tentativa: filho novo
        self.assertEqual(ciclo.pesada.estado, "aguardando_nova_tentativa")
        self.assertGreaterEqual(executor.reinicios, 1)
        self.assertNotEqual(executor.processo, antigo)

    def test_subprocesso_encerrar_para_o_filho_e_recusa_novas_tarefas(self):
        executor = self.novo_executor()
        processo = executor.processo
        executor.encerrar()
        self.assertFalse(processo.is_alive())
        self.assertEqual(processo.exitcode, 0)                              # pedido de parada, sem kill
        tarefa = nova_tarefa("simulacao", "interface", {}, chave_idempotencia="k", agora=self.relogio())
        with self.assertRaisesRegex(RuntimeError, "encerrado"):
            executor.iniciar(tarefa)
        executor.encerrar()                                                 # idempotente


# --------------------------------------------------------------------------------------------------
# Peças: handlers, executor e validação


class PecasWorkerTests(unittest.TestCase):
    def test_handlers_tabela_tem_as_leves_do_replay_e_e_imutavel(self):
        self.assertEqual(set(HANDLERS), set(fila.TIPOS_LEVES))
        with self.assertRaises(TypeError):
            HANDLERS["simulacao"] = lambda r, t: None
        self.assertIs(conferir_handlers(HANDLERS)["liberacao_replay"], HANDLERS["liberacao_replay"])

    def test_handlers_conferencia_recusa_tipo_fora_do_contrato_leve_ausente_e_nao_chamavel(self):
        with self.assertRaisesRegex(ValueError, "fora do contrato"):
            conferir_handlers({**HANDLERS, "reconciliar": lambda r, t: None})
        with self.assertRaisesRegex(ValueError, "leves sem handler"):
            conferir_handlers({"liberacao_replay": HANDLERS["liberacao_replay"]})
        with self.assertRaises(TypeError):
            conferir_handlers({**HANDLERS, "simulacao": "não chamável"})

    def test_handlers_referencia_do_replay_por_faixa_de_indices(self):
        self.assertEqual(referencia_replay("replay-1", ()), "replay:replay-1:liberadas=nenhuma")
        self.assertEqual(referencia_replay("replay-1", (2, 3, 4)), "replay:replay-1:liberadas=2..4")
        self.assertEqual(referencia_replay("replay-1", (0,), "iniciar"), "replay:replay-1:iniciar:liberadas=0..0")

    def test_handlers_montar_recursos_exige_repos_e_usa_relogio_unico_por_padrao(self):
        with self.assertRaisesRegex(TypeError, "repos"):
            montar_recursos(SimpleNamespace())
        contexto = contexto_memoria()
        recursos = montar_recursos(contexto)
        self.assertIsInstance(recursos, RecursosTarefas)
        self.assertIs(recursos.contexto, contexto)
        self.assertIsNone(recursos.replay._relogio)                         # clock_timestamp() no PostgreSQL

    def test_executor_inline_entrega_estado_terminal_uma_vez_e_recusa_ocupado(self):
        recursos = montar_recursos(contexto_memoria())
        executor = InlineExecutor(recursos, {**HANDLERS, "simulacao": lambda r, t: ResultadoTarefa(resultado_ref="x")})
        self.assertIsInstance(executor, Executor)
        self.assertEqual(executor.consultar().situacao, "ocioso")
        tarefa = nova_tarefa("simulacao", "interface", {}, chave_idempotencia="k", agora=contexto_memoria().relogio())
        executor.iniciar(tarefa)
        with self.assertRaisesRegex(RuntimeError, "ocupado"):
            executor.iniciar(tarefa)
        estado = executor.consultar()
        self.assertEqual((estado.situacao, estado.tarefa_id, estado.resultado), ("concluida", tarefa.id,
                                                                                 ResultadoTarefa(resultado_ref="x")))
        self.assertEqual(executor.consultar().situacao, "ocioso")           # entregue uma vez
        executor.iniciar(tarefa)
        executor.interromper()
        self.assertEqual(executor.consultar().situacao, "ocioso")

    def test_executor_handler_ausente_ou_resultado_errado_falha_definitivo(self):
        recursos = montar_recursos(contexto_memoria())
        tarefa = nova_tarefa("simulacao", "interface", {}, chave_idempotencia="k", agora=contexto_memoria().relogio())
        executor = InlineExecutor(recursos, HANDLERS)
        executor.iniciar(tarefa)
        estado = executor.consultar()
        self.assertEqual((estado.situacao, estado.definitivo, estado.erro),
                         ("falhou", True, "sem handler para o tipo simulacao"))
        executor = InlineExecutor(recursos, {**HANDLERS, "simulacao": lambda r, t: "ok"})
        executor.iniciar(tarefa)
        self.assertTrue(executor.consultar().definitivo)

    def test_executor_estado_e_resumo_de_erro_coerentes(self):
        with self.assertRaises(ValueError):
            EstadoExecucao(situacao="concluida", tarefa_id="t")
        with self.assertRaises(ValueError):
            EstadoExecucao(situacao="falhou", tarefa_id="t")
        with self.assertRaises(ValueError):
            EstadoExecucao(situacao="ocioso", tarefa_id="t")
        resumo = resumo_erro(RuntimeError("linha 1\nlinha 2  " + "x" * 1000))
        self.assertTrue(resumo.startswith("RuntimeError: linha 1 linha 2 x"))
        self.assertEqual(len(resumo), LIMITE_ERRO)
        self.assertNotIn("\n", resumo)

    def test_executor_subprocesso_construcao_recusa_argumentos_invalidos_sem_subir_filho(self):
        with self.assertRaises(ValueError):
            SubprocessExecutor(diretorio_logs=" ")
        with self.assertRaises(TypeError):
            SubprocessExecutor(diretorio_logs=tempfile.gettempdir(), fabrica="não chamável")
        with self.assertRaises(ValueError):
            SubprocessExecutor(diretorio_logs=tempfile.gettempdir(), prazo_encerramento_s=0)

    def test_executor_subprocesso_fabrica_padrao_recusa_perfil_memoria(self):
        ambiente = {"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "memoria",
                    "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes")}
        sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"
        with self.assertRaisesRegex(RuntimeError, "InlineExecutor"):
            recursos_do_filho(ambiente, sem_env)

    def test_worker_construcao_recusa_argumentos_invalidos(self):
        contexto = contexto_memoria()
        recursos = montar_recursos(contexto)
        executor = InlineExecutor(recursos, HANDLERS)
        relogio = contexto.relogio
        casos = {
            "executor_id vazio": (ValueError, dict(executor=executor, executor_id=" ", relogio=relogio)),
            "relógio não chamável": (TypeError, dict(executor=executor, executor_id="w", relogio=None)),
            "executor sem protocolo": (TypeError, dict(executor=object(), executor_id="w", relogio=relogio)),
            "limite de leves zero": (ValueError, dict(executor=executor, executor_id="w", relogio=relogio,
                                                      limite_leves_por_ciclo=0)),
            "handlers sem leve": (ValueError, dict(executor=executor, executor_id="w", relogio=relogio,
                                                   handlers={})),
        }
        for nome, (erro, argumentos) in casos.items():
            with self.subTest(caso=nome), self.assertRaises(erro):
                executor_arg = argumentos.pop("executor")
                Worker(contexto, executor_arg, **argumentos)

    def test_worker_relogio_sem_timezone_recusado_no_ciclo(self):
        from datetime import datetime

        contexto = contexto_memoria()
        recursos = montar_recursos(contexto)
        worker = Worker(contexto, InlineExecutor(recursos, HANDLERS), executor_id="w",
                        relogio=lambda: datetime(2026, 11, 3, 12, 0))
        with self.assertRaisesRegex(ValueError, "timezone"):
            worker.run_once()


# --------------------------------------------------------------------------------------------------
# Processo do worker (TOP-06.d): run_forever, main e a montagem pela raiz de composição


def ambiente_processo(**variaveis) -> dict:
    """Configuração do processo só destas variáveis (nunca `os.environ` nem o `implement/.env`)."""
    return {"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
            **variaveis}


class WorkerFalso:
    """Worker de `main()` nos testes: registra o `parar` recebido e devolve na hora."""

    executor_id = "worker-falso"

    def __init__(self) -> None:
        self.parar_recebido = None

    def run_forever(self, parar=None):
        self.parar_recebido = parar


class WorkerProcessoTests(unittest.TestCase):
    """`run_forever` e `main()` sem banco: laço até o `parar`, ciclo com erro registrado, saídas 0 e 1."""

    def setUp(self):
        self.log = CapturaLog()
        self._logger = logging.getLogger("aquagraph")
        self._logger_antes = (self._logger.level, self._logger.propagate)
        self._logger.addHandler(self.log)
        self._logger.setLevel(logging.DEBUG)
        self._logger.propagate = False

    def tearDown(self):
        self._logger.removeHandler(self.log)
        self._logger.level, self._logger.propagate = self._logger_antes

    def test_worker_run_forever_repete_ciclos_ate_parar_e_ciclo_com_erro_nao_derruba(self):
        contexto = contexto_memoria()
        worker = Worker(contexto, InlineExecutor(montar_recursos(contexto), HANDLERS), executor_id="worker-laco",
                        relogio=contexto.relogio, intervalo_s=0.01)
        parar, ciclos = threading.Event(), []
        original = worker.run_once

        def ciclo():
            ciclos.append(time.monotonic())
            if len(ciclos) == 2:
                raise ConnectionError("banco indisponível (simulado)")
            if len(ciclos) == 4:
                parar.set()
            return original()

        worker.run_once = ciclo
        fio = threading.Thread(target=worker.run_forever, args=(parar,), daemon=True)
        fio.start()
        fio.join(10)
        self.assertFalse(fio.is_alive(), "run_forever não parou com o evento")
        self.assertEqual(len(ciclos), 4)                                   # o erro do 2º ciclo não derrubou o laço
        falhas = [r for r in self.log.registros if getattr(r, "evento", None) == "worker.ciclo_falhou"]
        self.assertEqual(len(falhas), 1)
        self.assertIn("ConnectionError", falhas[0].erro)
        self.assertEqual(self.log.eventos()[0], "worker.iniciado")

    def test_worker_main_roda_ate_parar_e_encerra_a_montagem(self):
        falso, encerrados, configs = WorkerFalso(), [], []

        def montar(config):
            configs.append(config)
            return falso, lambda: encerrados.append(True)

        parar = threading.Event()
        codigo = main(ambiente=ambiente_processo(AQUAGRAPH_PERSISTENCIA="memoria"), arquivo_env=SEM_ENV,
                      montar=montar, parar=parar)
        self.assertEqual(codigo, SAIDA_OK)
        self.assertIs(falso.parar_recebido, parar)
        self.assertEqual(encerrados, [True])                               # filho e engine liberados ao sair
        self.assertEqual(configs[0].persistencia, "memoria")
        self.assertIn("worker.parado", self.log.eventos())

    def test_worker_main_ctrl_c_para_com_saida_0_e_encerra_a_montagem(self):
        class WorkerInterrompido(WorkerFalso):
            def run_forever(self, parar=None):
                raise KeyboardInterrupt

        encerrados = []
        codigo = main(ambiente=ambiente_processo(AQUAGRAPH_PERSISTENCIA="memoria"), arquivo_env=SEM_ENV,
                      montar=lambda config: (WorkerInterrompido(), lambda: encerrados.append(True)))
        self.assertEqual((codigo, encerrados), (SAIDA_OK, [True]))
        self.assertIn("worker.parada_pedida", self.log.eventos())

    def test_worker_main_sem_postgres_configuracao_invalida_ou_montagem_impossivel_sai_com_1(self):
        def montagem_impossivel(config):
            raise NotImplementedError("montagem indisponível (simulada)")

        casos = (
            (ambiente_processo(AQUAGRAPH_PERSISTENCIA="memoria"), None, "AQUAGRAPH_PERSISTENCIA=postgres"),
            (ambiente_processo(AQUAGRAPH_PERFIL="inexistente"), None, "AQUAGRAPH_PERFIL"),
            (ambiente_processo(AQUAGRAPH_PERSISTENCIA="memoria"), montagem_impossivel, "montagem indisponível"),
        )
        for variaveis, montar, mensagem in casos:
            with self.subTest(mensagem=mensagem):
                erros = io.StringIO()
                with contextlib.redirect_stderr(erros):
                    codigo = main(ambiente=variaveis, arquivo_env=SEM_ENV, montar=montar,
                                  parar=threading.Event())
                self.assertEqual(codigo, SAIDA_ERRO)
                self.assertIn(mensagem, erros.getvalue())
        self.assertNotIn("worker.iniciado", self.log.eventos())

    def test_worker_identificador_do_executor_tem_maquina_e_pid(self):
        self.assertEqual(identificador_executor(), f"worker-{socket.gethostname()}-{os.getpid()}")


class WorkerProcessoPostgresTests(CasoPostgres):
    """`main()` com a montagem padrão (`montar_pela_raiz`) contra o `aquagraph_test` (schema temporário): o contexto
    do perfil `postgres` da raiz de composição com o papel `aquagraph_worker`, o `SubprocessExecutor` real e o laço
    `run_forever` — o `iniciar` pedido é aplicado pelo worker e, ao parar, o filho e o engine são liberados (o
    `CasoPostgres` confere que as conexões voltam ao número inicial).

    Classe com PostgreSQL apesar do nome do arquivo sem o prefixo `test_pg_` (`docs/testing.md` §2), como a
    `AgendadorPostgresTests` do `test_scheduler.py`: verifica o ponto de entrada do worker, que é deste arquivo."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            from src.persistence.postgres.engine import criar_engine
            from src.persistence.postgres.replay import PreparacoesPostgres

            cls.preparacao = preparacao_de_teste()
            engine = criar_engine(replace(cls.banco, papel="aquagraph_prep"))
            try:
                PreparacoesPostgres(engine).importar(cls.preparacao)
            finally:
                engine.dispose()
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise

    def test_pg_worker_main_pela_raiz_aplica_o_iniciar_e_libera_conexoes_ao_parar(self):
        """Sem `@rastreia` (REV-M2.a, achado A7): não verifica o CA-039 (rotinas agendadas sem navegador e sem se
        multiplicar), que fica com os testes do agendador; e o decorador exige um alvo, não aceita só a TOP-06.d."""
        import sqlalchemy as sa

        from src.persistence.postgres.replay import ReplayLeituraPostgres, ReplayPostgres
        from src.persistence.postgres.tarefas import TarefasPostgres
        from src.services.replay_service import ReplayService

        engine = self.novo_engine(papel="aquagraph_worker")
        repos = SimpleNamespace(replay=ReplayPostgres(engine), replay_leitura=ReplayLeituraPostgres(engine),
                                tarefas=TarefasPostgres(engine))
        servico = ReplayService(repos)                                       # relógio único do banco
        replay_id = servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        pedido = servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        diretorio = Path(tempfile.mkdtemp(prefix="aquagraph-worker-main-"))
        variaveis = {
            "AQUAGRAPH_PERFIL": "dev", "AQUAGRAPH_PERSISTENCIA": "postgres",
            "AQUAGRAPH_DB_HOST": self.banco.host, "AQUAGRAPH_DB_PORTA": str(self.banco.porta),
            "AQUAGRAPH_DB_NOME": self.banco.nome, "AQUAGRAPH_DB_SCHEMA": self.schema,
            "AQUAGRAPH_DB_USUARIO": self.banco.usuario, "PGPASSFILE": str(self.banco.pgpassfile),
            "AQUAGRAPH_DIR_DADOS": str(diretorio), "AQUAGRAPH_WORKER_INTERVALO_S": "0.2",
        }
        parar, resultado = threading.Event(), {}
        fio = threading.Thread(target=lambda: resultado.setdefault(
            "codigo", main(ambiente=variaveis, arquivo_env=SEM_ENV, parar=parar)), daemon=True)
        fio.start()
        try:
            limite = time.monotonic() + 60
            while repos.tarefas.get(pedido.id).estado != "concluida" and time.monotonic() < limite:
                time.sleep(0.1)
            concluida = repos.tarefas.get(pedido.id)
            self.assertEqual(concluida.estado, "concluida")
            self.assertTrue(concluida.executor_id.startswith("worker-"))
            estado = servico.estado(replay_id)
            self.assertEqual((estado.state, estado.cursor), ("executando", 0))
            with self.novo_engine().connect() as conexao:                     # o worker conecta com o seu nome
                nomes = conexao.execute(sa.text(
                    "SELECT count(*) FROM pg_stat_activity WHERE application_name = 'aquagraph-worker'")).scalar_one()
            self.assertGreaterEqual(nomes, 1)
            # O filho do executor nasce com o worker e cria o próprio log ao subir; espera-se por ele ANTES de parar,
            # para a conferência não depender do tempo de partida do processo filho (achado A7).
            limite = time.monotonic() + 60
            while not list((diretorio / "logs").glob("worker-filho-*.log")) and time.monotonic() < limite:
                time.sleep(0.1)
            self.assertTrue(list((diretorio / "logs").glob("worker-filho-*.log")),
                            "o filho do executor não criou o log em DIR_DADOS/logs")
        finally:
            parar.set()
            fio.join(60)
            servico.aplicar_controle(replay_id, "encerrar", solicitado_por="limpeza-do-teste")
        self.assertFalse(fio.is_alive(), "o worker não parou")
        self.assertEqual(resultado.get("codigo"), SAIDA_OK)


if __name__ == "__main__":
    unittest.main()
