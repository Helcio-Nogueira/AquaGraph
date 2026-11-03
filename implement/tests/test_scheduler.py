"""TOP-06.c (cap. 2 §2.5.6 e §2.7.3; DEC-013; DEC-027, item 3; DEC-041, item 3; DEC-026, item 6; CA-039, CA-041):
o agendador `src/tasks/scheduler.py`.

- `AgendadorMemoriaTests`: o `BlockingScheduler` real (APScheduler 3.11.3) rodando numa thread sobre os
  repositórios em memória e um relógio injetado — a `liberacao_replay` é registrada a cada 1 s, só quando há
  amostra devida, uma vez por índice e sem gravar nada no replay; a `reconciliar_tarefas` (30 s, primeira rodada na
  partida) devolve à fila a tarefa abandonada; a rotina com erro não derruba o agendador; com a trava ocupada, o
  segundo agendador sai com 2 sem montar nem registrar nada; o agendador roda num processo sem navegador nem UI;
  `main()` sem PostgreSQL ou com o banco inacessível na partida sai com 1; a montagem pela raiz de composição
  (`montar_pela_raiz`, TOP-06.d) cria a trava do schema sem conectar; orçamento de conexões (pool 1/0 + lock = 2).
- `AgendadorPostgresTests` (`aquagraph_test`, schema temporário; `CasoPostgres`): o lock consultivo real
  (`pg_try_advisory_lock` por schema) — o segundo agendador do mesmo schema sai com 2 sem registrar nada; outro
  schema tem outra chave; quando o primeiro sai, o segundo assume e registra só o que falta, usando 2 conexões; uma
  conexão que cai solta o lock; montado pela raiz de composição (TOP-06.d), o agendador registra com o papel
  `aquagraph_worker` em 2 conexões e um segundo montado pela raiz sai com 2.
- Lock perdido com o processo vivo (REV-M2.a, achado A5): a trava é conferida a cada 5 s (job `conferir_trava`); na
  memória (`TravaMemoria.perder`) e no PostgreSQL (`pg_terminate_backend` da conexão do lock), o agendador registra
  `agendador.trava_perdida`, para sozinho e sai com 3, e só então outro agendador do schema assume.

Este arquivo tem uma classe com PostgreSQL apesar do nome sem o prefixo `test_pg_` (`docs/testing.md` §2): o nome
`test_scheduler.py` é o do "Pronto quando" da TOP-06 .c (`docs/plano/05-marcos.md` §5.4.3) e do cap. 2 §2.2.5.
A preparação é o recorte de 4 amostras de `test_replay_service.py` (dado de teste, não mock do produto).
"""

import contextlib
import dataclasses
from datetime import timedelta
import io
import json
import logging
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest import mock
import uuid

from apoio import IMPLEMENT, SEM_ENV, CasoPostgres, contexto_memoria, rastreia, remover_schema
from src.bootstrap import ContextoAplicacao
from src.domain.tarefas import nova_tarefa
from src.persistence.memory import RepositoriosMemoria
from src.services.replay_service import ReplayService, chave_liberacao
from src.tasks import scheduler as modulo_agendador
from src.tasks.scheduler import (
    APLICACAO, APLICACAO_TRAVA, INTERVALO_CONFERENCIA_TRAVA, JOB_CONFERIR_TRAVA, PAPEL_AGENDADOR, ROTINAS, SAIDA_ERRO,
    SAIDA_OUTRA_INSTANCIA, SAIDA_TRAVA_PERDIDA, Rotina, TravaInstancia, TravaConsultivaPostgres, banco_da_trava,
    banco_do_agendador, chave_trava, criar_agendador, executar, executar_rotina, main, montar_pela_raiz,
    montar_recursos_agendador, reconciliar_tarefas,
)
from test_replay_service import INICIO, OPERADOR, RelogioFalso, preparacao_de_teste


PRAZO_S = 5.0
SCHEMA = "aquagraph"


def ambiente(**variaveis) -> dict:
    """Configuração do processo só destas variáveis (nunca `os.environ` nem o `implement/.env`)."""
    return {"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
            **variaveis}


def aguardar(condicao, prazo_s: float = PRAZO_S, passo_s: float = 0.02):
    """Espera `condicao()` ficar verdadeira (devolve o valor) ou falha depois de `prazo_s`."""
    limite = time.monotonic() + prazo_s
    while True:
        valor = condicao()
        if valor:
            return valor
        if time.monotonic() >= limite:
            raise AssertionError(f"condição não atingida em {prazo_s} s")
        time.sleep(passo_s)


class CapturaLog(logging.Handler):
    """Guarda os registros de `aquagraph.*` (inclusive os da thread do agendador)."""

    def __init__(self) -> None:
        super().__init__(logging.DEBUG)
        self.registros: list[logging.LogRecord] = []
        self._trava = threading.Lock()

    def emit(self, registro: logging.LogRecord) -> None:
        with self._trava:
            self.registros.append(registro)

    def rodadas(self, rotina: str) -> list[logging.LogRecord]:
        with self._trava:
            return [r for r in self.registros
                    if getattr(r, "evento", None) == "agendador.rotina" and getattr(r, "rotina", None) == rotina]

    def eventos(self) -> list[str]:
        with self._trava:
            return [getattr(registro, "evento", None) for registro in self.registros]


def nao_montar():
    """Montagem do contexto que não pode acontecer: com a trava ocupada, nada é montado (e nada roda)."""
    raise AssertionError("o contexto foi montado com a trava ocupada")


class TravaMemoria:
    """`TravaInstancia` de teste: um conjunto de schemas ocupados compartilhado entre as travas. `perder()` simula a
    conexão do lock que cai (o "servidor" solta o lock: o schema fica livre e `conferir()` passa a dar False)."""

    def __init__(self, ocupados: set, schema: str = SCHEMA) -> None:
        self.ocupados, self.schema, self.adquirida = ocupados, schema, False
        self.conferencias = 0

    def adquirir(self) -> bool:
        if self.adquirida:
            return True
        if self.schema in self.ocupados:
            return False
        self.ocupados.add(self.schema)
        self.adquirida = True
        return True

    def conferir(self) -> bool:
        self.conferencias += 1
        return self.adquirida

    def perder(self) -> None:
        if self.adquirida:
            self.ocupados.discard(self.schema)
            self.adquirida = False

    def liberar(self) -> None:
        if self.adquirida:
            self.ocupados.discard(self.schema)
            self.adquirida = False


class AgendadorEmThread:
    """Roda `executar(...)` (o `BlockingScheduler` real) numa thread; ao sair do `with`, para e confere a saída 0."""

    def __init__(self, caso: unittest.TestCase, trava, montar_contexto, *, codigo_esperado: int = 0,
                 **opcoes) -> None:
        self.caso, self.agendadores, self.codigo = caso, [], None
        self.erro, self.codigo_esperado = None, codigo_esperado

        def alvo():
            try:
                self.codigo = executar(trava, montar_contexto, ao_iniciar=self.agendadores.append, **opcoes)
            except BaseException as erro:                     # noqa: BLE001 — repassado ao teste
                self.erro = erro

        self.thread = threading.Thread(target=alvo, name="agendador-teste", daemon=True)

    @property
    def agendador(self):
        return self.agendadores[0]

    def __enter__(self):
        self.thread.start()
        aguardar(lambda: self.erro is not None or (self.agendadores and self.agendador.running))
        if self.erro is not None:
            raise self.erro
        return self

    def __exit__(self, *excecao):
        if self.agendadores and self.agendador.running:
            self.agendador.shutdown()
        self.thread.join(PRAZO_S * 2)
        self.caso.assertFalse(self.thread.is_alive(), "o agendador não parou")
        if self.erro is not None:
            raise self.erro
        self.caso.assertEqual(self.codigo, self.codigo_esperado)
        return False


class ApoioAgendador:
    """Relógio injetado, captura de log, serviço do replay para preparar o cenário e limpeza das execuções."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        base = contexto_memoria()                     # só configuração e regras; os repositórios vêm do teste
        cls.config, cls.regras = base.config, base.regras

    def setUp(self):
        super().setUp()
        self.relogio = RelogioFalso(INICIO)
        self.log = CapturaLog()
        self._logger = logging.getLogger("aquagraph")
        self._logger_antes = (self._logger.level, self._logger.propagate)
        self._logger.addHandler(self.log)
        self._logger.setLevel(logging.DEBUG)
        self._logger.propagate = False
        self.repos = self.criar_repos()
        self.servico = ReplayService(self.repos, relogio=self.relogio)
        self.criados: list[str] = []

    def tearDown(self):
        try:
            for replay_id in self.criados:               # uma só ativa por schema: encerra o que o teste deixou
                estado = self.repos.replay.obter(replay_id)
                if estado is not None and estado.state in ("pendente", "executando", "pausada"):
                    self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por="limpeza-do-teste")
        finally:
            self._logger.removeHandler(self.log)
            self._logger.level, self._logger.propagate = self._logger_antes
            super().tearDown()

    def criar_repos(self):
        raise NotImplementedError

    def contexto(self, repos=None) -> ContextoAplicacao:
        return ContextoAplicacao(config=self.config, regras=self.regras, repos=repos or self.repos,
                                 relogio=self.relogio)

    def iniciado(self) -> str:
        replay_id = self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        self.assertEqual(self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR), (0,))
        return replay_id

    def liberacoes_registradas(self, replay_id: str) -> list:
        tarefas = [t for t in self.repos.tarefas.list_recent(limite=1000)
                   if t.tipo == "liberacao_replay" and t.parametros.get("replay_id") == replay_id]
        return sorted(tarefas, key=lambda tarefa: tarefa.parametros["indice_devido"])


# --------------------------------------------------------------------------------------------------
# Memória: o BlockingScheduler real numa thread


class AgendadorMemoriaTests(ApoioAgendador, unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        repos = RepositoriosMemoria(relogio=lambda: self.relogio())
        repos.preparacoes.importar(self.preparacao)
        return repos

    def em_thread(self, trava=None, repos=None, **opcoes) -> AgendadorEmThread:
        trava = trava if trava is not None else TravaMemoria(set())
        return AgendadorEmThread(self, trava, lambda: self.contexto(repos), relogio_replay=self.relogio, **opcoes)

    # -- rotinas -------------------------------------------------------------------------------

    def test_agendador_rotinas_liberacao_1s_e_reconciliacao_30s_com_instancia_unica_e_coalesce(self):
        # TOP-15: mais a rotina `sinal_de_vida` (heartbeat do agendador a cada 5 s; test_observabilidade).
        self.assertEqual([(rotina.nome, rotina.intervalo) for rotina in ROTINAS],
                         [("liberacao_replay", timedelta(seconds=1)), ("reconciliar_tarefas", timedelta(seconds=30)),
                          ("sinal_de_vida", timedelta(seconds=5))])
        with self.em_thread() as rodando:
            jobs = {job.id: job for job in rodando.agendador.get_jobs()}
            # REV-M2.a (achado A5): mais o job que confere a trava, no intervalo do sinal de vida.
            self.assertEqual(set(jobs), {"liberacao_replay", "reconciliar_tarefas", "sinal_de_vida", JOB_CONFERIR_TRAVA})
            self.assertEqual(jobs["liberacao_replay"].trigger.interval, timedelta(seconds=1))
            self.assertEqual(jobs["reconciliar_tarefas"].trigger.interval, timedelta(seconds=30))
            self.assertEqual(jobs["sinal_de_vida"].trigger.interval, timedelta(seconds=5))
            self.assertEqual(jobs[JOB_CONFERIR_TRAVA].trigger.interval, INTERVALO_CONFERENCIA_TRAVA)
            self.assertEqual(INTERVALO_CONFERENCIA_TRAVA, timedelta(seconds=5))
            for job in jobs.values():
                self.assertEqual((job.max_instances, job.coalesce, job.misfire_grace_time), (1, True, None))
            self.assertEqual(type(rodando.agendador).__name__, "BlockingScheduler")
        self.assertEqual(self.log.eventos().count("agendador.iniciado"), 1)
        self.assertEqual(self.log.eventos()[-1], "agendador.parado")

    @rastreia("CA-039", "TOP-06.c")
    def test_agendador_registra_liberacao_devida_a_cada_segundo_uma_vez_por_indice_sem_liberar(self):
        replay_id = self.iniciado()
        revisao = self.repos.replay.obter(replay_id).revision
        with self.em_thread():
            aguardar(lambda: len(self.log.rodadas("liberacao_replay")) >= 4)
            instantes = [registro.created for registro in self.log.rodadas("liberacao_replay")[:4]]
            for antes, depois in zip(instantes, instantes[1:]):        # uma rodada por segundo
                self.assertAlmostEqual(depois - antes, 1.0, delta=0.35)
            self.assertEqual(self.liberacoes_registradas(replay_id), [])          # nada devido antes de 60 s
            self.relogio.avancar(seconds=60)
            [primeira] = aguardar(lambda: self.liberacoes_registradas(replay_id))
            rodadas = len(self.log.rodadas("liberacao_replay"))
            aguardar(lambda: len(self.log.rodadas("liberacao_replay")) >= rodadas + 2)
            self.assertEqual(len(self.liberacoes_registradas(replay_id)), 1)     # rodadas repetidas: a mesma tarefa
            self.relogio.avancar(seconds=60)
            aguardar(lambda: len(self.liberacoes_registradas(replay_id)) == 2)
        registradas = self.liberacoes_registradas(replay_id)
        self.assertEqual([(t.chave_idempotencia, t.origem, t.estado) for t in registradas],
                         [(chave_liberacao(replay_id, 1), "agendador", "pendente"),
                          (chave_liberacao(replay_id, 2), "agendador", "pendente")])
        self.assertEqual(registradas[0].id, primeira.id)
        estado = self.repos.replay.obter(replay_id)
        self.assertEqual((estado.cursor, estado.revision), (0, revisao))       # só registra: libera o worker
        self.assertEqual([a.sample_index for a in self.repos.replay.liberacoes(replay_id)], [0])

    @rastreia("CA-041", "TOP-06.c")
    def test_agendador_reconcilia_tarefa_abandonada_na_partida(self):
        tarefa = nova_tarefa("simulacao", "interface", {"cenario_id": "CEN-001"},
                             chave_idempotencia=f"simulacao:teste:{uuid.uuid4().hex}", agora=self.relogio())
        self.repos.tarefas.enqueue(tarefa)
        self.assertEqual(self.repos.tarefas.claim("worker-que-caiu", self.relogio()).id, tarefa.id)
        recursos = montar_recursos_agendador(self.contexto(), relogio_replay=self.relogio)
        self.assertEqual(recursos.prazo_abandono, timedelta(seconds=self.config.worker.prazo_abandono_s))
        self.relogio.avancar(seconds=29)
        self.assertEqual(reconciliar_tarefas(recursos), [])                     # dentro do prazo: segue executando
        self.relogio.avancar(seconds=1)                                         # 30 s sem heartbeat
        with self.em_thread():
            aguardar(lambda: self.repos.tarefas.get(tarefa.id).estado == "aguardando_nova_tentativa")
            [rodada] = aguardar(lambda: [r for r in self.log.rodadas("reconciliar_tarefas") if r.ids])
            self.assertEqual(rodada.ids, [tarefa.id])

    def test_agendador_rotina_com_erro_registra_e_o_agendador_segue(self):
        replay_id = self.iniciado()
        falhas = {"restantes": 2}

        class ReplayInstavel:
            def __init__(self, replay):
                self._replay = replay

            def em_execucao(self):
                if falhas["restantes"] > 0:
                    falhas["restantes"] -= 1
                    raise ConnectionError("banco indisponível (simulado)")
                return self._replay.em_execucao()

            def __getattr__(self, nome):
                return getattr(self._replay, nome)

        repos = SimpleNamespace(replay=ReplayInstavel(self.repos.replay), replay_leitura=self.repos.replay_leitura,
                                tarefas=self.repos.tarefas)
        self.relogio.avancar(seconds=60)
        with self.em_thread(repos=repos):
            aguardar(lambda: self.liberacoes_registradas(replay_id))
        falhou = [r for r in self.log.registros if getattr(r, "evento", None) == "agendador.rotina_falhou"]
        self.assertEqual([(r.rotina, r.erro) for r in falhou],
                         [("liberacao_replay", "ConnectionError: banco indisponível (simulado)")] * 2)
        rotina = Rotina(nome="quebrada", intervalo=timedelta(seconds=1), funcao=lambda recursos: 1 / 0)
        recursos = montar_recursos_agendador(self.contexto(), relogio_replay=self.relogio)
        self.assertIsNone(executar_rotina(rotina, recursos))

    # -- instância única -----------------------------------------------------------------------

    @rastreia("CA-039", "TOP-06.c")
    def test_agendador_segundo_com_trava_ocupada_sai_com_2_sem_montar_nem_registrar(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)                                        # há amostra devida
        ocupados = {SCHEMA}                                                     # outro agendador está ativo
        trava = TravaMemoria(ocupados)
        self.assertIsInstance(trava, TravaInstancia)
        codigo = executar(trava, nao_montar, relogio_replay=self.relogio)
        self.assertEqual((codigo, trava.adquirida), (SAIDA_OUTRA_INSTANCIA, False))
        self.assertEqual(self.liberacoes_registradas(replay_id), [])
        self.assertIn("agendador.outra_instancia", self.log.eventos())
        self.assertNotIn("agendador.iniciado", self.log.eventos())
        erros = io.StringIO()
        with contextlib.redirect_stderr(erros):
            codigo = main(ambiente=ambiente(AQUAGRAPH_PERSISTENCIA="memoria"),
                          arquivo_env=SEM_ENV, montar=lambda config: (TravaMemoria(ocupados), nao_montar))
        self.assertEqual(codigo, SAIDA_OUTRA_INSTANCIA)
        self.assertIn("outro agendador já está ativo no schema aquagraph; nada foi registrado", erros.getvalue())
        self.assertEqual(self.liberacoes_registradas(replay_id), [])
        ocupados.clear()                                                        # o primeiro saiu: este assume
        trava_livre = TravaMemoria(ocupados)
        with self.em_thread(trava=trava_livre):
            self.assertEqual(ocupados, {SCHEMA})
            aguardar(lambda: self.liberacoes_registradas(replay_id))
        self.assertEqual((ocupados, trava_livre.adquirida), (set(), False))   # o lock é solto ao parar

    @rastreia("CA-039", "TOP-06.c")
    def test_agendador_trava_perdida_para_o_agendador_e_sai_com_3(self):
        """REV-M2.a, achado A5: o lock é conferido periodicamente; perdido (a conexão caiu e o servidor o soltou), o
        agendador registra `agendador.trava_perdida`, para sozinho e sai com 3, e não registra mais nada — o segundo
        agendador que assume o schema é o único a registrar."""
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        ocupados = set()
        trava = TravaMemoria(ocupados)
        with self.em_thread(trava=trava, intervalo_trava=timedelta(seconds=0.2),
                            codigo_esperado=SAIDA_TRAVA_PERDIDA) as rodando:
            aguardar(lambda: self.liberacoes_registradas(replay_id))
            aguardar(lambda: trava.conferencias >= 1)                       # conferida enquanto roda
            trava.perder()
            rodando.thread.join(PRAZO_S)
            self.assertFalse(rodando.thread.is_alive(), "o agendador não parou ao perder a trava")
            self.assertFalse(rodando.agendador.running)
        eventos = self.log.eventos()
        self.assertEqual(eventos.count("agendador.trava_perdida"), 1)
        self.assertEqual(eventos[-1], "agendador.parado")
        rodadas = len(self.log.rodadas("liberacao_replay"))
        self.relogio.avancar(seconds=60)                                    # amostra 2 devida
        time.sleep(1.5)
        self.assertEqual(len(self.log.rodadas("liberacao_replay")), rodadas)  # parado: nenhuma rodada nova
        self.assertEqual(len(self.liberacoes_registradas(replay_id)), 1)
        segundo = TravaMemoria(ocupados)                                    # o lock está livre: outro assume
        with self.em_thread(trava=segundo):
            aguardar(lambda: len(self.liberacoes_registradas(replay_id)) == 2)
        with mock.patch.object(modulo_agendador, "executar", return_value=SAIDA_TRAVA_PERDIDA):
            erros = io.StringIO()
            with contextlib.redirect_stderr(erros):
                codigo = main(ambiente=ambiente(AQUAGRAPH_PERSISTENCIA="memoria"), arquivo_env=SEM_ENV,
                              montar=lambda config: (TravaMemoria(set()), nao_montar))
        self.assertEqual(codigo, SAIDA_TRAVA_PERDIDA)
        self.assertIn("lock consultivo do agendador no schema aquagraph foi perdido", erros.getvalue())

    def test_agendador_chave_da_trava_estavel_por_schema(self):
        chave = chave_trava(SCHEMA)
        self.assertEqual(chave, chave_trava(SCHEMA))
        self.assertTrue(-(2 ** 63) <= chave < 2 ** 63)                         # bigint do pg_try_advisory_lock
        self.assertNotEqual(chave, chave_trava("aquagraph_capturas"))           # um agendador por schema
        for invalido in ("", "Aquagraph", "x; DROP", "a" * 64, None):
            with self.subTest(schema=invalido), self.assertRaises(ValueError):
                chave_trava(invalido)

    # -- processo ------------------------------------------------------------------------------

    @rastreia("CA-039", "TOP-06.c")
    def test_agendador_funciona_sem_navegador_num_processo_proprio(self):
        """O `BlockingScheduler` na thread principal de um processo Python sem UI: registra a liberação devida e
        para; nem `streamlit`, nem `src.ui`, nem `webbrowser` são importados."""
        script = "\n".join((
            "import json, sys, threading, time",
            f"sys.path[:0] = [{str(IMPLEMENT)!r}, {str(IMPLEMENT / 'tests')!r}]",
            "from datetime import timedelta",
            "from apoio import contexto_memoria",
            "from src.bootstrap import ContextoAplicacao",
            "from src.persistence.memory import RepositoriosMemoria",
            "from src.services.replay_service import ReplayService",
            "from src.tasks.scheduler import executar",
            "from test_replay_service import INICIO, RelogioFalso, preparacao_de_teste",
            "relogio = RelogioFalso(INICIO)",
            "repos = RepositoriosMemoria(relogio=lambda: relogio())",
            "preparacao = preparacao_de_teste()",
            "repos.preparacoes.importar(preparacao)",
            "servico = ReplayService(repos, relogio=relogio)",
            "replay_id = servico.criar(preparacao.id, solicitado_por='teste')",
            "servico.aplicar_controle(replay_id, 'iniciar', solicitado_por='teste')",
            "relogio.avancar(seconds=60)",
            "base = contexto_memoria()",
            "contexto = ContextoAplicacao(config=base.config, regras=base.regras, repos=repos, relogio=relogio)",
            "class Trava:",
            "    schema = 'aquagraph'",
            "    def adquirir(self): return True",
            "    def conferir(self): return True",
            "    def liberar(self): pass",
            "def parar_quando_registrar(agendador):",
            "    def vigiar():",
            "        limite = time.monotonic() + 10",
            "        while time.monotonic() < limite and not any(",
            "                t.tipo == 'liberacao_replay' for t in repos.tarefas.list_recent(limite=10)):",
            "            time.sleep(0.02)",
            "        while not agendador.running: time.sleep(0.01)",
            "        agendador.shutdown()",
            "    threading.Thread(target=vigiar, daemon=True).start()",
            "codigo = executar(Trava(), lambda: contexto, relogio_replay=relogio, ao_iniciar=parar_quando_registrar)",
            "print(json.dumps({",
            "    'codigo': codigo, 'thread_principal': threading.current_thread() is threading.main_thread(),",
            "    'liberacoes': [t.chave_idempotencia for t in repos.tarefas.list_recent(limite=10)",
            "                   if t.tipo == 'liberacao_replay'],",
            "    'esperada': f'replay:{replay_id}:1',",
            "    'ui': sorted(m for m in sys.modules if m.split('.')[0] in ('streamlit', 'webbrowser', 'pydeck', 'altair')",
            "                 or m.startswith('src.ui'))}))",
        ))
        ambiente = {chave: valor for chave, valor in os.environ.items() if not chave.startswith("AQUAGRAPH_")}
        processo = subprocess.run([sys.executable, "-B", "-c", script], cwd=IMPLEMENT, env=ambiente,
                                  capture_output=True, text=True, encoding="utf-8", timeout=120)
        self.assertEqual(processo.returncode, 0, processo.stderr[-2000:])
        resultado = json.loads(processo.stdout.strip().splitlines()[-1])
        self.assertEqual((resultado["codigo"], resultado["thread_principal"]), (0, True))
        self.assertEqual(resultado["liberacoes"], [resultado["esperada"]])
        self.assertEqual(resultado["ui"], [])

    def test_agendador_main_sem_postgres_ou_com_banco_inacessivel_sai_com_1(self):
        """Sem PostgreSQL configurado, com configuração inválida ou com o banco inacessível na partida (a trava não
        conecta): saída 1, nada montado nem registrado. A porta 1 de 127.0.0.1 recusa a conexão."""
        inacessivel = ambiente(AQUAGRAPH_PERSISTENCIA="postgres", AQUAGRAPH_DB_USUARIO="aquagraph_dev",
                               AQUAGRAPH_DB_PORTA="1", AQUAGRAPH_DB_TIMEOUT_CONEXAO_S="2")
        casos = (
            (ambiente(AQUAGRAPH_PERSISTENCIA="memoria"), "AQUAGRAPH_PERSISTENCIA=postgres"),
            (inacessivel, "o agendador não iniciou"),
            (ambiente(AQUAGRAPH_PERFIL="inexistente"), "AQUAGRAPH_PERFIL"),
        )
        for variaveis, mensagem in casos:
            with self.subTest(variaveis=variaveis):
                erros = io.StringIO()
                with contextlib.redirect_stderr(erros):
                    codigo = main(ambiente=variaveis, arquivo_env=SEM_ENV)
                self.assertEqual(codigo, SAIDA_ERRO)
                self.assertIn(mensagem, erros.getvalue())
        self.assertNotIn("agendador.iniciado", self.log.eventos())

    def test_agendador_montagem_pela_raiz_cria_trava_do_schema_sem_conectar(self):
        """`montar_pela_raiz` (TOP-06.d): a trava é a `TravaConsultivaPostgres` do schema configurado, sobre um engine
        sem pool da raiz de composição; nada conecta antes de `adquirir()`, e o contexto só é montado depois."""
        from src.config import carregar_configuracao

        config = carregar_configuracao(ambiente(AQUAGRAPH_PERSISTENCIA="postgres", AQUAGRAPH_DB_USUARIO="aquagraph_dev",
                                                AQUAGRAPH_DB_SCHEMA="aquagraph_capturas", AQUAGRAPH_DB_PORTA="1"),
                                       SEM_ENV)
        trava, montar_contexto = montar_pela_raiz(config)
        self.assertIsInstance(trava, TravaConsultivaPostgres)
        self.assertEqual((trava.schema, trava.chave, trava.adquirida),
                         ("aquagraph_capturas", chave_trava("aquagraph_capturas"), False))
        self.assertTrue(callable(montar_contexto))                              # porta 1: conectar falharia

    def test_agendador_orcamento_pool_1_0_mais_lock_cabe_nas_2_conexoes(self):
        """DEC-026, item 6: o lock consultivo conta dentro das 2 conexões do agendador."""
        from src.config import carregar_configuracao
        from src.persistence.postgres.engine import ORCAMENTO_CONEXOES, conexoes_maximas

        config = carregar_configuracao(ambiente(AQUAGRAPH_PERSISTENCIA="postgres",
                                                AQUAGRAPH_DB_USUARIO="aquagraph_dev"), SEM_ENV)
        banco = config.banco
        repositorios, trava = banco_do_agendador(banco), banco_da_trava(banco)
        self.assertEqual((repositorios.papel, repositorios.pool_tamanho, repositorios.pool_extra,
                          repositorios.sem_pool), (PAPEL_AGENDADOR, 1, 0, False))
        self.assertEqual((trava.papel, trava.sem_pool), (PAPEL_AGENDADOR, True))
        self.assertEqual(conexoes_maximas(repositorios) + 1, ORCAMENTO_CONEXOES["agendador"])   # + a do lock

    def test_agendador_argumentos_invalidos_recusados(self):
        with self.assertRaises(TypeError):
            montar_recursos_agendador(SimpleNamespace(repos=SimpleNamespace(replay=None, tarefas=None)))
        with self.assertRaises(ValueError):
            criar_agendador(self.contexto(), rotinas=())
        duplicada = (ROTINAS[0], ROTINAS[0])
        with self.assertRaisesRegex(ValueError, "repetido"):
            criar_agendador(self.contexto(), rotinas=duplicada)
        with self.assertRaises(TypeError):
            executar(object(), self.contexto)
        with self.assertRaises(TypeError):
            TravaConsultivaPostgres(object(), SCHEMA)


# --------------------------------------------------------------------------------------------------
# PostgreSQL: o lock consultivo real


class AgendadorPostgresTests(ApoioAgendador, CasoPostgres):
    """Lock consultivo por schema no `aquagraph_test` (papel `aquagraph_worker`; repositórios com pool 1/0 e a trava
    numa conexão dedicada sem pool, como no processo)."""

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

    def _engine(self, banco, aplicacao):
        from src.persistence.postgres.engine import criar_engine

        engine = criar_engine(banco, aplicacao=aplicacao)
        self.engines.append(engine)
        return engine

    def _repos(self, engine):
        from src.persistence.postgres.replay import ReplayLeituraPostgres, ReplayPostgres
        from src.persistence.postgres.tarefas import TarefasPostgres

        return SimpleNamespace(replay=ReplayPostgres(engine), replay_leitura=ReplayLeituraPostgres(engine),
                               tarefas=TarefasPostgres(engine))

    def criar_repos(self):
        """Repositórios do teste (conferência e preparo): conexão própria, sem pool."""
        return self._repos(self._engine(dataclasses.replace(self.banco, papel=PAPEL_AGENDADOR), "aquagraph-teste"))

    def contexto_do_agendador(self):
        """O contexto que o processo do agendador monta: repositórios com pool 1/0 (`banco_do_agendador`)."""
        return self.contexto(self._repos(self._engine(banco_do_agendador(self.banco), APLICACAO)))

    def trava(self, schema=None) -> TravaConsultivaPostgres:
        return TravaConsultivaPostgres(self._engine(banco_da_trava(self.banco), APLICACAO_TRAVA),
                                       schema or self.schema)

    def conexoes_do_agendador(self) -> int:
        import sqlalchemy as sa

        with self._engine(self.banco, "aquagraph-observador").connect() as conexao:
            return conexao.execute(sa.text(
                "SELECT count(*) FROM pg_stat_activity WHERE application_name IN (:a, :b)"),
                {"a": APLICACAO, "b": APLICACAO_TRAVA}).scalar_one()

    @rastreia("CA-039", "TOP-06.c")
    def test_pg_agendador_segundo_do_mesmo_schema_sai_com_2_sem_registrar_nada(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)                                        # amostra 1 devida
        primeira = self.trava()
        self.assertTrue(primeira.adquirir())
        try:
            segunda = self.trava()
            self.assertEqual(segunda.chave, primeira.chave)
            codigo = executar(segunda, nao_montar, relogio_replay=self.relogio)
            self.assertEqual((codigo, segunda.adquirida), (SAIDA_OUTRA_INSTANCIA, False))
            self.assertEqual(self.liberacoes_registradas(replay_id), [])       # nada registrado
            outra = self.trava("aquagraph_capturas")                            # outro schema: outra chave
            self.assertTrue(outra.adquirir())
            outra.liberar()
        finally:
            primeira.liberar()
        with AgendadorEmThread(self, segunda, self.contexto_do_agendador, relogio_replay=self.relogio):
            [registrada] = aguardar(lambda: self.liberacoes_registradas(replay_id))
            self.assertEqual(self.conexoes_do_agendador(), 2)                   # pool 1/0 + a conexão do lock
            self.assertFalse(self.trava().adquirir())                           # enquanto roda, ninguém entra
        self.assertEqual((registrada.chave_idempotencia, registrada.origem),
                         (chave_liberacao(replay_id, 1), "agendador"))
        self.assertEqual(self.repos.replay.obter(replay_id).cursor, 0)          # só o worker libera
        terceira = self.trava()
        self.assertTrue(terceira.adquirir())                                    # ao parar, o lock foi solto
        terceira.liberar()

    @rastreia("CA-039", "TOP-06.d")
    def test_pg_agendador_montado_pela_raiz_registra_com_papel_worker_em_2_conexoes(self):
        """A montagem padrão do processo (`montar_pela_raiz`, TOP-06.d) contra o schema temporário: trava e
        repositórios da raiz de composição, papel `aquagraph_worker`, pool 1/0 + a conexão do lock; um segundo
        agendador montado pela raiz sai com 2."""
        import sqlalchemy as sa

        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)                                        # amostra 1 devida
        config = dataclasses.replace(self.config, persistencia="postgres", banco=self.banco)
        trava, montar = montar_pela_raiz(config)
        contextos = []

        def montar_e_guardar():
            contexto = montar()
            contextos.append(contexto)
            return contexto

        try:
            with AgendadorEmThread(self, trava, montar_e_guardar, relogio_replay=self.relogio):
                [registrada] = aguardar(lambda: self.liberacoes_registradas(replay_id))
                self.assertEqual(self.conexoes_do_agendador(), 2)               # pool 1/0 + a conexão do lock
                [contexto] = contextos
                with contexto.repos.engine.connect() as conexao:
                    self.assertEqual(conexao.execute(sa.text("SELECT current_user")).scalar_one(), PAPEL_AGENDADOR)
                segunda, _ = montar_pela_raiz(config)
                self.assertEqual(executar(segunda, nao_montar), SAIDA_OUTRA_INSTANCIA)
            self.assertEqual(registrada.chave_idempotencia, chave_liberacao(replay_id, 1))
        finally:
            for contexto in contextos:
                contexto.repos.fechar()

    def encerrar_conexao_da_trava(self) -> None:
        """`pg_terminate_backend` da conexão do lock (a única com o `application_name` da trava)."""
        import sqlalchemy as sa

        with self._engine(self.banco, "aquagraph-observador").connect() as conexao:
            [pid] = conexao.execute(sa.text("SELECT pid FROM pg_stat_activity WHERE application_name = :a"),
                                    {"a": APLICACAO_TRAVA}).scalars().all()
            self.assertTrue(conexao.execute(sa.text("SELECT pg_terminate_backend(:pid)"), {"pid": pid}).scalar_one())

    def test_pg_agendador_conexao_do_lock_que_cai_solta_o_lock(self):
        primeira = self.trava()
        self.assertTrue(primeira.adquirir())
        self.assertTrue(primeira.conferir())                                    # o lock é desta sessão
        self.assertFalse(self.trava().adquirir())
        self.encerrar_conexao_da_trava()
        segunda = self.trava()
        self.assertTrue(aguardar(segunda.adquirir))                             # o servidor soltou o lock
        self.assertFalse(primeira.conferir())                                   # conexão morta: lock perdido
        self.assertTrue(segunda.conferir())
        primeira.liberar()                                                      # conexão morta: só registra
        self.assertIn("agendador.trava_nao_liberada", self.log.eventos())
        segunda.liberar()
        self.assertFalse(segunda.conferir())                                    # liberado: não confere mais

    @rastreia("CA-039", "TOP-06.c")
    def test_pg_agendador_lock_perdido_com_o_processo_vivo_para_e_outro_assume(self):
        """REV-M2.a, achado A5: a conexão do lock encerrada com o agendador rodando (`pg_terminate_backend`) faz o
        servidor soltar o lock; o agendador percebe na conferência periódica, registra `agendador.trava_perdida`, para
        e sai com 3 — e só então um segundo agendador do schema assume. Nunca dois registram juntos por mais que o
        intervalo da conferência."""
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)                                        # amostra 1 devida
        primeira = self.trava()
        with AgendadorEmThread(self, primeira, self.contexto_do_agendador, relogio_replay=self.relogio,
                               intervalo_trava=timedelta(seconds=0.3),
                               codigo_esperado=SAIDA_TRAVA_PERDIDA) as rodando:
            aguardar(lambda: self.liberacoes_registradas(replay_id))
            self.encerrar_conexao_da_trava()
            rodando.thread.join(PRAZO_S * 2)
            self.assertFalse(rodando.thread.is_alive(), "o agendador não parou ao perder o lock")
        self.assertEqual(self.log.eventos().count("agendador.trava_perdida"), 1)
        self.relogio.avancar(seconds=60)                                        # amostra 2 devida
        segunda = self.trava()
        with AgendadorEmThread(self, segunda, self.contexto_do_agendador, relogio_replay=self.relogio):
            aguardar(lambda: len(self.liberacoes_registradas(replay_id)) == 2)
            self.assertTrue(segunda.conferir())
        self.assertEqual([t.chave_idempotencia for t in self.liberacoes_registradas(replay_id)],
                         [chave_liberacao(replay_id, 1), chave_liberacao(replay_id, 2)])


if __name__ == "__main__":
    unittest.main()
