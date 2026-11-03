"""TNET3-04 (cap. 2 §2.5.3; DEC-017; DEC-041, itens 2 e 4; spec F11 §6.2): acréscimos aditivos do relógio.

- `ReplayClock.reidratar` reconstrói, a partir do estado persistido (`replay_runs`), o mesmo valor que as
  operações do núcleo produzem, e o relógio reidratado se comporta como o original; combinações que o
  núcleo não produz (cursor fora de `-1..sample_count-1`, estado incompatível com o cursor, cursor
  incompatível com o tempo ativo, horário sem timezone, `erro` fora de `falhou`) são recusadas.
- `falhar` e `encerrar` levam `pendente`/`executando`/`pausada` aos estados terminais `falhou` (com `erro`)
  e `encerrada` (v2), sem liberar amostras, sem mexer no cursor nem no tempo ativo; estados terminais
  não mudam mais e recomeçar exige outro objeto/ID.
- Os parâmetros 60 (`acceleration`) e 3600 (`sample_step_s`) da DEC-017 são explícitos; o período real
  por amostra é `sample_step_s / acceleration`.

Testes de núcleo, com relógio injetado e sem banco: não comprovam replay persistente (TNET3-09) nem
CA-019 (por isso sem `@rastreia`; os testes do serviço e o E2E é que verificam o CA).
"""

from dataclasses import fields
from datetime import datetime, timedelta, timezone
import unittest

from src.replay.clock import (
    ACELERACAO_PADRAO,
    ESTADOS,
    PASSO_AMOSTRA_S_PADRAO,
    ReplayClock,
)


T0 = datetime(2026, 11, 1, tzinfo=timezone.utc)


def _persistido(relogio: ReplayClock) -> dict:
    """O que o serviço lê de `replay_runs` para reidratar (todos os campos do valor)."""
    return {f.name: getattr(relogio, f.name) for f in fields(relogio)}


def _reidratar(relogio: ReplayClock) -> ReplayClock:
    dados = _persistido(relogio)
    return ReplayClock.reidratar(
        dados.pop("replay_id"), dados.pop("preparation_id"), dados.pop("sample_count"), **dados)


def _um_de_cada_estado(n: int = 169) -> dict[str, ReplayClock]:
    pendente = ReplayClock("replay-a", "prep-a", n)
    executando, _ = pendente.start(T0)
    executando, _ = executando.tick(T0 + timedelta(seconds=150))
    pausada, _ = executando.pause(T0 + timedelta(seconds=170))
    concluida, _ = executando.tick(T0 + timedelta(minutes=n))
    return {
        "pendente": pendente,
        "executando": executando,
        "pausada": pausada,
        "concluida": concluida,
        "falhou": executando.falhar(T0 + timedelta(seconds=171), "3 ticks seguidos com falha"),
        "encerrada": pausada.encerrar(T0 + timedelta(seconds=172)),
    }


class ParametrosExplicitosTests(unittest.TestCase):
    def test_parametros_padrao_dec017_periodo_de_60_segundos(self):
        relogio = ReplayClock("replay-a", "prep-a", 169)
        self.assertEqual((ACELERACAO_PADRAO, PASSO_AMOSTRA_S_PADRAO), (60, 3600))
        self.assertEqual((relogio.acceleration, relogio.sample_step_s), (60, 3600))
        self.assertEqual(relogio.periodo_real, timedelta(seconds=60))

    def test_parametros_explicitos_outro_fator_muda_o_periodo_de_liberacao(self):
        relogio = ReplayClock("replay-a", "prep-a", 10, acceleration=120, sample_step_s=3600)
        self.assertEqual(relogio.periodo_real, timedelta(seconds=30))
        executando, _ = relogio.start(T0)
        antes, liberadas = executando.tick(T0 + timedelta(seconds=29))
        self.assertEqual((antes.cursor, liberadas), (0, ()))
        depois, liberadas = antes.tick(T0 + timedelta(seconds=90))
        self.assertEqual((depois.cursor, liberadas), (3, (1, 2, 3)))

    def test_parametros_invalidos_recusados(self):
        for parametros in ({"acceleration": 0}, {"acceleration": -60}, {"acceleration": True},
                           {"acceleration": 60.0}, {"sample_step_s": 0}, {"sample_step_s": "3600"},
                           {"acceleration": 7, "sample_step_s": 3600}):
            with self.subTest(parametros=parametros), self.assertRaises(ValueError):
                ReplayClock("replay-a", "prep-a", 169, **parametros)

    def test_parametros_so_por_nome_posicao_antiga_preservada(self):
        with self.assertRaises(TypeError):
            ReplayClock("replay-a", "prep-a", 169, 60)
        for campo in ("state", "cursor", "active_elapsed", "last_real_at", "erro"):
            with self.subTest(campo=campo), self.assertRaises(TypeError):
                ReplayClock("replay-a", "prep-a", 169, **{campo: None})


class ReidratarTests(unittest.TestCase):
    def test_reidratar_estado_de_cada_operacao_igual_ao_original(self):
        relogios = _um_de_cada_estado()
        self.assertEqual(set(relogios), set(ESTADOS))
        for estado, original in relogios.items():
            with self.subTest(estado=estado):
                self.assertEqual(original.state, estado)
                self.assertEqual(_reidratar(original), original)

    def test_reidratar_executando_preserva_fracao_e_libera_como_o_original(self):
        original = _um_de_cada_estado()["executando"]
        self.assertEqual((original.cursor, original.active_elapsed), (2, timedelta(seconds=150)))
        reidratado = _reidratar(original)
        for segundos in (29, 30, 400):
            agora = T0 + timedelta(seconds=150 + segundos)
            with self.subTest(segundos=segundos):
                self.assertEqual(reidratado.tick(agora), original.tick(agora))
        sem_liberar, liberadas = reidratado.tick(T0 + timedelta(seconds=179))
        self.assertEqual((sem_liberar.cursor, liberadas), (2, ()))
        com_liberar, liberadas = sem_liberar.tick(T0 + timedelta(seconds=180))
        self.assertEqual((com_liberar.cursor, liberadas), (3, (3,)))

    def test_reidratar_pausada_retoma_sem_contar_o_tempo_pausado(self):
        original = _um_de_cada_estado()["pausada"]
        reidratado = _reidratar(original)
        retomado = reidratado.resume(T0 + timedelta(hours=5))
        self.assertEqual(retomado, original.resume(T0 + timedelta(hours=5)))
        ainda, liberadas = retomado.tick(T0 + timedelta(hours=5, seconds=9))
        self.assertEqual((ainda.cursor, liberadas), (2, ()))
        avancado, liberadas = ainda.tick(T0 + timedelta(hours=5, seconds=10))
        self.assertEqual((avancado.cursor, liberadas), (3, (3,)))

    def test_reidratar_pendente_inicia_e_terminais_nao_mudam(self):
        relogios = _um_de_cada_estado()
        iniciado, liberadas = _reidratar(relogios["pendente"]).start(T0)
        self.assertEqual((iniciado.state, iniciado.cursor, liberadas), ("executando", 0, (0,)))
        for estado in ("concluida", "falhou", "encerrada"):
            reidratado = _reidratar(relogios[estado])
            with self.subTest(estado=estado):
                self.assertEqual(reidratado.tick(T0 + timedelta(days=30)), (reidratado, ()))
                for operacao in (reidratado.start, reidratado.pause, reidratado.resume, reidratado.encerrar):
                    with self.assertRaises(ValueError):
                        operacao(T0 + timedelta(days=30))
                with self.assertRaises(ValueError):
                    reidratado.falhar(T0 + timedelta(days=30), "outra falha")

    def test_reidratar_leva_parametros_explicitos(self):
        original, _ = ReplayClock("replay-a", "prep-a", 10, acceleration=120).start(T0)
        original, _ = original.tick(T0 + timedelta(seconds=75))
        self.assertEqual(original.cursor, 2)
        reidratado = _reidratar(original)
        self.assertEqual(reidratado, original)
        self.assertEqual(reidratado.periodo_real, timedelta(seconds=30))
        with self.assertRaises(ValueError):
            ReplayClock.reidratar("replay-a", "prep-a", 10, state="executando", cursor=2,
                                  active_elapsed=timedelta(seconds=75), last_real_at=T0)

    def test_reidratar_cursor_fora_da_faixa_recusado(self):
        for cursor in (-2, 169, 500, True, 1.0, None):
            with self.subTest(cursor=cursor), self.assertRaises(ValueError):
                ReplayClock.reidratar("replay-a", "prep-a", 169, state="executando", cursor=cursor,
                                      active_elapsed=timedelta(seconds=60), last_real_at=T0)

    def test_reidratar_estado_incompativel_com_cursor_recusado(self):
        casos = [
            ("desconhecido", 1, timedelta(seconds=60), T0, None),
            ("pendente", 0, timedelta(0), T0, None),
            ("executando", -1, timedelta(0), None, None),
            ("executando", 168, timedelta(minutes=168), T0, None),
            ("pausada", 168, timedelta(minutes=168), T0, None),
            ("concluida", 167, timedelta(minutes=167), T0, None),
            ("encerrada", 168, timedelta(minutes=168), T0, None),
            ("falhou", 168, timedelta(minutes=168), T0, "x"),
        ]
        for estado, cursor, ativo, ultimo, erro in casos:
            with self.subTest(estado=estado, cursor=cursor), self.assertRaises(ValueError):
                ReplayClock.reidratar("replay-a", "prep-a", 169, state=estado, cursor=cursor,
                                      active_elapsed=ativo, last_real_at=ultimo, erro=erro)

    def test_reidratar_tempo_ativo_ou_instante_incoerente_recusado(self):
        casos = [
            ("executando", 2, timedelta(seconds=119), T0),          # devido 1, cursor 2
            ("executando", 2, timedelta(seconds=180), T0),          # devido 3, cursor 2
            ("executando", 2, timedelta(seconds=150), None),        # iniciada sem last_real_at
            ("executando", 2, timedelta(seconds=150), datetime(2026, 11, 1)),  # sem timezone
            ("executando", 2, -timedelta(seconds=1), T0),
            ("executando", 2, 150, T0),
            ("pendente", -1, timedelta(seconds=1), None),
            ("pendente", -1, timedelta(0), T0),
            ("concluida", 168, timedelta(minutes=167), T0),
        ]
        for estado, cursor, ativo, ultimo in casos:
            with self.subTest(estado=estado, ativo=ativo, ultimo=ultimo), self.assertRaises(ValueError):
                ReplayClock.reidratar("replay-a", "prep-a", 169, state=estado, cursor=cursor,
                                      active_elapsed=ativo, last_real_at=ultimo)

    def test_reidratar_erro_so_em_falhou(self):
        with self.assertRaises(ValueError):
            ReplayClock.reidratar("replay-a", "prep-a", 169, state="falhou", cursor=-1,
                                  active_elapsed=timedelta(0), last_real_at=None)
        with self.assertRaises(ValueError):
            ReplayClock.reidratar("replay-a", "prep-a", 169, state="falhou", cursor=-1,
                                  active_elapsed=timedelta(0), last_real_at=None, erro="  ")
        for estado in ("pendente", "encerrada"):
            with self.subTest(estado=estado), self.assertRaises(ValueError):
                ReplayClock.reidratar("replay-a", "prep-a", 169, state=estado, cursor=-1,
                                      active_elapsed=timedelta(0), last_real_at=None, erro="x")
        falhou = ReplayClock.reidratar("replay-a", "prep-a", 169, state="falhou", cursor=-1,
                                       active_elapsed=timedelta(0), last_real_at=None,
                                       erro="preparação com hash divergente")
        self.assertEqual((falhou.state, falhou.erro), ("falhou", "preparação com hash divergente"))

    def test_reidratar_ids_e_parametros_validados_como_no_construtor(self):
        for args, kwargs in ((("", "prep-a", 169), {}), (("replay-a", " ", 169), {}),
                             (("replay-a", "prep-a", 0), {}), (("replay-a", "prep-a", 169), {"acceleration": 0})):
            with self.subTest(args=args, kwargs=kwargs), self.assertRaises(ValueError):
                ReplayClock.reidratar(*args, state="pendente", cursor=-1, active_elapsed=timedelta(0),
                                      last_real_at=None, **kwargs)


class TransicoesTerminaisTests(unittest.TestCase):
    def setUp(self):
        self.relogios = _um_de_cada_estado()

    def test_falhar_estados_ativos_vai_para_falhou_sem_liberar(self):
        for estado in ("pendente", "executando", "pausada"):
            original = self.relogios[estado]
            with self.subTest(estado=estado):
                falhou = original.falhar(T0 + timedelta(hours=2), "amostra liberada com linhas incompletas")
                self.assertEqual(falhou.state, "falhou")
                self.assertEqual(falhou.erro, "amostra liberada com linhas incompletas")
                self.assertEqual((falhou.cursor, falhou.active_elapsed, falhou.last_real_at),
                                 (original.cursor, original.active_elapsed, original.last_real_at))
                self.assertEqual(original.state, estado)
                self.assertIsNone(original.erro)
                self.assertEqual(falhou.tick(T0 + timedelta(hours=3)), (falhou, ()))
                with self.assertRaises(ValueError):
                    falhou.require_released(falhou.cursor + 1)

    def test_encerrar_estados_ativos_vai_para_encerrada_sem_erro(self):
        for estado in ("pendente", "executando", "pausada"):
            original = self.relogios[estado]
            with self.subTest(estado=estado):
                encerrada = original.encerrar(T0 + timedelta(hours=2))
                self.assertEqual(encerrada.state, "encerrada")
                self.assertIsNone(encerrada.erro)
                self.assertEqual((encerrada.cursor, encerrada.active_elapsed, encerrada.last_real_at),
                                 (original.cursor, original.active_elapsed, original.last_real_at))
                self.assertEqual(original.state, estado)
                self.assertEqual(encerrada.tick(T0 + timedelta(hours=3)), (encerrada, ()))

    def test_terminais_recusam_nova_transicao_e_novo_inicio(self):
        for estado in ("concluida", "falhou", "encerrada"):
            terminal = self.relogios[estado]
            with self.subTest(estado=estado):
                with self.assertRaises(ValueError):
                    terminal.falhar(T0 + timedelta(hours=4), "falha")
                with self.assertRaises(ValueError):
                    terminal.encerrar(T0 + timedelta(hours=4))
                with self.assertRaises(ValueError):
                    terminal.start(T0 + timedelta(hours=4))
                with self.assertRaises(ValueError):
                    terminal.resume(T0 + timedelta(hours=4))

    def test_falhar_motivo_vazio_ou_sem_timezone_recusado(self):
        executando = self.relogios["executando"]
        for motivo in ("", "   ", None, 3):
            with self.subTest(motivo=motivo), self.assertRaises(ValueError):
                executando.falhar(T0 + timedelta(hours=2), motivo)
        with self.assertRaises(ValueError):
            executando.falhar(datetime(2026, 11, 1, 2), "falha")
        with self.assertRaises(ValueError):
            executando.encerrar(datetime(2026, 11, 1, 2))
        self.assertEqual(executando.state, "executando")

    def test_transicao_terminal_com_relogio_que_recuou_aceita_sem_mexer_no_tempo(self):
        executando = self.relogios["executando"]
        antes = executando.last_real_at - timedelta(seconds=30)
        with self.assertRaises(ValueError):
            executando.tick(antes)
        encerrada = executando.encerrar(antes)
        falhou = executando.falhar(antes, "falha de banco persistente")
        for terminal in (encerrada, falhou):
            with self.subTest(estado=terminal.state):
                self.assertEqual(terminal.last_real_at, executando.last_real_at)
                self.assertEqual(terminal.active_elapsed, executando.active_elapsed)


if __name__ == "__main__":
    unittest.main()
