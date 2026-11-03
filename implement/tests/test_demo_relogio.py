"""DF-01 (DEC-015, DEC-017, DEC-041, DEC-042, DEC-054; cap. 3 §3.7; cap. 4 §4.6.7): relógio de demonstração do perfil
`demo` — 1 amostra por minuto por padrão, velocidade configurável, compartilhado entre sessões, F5 não avança, pausa,
retomada e reinício pelo operador da demo, fim sem reinício automático.

Relógio sempre injetado (`RelogioAjustavel`); nenhum teste dorme.
"""

import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from apoio import RelogioAjustavel, contexto_demo, rastreia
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

    def test_relogio_demo_velocidade_invalida_so_afeta_o_perfil_demo(self):
        """Revisão do DF-01, nota d: a velocidade da demo só é lida no perfil `demo`; um valor inválido não impede
        os perfis `memoria` e `postgres` de subir (eles ficam com o padrão, que não usam)."""
        sem_env = Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env"
        for persistencia, extra in (("memoria", {}), ("postgres", {"AQUAGRAPH_DB_USUARIO": "aquagraph_dev"})):
            for valor in ("0", "7", "rapido"):
                with self.subTest(persistencia=persistencia, valor=valor):
                    config = carregar_configuracao({"AQUAGRAPH_PERSISTENCIA": persistencia, "AQUAGRAPH_PERFIL": "teste",
                                                    "AQUAGRAPH_DIR_DADOS": tempfile.gettempdir(),
                                                    "AQUAGRAPH_DEMO_S_POR_AMOSTRA": valor, **extra}, sem_env)
                    self.assertEqual((config.persistencia, config.demo_s_por_amostra), (persistencia, 60))

    def test_relogio_demo_sem_acesso_publico_a_serie_alem_do_cursor(self):
        """Revisão do DF-01, nota a (RNF-014): o relógio entregue à UI (`ctx.replay`) não expõe a preparação nem
        amostra alguma; só o estado no cursor. Nenhum atributo público devolve a série."""
        from src.replay.preparacao import PreparacaoValidada

        self.assertFalse(hasattr(self.replay, "preparacao"))
        for nome in dir(self.replay):
            if nome.startswith("_"):
                continue
            with self.subTest(atributo=nome):
                valor = getattr(self.replay, nome)
                self.assertNotIsInstance(valor, PreparacaoValidada)
                self.assertFalse(isinstance(valor, (list, tuple)) and any(
                    hasattr(item, "simulated_at") for item in valor), nome)
        self.assertEqual(set(n for n in dir(self.replay) if not n.startswith("_")), {
            "ajustar_velocidade", "cursor_de", "estado", "estado_ativo", "estado_operacional", "iniciar", "pausar",
            "reiniciar", "retomar", "segundos_por_amostra", "velocidades"})

    def test_relogio_demo_ajustar_velocidade_sem_salto_no_tempo(self):
        """DF-02 (painel do operador): mudar a velocidade conserva o cursor e a fração decorrida da amostra; só o ritmo
        das próximas liberações muda. Nada além do cursor é liberado no instante da mudança."""
        self.relogio.avancar(seconds=150)                             # amostra 2 + metade da 3ª (60 s/amostra)
        antes = self.replay.estado_ativo()
        depois = self.replay.ajustar_velocidade(10, solicitado_por=OPERADOR)
        self.assertEqual((depois.replay_id, depois.state, depois.cursor), (antes.replay_id, "executando", 2))
        self.assertGreater(depois.revision, antes.revision)
        self.assertEqual(self.replay.segundos_por_amostra, 10)
        self.relogio.avancar(seconds=4)                               # metade de 10 s já decorrida: faltam 5 s
        self.assertEqual(self.cursor(), 2)
        self.relogio.avancar(seconds=1)
        self.assertEqual(self.cursor(), 3)
        self.relogio.avancar(seconds=10 * 44)
        self.assertEqual(self.cursor(), 47)
        self.assertEqual(self.replay.estado_operacional().replay.instante_simulado_cursor,
                         INICIO_SIMULADO + timedelta(hours=47))
        # pausada: a mudança vale e a fração se conserva; ao retomar, o novo ritmo
        self.replay.pausar(solicitado_por=OPERADOR)
        self.replay.ajustar_velocidade(60, solicitado_por=OPERADOR)
        self.relogio.avancar(hours=1)
        self.assertEqual((self.replay.estado_ativo().state, self.cursor()), ("pausada", 47))
        self.replay.retomar(solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=59)
        self.assertEqual(self.cursor(), 47)
        self.relogio.avancar(seconds=1)
        self.assertEqual(self.cursor(), 48)
        # reiniciar mantém a velocidade escolhida; opções e valores inválidos
        self.replay.ajustar_velocidade(5, solicitado_por=OPERADOR)
        self.replay.reiniciar(solicitado_por=OPERADOR)
        self.relogio.avancar(seconds=5)
        self.assertEqual(self.cursor(), 1)
        self.assertEqual(self.replay.velocidades, (60, 30, 10, 5, 1))
        for invalido in (0, 7, 3601, "5", 2.5):
            with self.subTest(invalido=invalido), self.assertRaises(ValueError):
                self.replay.ajustar_velocidade(invalido, solicitado_por=OPERADOR)
        with self.assertRaises(ValueError):
            self.replay.ajustar_velocidade(10, solicitado_por=" ")
        self.assertEqual(self.replay.segundos_por_amostra, 5)

    def test_relogio_demo_ajustar_velocidade_antes_do_inicio_vale_para_a_partida(self):
        from src.demo.dados import carregar_dados_demo
        from src.demo.relogio import RelogioDemonstracao

        relogio = RelogioAjustavel(datetime(2026, 11, 3, 12, 0, tzinfo=timezone.utc))
        replay = RelogioDemonstracao(carregar_dados_demo(self.contexto.config.preparacao).preparacao, relogio=relogio,
                                     regras=self.contexto.regras, iniciar=False)
        self.assertEqual(replay.ajustar_velocidade(5, solicitado_por=OPERADOR).state, "pendente")
        replay.iniciar(solicitado_por=OPERADOR)
        relogio.avancar(seconds=5)
        self.assertEqual(replay.estado_ativo().cursor, 1)

    def test_relogio_demo_velocidade_configurada_entra_nas_opcoes(self):
        rapido = contexto_demo(ambiente={"AQUAGRAPH_DEMO_S_POR_AMOSTRA": "15"})
        self.assertEqual(rapido.replay.velocidades, (60, 30, 15, 10, 5, 1))


if __name__ == "__main__":
    unittest.main()
