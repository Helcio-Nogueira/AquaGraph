"""TOP-01 (cap. 2 §2.5.1, §2.5.3, §2.5.5 e §2.5.6; `contracts/README.md` §5.4/§5.5 v2; DEC-032, grupos m e n;
DEC-041, item 3; DEC-042; CA-037, CA-039 parcial, CA-041; RNF-009, RNF-010): fila persistente `AnalyticalTask`.

Mixins de contrato (rodam aqui contra a memória e, no `test_pg_task_queue.py`, contra o PostgreSQL):
- `ContratoFilaTarefas` (porta `TaskRepository`): registro idempotente por `chave_idempotencia` (a mesma chave
  devolve a existente, sem efeito); reivindicação atômica na ordem da fila (prioridade, antiguidade, ID), com filtro
  de tipos e backoff respeitado; duas reivindicações simultâneas nunca pegam a mesma tarefa; heartbeat só do dono;
  conclusão, falha com nova tentativa e falha definitiva; reconciliação de tarefas abandonadas por heartbeat, com
  outra instância do repositório (o "reinício" do worker; CA-041); cancelamento; eventos append-only.
- `ContratoArtefatos` (porta `ArtifactRepository`): registro append-only, ID e (sha256, localizacao) únicos.
- `ContratoPonteReplay` (`ReplayService.pedir` e `registrar_liberacoes_devidas`): comandos como `controle_replay`
  com chave por estado; liberação devida registrada uma vez por índice (`replay:{id}:{indice}`), sem gravar nada no
  replay; chamadas repetidas não multiplicam tarefas (parte de registro do CA-039; o agendador é a TOP-06.c).

Mais, só aqui: invariantes do domínio (`src/domain/tarefas.py`), backoff, `TaskService` e a transação da memória.
Os instantes são injetados; cada teste começa num dia novo (`instante_base`), para que as tarefas de um teste sejam
sempre mais novas que as dos anteriores (no PostgreSQL, o schema é o mesmo durante a classe).
"""

from datetime import datetime, timedelta, timezone
import itertools
import math
import threading
from types import SimpleNamespace
import unittest

from apoio import rastreia
from src.domain import tarefas as fila
from src.domain.replay import ReproducaoInexistente
from src.domain.tarefas import (
    AnalysisArtifact, AnalyticalTask, ArtefatoJaRegistrado, TarefaInexistente, TarefaJaRegistrada,
    TransicaoTarefaInvalida, atraso_nova_tentativa, nova_tarefa,
)
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import ArtifactRepository, Repositorios, TaskRepository
from src.services.replay_service import ReplayService, chave_controle, chave_liberacao
from src.services.task_service import TaskService
from test_replay_service import OPERADOR, ApoioReplay, preparacao_de_teste


BASE = datetime(2031, 1, 1, 12, 0, tzinfo=timezone.utc)
PRAZO = timedelta(seconds=30)                      # cap. 2 §2.5.6: abandonada sem heartbeat por 30 s
SHA_A = "a" * 64
SHA_B = "b" * 64
_DIAS = itertools.count()


def instante_base() -> datetime:
    """Um dia novo por teste (monótono no processo): as tarefas de cada teste são as mais recentes."""
    return BASE + timedelta(days=next(_DIAS))


def artefato(**ajustes) -> AnalysisArtifact:
    valores = dict(id="artefato-1", localizacao="artefatos/relatorio/" + SHA_A + ".json", versao="1",
                   sha256=SHA_A, criado_em=BASE, origem="aquagraph-teste@1", proveniencia="sintetico")
    valores.update(ajustes)
    return AnalysisArtifact(**valores)


# --------------------------------------------------------------------------------------------------
# Mixin de contrato da porta TaskRepository


class ContratoFilaTarefas:
    """Bateria única da fila. A subclasse define `criar_repos()`: um objeto com `tarefas` (e `artefatos`) sobre o
    mesmo armazenamento a cada chamada — no PostgreSQL, um engine novo (outra conexão, como outro processo)."""

    def criar_repos(self):
        raise NotImplementedError

    def setUp(self):
        super().setUp()
        self.agora = instante_base()
        self.repos = self.criar_repos()
        self.fila = self.repos.tarefas

    def tearDown(self):
        try:
            # O armazenamento é compartilhado no PostgreSQL: nada reivindicável sobra para o próximo teste.
            for tarefa in self.fila.list_recent(limite=1000):
                if tarefa.estado in fila.ESTADOS_REIVINDICAVEIS:
                    self.fila.cancel(tarefa.id, tarefa.criada_em + timedelta(hours=1), "limpeza do teste")
                elif tarefa.estado == "executando":
                    self.fila.fail(tarefa.id, tarefa.executor_id, tarefa.heartbeat_em, erro_resumido="limpeza do teste",
                                   log_ref=None, nova_tentativa_em=None)
        finally:
            super().tearDown()

    # -- auxiliares ----------------------------------------------------------------------------

    def nova(self, chave: str, *, tipo="simulacao", prioridade=fila.PRIORIDADE_PADRAO, segundos=0,
             limite_tentativas=3, **parametros) -> AnalyticalTask:
        return nova_tarefa(tipo, "interface", parametros or {"cenario_id": "CEN-001"},
                           chave_idempotencia=f"{chave}:{self.agora.date()}",
                           agora=self.agora + timedelta(seconds=segundos), prioridade=prioridade,
                           limite_tentativas=limite_tentativas)

    def registrar(self, chave: str, **ajustes) -> AnalyticalTask:
        registrada, criada = self.fila.enqueue(self.nova(chave, **ajustes))
        self.assertTrue(criada)
        return registrada

    def em(self, **intervalo) -> datetime:
        return self.agora + timedelta(**intervalo)

    def transicoes(self, tarefa_id) -> list[tuple]:
        return [(evento.seq, evento.de, evento.para) for evento in self.fila.eventos(tarefa_id)]

    # -- registro idempotente -----------------------------------------------------------------

    @rastreia("CA-037", "TOP-01")
    def test_fila_registro_grava_pendente_com_evento_e_devolve_copia(self):
        tarefa = self.nova("registro", cenario_id="CEN-002", horizonte={"inicio": 0, "fim": 3})
        registrada, criada = self.fila.enqueue(tarefa, limite_execucao_s=120)
        self.assertTrue(criada)
        self.assertEqual(registrada, tarefa)
        self.assertEqual(self.fila.get(tarefa.id), tarefa)
        self.assertEqual(self.fila.limite_execucao_s(tarefa.id), 120)
        self.assertEqual(self.transicoes(tarefa.id), [(1, None, "pendente")])
        evento = self.fila.eventos(tarefa.id)[0]
        self.assertEqual((evento.em, evento.executor_id, evento.detalhe),
                         (tarefa.criada_em, None, "registrada (origem interface)"))
        registrada.parametros["cenario_id"] = "alterado"          # cópia: o repositório não muda
        self.assertEqual(self.fila.get(tarefa.id).parametros["cenario_id"], "CEN-002")

    @rastreia("CA-037", "TOP-01")
    @rastreia("RNF-010", "TOP-01")
    def test_fila_mesma_chave_devolve_a_existente_sem_nenhum_efeito(self):
        primeira = self.registrar("idempotente")
        outra = nova_tarefa("deteccao", "agendador", {"outro": 1}, chave_idempotencia=primeira.chave_idempotencia,
                            agora=self.em(seconds=5), prioridade=9)
        devolvida, criada = self.fila.enqueue(outra, limite_execucao_s=60)
        self.assertFalse(criada)
        self.assertEqual(devolvida, primeira)                      # a existente, com o conteúdo original
        self.assertIsNone(self.fila.get(outra.id))
        self.assertEqual(self.fila.limite_execucao_s(primeira.id), None)
        self.assertEqual(self.transicoes(primeira.id), [(1, None, "pendente")])
        self.assertEqual([t.id for t in self.fila.list_recent(limite=5) if t.criada_em >= self.agora],
                         [primeira.id])                             # só as deste teste (dia próprio)

    def test_fila_mesmo_id_com_outra_chave_recusado_sem_efeito(self):
        primeira = self.registrar("id-repetido")
        repetida = AnalyticalTask(**{**vars(self.nova("id-repetido-2")), "id": primeira.id})
        with self.assertRaises(TarefaJaRegistrada):
            self.fila.enqueue(repetida)
        self.assertEqual(self.fila.get(primeira.id), primeira)
        self.assertEqual(self.transicoes(primeira.id), [(1, None, "pendente")])

    def test_fila_registro_so_de_tarefa_nova_e_limite_positivo(self):
        tarefa = self.nova("nao-nova")
        executando = fila.reivindicar(tarefa, "w-1", self.em(seconds=1))
        with self.assertRaises(ValueError):
            self.fila.enqueue(executando)
        with self.assertRaises(TypeError):
            self.fila.enqueue(vars(tarefa))
        for limite in (0, -5, 1.5, True):
            with self.subTest(limite=limite), self.assertRaises(ValueError):
                self.fila.enqueue(tarefa, limite_execucao_s=limite)
        self.assertIsNone(self.fila.get(tarefa.id))
        with self.assertRaises(TarefaInexistente):
            self.fila.limite_execucao_s(tarefa.id)

    # -- reivindicação -------------------------------------------------------------------------

    @rastreia("CA-037", "TOP-01")
    def test_fila_reivindicacao_na_ordem_prioridade_antiguidade_e_id(self):
        baixa = self.registrar("ordem-baixa", prioridade=1, segundos=0)
        nova_alta = self.registrar("ordem-alta-nova", prioridade=10, segundos=2)
        velha_alta = self.registrar("ordem-alta-velha", prioridade=10, segundos=1)
        media = self.registrar("ordem-media", prioridade=5, segundos=0)
        agora = self.em(seconds=10)
        ordem = [self.fila.claim("w-1", agora).id for _ in range(4)]
        self.assertEqual(ordem, [velha_alta.id, nova_alta.id, media.id, baixa.id])
        self.assertIsNone(self.fila.claim("w-1", agora))

    @rastreia("CA-037", "TOP-01")
    def test_fila_reivindicacao_marca_executando_com_executor_heartbeat_e_tentativa(self):
        tarefa = self.registrar("claim")
        agora = self.em(seconds=3)
        reivindicada = self.fila.claim("worker-a", agora)
        self.assertEqual((reivindicada.id, reivindicada.estado, reivindicada.executor_id, reivindicada.heartbeat_em,
                          reivindicada.iniciada_em, reivindicada.tentativas),
                         (tarefa.id, "executando", "worker-a", agora, agora, 1))
        self.assertEqual(self.fila.get(tarefa.id), reivindicada)
        self.assertEqual(self.transicoes(tarefa.id), [(1, None, "pendente"), (2, "pendente", "executando")])
        self.assertEqual(self.fila.eventos(tarefa.id)[1].executor_id, "worker-a")

    def test_fila_reivindicacao_filtra_por_tipos(self):
        pesada = self.registrar("tipos-pesada", tipo="simulacao", prioridade=10)
        leve = self.registrar("tipos-leve", tipo="liberacao_replay", prioridade=1)
        agora = self.em(seconds=1)
        self.assertEqual(self.fila.claim("w-1", agora, frozenset(fila.TIPOS_LEVES)).id, leve.id)
        self.assertIsNone(self.fila.claim("w-1", agora, frozenset({"controle_replay"})))
        self.assertIsNone(self.fila.claim("w-1", agora, frozenset()))
        self.assertEqual(self.fila.claim("w-1", agora).id, pesada.id)
        with self.assertRaises(TypeError):
            self.fila.claim("w-1", agora, "simulacao")
        with self.assertRaises(ValueError):
            self.fila.claim("w-1", agora, frozenset({"reconciliar"}))
        with self.assertRaises(ValueError):
            self.fila.claim("w-1", datetime(2031, 1, 1, 12, 0))     # sem timezone

    @rastreia("CA-037", "TOP-01")
    def test_fila_reivindicacoes_simultaneas_nunca_pegam_a_mesma_tarefa(self):
        registradas = {self.registrar(f"concorrencia-{n}", segundos=n).id for n in range(12)}
        agora = self.em(minutes=1)
        pegas: dict[str, list[str]] = {}
        barreira = threading.Barrier(3)

        def trabalhar(nome):
            repositorio = self.criar_repos().tarefas               # outra conexão no PostgreSQL
            barreira.wait()
            while (tarefa := repositorio.claim(nome, agora)) is not None:
                pegas.setdefault(nome, []).append(tarefa.id)

        linhas = [threading.Thread(target=trabalhar, args=(f"w-{n}",)) for n in range(3)]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join(30)
            self.assertFalse(linha.is_alive())
        todas = [tarefa_id for lista in pegas.values() for tarefa_id in lista]
        self.assertEqual(sorted(todas), sorted(registradas))       # cada tarefa uma única vez
        for tarefa_id in registradas:
            self.assertEqual(self.fila.get(tarefa_id).tentativas, 1)

    # -- heartbeat, conclusão e falha ----------------------------------------------------------

    @rastreia("CA-037", "TOP-01")
    def test_fila_heartbeat_so_do_executor_dono_enquanto_executando(self):
        tarefa = self.registrar("heartbeat")
        self.fila.claim("w-1", self.em(seconds=1))
        self.assertTrue(self.fila.heartbeat(tarefa.id, "w-1", self.em(seconds=6)))
        self.assertEqual(self.fila.get(tarefa.id).heartbeat_em, self.em(seconds=6))
        self.assertFalse(self.fila.heartbeat(tarefa.id, "w-2", self.em(seconds=7)))
        self.assertFalse(self.fila.heartbeat("tarefa-inexistente", "w-1", self.em(seconds=7)))
        self.assertEqual(self.fila.get(tarefa.id).heartbeat_em, self.em(seconds=6))
        self.assertEqual(len(self.fila.eventos(tarefa.id)), 2)      # heartbeat não gera evento
        self.fila.complete(tarefa.id, "w-1", self.em(seconds=8), resultado_ref="r", artefato_ref=None)
        self.assertFalse(self.fila.heartbeat(tarefa.id, "w-1", self.em(seconds=9)))

    @rastreia("CA-037", "TOP-01")
    def test_fila_conclusao_persiste_resultado_e_so_o_dono_conclui(self):
        tarefa = self.registrar("conclusao")
        self.fila.claim("w-1", self.em(seconds=1))
        with self.assertRaises(TransicaoTarefaInvalida):
            self.fila.complete(tarefa.id, "w-2", self.em(seconds=2), resultado_ref="x", artefato_ref=None)
        concluida = self.fila.complete(tarefa.id, "w-1", self.em(seconds=3), resultado_ref="execucao-1",
                                       artefato_ref="artefato-1")
        self.assertEqual((concluida.estado, concluida.concluida_em, concluida.resultado_ref, concluida.artefato_ref),
                         ("concluida", self.em(seconds=3), "execucao-1", "artefato-1"))
        self.assertEqual(self.fila.get(tarefa.id), concluida)
        with self.assertRaises(TransicaoTarefaInvalida):            # concluir de novo: sem efeito
            self.fila.complete(tarefa.id, "w-1", self.em(seconds=4), resultado_ref="outra", artefato_ref=None)
        with self.assertRaises(TarefaInexistente):
            self.fila.complete("tarefa-inexistente", "w-1", self.em(seconds=4), resultado_ref=None, artefato_ref=None)
        self.assertEqual(self.fila.get(tarefa.id), concluida)
        self.assertEqual(self.transicoes(tarefa.id)[-1], (3, "executando", "concluida"))
        self.assertIsNone(self.fila.claim("w-1", self.em(seconds=5)))

    @rastreia("CA-037", "TOP-01")
    def test_fila_falha_temporaria_volta_apos_backoff_e_esgota_em_falhou(self):
        tarefa = self.registrar("falha", limite_tentativas=2)
        self.fila.claim("w-1", self.em(seconds=1))
        espera = self.em(seconds=1) + atraso_nova_tentativa(1)
        aguardando = self.fila.fail(tarefa.id, "w-1", self.em(seconds=1), erro_resumido="timeout do motor",
                                    log_ref="logs/w-1.log", nova_tentativa_em=espera)
        self.assertEqual((aguardando.estado, aguardando.proxima_tentativa_em, aguardando.erro_resumido,
                          aguardando.log_ref), ("aguardando_nova_tentativa", espera, "timeout do motor", "logs/w-1.log"))
        self.assertIsNone(self.fila.claim("w-2", espera - timedelta(seconds=1)))    # backoff respeitado
        segunda = self.fila.claim("w-2", espera)
        self.assertEqual((segunda.id, segunda.tentativas, segunda.executor_id, segunda.proxima_tentativa_em),
                         (tarefa.id, 2, "w-2", None))
        falhou = self.fila.fail(tarefa.id, "w-2", self.em(seconds=30), erro_resumido="timeout de novo",
                                log_ref=None, nova_tentativa_em=self.em(seconds=60))     # sem tentativas restantes
        self.assertEqual((falhou.estado, falhou.concluida_em), ("falhou", self.em(seconds=30)))
        self.assertIsNone(self.fila.claim("w-2", self.em(minutes=10)))
        self.assertEqual([para for _, _, para in self.transicoes(tarefa.id)],
                         ["pendente", "executando", "aguardando_nova_tentativa", "executando", "falhou"])
        self.assertEqual([evento.seq for evento in self.fila.eventos(tarefa.id)], [1, 2, 3, 4, 5])

    def test_fila_falha_definitiva_e_falha_de_outro_executor(self):
        tarefa = self.registrar("falha-definitiva")
        self.fila.claim("w-1", self.em(seconds=1))
        with self.assertRaises(TransicaoTarefaInvalida):
            self.fila.fail(tarefa.id, "w-2", self.em(seconds=2), erro_resumido="x", log_ref=None,
                           nova_tentativa_em=None)
        with self.assertRaises(ValueError):
            self.fila.fail(tarefa.id, "w-1", self.em(seconds=2), erro_resumido=" ", log_ref=None,
                           nova_tentativa_em=None)
        falhou = self.fila.fail(tarefa.id, "w-1", self.em(seconds=2), erro_resumido="parâmetro inválido",
                                log_ref=None, nova_tentativa_em=None)
        self.assertEqual((falhou.estado, falhou.tentativas, falhou.erro_resumido), ("falhou", 1, "parâmetro inválido"))
        self.assertEqual(self.fila.eventos(tarefa.id)[-1].detalhe, "parâmetro inválido")

    # -- reconciliação de abandonadas (CA-041) ------------------------------------------------

    @rastreia("CA-041", "TOP-01")
    @rastreia("RNF-009", "TOP-01")
    def test_fila_abandonada_sem_heartbeat_volta_a_fila_e_outra_instancia_retoma(self):
        """O worker A reivindica e "cai"; outra instância (B: outra conexão, como um processo reiniciado) reconcilia
        depois do prazo, a tarefa volta à fila e B a retoma. A, de volta, não consegue mais concluir."""
        tarefa = self.registrar("abandono")
        fresca = self.registrar("abandono-fresca", segundos=1)
        self.fila.claim("worker-a", self.em(seconds=10))
        self.fila.claim("worker-c", self.em(seconds=10))
        self.fila.heartbeat(fresca.id, "worker-c", self.em(seconds=30))
        outra = self.criar_repos().tarefas
        self.assertEqual(outra.recover_abandoned(self.em(seconds=39), PRAZO), [])     # 29 s sem sinal: ainda não
        recuperadas = outra.recover_abandoned(self.em(seconds=40), PRAZO)             # 30 s sem sinal
        self.assertEqual(recuperadas, [tarefa.id])
        recuperada = outra.get(tarefa.id)
        self.assertEqual((recuperada.estado, recuperada.proxima_tentativa_em, recuperada.executor_id,
                          recuperada.tentativas), ("aguardando_nova_tentativa", self.em(seconds=40), "worker-a", 1))
        self.assertIn("abandonada: sem heartbeat do executor worker-a", recuperada.erro_resumido)
        self.assertEqual(outra.get(fresca.id).estado, "executando")                    # heartbeat recente: intacta
        self.assertEqual(self.transicoes(tarefa.id)[-1], (3, "executando", "aguardando_nova_tentativa"))
        self.assertEqual(self.fila.eventos(tarefa.id)[-1].executor_id, "worker-a")
        retomada = outra.claim("worker-b", self.em(seconds=41))
        self.assertEqual((retomada.id, retomada.executor_id, retomada.tentativas), (tarefa.id, "worker-b", 2))
        self.assertFalse(self.fila.heartbeat(tarefa.id, "worker-a", self.em(seconds=42)))
        with self.assertRaises(TransicaoTarefaInvalida):
            self.fila.complete(tarefa.id, "worker-a", self.em(seconds=42), resultado_ref="r", artefato_ref=None)
        self.assertEqual(outra.complete(tarefa.id, "worker-b", self.em(seconds=43), resultado_ref="r",
                                        artefato_ref=None).estado, "concluida")

    @rastreia("CA-041", "TOP-01")
    def test_fila_abandonada_sem_tentativas_restantes_vai_para_falhou(self):
        tarefa = self.registrar("abandono-final", limite_tentativas=1)
        self.fila.claim("worker-a", self.em(seconds=1))
        self.assertEqual(self.fila.recover_abandoned(self.em(minutes=5), PRAZO), [tarefa.id])
        falhou = self.fila.get(tarefa.id)
        self.assertEqual((falhou.estado, falhou.concluida_em), ("falhou", self.em(minutes=5)))
        self.assertIn("worker-a", falhou.erro_resumido)
        self.assertEqual(self.fila.recover_abandoned(self.em(minutes=6), PRAZO), [])     # nada a reconciliar
        with self.assertRaises(ValueError):
            self.fila.recover_abandoned(self.em(minutes=6), timedelta(0))

    # -- cancelamento, consulta e eventos -------------------------------------------------------

    def test_fila_cancelamento_so_antes_da_execucao(self):
        pendente = self.registrar("cancelar-pendente")
        executando = self.registrar("cancelar-executando", segundos=1)
        cancelada = self.fila.cancel(pendente.id, self.em(seconds=2), "pedido do operador")
        self.assertEqual((cancelada.estado, cancelada.concluida_em, cancelada.erro_resumido),
                         ("cancelada", self.em(seconds=2), "cancelada: pedido do operador"))
        self.fila.claim("w-1", self.em(seconds=3))
        with self.assertRaises(TransicaoTarefaInvalida):
            self.fila.cancel(executando.id, self.em(seconds=4), "tarde demais")
        with self.assertRaises(TransicaoTarefaInvalida):
            self.fila.cancel(pendente.id, self.em(seconds=4), "de novo")
        with self.assertRaises(TarefaInexistente):
            self.fila.cancel("tarefa-inexistente", self.em(seconds=4), "x")
        self.assertIsNone(self.fila.claim("w-2", self.em(seconds=5)))
        self.assertEqual(self.transicoes(pendente.id), [(1, None, "pendente"), (2, "pendente", "cancelada")])

    def test_fila_consulta_recentes_get_e_eventos_de_inexistente(self):
        ids = [self.registrar(f"recentes-{n}", segundos=n).id for n in range(4)]
        self.assertEqual([t.id for t in self.fila.list_recent(limite=3)], list(reversed(ids))[:3])
        self.assertIsNone(self.fila.get("tarefa-inexistente"))
        self.assertEqual(self.fila.eventos("tarefa-inexistente"), [])
        for limite in (0, -1, "10"):
            with self.subTest(limite=limite), self.assertRaises(ValueError):
                self.fila.list_recent(limite=limite)


class ContratoArtefatos:
    """Bateria da porta `ArtifactRepository`. A subclasse define `criar_repos()` (com `artefatos`)."""

    def setUp(self):
        super().setUp()
        self.sufixo = f"{next(_DIAS)}"

    def test_artefatos_registro_append_only_com_id_e_hash_local_unicos(self):
        repositorio = self.criar_repos().artefatos
        original = artefato(id=f"artefato-{self.sufixo}", localizacao=f"artefatos/rel/{self.sufixo}.json",
                            execucao_id="tarefa-1", configuracao_versao="regras-v1")
        repositorio.register(original)
        self.assertEqual(repositorio.get(original.id), original)
        self.assertIsNone(repositorio.get("artefato-inexistente"))
        with self.assertRaises(ArtefatoJaRegistrado):               # mesmo ID
            repositorio.register(artefato(id=original.id, localizacao=f"outro/{self.sufixo}.json", sha256=SHA_B))
        with self.assertRaises(ArtefatoJaRegistrado):               # mesmo (sha256, localizacao)
            repositorio.register(artefato(id=f"outro-{self.sufixo}", localizacao=original.localizacao))
        with self.assertRaises(TypeError):
            repositorio.register(vars(original))
        mesmo_hash = artefato(id=f"copia-{self.sufixo}", localizacao=f"artefatos/rel/copia-{self.sufixo}.json")
        repositorio.register(mesmo_hash)                            # mesmo conteúdo noutro local: permitido
        self.assertEqual(self.criar_repos().artefatos.get(original.id), original)


# --------------------------------------------------------------------------------------------------
# Mixin da ponte replay -> fila (ReplayService.pedir e registrar_liberacoes_devidas)


class ContratoPonteReplay(ApoioReplay):
    """A subclasse define `preparacao` e `criar_repos()` (com `replay`, `replay_leitura` e `tarefas`)."""

    def tarefas_do_replay(self, replay_id: str) -> list[AnalyticalTask]:
        return [t for t in self.repos.tarefas.list_recent(limite=1000) if t.parametros.get("replay_id") == replay_id]

    @rastreia("CA-037", "TOP-01")
    def test_ponte_pedir_registra_controle_replay_com_chave_por_estado(self):
        replay_id = self.criar()
        pedido = self.servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.assertEqual((pedido.tipo, pedido.origem, pedido.estado, pedido.prioridade, pedido.chave_idempotencia),
                         ("controle_replay", "interface", "pendente", fila.PRIORIDADE_REPLAY,
                          chave_controle(replay_id, "iniciar", 0)))
        self.assertEqual(pedido.parametros, {"replay_id": replay_id, "acao": "iniciar", "solicitado_por": OPERADOR})
        repetido = self.servico.pedir(replay_id, "iniciar", solicitado_por="outro-operador")   # duplo clique
        self.assertEqual(repetido, pedido)
        self.assertEqual(self.estado(replay_id).revision, 0)        # pedir não aplica nada: o worker aplica
        self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR, tarefa_id=pedido.id)
        pausa = self.servico.pedir(replay_id, "pausar", solicitado_por=OPERADOR)
        self.assertEqual(pausa.chave_idempotencia, chave_controle(replay_id, "pausar", 1))
        self.assertEqual(len(self.tarefas_do_replay(replay_id)), 2)

    def test_ponte_pedir_recusa_terminal_inexistente_e_acao_invalida_sem_registrar(self):
        replay_id = self.iniciado()
        self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por=OPERADOR)
        with self.assertRaisesRegex(ValueError, "estado terminal"):
            self.servico.pedir(replay_id, "retomar", solicitado_por=OPERADOR)
        with self.assertRaises(ReproducaoInexistente):
            self.servico.pedir("replay-inexistente", "iniciar", solicitado_por=OPERADOR)
        with self.assertRaises(ValueError):
            self.servico.pedir(replay_id, "reiniciar", solicitado_por=OPERADOR)
        self.assertEqual(self.tarefas_do_replay(replay_id), [])

    @rastreia("CA-037", "TOP-01")
    def test_ponte_liberacao_devida_registrada_uma_vez_por_indice_sem_gravar_no_replay(self):
        pendente = self.criar()
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])          # pendente não está em execução
        self.servico.aplicar_controle(pendente, "iniciar", solicitado_por=OPERADOR)
        revisao = self.estado(pendente).revision
        self.relogio.avancar(seconds=59)
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])          # 59 s: nada devido
        self.relogio.avancar(seconds=1)
        [tarefa] = self.servico.registrar_liberacoes_devidas()                     # 60 s: a amostra 1
        self.assertEqual((tarefa.tipo, tarefa.origem, tarefa.chave_idempotencia, tarefa.parametros, tarefa.prioridade),
                         ("liberacao_replay", "agendador", chave_liberacao(pendente, 1),
                          {"replay_id": pendente, "indice_devido": 1}, fila.PRIORIDADE_REPLAY))
        estado = self.estado(pendente)
        self.assertEqual((estado.cursor, estado.revision), (0, revisao))           # só mediu: nada gravado
        self.assertEqual(self.indices(pendente), [0])
        self.relogio.avancar(seconds=70)                                           # 130 s: devida a 2
        [segunda] = self.servico.registrar_liberacoes_devidas()
        self.assertEqual(segunda.chave_idempotencia, chave_liberacao(pendente, 2))
        self.assertEqual(self.servico.liberar(pendente, tarefa_id=segunda.id), (1, 2))   # o worker libera contíguo
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])          # nada além do cursor devido
        self.assertEqual(self.servico.indice_devido(pendente), (2, 2))

    @rastreia("CA-039", "TOP-01")
    def test_ponte_registro_repetido_ou_por_dois_servicos_nao_multiplica_tarefas(self):
        replay_id = self.iniciado()
        self.relogio.avancar(minutes=1)
        outro = self.outro_servico()
        resultados: list[list[AnalyticalTask]] = []
        barreira = threading.Barrier(2)

        def registrar(servico):
            barreira.wait()
            resultados.append(servico.registrar_liberacoes_devidas())

        linhas = [threading.Thread(target=registrar, args=(servico,)) for servico in (self.servico, outro)]
        for linha in linhas:
            linha.start()
        for linha in linhas:
            linha.join(30)
        self.assertEqual(sorted(len(r) for r in resultados), [0, 1])               # uma tarefa nova no total
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])
        liberacoes = [t for t in self.tarefas_do_replay(replay_id) if t.tipo == "liberacao_replay"]
        self.assertEqual([t.chave_idempotencia for t in liberacoes], [chave_liberacao(replay_id, 1)])

    def test_ponte_pausada_ou_relogio_que_recua_nao_registra_nada(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=30)
        self.servico.aplicar_controle(replay_id, "pausar", solicitado_por=OPERADOR)
        self.relogio.avancar(minutes=5)
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])
        self.assertIsNone(self.servico.indice_devido(replay_id))
        self.servico.aplicar_controle(replay_id, "retomar", solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=-10)                                          # relógio real recua
        self.assertEqual(self.servico.registrar_liberacoes_devidas(), [])
        self.assertEqual(self.estado(replay_id).cursor, 0)


# --------------------------------------------------------------------------------------------------
# Memória


class FilaTarefasMemoriaTests(ContratoFilaTarefas, unittest.TestCase):
    """`ContratoFilaTarefas` contra `TarefasMemoria` (a trava única faz o papel do `FOR UPDATE SKIP LOCKED`)."""

    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.agora)
        return self._repos_memoria

    def test_memoria_portas_e_agregado(self):
        self.assertIsInstance(self.repos.tarefas, TaskRepository)
        self.assertIsInstance(self.repos.artefatos, ArtifactRepository)
        self.assertIsInstance(self.repos, Repositorios)

    def test_memoria_transacao_desfaz_registro_reivindicacao_e_artefato(self):
        anterior = self.registrar("transacao-antes")
        with self.assertRaisesRegex(RuntimeError, "desfazer"):
            with self.repos.transacao():
                dentro = self.registrar("transacao-dentro", segundos=1)
                self.fila.claim("w-1", self.em(seconds=2))
                self.repos.artefatos.register(artefato())
                raise RuntimeError("desfazer")
        self.assertIsNone(self.fila.get(dentro.id))
        self.assertEqual(self.fila.eventos(dentro.id), [])
        self.assertEqual(self.fila.get(anterior.id), anterior)
        self.assertIsNone(self.repos.artefatos.get("artefato-1"))
        self.assertEqual(self.fila.enqueue(self.nova("transacao-dentro"))[1], True)   # a chave ficou livre


class ArtefatosMemoriaTests(ContratoArtefatos, unittest.TestCase):
    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: BASE)
        return self._repos_memoria


class PonteReplayMemoriaTests(ContratoPonteReplay, unittest.TestCase):
    """`ContratoPonteReplay` contra `RepositoriosMemoria` (replay e fila no mesmo armazenamento)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.relogio())
            self._repos_memoria.preparacoes.importar(self.preparacao)
        return self._repos_memoria

    def test_memoria_ponte_exige_a_fila(self):
        replay_id = self.criar()
        sem_fila = ReplayService(SimpleNamespace(replay=self.repos.replay), relogio=self.relogio)
        with self.assertRaisesRegex(TypeError, "repos.tarefas"):
            sem_fila.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        with self.assertRaisesRegex(TypeError, "repos.tarefas"):
            sem_fila.registrar_liberacoes_devidas()

    def test_memoria_ponte_pedido_pelo_web_app_so_com_leitura_e_fila(self):
        """Modo operador do Web App (DEC-042): sem o repositório de escrita, o estado vem das views."""
        replay_id = self.criar()
        web_app = ReplayService(SimpleNamespace(replay_leitura=self.repos.replay_leitura, tarefas=self.repos.tarefas),
                                relogio=self.relogio)
        pedido = web_app.pedir(replay_id, "iniciar", solicitado_por="painel-operador")
        self.assertEqual(pedido.chave_idempotencia, chave_controle(replay_id, "iniciar", 0))

    def test_memoria_ponte_sem_relogio_injetado_carimba_em_utc(self):
        replay_id = self.criar()
        servico = ReplayService(self.repos)                         # relogio=None: replay no relógio do repositório
        antes = datetime.now(timezone.utc)
        pedido = servico.pedir(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.assertLessEqual(antes, pedido.criada_em)
        self.assertEqual(pedido.criada_em.utcoffset(), timedelta(0))


# --------------------------------------------------------------------------------------------------
# Domínio (src/domain/tarefas.py) e TaskService


class DominioTarefasTests(unittest.TestCase):
    def base(self, **ajustes) -> dict:
        valores = dict(id="tarefa-1", tipo="simulacao", origem="interface", parametros={"cenario_id": "CEN-001"},
                       prioridade=5, chave_idempotencia="simulacao:CEN-001", estado="pendente", criada_em=BASE,
                       tentativas=0, limite_tentativas=3)
        valores.update(ajustes)
        return valores

    def test_dominio_nova_tarefa_pendente_com_id_novo(self):
        primeira = nova_tarefa("avaliacao_hipoteses", "interface", {"ocorrencia_id": "OC-001"},
                               chave_idempotencia="hipoteses:OC-001:3", agora=BASE)
        segunda = nova_tarefa("avaliacao_hipoteses", "interface", {}, chave_idempotencia="outra", agora=BASE)
        self.assertEqual((primeira.estado, primeira.tentativas, primeira.prioridade, primeira.limite_tentativas),
                         ("pendente", 0, fila.PRIORIDADE_PADRAO, fila.LIMITE_TENTATIVAS_PADRAO))
        self.assertTrue(primeira.id.startswith(fila.PREFIXO_TAREFA))
        self.assertNotEqual(primeira.id, segunda.id)
        self.assertFalse(primeira.leve)
        self.assertTrue(nova_tarefa("controle_replay", "interface", {}, chave_idempotencia="c", agora=BASE).leve)

    def test_dominio_invariantes_por_estado_recusadas(self):
        casos = {
            "tipo fora do contrato": dict(tipo="reconciliar"),
            "origem fora do contrato": dict(origem="sistema"),
            "estado fora do contrato": dict(estado="rodando"),
            "pendente com tentativa": dict(tentativas=1),
            "executando sem executor": dict(estado="executando", tentativas=1, iniciada_em=BASE, heartbeat_em=BASE),
            "aguardando sem próxima tentativa": dict(estado="aguardando_nova_tentativa", tentativas=1,
                                                     erro_resumido="x"),
            "próxima tentativa fora de aguardando": dict(proxima_tentativa_em=BASE),
            "falhou sem erro": dict(estado="falhou", tentativas=1, concluida_em=BASE),
            "concluída sem término": dict(estado="concluida", tentativas=1),
            "tentativas acima do limite": dict(estado="falhou", tentativas=4, concluida_em=BASE, erro_resumido="x"),
            "limite zero": dict(limite_tentativas=0),
            "sem timezone": dict(criada_em=datetime(2031, 1, 1)),
            "prioridade não inteira": dict(prioridade=1.5),
            "chave vazia": dict(chave_idempotencia=" "),
        }
        for nome, ajuste in casos.items():
            with self.subTest(caso=nome), self.assertRaises(ValueError):
                AnalyticalTask(**self.base(**ajuste))
        AnalyticalTask(**self.base())                                 # a base é válida

    def test_dominio_parametros_sem_segredo_nan_ou_valor_nao_json(self):
        for parametros in ({"senha": "x"}, {"conexao": {"api_key": "x"}}, {"lista": [{"Token": "x"}]},
                           {"valor": math.nan}, {"valor": math.inf}, {"data": BASE}, {1: "chave numérica"}, ["lista"]):
            with self.subTest(parametros=parametros), self.assertRaises(ValueError):
                AnalyticalTask(**self.base(parametros=parametros))
        AnalyticalTask(**self.base(parametros={"cenario_id": "CEN-001", "horizonte": [0, 3], "fator": 1.5,
                                               "ativo": True, "nada": None}))

    def test_dominio_backoff_dez_segundos_vezes_dois_a_n(self):
        self.assertEqual([atraso_nova_tentativa(n).total_seconds() for n in (1, 2, 3)], [10, 20, 40])
        with self.assertRaises(ValueError):
            atraso_nova_tentativa(0)

    def test_dominio_artefato_proveniencia_v2_e_hash(self):
        self.assertEqual(artefato().proveniencia, "sintetico")
        for ajuste in (dict(proveniencia="estimado"), dict(sha256="A" * 64), dict(sha256="a" * 63),
                       dict(localizacao=""), dict(criado_em=datetime(2031, 1, 1))):
            with self.subTest(ajuste=ajuste), self.assertRaises(ValueError):
                artefato(**ajuste)

    def test_dominio_transicoes_cobrem_a_maquina_de_estados(self):
        tarefa = AnalyticalTask(**self.base())
        executando = fila.reivindicar(tarefa, "w-1", BASE)
        self.assertIn(executando.estado, fila.TRANSICOES[tarefa.estado])
        destinos = {
            fila.concluir(executando, "w-1", BASE, resultado_ref=None, artefato_ref=None).estado,
            fila.falhar(executando, "w-1", BASE, erro_resumido="e", log_ref=None, nova_tentativa_em=BASE).estado,
            fila.falhar(executando, "w-1", BASE, erro_resumido="e", log_ref=None, nova_tentativa_em=None).estado,
        }
        self.assertEqual(destinos, set(fila.TRANSICOES["executando"]))
        self.assertEqual(fila.cancelar(tarefa, BASE, "m").estado, "cancelada")
        with self.assertRaises(TransicaoTarefaInvalida):
            fila.reivindicar(executando, "w-2", BASE)
        with self.assertRaises(TransicaoTarefaInvalida):
            fila.recuperar(executando, BASE + timedelta(seconds=29), PRAZO)


class TaskServiceTests(unittest.TestCase):
    def setUp(self):
        self.agora = instante_base()
        self.repos = RepositoriosMemoria(relogio=lambda: self.agora)
        self.servico = TaskService(self.repos, lambda: self.agora, limites_s={"simulacao": 120, "deteccao": 60},
                                   limite_tentativas=2)

    @rastreia("CA-037", "TOP-01")
    def test_task_service_registro_idempotente_com_relogio_e_limites_da_configuracao(self):
        tarefa, criada = self.servico.registrar("simulacao", "interface", {"cenario_id": "CEN-001"},
                                                chave_idempotencia="simulacao:CEN-001")
        self.assertTrue(criada)
        self.assertEqual((tarefa.criada_em, tarefa.limite_tentativas, tarefa.prioridade),
                         (self.agora, 2, fila.PRIORIDADE_PADRAO))
        self.assertEqual(self.repos.tarefas.limite_execucao_s(tarefa.id), 120)
        self.agora += timedelta(seconds=5)
        repetida = self.servico.enqueue("simulacao", "interface", {"cenario_id": "outro"},
                                        chave_idempotencia="simulacao:CEN-001")
        self.assertEqual(repetida, tarefa)
        self.assertEqual(self.servico.status(tarefa.id), tarefa)
        self.assertEqual([evento.para for evento in self.servico.eventos(tarefa.id)], ["pendente"])
        leve = self.servico.enqueue("controle_replay", "interface", {}, chave_idempotencia="controle:x:iniciar:0",
                                    prioridade=fila.PRIORIDADE_REPLAY, limite_tentativas=1)
        self.assertIsNone(self.repos.tarefas.limite_execucao_s(leve.id))         # leve: sem limite configurado
        self.assertEqual([t.id for t in self.servico.recent(5)], [leve.id, tarefa.id])

    def test_task_service_recusas_sem_efeito(self):
        with self.assertRaises(ValueError):
            self.servico.enqueue("simulacao", "interface", {"password": "x"}, chave_idempotencia="k")
        with self.assertRaises(ValueError):
            self.servico.enqueue("reconciliar", "interface", {}, chave_idempotencia="k")
        self.assertEqual(self.servico.recent(), [])
        with self.assertRaises(ValueError):
            self.servico.recent(0)
        with self.assertRaises(TypeError):
            TaskService(SimpleNamespace(), lambda: self.agora)
        with self.assertRaises(TypeError):
            TaskService(self.repos, "agora")
        with self.assertRaises(ValueError):
            TaskService(self.repos, lambda: self.agora, limite_tentativas=0)
        sem_fuso = TaskService(self.repos, lambda: datetime(2031, 1, 1))
        with self.assertRaisesRegex(ValueError, "timezone"):
            sem_fuso.enqueue("simulacao", "interface", {}, chave_idempotencia="k")


if __name__ == "__main__":
    unittest.main()
