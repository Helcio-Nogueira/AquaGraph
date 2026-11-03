"""TOP-06.a (cap. 2 §2.5.6, §2.5.3 e §2.6.7; `contracts/README.md` §5.4 v2; DEC-041, itens 3 e 4; DEC-042; CA-019,
CA-037, CA-041): handlers, `InlineExecutor` e `Worker.run_once` com as tarefas leves do replay.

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
- posse perdida (tarefa reconciliada como abandonada enquanto rodava): o worker registra e segue, e a tarefa é
  reexecutada sem efeito duplicado (pelo menos uma vez);
- a tarefa pesada: sem handler, não é reivindicada; com handler, roda no executor depois das leves, com heartbeat,
  conclusão e falha com backoff; heartbeat recusado interrompe o executor.

Mais, só aqui: `InlineExecutor`, `EstadoExecucao`, a tabela `HANDLERS` e a validação dos argumentos.
A preparação é o recorte de 4 amostras de `test_replay_service.py` (dado de teste, não mock do produto).
"""

from datetime import timedelta
import logging
import threading
from types import SimpleNamespace
import unittest
import uuid

from apoio import contexto_memoria, rastreia
from src.bootstrap import ContextoAplicacao
from src.domain import tarefas as fila
from src.domain.tarefas import AnalyticalTask, nova_tarefa
from src.persistence.memory import RepositoriosMemoria
from src.services.replay_service import MOTIVO_LIBERACAO, chave_liberacao
from src.tasks.executor import EstadoExecucao, Executor, InlineExecutor, LIMITE_ERRO, resumo_erro
from src.tasks.handlers import (
    HANDLERS, ErroDefinitivo, RecursosTarefas, ResultadoTarefa, conferir_handlers, montar_recursos,
    referencia_replay,
)
from src.tasks.worker import CicloWorker, Worker
from test_replay_service import OPERADOR, ApoioReplay, preparacao_de_teste


PRAZO_ABANDONO = timedelta(seconds=30)            # cap. 2 §2.5.6


class ReplayComFalhas:
    """Envolve um `ReplayRepository`: os próximos `falhas` ticks (`motivo = liberacao_replay`) levantam erro de
    banco simulado antes de qualquer gravação; as demais operações (comandos, medição, `falhar`) passam."""

    def __init__(self, replay, falhas: int) -> None:
        self._replay = replay
        self.falhas = falhas

    def aplicar(self, replay_id, transicao, *, agora=None, motivo, tarefa_id=None):
        if motivo == MOTIVO_LIBERACAO and self.falhas > 0:
            self.falhas -= 1
            raise RuntimeError("conexão perdida (simulada)")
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

    def repos_com_falhas(self, falhas: int):
        return SimpleNamespace(replay=ReplayComFalhas(self.repos.replay, falhas),
                               replay_leitura=self.repos.replay_leitura, tarefas=self.repos.tarefas)

    def tarefa(self, tarefa_id) -> AnalyticalTask:
        return self.repos.tarefas.get(tarefa_id)

    def registrar_devida(self) -> AnalyticalTask:
        [tarefa] = self.servico.registrar_liberacoes_devidas()
        return tarefa

    def registrar_pesada(self, tipo="simulacao", **parametros) -> AnalyticalTask:
        tarefa = nova_tarefa(tipo, "interface", parametros or {"cenario_id": "CEN-001"},
                             chave_idempotencia=f"{tipo}:teste:{uuid.uuid4().hex}", agora=self.relogio())
        registrada, criada = self.repos.tarefas.enqueue(tarefa)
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


if __name__ == "__main__":
    unittest.main()
