"""TNET3-09 (cap. 2 §2.5.1 e §2.5.3; spec F11 §6.2, §6.3 e §8; DEC-017; DEC-041, itens 2–4; DEC-042): `ReplayService`.

`ContratoReplayService` é o **mixin de contrato** do serviço transacional sobre a porta `ReplayRepository`:
roda aqui contra a memória (`RepositoriosMemoria`) e, no `test_pg_repositorios.py`, contra o PostgreSQL
(`ReplayPostgres`, papel `aquagraph_worker`, schema temporário do `aquagraph_test`). Cobre:
- criação com novo ID em `pendente`; `iniciar` libera a amostra 0 e grava cursor, `revision` e transição
  juntos; tick no limite de 60 s; tick atrasado libera o intervalo contíguo; conclusão na última amostra;
- tick repetido não duplica (nada gravado, `revision` igual); duas conexões/instâncias ao mesmo tempo
  produzem um único efeito;
- pausa e retomada (fração do minuto conservada, tempo pausado fora); `encerrar` -> `encerrada` sem `erro`;
  3 ticks seguidos com falha -> `falhou` com `erro`; falha intercalada com sucesso não acumula;
- relógio real que recua: registrado (`replay.relogio_retrocedeu`) e pulado, sem gravar e sem `falhou`;
- novo início exige novo ID (CA-052): terminal não reinicia, ID não se repete, uma só execução ativa;
- falha no meio da gravação (depois das liberações e do cursor): nada fica gravado.

O relógio é injetado (`RelogioFalso`); a preparação é um recorte de 4 amostras de `reference-v1`
(`preparacao_sintetica` de `test_replay_preparacao.py`): dado de teste, não mock do produto.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock
import uuid

from apoio import rastreia
from src.domain.replay import (
    AmostraLiberada, PreparacaoNaoRegistrada, ReproducaoAtivaExistente, ReproducaoInexistente,
    ReproducaoJaRegistrada, TransicaoReproducao,
)
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import ReplayRepository, Repositorios
from src.replay.clock import ESTADOS_ATIVOS, ReplayClock
from src.replay.preparacao import carregar_preparacao
from src.services.replay_service import LIMITE_TICKS_COM_FALHA, PREFIXO_ID, ReplayService
from test_replay_preparacao import preparacao_sintetica


INICIO = datetime(2026, 11, 3, 12, 0, tzinfo=timezone.utc)
AMOSTRAS = 4
OPERADOR = "operador-teste"
LOG_REPLAY = "aquagraph.replay"


class RelogioFalso:
    """Relógio injetado: devolve `agora` (com timezone) até o teste mudá-lo."""

    def __init__(self, inicio: datetime) -> None:
        self.agora = inicio

    def __call__(self) -> datetime:
        return self.agora

    def avancar(self, **intervalo) -> datetime:
        self.agora += timedelta(**intervalo)
        return self.agora


def preparacao_de_teste():
    """Recorte de `AMOSTRAS` amostras de `reference-v1`, carregado e validado (diretório temporário)."""
    with tempfile.TemporaryDirectory(prefix="aquagraph-tnet3-09-") as pasta:
        return carregar_preparacao(preparacao_sintetica(Path(pasta) / "prep", amostras=AMOSTRAS))


def eventos(registros) -> list[str]:
    return [getattr(registro, "evento", None) for registro in registros.records]


# --------------------------------------------------------------------------------------------------
# Mixin de contrato do serviço sobre a porta ReplayRepository


class ContratoReplayService:
    """Bateria única do `ReplayService`. A subclasse define `preparacao` (já importada no repositório da
    classe ou de cada teste), `criar_repos()` (um `Repositorios` com `replay`, sobre o mesmo armazenamento a
    cada chamada — no PostgreSQL, uma conexão nova) e `MODULO_REPOSITORIO` (onde a implementação usa
    `motivo_transicao`)."""

    preparacao = None
    MODULO_REPOSITORIO = ""

    def criar_repos(self):
        raise NotImplementedError

    def setUp(self):
        super().setUp()
        self.relogio = RelogioFalso(INICIO)
        self.repos = self.criar_repos()
        self.servico = ReplayService(self.repos, relogio=self.relogio)
        self.criados: list[str] = []

    def tearDown(self):
        try:
            for replay_id in self.criados:               # uma só ativa por vez: encerra o que o teste deixou
                estado = self.repos.replay.obter(replay_id)
                if estado is not None and estado.state in ESTADOS_ATIVOS:
                    self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por="limpeza-do-teste")
        finally:
            super().tearDown()

    # -- auxiliares ----------------------------------------------------------------------------

    def criar(self) -> str:
        replay_id = self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        return replay_id

    def iniciado(self) -> str:
        replay_id = self.criar()
        self.assertEqual(self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR), (0,))
        return replay_id

    def estado(self, replay_id):
        return self.repos.replay.obter(replay_id)

    def indices(self, replay_id) -> list[int]:
        return [amostra.sample_index for amostra in self.repos.replay.liberacoes(replay_id)]

    def outro_servico(self) -> ReplayService:
        return ReplayService(self.criar_repos(), relogio=self.relogio)

    # -- criação -------------------------------------------------------------------------------

    def test_replay_servico_implementacao_satisfaz_a_porta(self):
        self.assertIsInstance(self.repos.replay, ReplayRepository)

    def test_replay_servico_criar_novo_id_pendente_sem_liberacao(self):
        replay_id = self.criar()
        self.assertTrue(replay_id.startswith(PREFIXO_ID))
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor, estado.revision, estado.erro), ("pendente", -1, 0, None))
        self.assertEqual((estado.preparation_id, estado.scenario_id, estado.rede_versao, estado.sample_count),
                         (self.preparacao.id, self.preparacao.scenario_id, self.preparacao.network_sha256, AMOSTRAS))
        self.assertIsNone(estado.started_at)
        self.assertIsNone(estado.last_real_at)
        self.assertIsNone(estado.instante_simulado_cursor)
        self.assertEqual(self.repos.replay.liberacoes(replay_id), [])
        self.assertEqual(self.repos.replay.transicoes(replay_id), [TransicaoReproducao(
            replay_id=replay_id, revision=0, de=None, para="pendente", em=INICIO, motivo=f"criada por {OPERADOR}")])
        self.assertEqual(self.repos.replay.em_execucao(), [])

    def test_replay_servico_criar_preparacao_inexistente_recusada_sem_efeito(self):
        with self.assertRaises(PreparacaoNaoRegistrada):
            self.servico.criar("net3-preparation-inexistente", solicitado_por=OPERADOR)
        with self.assertRaises(PreparacaoNaoRegistrada):
            self.repos.replay.criar("replay-teste-sem-preparacao", "net3-preparation-inexistente",
                                    solicitado_por=OPERADOR)
        self.assertIsNone(self.repos.replay.obter("replay-teste-sem-preparacao"))
        self.criar()                                    # nada ficou ativo: uma nova execução ainda é aceita

    # -- liberação -----------------------------------------------------------------------------

    @rastreia("CA-019", "TNET3-09")
    def test_replay_servico_iniciar_libera_amostra_zero_com_cursor_revisao_e_transicao(self):
        replay_id = self.criar()
        liberadas = self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR, tarefa_id="t-1")
        self.assertEqual(liberadas, (0,))
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor, estado.revision), ("executando", 0, 1))
        self.assertEqual((estado.started_at, estado.last_real_at), (INICIO, INICIO))
        self.assertEqual(estado.instante_simulado_cursor, self.preparacao.amostras[0].simulated_at)
        self.assertEqual(self.repos.replay.liberacoes(replay_id), [AmostraLiberada(
            replay_id=replay_id, sample_index=0, elapsed_s=0, simulated_at=self.preparacao.amostras[0].simulated_at,
            available_at=INICIO, ingested_at=None, analyzed_at=None)])
        self.assertEqual(self.repos.replay.transicoes(replay_id)[-1], TransicaoReproducao(
            replay_id=replay_id, revision=1, de="pendente", para="executando", em=INICIO,
            motivo=f"iniciar por {OPERADOR} (tarefa t-1)"))
        self.assertEqual(self.repos.replay.em_execucao(), [replay_id])

    @rastreia("CA-019", "TNET3-09")
    def test_replay_servico_tick_repetido_nao_duplica(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        self.assertEqual(self.servico.liberar(replay_id), (1,))
        depois = self.estado(replay_id)
        for _ in range(3):                                 # o mesmo tick, de novo, no mesmo instante
            self.assertEqual(self.servico.liberar(replay_id), ())
        self.assertEqual(self.estado(replay_id), depois)   # nada gravado: revision e cursor iguais
        self.assertEqual((depois.cursor, depois.revision), (1, 2))
        self.assertEqual(self.indices(replay_id), [0, 1])
        self.assertEqual(len(self.repos.replay.liberacoes(replay_id)), depois.cursor + 1)
        self.assertEqual([a.available_at for a in self.repos.replay.liberacoes(replay_id)],
                         [INICIO, INICIO + timedelta(seconds=60)])

    @rastreia("CA-019", "TNET3-09")
    def test_replay_servico_tick_atrasado_libera_intervalo_contiguo_ate_concluir(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=59)
        self.assertEqual(self.servico.liberar(replay_id), ())          # 59 s: nada vence
        self.assertEqual(self.estado(replay_id).revision, 1)
        self.relogio.avancar(seconds=1)
        self.assertEqual(self.servico.liberar(replay_id), (1,))        # 60 s: a amostra 1
        self.relogio.avancar(minutes=10)                               # worker parado: alcança de forma contígua
        self.assertEqual(self.servico.liberar(replay_id), (2, 3))
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("concluida", AMOSTRAS - 1))
        self.assertEqual(self.indices(replay_id), list(range(AMOSTRAS)))
        self.assertEqual(estado.instante_simulado_cursor, self.preparacao.amostras[-1].simulated_at)
        ultima = self.repos.replay.transicoes(replay_id)[-1]
        self.assertEqual((ultima.de, ultima.para, ultima.motivo), ("executando", "concluida", "liberacao_replay"))
        self.relogio.avancar(minutes=10)
        self.assertEqual(self.servico.liberar(replay_id), ())          # terminal: sem reinício automático
        self.assertEqual(self.estado(replay_id), estado)
        self.assertEqual(self.repos.replay.em_execucao(), [])

    @rastreia("CA-019", "TNET3-09")
    def test_replay_servico_duas_conexoes_concorrentes_um_unico_efeito(self):
        replay_id = self.iniciado()
        self.relogio.avancar(minutes=2)
        servicos = [self.servico, self.outro_servico()]
        barreira, resultados = threading.Barrier(2), []

        def liberar(servico):
            try:
                barreira.wait(10)
                resultados.append(servico.liberar(replay_id))
            except BaseException as erro:          # noqa: BLE001 — o resultado é conferido abaixo
                resultados.append(erro)

        fios = [threading.Thread(target=liberar, args=(servico,)) for servico in servicos]
        for fio in fios:
            fio.start()
        for fio in fios:
            fio.join(60)
        self.assertEqual(sorted(resultados, key=len), [(), (1, 2)], resultados)
        estado = self.estado(replay_id)
        self.assertEqual((estado.cursor, estado.revision), (2, 2))     # uma só gravação depois do iniciar
        self.assertEqual(self.indices(replay_id), [0, 1, 2])

    def test_replay_servico_pausar_retomar_conserva_fracao_sem_contar_pausa(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=90)
        self.assertEqual(self.servico.aplicar_controle(replay_id, "pausar", solicitado_por=OPERADOR), (1,))
        self.assertEqual(self.estado(replay_id).state, "pausada")
        self.relogio.avancar(hours=1)
        self.assertEqual(self.servico.liberar(replay_id), ())          # pausada: o tempo não conta
        self.assertEqual(self.servico.aplicar_controle(replay_id, "retomar", solicitado_por=OPERADOR), ())
        self.assertEqual(self.estado(replay_id).state, "executando")
        self.relogio.avancar(seconds=29)
        self.assertEqual(self.servico.liberar(replay_id), ())          # 90 + 29 = 119 s ativos
        self.relogio.avancar(seconds=1)
        self.assertEqual(self.servico.liberar(replay_id), (2,))        # 120 s ativos
        self.assertEqual([(t.de, t.para) for t in self.repos.replay.transicoes(replay_id)],
                         [(None, "pendente"), ("pendente", "executando"), ("executando", "pausada"),
                          ("pausada", "executando")])

    # -- estados terminais ---------------------------------------------------------------------

    def test_replay_servico_encerrar_leva_a_encerrada_sem_erro_e_terminal(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        self.servico.liberar(replay_id)
        self.assertEqual(self.servico.aplicar_controle(replay_id, "encerrar", solicitado_por=OPERADOR), ())
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.erro, estado.cursor), ("encerrada", None, 1))
        ultima = self.repos.replay.transicoes(replay_id)[-1]
        self.assertEqual((ultima.de, ultima.para, ultima.motivo),
                         ("executando", "encerrada", f"encerrar por {OPERADOR}"))
        self.relogio.avancar(minutes=10)
        self.assertEqual(self.servico.liberar(replay_id), ())
        for acao in ("iniciar", "pausar", "retomar", "encerrar"):
            with self.subTest(acao=acao), self.assertRaises(ValueError):
                self.servico.aplicar_controle(replay_id, acao, solicitado_por=OPERADOR)
        with self.assertRaises(ValueError):
            self.servico.falhar(replay_id, "depois do encerramento")
        self.assertEqual(self.estado(replay_id), estado)
        self.assertEqual(self.indices(replay_id), [0, 1])
        pendente = self.criar()                                         # encerrar também vale em pendente
        self.servico.aplicar_controle(pendente, "encerrar", solicitado_por=OPERADOR)
        self.assertEqual((self.estado(pendente).state, self.estado(pendente).cursor), ("encerrada", -1))

    def test_replay_servico_falhar_explicito_vai_para_falhou_com_erro(self):
        replay_id = self.criar()
        with self.assertLogs(LOG_REPLAY, level="ERROR") as registros:
            self.servico.falhar(replay_id, "preparação recusada na partida (teste)")
        self.assertIn("replay.falhou", eventos(registros))
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.erro, estado.cursor),
                         ("falhou", "preparação recusada na partida (teste)", -1))
        ultima = self.repos.replay.transicoes(replay_id)[-1]
        self.assertEqual((ultima.de, ultima.para), ("pendente", "falhou"))
        with self.assertRaises(ValueError):
            self.servico.falhar(replay_id, "de novo")

    def test_replay_servico_tres_ticks_com_falha_levam_a_falhou_com_erro(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        antes = self.estado(replay_id)
        with mock.patch.object(ReplayClock, "tick", side_effect=RuntimeError("falha simulada no tick")):
            for falhas in range(1, LIMITE_TICKS_COM_FALHA):
                with self.assertLogs(LOG_REPLAY, level="WARNING") as registros,                         self.assertRaisesRegex(RuntimeError, "falha simulada no tick"):
                    self.servico.liberar(replay_id)
                self.assertEqual(eventos(registros), ["replay.tick_falhou"])
                self.assertEqual(registros.records[0].falhas_seguidas, falhas)
                self.assertEqual(self.estado(replay_id), antes)        # rollback: nada gravado
            with self.assertLogs(LOG_REPLAY, level="WARNING") as registros:
                self.assertEqual(self.servico.liberar(replay_id), ())
        self.assertEqual(eventos(registros), ["replay.tick_falhou", "replay.falhou"])
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("falhou", 0))
        self.assertIn("3 ticks seguidos com falha", estado.erro)
        self.assertIn("falha simulada no tick", estado.erro)
        self.assertEqual(self.indices(replay_id), [0])
        self.assertEqual((self.repos.replay.transicoes(replay_id)[-1].de,
                          self.repos.replay.transicoes(replay_id)[-1].para), ("executando", "falhou"))
        self.assertEqual(self.servico.liberar(replay_id), ())          # terminal: o tick não faz nada

    def test_replay_servico_falha_intercalada_com_sucesso_nao_leva_a_falhou(self):
        replay_id = self.iniciado()

        def duas_falhas():
            with mock.patch.object(ReplayClock, "tick", side_effect=RuntimeError("falha simulada")):
                for _ in range(LIMITE_TICKS_COM_FALHA - 1):
                    with self.assertLogs(LOG_REPLAY, level="WARNING"), self.assertRaises(RuntimeError):
                        self.servico.liberar(replay_id)

        duas_falhas()
        self.relogio.avancar(seconds=60)
        self.assertEqual(self.servico.liberar(replay_id), (1,))       # sucesso zera a contagem
        duas_falhas()
        self.assertEqual(self.estado(replay_id).state, "executando")

    def test_replay_servico_relogio_que_recua_registrado_e_pulado_sem_falhou(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=120)
        self.assertEqual(self.servico.liberar(replay_id), (1, 2))
        antes = self.estado(replay_id)
        self.relogio.avancar(minutes=-30)                               # ajuste de NTP para trás
        for _ in range(LIMITE_TICKS_COM_FALHA + 2):
            with self.assertLogs(LOG_REPLAY, level="WARNING") as registros:
                self.assertEqual(self.servico.liberar(replay_id), ())
            self.assertEqual(eventos(registros), ["replay.relogio_retrocedeu"])
            self.assertEqual(self.estado(replay_id), antes)            # pulado: nada gravado
        self.relogio.agora = antes.last_real_at + timedelta(seconds=60)  # agora >= last_real_at de novo
        self.assertEqual(self.servico.liberar(replay_id), (3,))
        self.assertEqual(self.estado(replay_id).state, "concluida")
        self.assertNotIn("falhou", [t.para for t in self.repos.replay.transicoes(replay_id)])

    # -- CA-052: novo início exige novo ID -------------------------------------------------------

    @rastreia("CA-052", "TNET3-09")
    def test_replay_servico_novo_inicio_exige_novo_id(self):
        primeira = self.iniciado()
        self.relogio.avancar(seconds=60)
        self.servico.liberar(primeira)
        with self.assertRaises(ReproducaoAtivaExistente):              # uma só execução ativa (DEC-042, item 4)
            self.servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        with self.assertRaises(ReproducaoAtivaExistente):
            self.repos.replay.criar("replay-teste-segunda-ativa", self.preparacao.id, solicitado_por=OPERADOR)
        self.assertIsNone(self.repos.replay.obter("replay-teste-segunda-ativa"))
        self.servico.aplicar_controle(primeira, "encerrar", solicitado_por=OPERADOR)
        encerrada = self.estado(primeira)
        with self.assertRaises(ValueError):                             # a mesma execução não recomeça
            self.servico.aplicar_controle(primeira, "iniciar", solicitado_por=OPERADOR)
        with self.assertRaises(ReproducaoJaRegistrada):                 # o ID não é reaproveitado
            self.repos.replay.criar(primeira, self.preparacao.id, solicitado_por=OPERADOR)
        segunda = self.iniciado()                                       # recomeçar = nova execução, novo ID
        self.assertNotEqual(segunda, primeira)
        self.assertEqual(self.estado(primeira), encerrada)              # a anterior fica guardada, intacta
        self.assertEqual(self.indices(primeira), [0, 1])
        self.assertEqual(self.indices(segunda), [0])                    # liberações próprias: não somam às da 1ª
        self.assertEqual(self.estado(segunda).preparation_id, self.preparacao.id)

    # -- recusas e atomicidade -----------------------------------------------------------------

    def test_replay_servico_acao_desconhecida_ou_execucao_inexistente_recusadas(self):
        replay_id = self.criar()
        for acao in ("reiniciar", "acelerar", "saltar"):
            with self.subTest(acao=acao), self.assertRaises(ValueError):
                self.servico.aplicar_controle(replay_id, acao, solicitado_por=OPERADOR)
        with self.assertRaises(ReproducaoInexistente):
            self.servico.liberar("replay-inexistente")
        with self.assertRaises(ReproducaoInexistente):
            self.servico.aplicar_controle("replay-inexistente", "iniciar", solicitado_por=OPERADOR)
        self.assertEqual(self.estado(replay_id).revision, 0)

    def test_replay_servico_transicao_com_liberacao_nao_contigua_recusada_sem_efeito(self):
        replay_id = self.iniciado()
        self.relogio.avancar(minutes=2)
        antes = self.estado(replay_id)

        def pula_um(relogio, agora):
            novo, liberadas = relogio.tick(agora)
            return novo, liberadas[1:]

        with self.assertRaisesRegex(ValueError, "contíguas"):
            self.repos.replay.aplicar(replay_id, pula_um, agora=self.relogio(), motivo="teste")
        self.assertEqual(self.estado(replay_id), antes)
        self.assertEqual(self.indices(replay_id), [0])

    def test_replay_servico_falha_depois_das_liberacoes_e_do_cursor_nada_fica_gravado(self):
        """Liberações, cursor, revision e transição na mesma transação: erro no último passo desfaz tudo."""
        replay_id = self.criar()
        with mock.patch(f"{self.MODULO_REPOSITORIO}.motivo_transicao",
                        side_effect=RuntimeError("falha simulada na transição")):
            with self.assertRaisesRegex(RuntimeError, "falha simulada na transição"):
                self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR)
        estado = self.estado(replay_id)
        self.assertEqual((estado.state, estado.cursor, estado.revision, estado.started_at), ("pendente", -1, 0, None))
        self.assertEqual(self.repos.replay.liberacoes(replay_id), [])
        self.assertEqual(len(self.repos.replay.transicoes(replay_id)), 1)


# --------------------------------------------------------------------------------------------------
# Memória


class ReplayServiceMemoriaTests(ContratoReplayService, unittest.TestCase):
    """`ContratoReplayService` contra `RepositoriosMemoria` (a trava única faz o papel do `FOR UPDATE`)."""

    MODULO_REPOSITORIO = "src.persistence.memory"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.relogio())
            self._repos_memoria.preparacoes.importar(self.preparacao)
        return self._repos_memoria                     # o "armazenamento" é o mesmo objeto

    def test_memoria_repositorios_satisfazem_o_agregado(self):
        self.assertIsInstance(self.repos, Repositorios)

    def test_memoria_sem_relogio_injetado_usa_o_relogio_do_repositorio(self):
        servico = ReplayService(self.repos)            # relogio=None: o instante vem do repositório
        replay_id = servico.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.criados.append(replay_id)
        self.relogio.avancar(seconds=5)
        self.assertEqual(servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR), (0,))
        self.assertEqual(self.estado(replay_id).started_at, INICIO + timedelta(seconds=5))

    def test_memoria_transacao_desfaz_criacao_e_liberacao(self):
        with self.assertRaisesRegex(RuntimeError, "desfazer"):
            with self.repos.transacao():
                replay_id = self.criar()
                self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR)
                raise RuntimeError("desfazer")
        self.assertIsNone(self.estado(replay_id))
        self.assertEqual(self.repos.replay.liberacoes(replay_id), [])
        self.assertEqual(self.repos.replay.transicoes(replay_id), [])
        self.criados.remove(replay_id)
        self.criar()                                   # nada ficou ativo

    def test_memoria_servico_exige_repositorio_do_replay_e_relogio_valido(self):
        with self.assertRaises(TypeError):
            ReplayService(object())
        with self.assertRaises(TypeError):
            ReplayService(self.repos, relogio="agora")
        sem_fuso = ReplayService(self.repos, relogio=lambda: datetime(2026, 11, 3, 12, 0))
        with self.assertRaisesRegex(ValueError, "timezone"):
            sem_fuso.criar(self.preparacao.id, solicitado_por=OPERADOR)
        self.assertEqual(uuid.UUID(self.criar().removeprefix(PREFIXO_ID)).version, 4)


if __name__ == "__main__":
    unittest.main()
