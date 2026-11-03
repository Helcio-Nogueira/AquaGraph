"""TVAL-01 (`docs/plano/05-marcos.md` §5.4.7 e §5.6, M2, passo 11; cap. 2 §2.2.5, §2.5.3, §2.5.6, §2.6.7 e §2.8;
DEC-017; DEC-041, itens 2–4; DEC-042; CA-019 no backend, CA-037, CA-039, CA-041, CA-051, CA-052): E2E do replay
persistente com o PostgreSQL de teste.

`ReplayE2EPostgresTests` monta, no schema temporário do `aquagraph_test` (`CasoPostgres`), as peças reais da operação
com **relógio injetado** (nenhum teste dorme 60 s; cap. 2 §2.8.2):
- a preparação `reference-v1` versionada (169 amostras), importada com o papel `aquagraph_prep`;
- o operador: `ReplayService.criar`/`pedir` (o mesmo caminho do `tools/replay_ctl.py`, TOP-07), que só registram
  `controle_replay`;
- o agendador: `montar_recursos_agendador` + as `ROTINAS` reais (`liberacao_replay`, `reconciliar_tarefas`,
  `sinal_de_vida`) rodadas por `executar_rotina`, uma rodada por minuto simulado, num engine próprio com o papel
  `aquagraph_worker`; num teste, o `BlockingScheduler` real numa thread com o lock consultivo do schema;
- o worker: `Worker.run_once` + `InlineExecutor` + `HANDLERS`, cada instância num engine próprio com o papel
  `aquagraph_worker` (reiniciar o worker = outra instância, outro engine, outro `executor_id`);
- a leitura da Tela 1: `ReplayLeituraPostgres` pelo login do Web App (`aquagraph_app_login`), só pelas views.

Fluxos verificados:
- liberação em ordem, uma amostra por minuto, sem duplicar e **só pelo worker** (pedir e registrar não gravam nada no
  replay; rodadas repetidas não registram de novo; a leitura do Web App nunca passa do cursor) — CA-019 no backend;
- worker parado 3 minutos, com uma tarefa reivindicada e aplicada antes da queda: o agendador segue registrando, a
  reconciliação devolve a tarefa abandonada à fila e outra instância do worker alcança o devido de forma contígua,
  sem lacuna nem duplicação (`count(releases) = cursor + 1`) — CA-041;
- pausa e retomada aplicadas pelo worker: o tempo pausado não conta, a fração do minuto é conservada e o pedido
  repetido no mesmo estado é uma só tarefa;
- conclusão depois de 168 min ativos (a amostra 168, a última): `concluida` sinalizada na leitura do Web App e no
  `estado_operacional()`, sem reinício automático e sem tarefa nova — CA-051;
- novo início exige novo ID; a execução anterior fica intacta; uma só ativa — CA-052;
- dois workers simultâneos (engines distintos) não duplicam efeitos — CA-037;
- segundo agendador do mesmo schema sai com 2 sem montar nem registrar nada, e o primeiro segue — CA-039.

Pendências da TOP-06.a/.b resolvidas aqui (`PROJECT_STATE.md` §6, "Worker contra o PostgreSQL versionado"):
`WorkerContratoPostgresTests` roda o mixin `ContratoWorker` (`test_worker.py`) inteiro contra o `aquagraph_test`, e
`WorkerSubprocessoPostgresTests` roda o `SubprocessExecutor` real com o filho montado pela fábrica padrão
(`recursos_do_filho`) lendo a fila do schema de teste.

Dados: `reference-v1` (Net3 simulada, DEC-041) e o recorte de 4 amostras de `test_replay_service.py` — dados de
teste, não medição real. Nada é criado no `aquagraph_dev`.
"""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import functools
import logging
import os
from pathlib import Path
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
import uuid

from apoio import SEM_ENV, CasoPostgres, banco_pg, contexto_memoria, rastreia, remover_schema
from src.domain import tarefas as fila
from src.domain.replay import ReproducaoAtivaExistente, ReproducaoJaRegistrada
from src.domain.tarefas import TIPOS_LEVES, nova_tarefa
from src.replay.clock import ESTADOS_ATIVOS
from src.replay.preparacao import carregar_preparacao
from src.services.replay_service import ReplayService, chave_liberacao
from src.tasks.executor import InlineExecutor, SubprocessExecutor, recursos_do_filho
from src.tasks.handlers import HANDLERS, ResultadoTarefa, executar_liberacao, montar_recursos
from src.tasks.scheduler import (
    APLICACAO, APLICACAO_TRAVA, ROTINAS, SAIDA_OUTRA_INSTANCIA, TravaConsultivaPostgres, banco_da_trava,
    banco_do_agendador, executar, executar_rotina, montar_recursos_agendador,
)
from src.tasks.worker import Worker
from test_replay_preparacao import REFERENCIA
from test_replay_service import RelogioFalso, preparacao_de_teste
from test_scheduler import AgendadorEmThread, CapturaLog, aguardar, nao_montar
from test_worker import ContratoWorker


PAPEL_WORKER = "aquagraph_worker"
PAPEL_PREP = "aquagraph_prep"
LOGIN_APP = "aquagraph_app_login"
OPERADOR = "operador-e2e"
MINUTO = timedelta(seconds=60)                    # DEC-017: 1 amostra (1 h simulada) por minuto real
ULTIMA = 168                                      # reference-v1: amostras 0..168
FOLGA_ENTRE_TESTES = timedelta(hours=6)


def importar_preparacao(banco, preparacao) -> None:
    """Importa a preparação no schema do teste com o papel `aquagraph_prep` (como `tools/importar_preparacao.py`)."""
    from src.persistence.postgres.engine import criar_engine
    from src.persistence.postgres.replay import PreparacoesPostgres

    engine = criar_engine(replace(banco, papel=PAPEL_PREP))
    try:
        PreparacoesPostgres(engine).importar(preparacao)
    finally:
        engine.dispose()


def agora_utc_inteiro() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


# --------------------------------------------------------------------------------------------------
# E2E: operador -> fila -> agendador -> worker -> views, com relógio injetado


class ReplayE2EPostgresTests(CasoPostgres):
    """Replay persistente de ponta a ponta no `aquagraph_test` (schema temporário, papel `aquagraph_worker`)."""

    proximo_inicio: datetime

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            cls.preparacao = carregar_preparacao(REFERENCIA)        # a preparação versionada, conferida
            importar_preparacao(cls.banco, cls.preparacao)
            base = contexto_memoria()                                # só configuração e regras
            cls.config, cls.regras = base.config, base.regras
            cls.proximo_inicio = agora_utc_inteiro()
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise

    def setUp(self):
        super().setUp()
        from src.bootstrap import RepositoriosPostgres
        from src.persistence.postgres.engine import criar_engine
        from src.persistence.postgres.replay import ReplayLeituraPostgres

        # Linha do tempo injetada e crescente entre os testes da classe: a `v_replay_ativo` ordena por `started_at`.
        inicio = max(agora_utc_inteiro(), type(self).proximo_inicio)
        self.relogio = RelogioFalso(inicio)
        self.inicio = inicio
        self.repos = RepositoriosPostgres(self.novo_engine(papel=PAPEL_WORKER))          # conferência do teste
        self.servico = ReplayService(self.repos, relogio=self.relogio, regras=self.regras)
        login = criar_engine(replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))   # Web App: sem papel
        self.engines.append(login)
        self.tela = ReplayLeituraPostgres(login)
        self.criados: list[str] = []
        self.sufixo = uuid.uuid4().hex[:6]
        self.log = CapturaLog()                          # eventos `aquagraph.*` (inclusive da thread do agendador)
        logger = logging.getLogger("aquagraph")
        antes = (logger.level, logger.propagate)
        logger.addHandler(self.log)
        logger.setLevel(logging.DEBUG)
        logger.propagate = False

        def restaurar():
            logger.removeHandler(self.log)
            logger.level, logger.propagate = antes

        self.addCleanup(restaurar)

    def tearDown(self):
        try:
            for replay_id in self.criados:               # uma só ativa por schema: encerra o que o teste deixou
                estado = self.repos.replay.obter(replay_id)
                if estado is not None and estado.state in ESTADOS_ATIVOS:
                    self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por="limpeza-do-teste")
            for tarefa in self.repos.tarefas.list_recent(limite=1000):   # nada reivindicável para o próximo teste
                if tarefa.estado in fila.ESTADOS_REIVINDICAVEIS:
                    self.repos.tarefas.cancel(tarefa.id, self.relogio(), "limpeza do teste")
                elif tarefa.estado == "executando":
                    self.repos.tarefas.fail(tarefa.id, tarefa.executor_id, self.relogio(),
                                            erro_resumido="limpeza do teste", log_ref=None, nova_tentativa_em=None)
        finally:
            type(self).proximo_inicio = self.relogio() + FOLGA_ENTRE_TESTES
            super().tearDown()

    # -- processos (cada um com o próprio engine, papel aquagraph_worker) ---------------------

    def contexto_de_processo(self, banco):
        from src.bootstrap import ContextoAplicacao, RepositoriosPostgres

        engine = self.novo_engine(**{campo: getattr(banco, campo) for campo in
                                     ("papel", "sem_pool", "pool_tamanho", "pool_extra")})
        return ContextoAplicacao(config=self.config, regras=self.regras, relogio=self.relogio,
                                 repos=RepositoriosPostgres(engine))

    def novo_worker(self, nome: str) -> SimpleNamespace:
        """Um worker (instância do processo): engine próprio com pool 1/1, `InlineExecutor` e `HANDLERS` reais."""
        contexto = self.contexto_de_processo(replace(self.banco, papel=PAPEL_WORKER, sem_pool=False,
                                                     pool_tamanho=1, pool_extra=1))
        recursos = montar_recursos(contexto, relogio_replay=self.relogio)
        worker = Worker(contexto, InlineExecutor(recursos, HANDLERS), executor_id=f"{nome}-{self.sufixo}",
                        relogio=self.relogio, recursos=recursos)
        return SimpleNamespace(worker=worker, recursos=recursos, repos=contexto.repos)

    def novo_agendador(self):
        """Os recursos do agendador como o processo os monta (`banco_do_agendador`: pool 1/0), com relógio injetado."""
        contexto = self.contexto_de_processo(banco_do_agendador(self.banco))
        return montar_recursos_agendador(contexto, relogio_replay=self.relogio)

    def rodada(self, agendador) -> dict[str, list[str]]:
        """Uma rodada de cada rotina do agendador (`ROTINAS`), como o `BlockingScheduler` as dispara."""
        resultado = {}
        for rotina in ROTINAS:
            ids = executar_rotina(rotina, agendador)
            self.assertIsNotNone(ids, f"a rotina {rotina.nome} falhou")
            resultado[rotina.nome] = ids
        return resultado

    # -- auxiliares ----------------------------------------------------------------------------

    def criar(self) -> str:
        replay_id = self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        return replay_id

    def iniciado(self, processo) -> str:
        """Cria a execução, pede o `iniciar` (como o `replay_ctl`) e deixa o worker aplicá-lo: amostra 0 liberada."""
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        [processada] = processo.worker.run_once().leves
        self.assertEqual((processada.tarefa_id, processada.estado), (pedido.id, "concluida"))
        self.assertEqual(self.estado(replay_id).cursor, 0)
        return replay_id

    def estado(self, replay_id):
        return self.repos.replay.obter(replay_id)

    def indices(self, replay_id) -> list[int]:
        return [amostra.sample_index for amostra in self.repos.replay.liberacoes(replay_id)]

    def liberacoes_registradas(self, replay_id) -> list:
        tarefas = [t for t in self.repos.tarefas.list_recent(limite=1000)
                   if t.tipo == "liberacao_replay" and t.parametros.get("replay_id") == replay_id]
        return sorted(tarefas, key=lambda tarefa: tarefa.parametros["indice_devido"])

    def conferir_contiguo(self, replay_id) -> None:
        """Invariante do CA-019/CA-041: liberações 0..cursor, sem lacuna nem repetição (`count = cursor + 1`)."""
        estado = self.estado(replay_id)
        indices = self.indices(replay_id)
        self.assertEqual(indices, list(range(estado.cursor + 1)))
        self.assertEqual(len(indices), estado.cursor + 1)

    def conferir_tela_ate_o_cursor(self, replay_id, cursor: int) -> None:
        """A leitura do Web App (só as views) mostra exatamente as amostras 0..cursor e nada além."""
        self.assertEqual([a.sample_index for a in self.tela.amostras_liberadas(replay_id)], list(range(cursor + 1)))
        self.assertEqual(self.tela.estado(replay_id).cursor, cursor)
        self.assertEqual(self.tela.resultados_nos(replay_id, indices=(cursor + 1,)), [])
        if cursor >= 0:
            self.assertTrue(self.tela.resultados_ligacoes(replay_id, indices=(cursor,)))

    # -- CA-019: em ordem, sem duplicar, só pelo worker ----------------------------------------

    @rastreia("CA-019", "TVAL-01")
    def test_e2e_replay_libera_em_ordem_uma_por_minuto_sem_duplicar_e_so_pelo_worker(self):
        """CA-019 (backend): o agendador e o worker processam as janelas devidas; as amostras saem em ordem, sem
        duplicação, só pelo worker, e a leitura da Tela 1 nunca passa da posição liberada."""
        agendador, processo = self.novo_agendador(), self.novo_worker("worker-e2e")
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])        # pendente: nada devido
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor, self.indices(replay_id)), ("pendente", -1, []))
        self.assertEqual(self.tela.amostras_liberadas(replay_id), [])            # pedir não libera
        [aplicado] = processo.worker.run_once().leves
        self.assertEqual((aplicado.tarefa_id, aplicado.estado, aplicado.resultado_ref),
                         (pedido.id, "concluida", f"replay:{replay_id}:iniciar:liberadas=0..0"))
        self.conferir_tela_ate_o_cursor(replay_id, 0)

        for minuto in range(1, 6):
            self.relogio.avancar(seconds=59)
            self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])    # ainda não devida
            self.relogio.avancar(seconds=1)
            [registrada] = self.rodada(agendador)["liberacao_replay"]
            self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])    # rodada repetida: nada novo
            tarefa = self.repos.tarefas.get(registrada)
            self.assertEqual((tarefa.tipo, tarefa.origem, tarefa.chave_idempotencia),
                             ("liberacao_replay", "agendador", chave_liberacao(replay_id, minuto)))
            self.assertEqual(self.estado(replay_id).cursor, minuto - 1)          # registrar não libera
            self.conferir_tela_ate_o_cursor(replay_id, minuto - 1)
            [processada] = processo.worker.run_once().leves
            self.assertEqual((processada.tarefa_id, processada.estado, processada.resultado_ref),
                             (registrada, "concluida", f"replay:{replay_id}:liberadas={minuto}..{minuto}"))
            self.assertTrue(processo.worker.run_once().ocioso)                   # nada a repetir
            self.conferir_tela_ate_o_cursor(replay_id, minuto)

        self.conferir_contiguo(replay_id)
        liberacoes = self.repos.replay.liberacoes(replay_id)
        self.assertEqual([a.available_at for a in liberacoes], [self.inicio + i * MINUTO for i in range(6)])
        self.assertEqual([a.simulated_at for a in liberacoes],
                         [amostra.simulated_at for amostra in self.preparacao.amostras[:6]])
        tarefas = self.liberacoes_registradas(replay_id)
        self.assertEqual([t.parametros["indice_devido"] for t in tarefas], [1, 2, 3, 4, 5])   # uma por índice
        self.assertTrue(all(t.estado == "concluida" and t.tentativas == 1 for t in tarefas))
        self.assertEqual({t.executor_id for t in tarefas}, {processo.worker.executor_id})
        self.assertEqual([(t.de, t.para) for t in self.repos.replay.transicoes(replay_id)],
                         [(None, "pendente"), ("pendente", "executando")])

    # -- CA-041: parada, queda no meio da tarefa e reinício do worker --------------------------

    @rastreia("CA-041", "CA-019", "TVAL-01")
    def test_e2e_replay_worker_parado_e_reiniciado_alcanca_o_devido_contiguo_sem_duplicar(self):
        """CA-041: com o worker parado por 3 minutos (e uma tarefa abandonada no meio), o agendador segue
        registrando, reconcilia a abandonada, e outra instância do worker alcança o devido de forma contígua."""
        agendador, primeiro = self.novo_agendador(), self.novo_worker("worker-e2e-1")
        replay_id = self.iniciado(primeiro)
        self.relogio.avancar(seconds=60)
        self.rodada(agendador)
        primeiro.worker.run_once()                                                # cursor 1
        self.assertEqual(self.estado(replay_id).cursor, 1)

        # Minuto 2: o worker reivindica a liberação devida, aplica o efeito e cai antes de gravar a conclusão.
        self.relogio.avancar(seconds=60)
        [orfa_id] = self.rodada(agendador)["liberacao_replay"]
        orfa = primeiro.repos.tarefas.claim(primeiro.worker.executor_id, self.relogio(), frozenset(TIPOS_LEVES))
        self.assertEqual(orfa.id, orfa_id)
        self.assertEqual(executar_liberacao(primeiro.recursos, orfa).resultado_ref,
                         f"replay:{replay_id}:liberadas=2..2")
        self.assertEqual(self.repos.tarefas.get(orfa_id).estado, "executando")   # sem conclusão: processo morto

        # Minutos 3, 4 e 5: worker parado; o agendador registra o devido e reconcilia a tarefa abandonada (30 s).
        reconciliadas = []
        for minuto in (3, 4, 5):
            self.relogio.avancar(seconds=60)
            rodada = self.rodada(agendador)
            self.assertEqual([self.repos.tarefas.get(i).parametros["indice_devido"]
                              for i in rodada["liberacao_replay"]], [minuto])
            reconciliadas += rodada["reconciliar_tarefas"]
            self.assertEqual(self.estado(replay_id).cursor, 2)                    # nada sai sem o worker
        self.assertEqual(reconciliadas, [orfa_id])
        self.assertIn("tarefa.abandonada", self.log.eventos())                    # evento do cap. 2 §2.7.3
        devolvida = self.repos.tarefas.get(orfa_id)
        self.assertEqual((devolvida.estado, devolvida.tentativas), ("aguardando_nova_tentativa", 1))
        self.assertIn("abandonada", devolvida.erro_resumido)
        parado = self.servico.estado_operacional()                                # a faixa: processamento parado
        self.assertEqual((parado.processamento, parado.replay.replay_id, parado.replay.cursor),
                         ("indisponivel", replay_id, 2))
        self.assertGreater(parado.segundos_sem_sinal, parado.limite_sem_sinal_s)

        # Reinício: outra instância (outro engine, outro executor_id) lê o estado do banco e alcança o devido.
        segundo = self.novo_worker("worker-e2e-2")
        ciclo = segundo.worker.run_once()
        self.assertEqual([(p.tarefa_id, p.estado) for p in ciclo.leves][0], (orfa_id, "concluida"))
        self.assertEqual([p.resultado_ref for p in ciclo.leves],
                         [f"replay:{replay_id}:liberadas=3..5"] + [f"replay:{replay_id}:liberadas=nenhuma"] * 3)
        self.assertEqual(self.repos.tarefas.get(orfa_id).tentativas, 2)          # pelo menos uma vez, sem duplicar
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("executando", 5))
        self.conferir_contiguo(replay_id)                                         # count(releases) = cursor + 1
        liberacoes = self.repos.replay.liberacoes(replay_id)
        self.assertEqual({a.available_at for a in liberacoes[3:]}, {self.relogio()})   # o intervalo, num tick
        self.conferir_tela_ate_o_cursor(replay_id, 5)
        self.assertEqual(self.servico.estado_operacional().processamento, "ativo")
        self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])          # nada a refazer
        self.assertTrue(segundo.worker.run_once().ocioso)

        self.relogio.avancar(seconds=60)                                          # e segue no ritmo normal
        self.rodada(agendador)
        [processada] = segundo.worker.run_once().leves
        self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:liberadas=6..6")
        self.conferir_contiguo(replay_id)

    # -- pausa e retomada -----------------------------------------------------------------------

    @rastreia("CA-019", "TVAL-01")
    def test_e2e_replay_pausa_e_retomada_pelo_worker_nao_contam_o_tempo_pausado(self):
        """DEC-042: pausar processa o tick devido e congela o tempo; retomar conserva a fração do minuto."""
        agendador, processo = self.novo_agendador(), self.novo_worker("worker-e2e")
        replay_id = self.iniciado(processo)
        self.relogio.avancar(seconds=90)
        self.rodada(agendador)
        processo.worker.run_once()                                                # cursor 1 (90 s ativos)
        self.relogio.avancar(seconds=10)
        pausar = self.servico.pedir(replay_id, "pausar", solicitado_por=OPERADOR)
        self.assertEqual(self.servico.pedir(replay_id, "pausar", solicitado_por=OPERADOR).id, pausar.id)  # duplo clique
        [aplicada] = processo.worker.run_once().leves
        self.assertEqual((aplicada.tarefa_id, aplicada.estado), (pausar.id, "concluida"))
        self.assertEqual((self.estado(replay_id).state, self.estado(replay_id).cursor), ("pausada", 1))

        for _ in range(10):                                                       # 10 minutos pausada
            self.relogio.avancar(seconds=60)
            self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])
            self.assertTrue(processo.worker.run_once().ocioso)
        self.assertEqual(self.indices(replay_id), [0, 1])

        retomar = self.servico.pedir(replay_id, "retomar", solicitado_por=OPERADOR)
        [aplicada] = processo.worker.run_once().leves
        self.assertEqual((aplicada.tarefa_id, aplicada.estado), (retomar.id, "concluida"))
        self.assertEqual(self.estado(replay_id).state, "executando")
        self.relogio.avancar(seconds=19)                                          # 119 s ativos: ainda a 1
        self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])
        self.relogio.avancar(seconds=1)                                           # 120 s ativos: a 2 é devida
        [registrada] = self.rodada(agendador)["liberacao_replay"]
        self.assertEqual(self.repos.tarefas.get(registrada).chave_idempotencia, chave_liberacao(replay_id, 2))
        [processada] = processo.worker.run_once().leves
        self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:liberadas=2..2")
        self.conferir_contiguo(replay_id)
        self.assertEqual([(t.de, t.para) for t in self.repos.replay.transicoes(replay_id)],
                         [(None, "pendente"), ("pendente", "executando"), ("executando", "pausada"),
                          ("pausada", "executando")])
        self.assertEqual(len([t for t in self.repos.tarefas.list_recent(limite=1000)
                              if t.tipo == "controle_replay" and t.parametros["replay_id"] == replay_id]), 3)

    # -- CA-051: conclusão na última amostra ----------------------------------------------------

    @rastreia("CA-051", "CA-019", "TVAL-01")
    def test_e2e_replay_conclui_apos_168_minutos_na_ultima_amostra_e_sinaliza_concluida(self):
        """CA-051: a fonte simulada opera sem navegador e sinaliza o esgotamento — depois de 168 min ativos, a
        amostra 168 (a última de `reference-v1`) sai e a execução fica `concluida`, sem reinício automático."""
        agendador, processo = self.novo_agendador(), self.novo_worker("worker-e2e")
        replay_id = self.iniciado(processo)
        for minuto in range(1, ULTIMA + 1):                                       # um tick por minuto, 168 min
            self.relogio.avancar(seconds=60)
            [registrada] = self.rodada(agendador)["liberacao_replay"]
            [processada] = processo.worker.run_once().leves
            self.assertEqual((processada.tarefa_id, processada.resultado_ref),
                             (registrada, f"replay:{replay_id}:liberadas={minuto}..{minuto}"))
            if minuto == ULTIMA - 1:
                self.assertEqual(self.estado(replay_id).state, "executando")      # 167 min: ainda executando
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor, estado.sample_count), ("concluida", ULTIMA, ULTIMA + 1))
        self.assertEqual(estado.last_real_at - estado.started_at, ULTIMA * MINUTO)
        self.assertIsNone(estado.erro)
        self.conferir_contiguo(replay_id)                                         # 169 = cursor + 1
        self.assertEqual(self.repos.replay.transicoes(replay_id)[-1].para, "concluida")

        # Sinalizado onde a Tela 1 lê: a execução de referência (v_replay_ativo) e o estado operacional.
        ativo = self.tela.ativo()
        self.assertEqual((ativo.replay_id, ativo.state, ativo.cursor), (replay_id, "concluida", ULTIMA))
        self.assertEqual(ativo.instante_simulado_cursor, self.preparacao.amostras[ULTIMA].simulated_at)
        operacional = self.servico.estado_operacional()
        self.assertEqual((operacional.replay.state, operacional.processamento), ("concluida", "ativo"))
        self.conferir_tela_ate_o_cursor(replay_id, ULTIMA)

        revisao = estado.revision
        for _ in range(5):                                                        # nada recomeça sozinho
            self.relogio.avancar(seconds=60)
            self.assertEqual(self.rodada(agendador)["liberacao_replay"], [])
            self.assertTrue(processo.worker.run_once().ocioso)
        self.assertEqual((self.estado(replay_id).revision, len(self.indices(replay_id))), (revisao, ULTIMA + 1))
        with self.assertRaisesRegex(ValueError, "estado terminal"):
            self.servico.pedir(replay_id, "retomar", solicitado_por=OPERADOR)

    # -- CA-052: novo início, novo ID --------------------------------------------------------------

    @rastreia("CA-052", "TVAL-01")
    def test_e2e_replay_novo_inicio_exige_novo_id_e_preserva_a_execucao_anterior(self):
        """CA-052: recomeçar é sempre outra execução, com novo ID; a anterior não volta a iniciar nem muda."""
        agendador, processo = self.novo_agendador(), self.novo_worker("worker-e2e")
        primeira = self.iniciado(processo)
        for _ in range(2):
            self.relogio.avancar(seconds=60)
            self.rodada(agendador)
            processo.worker.run_once()
        self.servico.pedir(primeira, "encerrar", solicitado_por=OPERADOR)
        processo.worker.run_once()
        anterior = self.estado(primeira)
        self.assertEqual((anterior.state, anterior.cursor, anterior.erro), ("encerrada", 2, None))
        with self.assertRaisesRegex(ValueError, "CA-052"):
            self.servico.pedir(primeira, "iniciar", solicitado_por=OPERADOR)
        with self.assertRaises(ReproducaoJaRegistrada):                          # o ID não é reaproveitado
            self.repos.replay.criar(primeira, self.preparacao.id, solicitado_por=OPERADOR, agora=self.relogio())

        self.relogio.avancar(seconds=60)
        segunda = self.iniciado(processo)
        self.assertNotEqual(segunda, primeira)
        with self.assertRaises(ReproducaoAtivaExistente):                        # uma só ativa (DEC-042, item 4)
            self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=60)
        [registrada] = self.rodada(agendador)["liberacao_replay"]
        self.assertEqual(self.repos.tarefas.get(registrada).chave_idempotencia, chave_liberacao(segunda, 1))
        processo.worker.run_once()
        self.assertEqual(self.indices(segunda), [0, 1])                           # a nova começa do 0
        self.assertEqual(self.indices(primeira), [0, 1, 2])                       # a anterior fica intacta
        self.assertEqual(self.estado(primeira).revision, anterior.revision)
        self.assertEqual(self.tela.ativo().replay_id, segunda)

    # -- CA-037: dois workers não duplicam efeitos ----------------------------------------------

    @rastreia("CA-037", "TVAL-01")
    def test_e2e_replay_dois_workers_simultaneos_nao_duplicam_efeitos(self):
        """CA-037: dois workers (engines e executores distintos) disputando a mesma fila: cada tarefa é processada
        uma única vez e nenhuma liberação se repete."""
        agendador, a = self.novo_agendador(), self.novo_worker("worker-e2e-a")
        b = self.novo_worker("worker-e2e-b")
        replay_id = self.iniciado(a)
        registradas = []
        for _ in range(5):                                                        # fila acumulada: devidas 1..5
            self.relogio.avancar(seconds=60)
            registradas += self.rodada(agendador)["liberacao_replay"]

        def em_paralelo() -> list:
            barreira, ciclos, erros = threading.Barrier(2), {}, []

            def rodar(processo):
                try:
                    barreira.wait(10)
                    ciclos[processo.worker.executor_id] = processo.worker.run_once()
                except BaseException as erro:                                     # noqa: BLE001 — repassado
                    erros.append(erro)

            linhas = [threading.Thread(target=rodar, args=(p,)) for p in (a, b)]
            for linha in linhas:
                linha.start()
            for linha in linhas:
                linha.join(30)
            if erros:
                raise erros[0]
            return [p for ciclo in ciclos.values() for p in ciclo.leves]

        processadas = em_paralelo()
        for _ in range(3):                                                        # e depois um tick por minuto
            self.relogio.avancar(seconds=60)
            registradas += self.rodada(agendador)["liberacao_replay"]
            processadas += em_paralelo()
        self.assertEqual(sorted(p.tarefa_id for p in processadas), sorted(registradas))   # cada uma, uma vez
        self.assertTrue(all(p.estado == "concluida" and p.tentativas == 1 for p in processadas))
        self.assertEqual(self.estado(replay_id).cursor, 8)
        self.conferir_contiguo(replay_id)
        executores = {self.repos.tarefas.get(i).executor_id for i in registradas}
        self.assertLessEqual(executores, {a.worker.executor_id, b.worker.executor_id})

    # -- CA-039: segundo agendador inerte -------------------------------------------------------

    @rastreia("CA-039", "TVAL-01")
    def test_e2e_replay_segundo_agendador_sai_sem_registrar_e_o_primeiro_segue(self):
        """CA-039: o agendador real (BlockingScheduler numa thread, lock consultivo do schema) registra a liberação
        devida sem navegador; um segundo agendador do mesmo schema sai com 2 sem montar nem registrar nada."""
        processo = self.novo_worker("worker-e2e")

        def trava():
            from src.persistence.postgres.engine import criar_engine

            engine = criar_engine(banco_da_trava(self.banco), aplicacao=APLICACAO_TRAVA)
            self.engines.append(engine)
            return TravaConsultivaPostgres(engine, self.schema)

        def montar_contexto():
            from src.bootstrap import ContextoAplicacao, RepositoriosPostgres
            from src.persistence.postgres.engine import criar_engine

            engine = criar_engine(banco_do_agendador(self.banco), aplicacao=APLICACAO)
            self.engines.append(engine)
            return ContextoAplicacao(config=self.config, regras=self.regras, relogio=self.relogio,
                                     repos=RepositoriosPostgres(engine))

        replay_id = self.iniciado(processo)
        with AgendadorEmThread(self, trava(), montar_contexto, relogio_replay=self.relogio):
            for indice in (1, 2):
                self.relogio.avancar(seconds=60)
                aguardar(lambda: len(self.liberacoes_registradas(replay_id)) == indice)
                segunda = trava()
                self.assertEqual(executar(segunda, nao_montar, relogio_replay=self.relogio), SAIDA_OUTRA_INSTANCIA)
                self.assertFalse(segunda.adquirida)
                self.assertEqual(self.estado(replay_id).cursor, indice - 1)       # o agendador não libera
                [processada] = processo.worker.run_once().leves
                self.assertEqual(processada.resultado_ref, f"replay:{replay_id}:liberadas={indice}..{indice}")
            time.sleep(1.5)                                                       # mais rodadas reais: nada novo
        self.assertEqual(self.log.eventos().count("agendador.outra_instancia"), 2)
        tarefas = self.liberacoes_registradas(replay_id)
        self.assertEqual([t.chave_idempotencia for t in tarefas],
                         [chave_liberacao(replay_id, 1), chave_liberacao(replay_id, 2)])
        self.conferir_contiguo(replay_id)
        livre = trava()
        self.assertTrue(livre.adquirir())                                         # parado, o lock foi solto
        livre.liberar()


# --------------------------------------------------------------------------------------------------
# O mixin do worker (test_worker.py) contra o PostgreSQL (pendência da TOP-06.a)


class WorkerContratoPostgresTests(ContratoWorker, CasoPostgres):
    """`ContratoWorker` contra o `aquagraph_test`: fila e replay em `RepositoriosPostgres`, papel `aquagraph_worker`,
    uma conexão nova (engine sem pool) a cada `criar_repos()`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            cls.preparacao = preparacao_de_teste()
            importar_preparacao(cls.banco, cls.preparacao)
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise

    def criar_repos(self):
        from src.bootstrap import RepositoriosPostgres

        return RepositoriosPostgres(self.novo_engine(papel=PAPEL_WORKER))


# --------------------------------------------------------------------------------------------------
# SubprocessExecutor com o filho na fila do aquagraph_test (pendência da TOP-06.b)


def simulacao_pg_no_filho(recursos, tarefa):
    """Handler `simulacao` de teste, executado no filho: confirma o usuário efetivo e o schema da conexão dele."""
    import sqlalchemy as sa

    with recursos.contexto.repos.engine.connect() as conexao:
        usuario, schema = conexao.execute(sa.text("SELECT current_user, current_schema()")).one()
    return ResultadoTarefa(resultado_ref=f"filho:{os.getpid()}:{tarefa.parametros['marca']}:{usuario}:{schema}")


def fabrica_pg_no_filho(ambiente, arquivo_env):
    """Fábrica do filho: a padrão (`recursos_do_filho`, raiz de composição, papel `aquagraph_worker`) sobre o
    schema de teste, com o handler `simulacao_pg_no_filho` acrescentado."""
    recursos, handlers = recursos_do_filho(ambiente, Path(arquivo_env))
    return recursos, {**handlers, "simulacao": simulacao_pg_no_filho}


class WorkerSubprocessoPostgresTests(CasoPostgres):
    """`Worker` + `SubprocessExecutor` real: o filho `spawn` monta o contexto pela raiz de composição e lê a tarefa
    pela fila do schema de teste; só o `tarefa_id` passa pelo `Pipe`."""

    PRAZO_S = 90.0                     # spawn, imports e conexão do filho no Windows

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        base = contexto_memoria()
        cls.config, cls.regras = base.config, base.regras

    def ambiente(self) -> dict:
        return {
            "AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "postgres",
            "AQUAGRAPH_DB_HOST": self.banco.host, "AQUAGRAPH_DB_PORTA": str(self.banco.porta),
            "AQUAGRAPH_DB_NOME": self.banco.nome, "AQUAGRAPH_DB_USUARIO": self.banco.usuario,
            "AQUAGRAPH_DB_SCHEMA": self.schema, "PGPASSFILE": str(self.banco.pgpassfile),
            "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
        }

    def test_pg_subprocesso_filho_le_a_fila_do_schema_de_teste_e_a_pesada_conclui(self):
        from src.bootstrap import ContextoAplicacao, RepositoriosPostgres

        relogio = RelogioFalso(agora_utc_inteiro())
        repos = RepositoriosPostgres(self.novo_engine(papel=PAPEL_WORKER))
        contexto = ContextoAplicacao(config=self.config, regras=self.regras, relogio=relogio, repos=repos)
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph-tval-01-")
        self.addCleanup(temporaria.cleanup)
        executor = SubprocessExecutor(diretorio_logs=Path(temporaria.name) / "logs",
                                      fabrica=functools.partial(fabrica_pg_no_filho, self.ambiente(), str(SEM_ENV)))
        self.addCleanup(executor.encerrar)                  # antes da limpeza do diretório (ordem inversa)
        handlers = {**HANDLERS, "simulacao": simulacao_pg_no_filho}
        worker = Worker(contexto, executor, executor_id=f"worker-e2e-pai-{uuid.uuid4().hex[:6]}", relogio=relogio,
                        recursos=montar_recursos(contexto, relogio_replay=relogio), handlers=handlers)
        tarefa = nova_tarefa("simulacao", "interface", {"marca": "da-fila-pg"}, agora=relogio(),
                             chave_idempotencia=f"simulacao:tval-01:{uuid.uuid4().hex}")
        registrada, criada = repos.tarefas.enqueue(tarefa, limite_execucao_s=120)
        self.assertTrue(criada)
        self.assertEqual(worker.run_once().pesada_iniciada, registrada.id)
        prazo = time.monotonic() + self.PRAZO_S
        while True:
            ciclo = worker.run_once()
            if ciclo.pesada is not None:
                break
            self.assertLess(time.monotonic(), prazo, "sem desfecho da tarefa pesada no prazo")
            time.sleep(0.05)
        esperado = f"filho:{executor.pid}:da-fila-pg:{PAPEL_WORKER}:{self.schema}"
        self.assertNotEqual(executor.pid, os.getpid())
        self.assertEqual((ciclo.pesada.tarefa_id, ciclo.pesada.estado, ciclo.pesada.resultado_ref),
                         (registrada.id, "concluida", esperado))
        gravada = repos.tarefas.get(registrada.id)
        self.assertEqual((gravada.estado, gravada.executor_id, gravada.resultado_ref),
                         ("concluida", worker.executor_id, esperado))


if __name__ == "__main__":
    unittest.main()
