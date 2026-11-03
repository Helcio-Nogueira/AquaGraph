"""TNET3-09 e TNET3-10 (cap. 2 §2.5.1, §2.5.3 e §2.6.1; spec F11 §6.2–§6.4 e §8; DEC-017; DEC-041; DEC-042;
RNF-014): `ReplayService` e a leitura restrita ao cursor.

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

`ContratoReplayLeitura` (TNET3-10) é o mixin da porta `ReplayReadRepository` e do `ReplayService.estado_ativo`:
roda aqui contra a memória e, no `test_pg_replay_views.py`, contra as views do PostgreSQL pelo login do Web App
(`aquagraph_app_login`). Cobre: nenhuma consulta devolve índice além do cursor (RNF-014), em cada passo da
execução; filtros por índice e por ID canônico (DEC-030); estado exposto para a UI (estado, cursor, instante
simulado do cursor e última atualização, `last_real_at`); `concluida` sinalizada (CA-051, parte do backend);
`ativo` é a execução ativa, inclusive `pendente`; consultas repetidas não alteram nada (refresh inerte).

O relógio é injetado (`RelogioFalso`); a preparação é um recorte de 4 amostras de `reference-v1`
(`preparacao_sintetica` de `test_replay_preparacao.py`): dado de teste, não mock do produto.
"""

from datetime import datetime, timedelta, timezone
import itertools
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest import mock
import uuid

from apoio import rastreia
from src.domain.replay import (
    AmostraLiberada, PreparacaoNaoRegistrada, ReproducaoAtivaExistente, ReproducaoInexistente,
    ReproducaoJaRegistrada, ResultadoLigacaoLiberado, ResultadoNoLiberado, TransicaoReproducao,
)
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import ReplayReadRepository, ReplayRepository, Repositorios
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


class ApoioReplay:
    """Base comum dos mixins do replay: relógio injetado, serviço e limpeza das execuções ativas.

    A subclasse define `preparacao` (já importada no repositório da classe ou de cada teste) e `criar_repos()`
    (um `Repositorios` sobre o mesmo armazenamento a cada chamada — no PostgreSQL, uma conexão nova)."""

    preparacao = None
    INICIO_RELOGIO = INICIO

    def criar_repos(self):
        raise NotImplementedError

    def setUp(self):
        super().setUp()
        self.relogio = RelogioFalso(self.INICIO_RELOGIO)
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


class ContratoReplayService(ApoioReplay):
    """Bateria única do `ReplayService`. A subclasse define `preparacao`, `criar_repos()` (um `Repositorios`
    com `replay`) e `MODULO_REPOSITORIO` (onde a implementação usa `motivo_transicao`)."""

    MODULO_REPOSITORIO = ""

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
# Mixin de contrato da leitura restrita ao cursor (TNET3-10)

# DEC-030 (cap. 3 §3.4.2): prefixo por tipo WNTR — referência independente da implementação, até existir
# `src/domain/ids.py` (TCV-02.a).
PREFIXOS_DEC030 = {"Junction": "N-", "Tank": "TQ-", "Reservoir": "RSV-", "Pipe": "T-", "Pump": "B-", "Valve": "V-"}
INICIO_LEITURA = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
_DIAS_LEITURA = itertools.count()


class ContratoReplayLeitura(ApoioReplay):
    """Bateria única da porta `ReplayReadRepository` e do `ReplayService.estado_ativo` (TNET3-10; cap. 2 §2.5.1,
    §2.5.3 e §2.6.1, item 5; RNF-014). A subclasse define `preparacao` e `criar_repos()` (um `Repositorios` com
    `replay`, para escrever como o worker, e `replay_leitura`, a porta sob teste — no PostgreSQL, sobre as views
    e pelo login do Web App).

    O relógio injetado de cada teste começa num dia novo a partir de 2030 (`INICIO_LEITURA`): no PostgreSQL,
    `created_at` é o `now()` do banco e a ordem de `v_replay_ativo` compara `COALESCE(started_at, created_at)`;
    com o início no futuro e crescente, a execução iniciada no teste corrente é sempre a mais recente do schema
    da classe."""

    INICIO_RELOGIO = INICIO_LEITURA

    def setUp(self):
        super().setUp()
        self.inicio = INICIO_LEITURA + timedelta(days=next(_DIAS_LEITURA))
        self.relogio.agora = self.inicio                     # o mesmo objeto injetado no serviço

    # -- auxiliares ----------------------------------------------------------------------------

    @property
    def leitura(self):
        return self.repos.replay_leitura

    def esperados_nos(self, replay_id: str, cursor: int) -> list[ResultadoNoLiberado]:
        """Linhas da preparação até o cursor, com o ID canônico da DEC-030, na ordem (índice, ID canônico)."""
        amostras = {amostra.indice: amostra for amostra in self.preparacao.amostras}
        linhas = [ResultadoNoLiberado(
            replay_id=replay_id, sample_index=linha.indice, simulated_at=amostras[linha.indice].simulated_at,
            no_id=PREFIXOS_DEC030[linha.no_tipo] + linha.no_id, no_id_nativo=linha.no_id, node_type=linha.no_tipo,
            pressao_mca=linha.pressao_mca, carga_hidraulica_m=linha.carga_hidraulica_m, demanda_ls=linha.demanda_ls,
            qualidade_trace_pct=linha.qualidade_trace_pct) for linha in self.preparacao.nos if linha.indice <= cursor]
        return sorted(linhas, key=lambda resultado: (resultado.sample_index, resultado.no_id))

    def esperadas_ligacoes(self, replay_id: str, cursor: int) -> list[ResultadoLigacaoLiberado]:
        amostras = {amostra.indice: amostra for amostra in self.preparacao.amostras}
        linhas = [ResultadoLigacaoLiberado(
            replay_id=replay_id, sample_index=linha.indice, simulated_at=amostras[linha.indice].simulated_at,
            ligacao_id=PREFIXOS_DEC030[linha.ligacao_tipo] + linha.ligacao_id, ligacao_id_nativo=linha.ligacao_id,
            link_type=linha.ligacao_tipo, no_montante_id_nativo=linha.no_montante_id,
            no_jusante_id_nativo=linha.no_jusante_id, vazao_ls=linha.vazao_ls, velocidade_ms=linha.velocidade_ms,
            perda_carga_m=linha.perda_carga_m, estado_codigo=linha.estado_codigo)
            for linha in self.preparacao.ligacoes if linha.indice <= cursor]
        return sorted(linhas, key=lambda resultado: (resultado.sample_index, resultado.ligacao_id))

    def conferir_ate_o_cursor(self, replay_id: str, cursor: int) -> None:
        """Toda consulta da porta devolve exatamente o que vai de 0 ao cursor — nada além (RNF-014)."""
        amostras = self.leitura.amostras_liberadas(replay_id)
        self.assertEqual([amostra.sample_index for amostra in amostras], list(range(cursor + 1)))
        self.assertEqual([amostra.simulated_at for amostra in amostras],
                         [amostra.simulated_at for amostra in self.preparacao.amostras[:cursor + 1]])
        todos = list(range(AMOSTRAS))
        self.assertEqual(self.leitura.resultados_nos(replay_id), self.esperados_nos(replay_id, cursor))
        self.assertEqual(self.leitura.resultados_nos(replay_id, indices=todos), self.esperados_nos(replay_id, cursor))
        self.assertEqual(self.leitura.resultados_ligacoes(replay_id), self.esperadas_ligacoes(replay_id, cursor))
        self.assertEqual(self.leitura.resultados_ligacoes(replay_id, indices=todos),
                         self.esperadas_ligacoes(replay_id, cursor))
        futuros = list(range(cursor + 1, AMOSTRAS))
        self.assertEqual(self.leitura.resultados_nos(replay_id, indices=futuros), [])
        self.assertEqual(self.leitura.resultados_ligacoes(replay_id, indices=futuros), [])

    # -- porta ---------------------------------------------------------------------------------

    def test_replay_leitura_implementacao_satisfaz_a_porta(self):
        self.assertIsInstance(self.leitura, ReplayReadRepository)

    @rastreia("RNF-014", "TNET3-10")
    def test_replay_leitura_nada_alem_do_cursor_em_nenhuma_consulta(self):
        replay_id = self.criar()
        self.conferir_ate_o_cursor(replay_id, -1)                      # pendente: nada liberado
        self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR)
        self.conferir_ate_o_cursor(replay_id, 0)
        self.relogio.avancar(seconds=60)
        self.assertEqual(self.servico.liberar(replay_id), (1,))
        self.conferir_ate_o_cursor(replay_id, 1)
        self.assertEqual(len(self.leitura.resultados_nos(replay_id)), 2 * 97)
        self.assertEqual(len(self.leitura.resultados_ligacoes(replay_id)), 2 * 119)
        self.relogio.avancar(seconds=59)
        self.assertEqual(self.servico.liberar(replay_id), ())         # 119 s: a amostra 2 ainda não venceu
        self.conferir_ate_o_cursor(replay_id, 1)
        self.relogio.avancar(minutes=10)
        self.assertEqual(self.servico.liberar(replay_id), (2, 3))
        self.conferir_ate_o_cursor(replay_id, AMOSTRAS - 1)

    def test_replay_leitura_filtros_por_indice_e_por_id_canonico(self):
        replay_id = self.iniciado()
        self.relogio.avancar(seconds=60)
        self.servico.liberar(replay_id)                                  # cursor 1
        no = self.preparacao.nos[0]
        canonico = PREFIXOS_DEC030[no.no_tipo] + no.no_id
        bomba = next(linha for linha in self.preparacao.ligacoes if linha.ligacao_tipo == "Pump")
        canonico_bomba = "B-" + bomba.ligacao_id
        nos = self.leitura.resultados_nos(replay_id, nos=[canonico, "N-inexistente"])
        self.assertEqual([(r.sample_index, r.no_id, r.no_id_nativo) for r in nos],
                         [(0, canonico, no.no_id), (1, canonico, no.no_id)])
        self.assertEqual(self.leitura.resultados_nos(replay_id, nos=[no.no_id]), [])      # o nativo não é a chave
        self.assertEqual(self.leitura.resultados_nos(replay_id, indices=[1], nos=[canonico]), nos[1:])
        bombas = self.leitura.resultados_ligacoes(replay_id, ligacoes=[canonico_bomba], indices=[0, 1, 2, 3])
        self.assertEqual([(r.sample_index, r.link_type, r.velocidade_ms) for r in bombas],
                         [(0, "Pump", None), (1, "Pump", None)])             # bomba sem velocidade: vazio
        self.assertEqual(self.leitura.resultados_nos(replay_id, indices=[]), [])
        self.assertEqual(self.leitura.resultados_ligacoes(replay_id, ligacoes=[]), [])
        for argumentos in ({"nos": canonico}, {"indices": ["0"]}, {"indices": [True]}, {"indices": "01"}):
            with self.subTest(argumentos=argumentos), self.assertRaises(TypeError):
                self.leitura.resultados_nos(replay_id, **argumentos)
        with self.assertRaises(TypeError):
            self.leitura.resultados_ligacoes(replay_id, ligacoes=canonico_bomba)

    def test_replay_leitura_execucao_inexistente(self):
        with self.assertRaises(ReproducaoInexistente):
            self.leitura.estado("replay-inexistente")
        self.assertEqual(self.leitura.amostras_liberadas("replay-inexistente"), [])
        self.assertEqual(self.leitura.resultados_nos("replay-inexistente"), [])
        self.assertEqual(self.leitura.resultados_ligacoes("replay-inexistente", indices=[0]), [])

    # -- estado para a UI ----------------------------------------------------------------------

    @rastreia("RNF-014", "TNET3-10")
    def test_replay_leitura_estado_ativo_expoe_estado_instante_e_ultima_atualizacao(self):
        """A faixa recebe estado, amostra (cursor/total), instante simulado do cursor — nunca de amostra além
        dele — e a última atualização (`last_real_at`: instante real da última gravação)."""
        inicio = self.inicio
        replay_id = self.criar()
        estado = self.servico.estado_ativo()
        self.assertEqual((estado.replay_id, estado.state, estado.cursor, estado.sample_count),
                         (replay_id, "pendente", -1, AMOSTRAS))
        self.assertEqual((estado.instante_simulado_cursor, estado.last_real_at, estado.started_at), (None, None, None))
        self.servico.aplicar_controle(replay_id, "iniciar", solicitado_por=OPERADOR)
        estado = self.servico.estado_ativo()
        self.assertEqual((estado.state, estado.cursor), ("executando", 0))
        self.assertEqual(estado.instante_simulado_cursor, self.preparacao.amostras[0].simulated_at)
        self.assertEqual((estado.last_real_at, estado.started_at), (inicio, inicio))
        self.relogio.avancar(seconds=90)
        self.servico.liberar(replay_id)                                  # libera a 1; a 2 vence aos 120 s
        estado = self.servico.estado_ativo()
        self.assertEqual(estado.cursor, 1)
        self.assertEqual(estado.instante_simulado_cursor, self.preparacao.amostras[1].simulated_at)
        self.assertEqual(estado.last_real_at, inicio + timedelta(seconds=90))
        self.relogio.avancar(seconds=10)
        self.servico.liberar(replay_id)                                  # sem efeito: nada gravado
        self.assertEqual(self.servico.estado_ativo(), estado)            # a última atualização não muda
        self.servico.aplicar_controle(replay_id, "pausar", solicitado_por=OPERADOR)
        estado = self.servico.estado_ativo()
        self.assertEqual((estado.state, estado.cursor, estado.last_real_at),
                         ("pausada", 1, inicio + timedelta(seconds=100)))
        self.assertEqual(estado, self.leitura.estado(replay_id))         # a mesma leitura pela porta
        self.assertEqual(estado, self.repos.replay.obter(replay_id))     # e a do worker, nas tabelas-base

    @rastreia("CA-051", "TNET3-10")
    def test_replay_leitura_concluida_sinalizada_sem_reinicio_automatico(self):
        """Parte do backend do CA-051: no esgotamento da série, o estado exposto é `concluida`, com o cursor na
        última amostra; ticks seguintes não liberam nada nem reiniciam (a faixa é da TUI-04)."""
        replay_id = self.iniciado()
        self.relogio.avancar(minutes=10)
        self.assertEqual(self.servico.liberar(replay_id), (1, 2, 3))
        estado = self.servico.estado_ativo()
        self.assertEqual((estado.replay_id, estado.state, estado.cursor, estado.sample_count),
                         (replay_id, "concluida", AMOSTRAS - 1, AMOSTRAS))
        self.assertEqual(estado.instante_simulado_cursor, self.preparacao.amostras[-1].simulated_at)
        self.relogio.avancar(hours=1)
        self.assertEqual(self.servico.liberar(replay_id), ())
        self.assertEqual(self.servico.estado_ativo(), estado)
        self.conferir_ate_o_cursor(replay_id, AMOSTRAS - 1)

    def test_replay_leitura_ativo_e_a_execucao_ativa_inclusive_pendente(self):
        primeira = self.iniciado()
        self.servico.aplicar_controle(primeira, "encerrar", solicitado_por=OPERADOR)
        self.assertNotIn(self.servico.estado_ativo().state, ESTADOS_ATIVOS)   # nenhuma ativa
        self.relogio.avancar(minutes=5)
        segunda = self.criar()
        self.assertEqual((self.servico.estado_ativo().replay_id, self.servico.estado_ativo().state),
                         (segunda, "pendente"))
        self.servico.aplicar_controle(segunda, "iniciar", solicitado_por=OPERADOR)
        self.assertEqual((self.servico.estado_ativo().replay_id, self.servico.estado_ativo().state),
                         (segunda, "executando"))
        self.assertEqual(self.leitura.estado(primeira).state, "encerrada")
        self.conferir_ate_o_cursor(primeira, 0)                          # a anterior continua consultável

    @rastreia("CA-019", "TNET3-10")
    def test_replay_leitura_consultas_repetidas_nao_alteram_o_replay(self):
        """Refresh inerte (DEC-015): ler não libera, não avança o relógio e não grava nada."""
        replay_id = self.iniciado()
        self.relogio.avancar(minutes=2)                                  # há amostras vencidas e não liberadas
        antes = (self.repos.replay.obter(replay_id), self.repos.replay.liberacoes(replay_id),
                 self.repos.replay.transicoes(replay_id))
        for _ in range(3):
            self.servico.estado_ativo()
            self.leitura.estado(replay_id)
            self.leitura.amostras_liberadas(replay_id)
            self.leitura.resultados_nos(replay_id, indices=[0, 1, 2])
            self.leitura.resultados_ligacoes(replay_id)
        depois = (self.repos.replay.obter(replay_id), self.repos.replay.liberacoes(replay_id),
                  self.repos.replay.transicoes(replay_id))
        self.assertEqual(depois, antes)
        self.assertEqual(self.servico.estado_ativo().cursor, 0)          # só o tick do worker libera
        self.assertEqual(self.servico.liberar(replay_id), (1, 2))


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


class ReplayLeituraMemoriaTests(ContratoReplayLeitura, unittest.TestCase):
    """`ContratoReplayLeitura` contra `ReplayLeituraMemoria` (`RepositoriosMemoria.replay_leitura`)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.preparacao = preparacao_de_teste()

    def criar_repos(self):
        if not hasattr(self, "_repos_memoria"):
            self._repos_memoria = RepositoriosMemoria(relogio=lambda: self.relogio())
            self._repos_memoria.preparacoes.importar(self.preparacao)
        return self._repos_memoria

    def test_memoria_leitura_sem_execucao_nenhuma_ativa(self):
        self.assertIsNone(self.servico.estado_ativo())
        self.assertIsNone(self.leitura.ativo())

    @rastreia("RNF-014", "TNET3-10")
    def test_memoria_leitura_liberacao_alem_do_cursor_plantada_nao_aparece(self):
        """Defesa redundante, como nas views: uma liberação além do cursor (estado inconsistente plantado de
        propósito) não aparece em nenhuma consulta nem no estado."""
        replay_id = self.iniciado()                                      # cursor 0
        amostra = self.preparacao.amostras[2]
        self.repos.replay._liberacoes[replay_id].append(AmostraLiberada(
            replay_id=replay_id, sample_index=2, elapsed_s=amostra.instante_relativo_s,
            simulated_at=amostra.simulated_at, available_at=self.inicio, ingested_at=None, analyzed_at=None))
        self.conferir_ate_o_cursor(replay_id, 0)
        self.assertEqual({r.sample_index for r in self.leitura.resultados_ligacoes(replay_id, indices=[0, 2])}, {0})
        estado = self.servico.estado_ativo()
        self.assertEqual((estado.cursor, estado.instante_simulado_cursor),
                         (0, self.preparacao.amostras[0].simulated_at))

    def test_memoria_leitura_ativo_sem_ativa_segue_a_ordem_da_view(self):
        """A ordem de `v_replay_ativo` (0001a): sem ativa, a mais recente por `COALESCE(started_at, created_at)`."""
        iniciada = self.iniciado()                                       # started_at = início
        self.servico.aplicar_controle(iniciada, "encerrar", solicitado_por=OPERADOR)
        self.relogio.avancar(hours=1)
        pendente = self.criar()                                          # created_at = início + 1 h, sem started_at
        self.servico.aplicar_controle(pendente, "encerrar", solicitado_por=OPERADOR)
        self.assertEqual(self.servico.estado_ativo().replay_id, pendente)
        self.relogio.avancar(hours=1)
        outra = self.iniciado()                                          # started_at = início + 2 h
        self.relogio.avancar(minutes=10)
        self.servico.liberar(outra)                                      # concluída
        self.assertEqual((self.servico.estado_ativo().replay_id, self.servico.estado_ativo().state),
                         (outra, "concluida"))

    def test_memoria_servico_so_de_leitura_consulta_e_sem_leitura_recusa(self):
        so_leitura = ReplayService(SimpleNamespace(replay_leitura=self.repos.replay_leitura))
        replay_id = self.iniciado()
        self.assertEqual(so_leitura.estado_ativo().replay_id, replay_id)
        so_escrita = ReplayService(SimpleNamespace(replay=self.repos.replay))
        with self.assertRaisesRegex(TypeError, "replay_leitura"):
            so_escrita.estado_ativo()

    def test_memoria_leitura_devolve_copias_imutaveis(self):
        replay_id = self.iniciado()
        resultado = self.leitura.resultados_nos(replay_id)[0]
        with self.assertRaises(AttributeError):
            resultado.pressao_mca = 0.0                                  # frozen: o repositório não muda
        self.assertEqual(self.leitura.resultados_nos(replay_id)[0], resultado)


if __name__ == "__main__":
    unittest.main()
