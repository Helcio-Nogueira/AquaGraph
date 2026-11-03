"""DF-01 (DEC-015, DEC-017, DEC-041, DEC-042, DEC-054; cap. 3 §3.7; cap. 4 §4.6.7): relógio de demonstração do perfil
`demo` — 1 amostra por minuto por padrão, velocidade configurável, compartilhado entre sessões, F5 não avança, pausa,
retomada e reinício pelo operador da demo, fim sem reinício automático.

Relógio sempre injetado (`RelogioAjustavel`); nenhum teste dorme.
"""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from apoio import contexto_demo, rastreia
from src.config import carregar_configuracao
from src.domain.replay import ReproducaoInexistente
from src.services.replay_service import ControleDemonstracao, LeituraReproducao


INICIO_SIMULADO = datetime(2026, 11, 1, tzinfo=timezone.utc)
OPERADOR = "operador-demo-teste"


class RelogioDemonstracaoTests(unittest.TestCase):
    def setUp(self):
        self.contexto = contexto_demo()
        self.replay = self.contexto.replay
        self.relogio = self.contexto.relogio

    def cursor(self) -> int:
        return self.replay.estado_ativo().cursor

    def test_relogio_demo_satisfaz_as_interfaces_e_inicia_na_amostra_0(self):
        self.assertIsInstance(self.replay, LeituraReproducao)
        self.assertIsInstance(self.replay, ControleDemonstracao)
        estado = self.replay.estado_ativo()
        self.assertEqual((estado.state, estado.cursor, estado.sample_count), ("executando", 0, 169))
        self.assertEqual(estado.instante_simulado_cursor, INICIO_SIMULADO)
        self.assertEqual(estado.scenario_id, "net3-reference-v1")
        self.assertTrue(estado.replay_id.startswith("replay-"))
        operacional = self.replay.estado_operacional()
        self.assertEqual((operacional.processamento, operacional.replay, self.replay.segundos_por_amostra),
                         ("ativo", estado, 60))
        self.assertEqual(self.contexto.consulta.get_replay_status(), estado)

    def test_relogio_demo_uma_amostra_por_minuto_por_padrao(self):
        """DEC-017: a amostra i vence com 60·i s de tempo ativo; amostra 47 = Dia 2 · 23:00 UTC."""
        self.relogio.avancar(seconds=59)
        self.assertEqual(self.cursor(), 0)
        self.relogio.avancar(seconds=1)
        self.assertEqual(self.cursor(), 1)
        self.relogio.avancar(minutes=46)
        estado = self.replay.estado_ativo()
        self.assertEqual(estado.cursor, 47)
        self.assertEqual(estado.instante_simulado_cursor, INICIO_SIMULADO + timedelta(hours=47))

    @rastreia("CA-019")
    def test_relogio_demo_consultas_repetidas_e_f5_nao_avancam(self):
        """DEC-015: consultar não avança: 200 consultas (várias "sessões" ao mesmo contexto, como no F5) no mesmo
        instante deixam cursor e `revision` iguais; só o tempo real ativo decorrido muda o cursor."""
        self.relogio.avancar(minutes=3, seconds=30)
        antes = self.replay.estado_ativo()
        for _ in range(100):
            self.assertEqual(self.replay.estado_operacional().replay, antes)
            self.assertEqual(self.contexto.consulta.get_sector_detail("net3").reproducao, antes)
        self.relogio.avancar(seconds=29)
        self.assertEqual((self.replay.estado_ativo().cursor, self.replay.estado_ativo().revision),
                         (antes.cursor, antes.revision))
        self.relogio.avancar(seconds=1)
        depois = self.replay.estado_ativo()
        self.assertEqual((depois.cursor, depois.revision), (antes.cursor + 1, antes.revision + 1))

    @rastreia("CA-019")
    def test_relogio_demo_cursor_depende_so_do_tempo_e_nao_do_numero_de_consultas(self):
        """Dois contextos com o mesmo relógio: um consultado a cada 7 s por 25 min, outro só no fim → mesmo estado."""
        outro = contexto_demo()
        for _ in range(25 * 60 // 7):
            self.relogio.avancar(seconds=7)
            self.replay.estado_operacional()
        outro.relogio.agora = self.relogio.agora
        a, b = self.replay.estado_ativo(), outro.replay.estado_ativo()
        self.assertEqual((a.cursor, a.state, a.instante_simulado_cursor), (b.cursor, b.state, b.instante_simulado_cursor))
        self.assertEqual(a.cursor, 25 * 60 // 7 * 7 // 60)
        self.assertNotEqual(a.replay_id, b.replay_id)                 # cada contexto, a sua reprodução

    def test_relogio_demo_pausa_congela_e_retomada_conserva_a_fracao(self):
        """DEC-042: pausar processa o devido e congela; o tempo pausado não conta; retomar conserva a fração."""
        self.relogio.avancar(seconds=150)
        pausada = self.replay.pausar(solicitado_por=OPERADOR)
        self.assertEqual((pausada.state, pausada.cursor), ("pausada", 2))
        self.relogio.avancar(minutes=30)
        self.assertEqual((self.replay.estado_ativo().state, self.cursor()), ("pausada", 2))
        with self.assertRaises(ValueError):
            self.replay.pausar(solicitado_por=OPERADOR)
        retomada = self.replay.retomar(solicitado_por=OPERADOR)
        self.assertEqual((retomada.state, retomada.cursor), ("executando", 2))
        self.relogio.avancar(seconds=29)
        self.assertEqual(self.cursor(), 2)
        self.relogio.avancar(seconds=1)                               # 150 s + 30 s ativos = 3 amostras
        self.assertEqual(self.cursor(), 3)
        with self.assertRaises(ValueError):
            self.replay.retomar(solicitado_por=OPERADOR)

    def test_relogio_demo_reiniciar_cria_nova_reproducao_na_amostra_0(self):
        """CA-052: reiniciar = nova reprodução, com novo ID, a partir da amostra 0; a anterior fica `encerrada`."""
        self.relogio.avancar(minutes=5)
        anterior = self.replay.estado_ativo()
        nova = self.replay.reiniciar(solicitado_por=OPERADOR)
        self.assertNotEqual(nova.replay_id, anterior.replay_id)
        self.assertEqual((nova.state, nova.cursor, nova.instante_simulado_cursor), ("executando", 0, INICIO_SIMULADO))
        self.assertEqual(self.replay.estado_ativo().replay_id, nova.replay_id)
        encerrada = self.replay.estado(anterior.replay_id)
        self.assertEqual((encerrada.state, encerrada.cursor), ("encerrada", 5))
        self.relogio.avancar(minutes=2)
        self.assertEqual((self.replay.estado(anterior.replay_id).cursor, self.cursor()), (5, 2))
        with self.assertRaises(ReproducaoInexistente):
            self.replay.estado("replay-inexistente")
        with self.assertRaises(ValueError):
            self.replay.reiniciar(solicitado_por=" ")

    def test_relogio_demo_fim_da_serie_concluida_sem_reinicio_automatico(self):
        """CA-051: na amostra 168 a reprodução conclui e não recomeça sozinha; só o operador reinicia."""
        self.relogio.avancar(minutes=168)
        estado = self.replay.estado_ativo()
        self.assertEqual((estado.state, estado.cursor), ("concluida", 168))
        self.relogio.avancar(hours=5)
        self.assertEqual((self.replay.estado_ativo().state, self.cursor()), ("concluida", 168))
        with self.assertRaises(ValueError):
            self.replay.pausar(solicitado_por=OPERADOR)
        self.assertEqual(self.replay.reiniciar(solicitado_por=OPERADOR).cursor, 0)

    def test_relogio_demo_relogio_real_que_recua_nao_altera_o_estado(self):
        self.relogio.avancar(minutes=10)
        antes = self.replay.estado_ativo()
        with self.assertLogs("aquagraph.demo", level="WARNING"):
            self.relogio.agora -= timedelta(minutes=3)
            self.assertEqual(self.replay.estado_ativo(), antes)

    def test_relogio_demo_velocidade_configuravel(self):
        """`AQUAGRAPH_DEMO_S_POR_AMOSTRA=5`: 1 amostra a cada 5 s; a faixa recebe a velocidade do serviço."""
        rapido = contexto_demo(ambiente={"AQUAGRAPH_DEMO_S_POR_AMOSTRA": "5"})
        self.assertEqual(rapido.config.demo_s_por_amostra, 5)
        rapido.relogio.avancar(seconds=4)
        self.assertEqual(rapido.replay.estado_ativo().cursor, 0)
        rapido.relogio.avancar(seconds=1)
        self.assertEqual(rapido.replay.estado_ativo().cursor, 1)
        rapido.relogio.avancar(seconds=46 * 5)
        self.assertEqual(rapido.replay.estado_ativo().cursor, 47)
        self.assertEqual(rapido.replay.segundos_por_amostra, 5)
        self.assertEqual(contexto_demo(cursor=10, ambiente={"AQUAGRAPH_DEMO_S_POR_AMOSTRA": "30"})
                         .replay.estado_ativo().cursor, 10)

    def test_relogio_demo_velocidade_invalida_recusada_na_configuracao(self):
        sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"
        base = {"AQUAGRAPH_PERSISTENCIA": "demo", "AQUAGRAPH_PERFIL": "teste",
                "AQUAGRAPH_DIR_DADOS": tempfile.gettempdir()}
        self.assertEqual(carregar_configuracao(base, sem_env).demo_s_por_amostra, 60)
        for valor in ("0", "7", "-5", "rapido", "3601"):
            with self.subTest(valor=valor), self.assertRaisesRegex(ValueError, "AQUAGRAPH_DEMO_S_POR_AMOSTRA"):
                carregar_configuracao({**base, "AQUAGRAPH_DEMO_S_POR_AMOSTRA": valor}, sem_env)


if __name__ == "__main__":
    unittest.main()
