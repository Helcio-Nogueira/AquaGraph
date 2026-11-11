"""TAV-05: Tela 1 ao vivo — auxiliares de apresentação e AppTest com PostgreSQL real (opt-in).

AppTest executa a página sem navegador: cada `run()` é uma execução completa do script,
como a que o fragmento de acompanhamento dispara a cada ~2 s. IDs exclusivos
`tav-ui-<uuid>`; a reprodução começa no instante atual e o relógio injetado do worker
(API de teste) avança as amostras poucos segundos à frente. Nada fica com instante
futuro distante: um teste interrompido não vira a reprodução padrão (atividade recente).
O tearDown encerra a reprodução. A persistência dos widgets no navegador é provada à parte
(Playwright), pois o AppTest não reproduz o estado do frontend.
"""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unittest
import uuid

from unittest.mock import Mock

from src.services.risk_monitor import truncated
from src.ui import theme
from src.ui.live_monitor import (default_replay, is_stale, poll_decision, shown_view, status_pill, stopped_text,
                                 timing_text)

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT.parent / "mocks/net3-complementar/v1"
NET = ROOT / "data/reference/net3"


NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)


def run(ident, state, started, last):
    return {"replay_id": ident, "state": state, "started_at": (NOW + started).isoformat(),
            "last_real_at": (NOW + last).isoformat()}


class LiveHelpersTests(unittest.TestCase):
    def test_reproducao_padrao_prefere_atividade_recente(self):
        runs = [run("net3-integracao-mocks-v1", "pausada", timedelta(days=-2), timedelta(days=-2)),
                run("a", "executando", timedelta(minutes=-30), timedelta(seconds=-2)),
                run("b", "executando", timedelta(minutes=-10), timedelta(seconds=-1)),
                run("parada", "executando", timedelta(minutes=-1), timedelta(seconds=-900)),  # serve interrompido
                run("futura", "executando", timedelta(days=1), timedelta(days=1)),  # relógio de teste à frente
                run("c", "pausada", timedelta(minutes=-1), timedelta(seconds=-1))]
        self.assertEqual(default_replay(runs, NOW), "b")
        self.assertEqual(default_replay([r for r in runs if r["replay_id"] not in ("a", "b")], NOW),
                         "net3-integracao-mocks-v1")
        self.assertIsNone(default_replay([runs[3], runs[5]], NOW))
        self.assertIsNone(default_replay([], NOW))

    def test_desatualizado_por_amostra_estado_avaliacao_ou_parada(self):
        snapshot = {"status": {"state": "executando"}, "sample": {"sample_index": 3}}
        base = {"state": "executando", "cursor": 3, "latest_assessed": 3, "stalled": False}
        view = shown_view(snapshot, assessed=3, stalled=False)
        self.assertFalse(is_stale(base, view))
        self.assertTrue(is_stale({**base, "cursor": 4}, view))
        self.assertTrue(is_stale({**base, "state": "pausada"}, view))
        lagging = shown_view(snapshot, assessed=2, stalled=False)  # amostra 3 ainda sem avaliação na tela
        self.assertTrue(is_stale(base, lagging))
        self.assertFalse(is_stale({**base, "latest_assessed": 2}, lagging))
        self.assertTrue(is_stale({**base, "stalled": True}, view))
        self.assertFalse(is_stale({**base, "latest_assessed": None}, shown_view(snapshot, assessed=-1, stalled=False)))
        self.assertFalse(is_stale({**base, "stalled": True}, shown_view(snapshot)))  # sem consulta prévia, sem laço
        self.assertTrue(is_stale({**base, "cursor": 0}, shown_view({"status": {"state": "executando"}, "sample": None})))
        self.assertFalse(is_stale(None, view))

    def test_selo_unico_coerente_com_o_estado(self):
        running = {"state": "executando", "seconds_per_hour": 30}
        self.assertEqual(status_pill(running, True), ("live", "Ao vivo · 1 h simulada a cada 30 s"))
        self.assertEqual(status_pill(running, False), ("paused", "Reprodução em execução · acompanhamento ao vivo desligado"))
        self.assertEqual(status_pill(running, True, stalled=True)[0], "stalled")  # estilo próprio (TUI-02 P2.5)
        self.assertIn("serviço de reprodução parado?", status_pill(running, True, stalled=True)[1])
        self.assertEqual(status_pill({"state": "concluida"}, True), ("paused", "Monitoramento Operacional · reprodução concluída"))
        self.assertEqual(status_pill(None, False), ("paused", "Monitoramento Operacional · reprodução indisponível"))

    def test_textos_por_estado_e_servico_parado(self):
        self.assertIn("control r1 resume", stopped_text("pausada", "r1"))
        self.assertIn("concluída", stopped_text("concluida", "r1"))
        self.assertIn("criar outra com tools/demo_ao_vivo.py", stopped_text("falhou", "r1"))
        self.assertNotIn("Retomar", stopped_text("falhou", "r1"))
        self.assertIn("control r1 start", stopped_text("pendente", "r1"))
        stalled = timing_text({"stalled": True, "since_release_s": 900.4, "worker_idle_s": 870.2, "seconds_per_hour": 30})
        self.assertIn("sem atividade há 870 s", stalled)
        self.assertIn("Sem amostra nova há 900 s (esperada a cada 30 s)", stalled)
        self.assertNotIn("próxima", stalled)

    def test_estilo_do_selo_faixa_e_badges_f07(self):
        """TUI-02 parte B: cores do selo, contraste da célula neutra da faixa e cor F07 igual à do mapa."""
        def luminance(hex_color):
            channels = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            linear = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
            return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

        def contrast(a, b):
            high, low = sorted((luminance(a), luminance(b)), reverse=True)
            return (high + 0.05) / (low + 0.05)

        tokens = theme.TOKENS
        self.assertGreaterEqual(contrast(tokens["on-brand"], tokens["neutral"]), 4.5)  # célula "indisponível"
        for kind in ("ok", "warn", "alert"):
            self.assertGreaterEqual(contrast(tokens["on-brand"], tokens[kind]), 4.5)
        self.assertGreaterEqual(contrast(tokens["ok-text"], tokens["ok-deep"]), 4.5)  # selo ao vivo
        self.assertGreaterEqual(contrast(tokens["warn-text"], tokens["warn-tint"]), 4.5)  # pausada / serviço parado
        for rule in (".aq-pill.live{", ".aq-pill.paused{", ".aq-pill.stalled{", ".aq-strip span.neutral{"):
            self.assertIn(rule, theme.CSS)
        for category, color in theme.F07.items():
            self.assertIn(f".aq-badge.f07-{category}::before{{", theme.CSS)
            self.assertIn(f"background:{color};margin-right", theme.CSS)  # mesmo hex da camada do mapa
        self.assertEqual(theme.F07_LABEL["critica"], "Crítica")

    def test_area_de_busca_usa_a_avaliacao_gravada_sem_recalcular(self):
        from src.ui import risk_panel
        point = {"node_id": "61", "drop_mca": 22.456, "pressure_mca": 30.0, "mean_pressure_mca": 52.4,
                 "released_samples": 6, "search_km": 0.62, "total_km": 65.7, "candidate_pipes": ["329", "333"]}
        overview = {"current": {"sample_index": 5, "level": "acionar_equipe", "payload": {"pressure_point": point}}}
        html, candidates = risk_panel.operational(overview)
        self.assertEqual(candidates, ["329", "333"])
        self.assertIn("Prioridade de ocorrência · avaliação agendada da amostra 5", html)
        self.assertIn("queda 22,45 mca", html)  # truncado como o motivo gravado
        self.assertIn('class="aq-badge alert">maior queda<', html)  # cor do nível gravado
        self.assertEqual(risk_panel.operational(None), ("", []))
        self.assertEqual(risk_panel.operational({"current": None}), ("", []))

    def test_decisao_do_fragmento(self):
        snapshot = {"status": {"state": "executando"}, "sample": {"sample_index": 3}}
        view = shown_view(snapshot, assessed=3, stalled=False)
        status = {"state": "executando", "cursor": 3, "latest_assessed": 3, "stalled": False, "since_release_s": 4.0,
                  "next_release_in_s": 26.0, "seconds_per_hour": 30}
        service = Mock()
        service.run_status.return_value = status
        self.assertEqual(poll_decision(service, "r1", view, "modelo"), ("show", timing_text(status)))
        service.run_status.assert_called_with("r1", "modelo")
        service.run_status.return_value = {**status, "cursor": 4}
        self.assertEqual(poll_decision(service, "r1", view, "modelo"), ("reload", ""))
        service.run_status.side_effect = RuntimeError("banco fora (fixture)")
        action, text = poll_decision(service, "r1", view, "modelo")
        self.assertEqual(action, "show")
        self.assertIn("banco temporariamente indisponível", text)


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class FakeReader:
    """Banco falso do leitor: responde à checagem da view 005 e à consulta de status."""

    def __init__(self, view_exists: bool, found: dict):
        self.view_exists, self.found, self.expressions = view_exists, found, []

    def query(self, expression):
        self.expressions.append(expression)
        return self.view_exists if "to_regclass" in expression else self.found


class RunStatusTests(unittest.TestCase):
    """run_status sem PostgreSQL: estimativa honesta após pausa e funcionamento sem a migração 005."""

    def setUp(self):
        from src.services.network_query import NetworkQueryService
        self.service_class = NetworkQueryService
        self.service_class._assessments_known = False
        self.addCleanup(setattr, self.service_class, "_assessments_known", False)

    def status_with(self, since_s, idle_s, view_exists=True):
        found = {"now": NOW.isoformat(), "latest_available_at": (NOW - timedelta(seconds=since_s)).isoformat(),
                 "latest_assessed": 3 if view_exists else None,
                 "status": {"replay_id": "r1", "state": "executando", "cursor": 3, "seconds_per_hour": 30,
                            "last_real_at": (NOW - timedelta(seconds=idle_s)).isoformat()}}
        service = self.service_class.__new__(self.service_class)
        service.database = FakeReader(view_exists, found)
        return service, service.run_status("r1")

    def test_estimativa_dentro_do_periodo(self):
        _, status = self.status_with(since_s=10, idle_s=1)
        self.assertEqual(status["next_release_in_s"], 20.0)
        self.assertFalse(status["stalled"])

    def test_sem_estimativa_depois_de_pausa_ou_atraso(self):
        # 90 s desde a última liberação com o worker ativo: houve pausa; o tempo ativo não está na view.
        _, status = self.status_with(since_s=90, idle_s=1)
        self.assertIsNone(status["next_release_in_s"])
        self.assertFalse(status["stalled"])
        self.assertIn("sem estimativa", timing_text(status))

    def test_sem_migracao_005_o_acompanhamento_continua(self):
        service, status = self.status_with(since_s=10, idle_s=1, view_exists=False)
        self.assertIsNone(status["latest_assessed"])
        self.assertEqual(status["cursor"], 3)
        status_queries = [expression for expression in service.database.expressions if "to_regclass" not in expression]
        self.assertEqual(len(status_queries), 1)
        self.assertNotIn("risk_assessments", status_queries[0])


class LiveScreenTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from src.replay.importer import import_preparation
        from src.services.integration_service import import_complementary, prepare_complementary
        prepared = ROOT / "data/prepared/net3/reference-v1"
        cls.preparation_id = json.loads((prepared / "manifest.json").read_text(encoding="utf-8"))["id"]
        import_preparation(prepared)
        cls.dataset_id = import_complementary(prepare_complementary(DATASET, NET, cls.preparation_id))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        from src.services.network_query import NetworkQueryService
        self.worker, self.reader, self.query = ReplayWorker(), ReplayReader(), NetworkQueryService()
        self.replay_id = "tav-ui-" + uuid.uuid4().hex
        self.worker.create(self.replay_id, self.preparation_id, 30)
        # Instante atual: a reprodução iniciada aqui tem atividade recente e vira a padrão; os ticks
        # injetados ficam no máximo alguns minutos à frente (nada de reprodução "futura" esquecida).
        self.t = datetime.now(timezone.utc)

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            at = datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1) if status["last_real_at"] else self.t
            self.worker.transition(self.replay_id, "fail", at=at)

    def tick(self, seconds, action="tick"):
        return self.worker.transition(self.replay_id, action, at=self.t + timedelta(seconds=seconds))

    def app(self, select=True):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(ROOT / "src/ui/app.py"), default_timeout=90).run()
        if select:
            app.selectbox(key="replay_choice").select(self.replay_id).run()
            app.selectbox(key="dataset_choice").select(self.dataset_id).run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        return app

    def text(self, app):
        return " ".join(item.value for item in app.markdown)

    def shown(self, app):
        return app.session_state["monitoring_snapshot"]["sample"]["sample_index"]

    def card(self, app):
        table = app.table[0].value
        return dict(zip(table["Grandeza"], table["Valor"]))

    def sequence(self, node, out=None):
        """Elementos na ordem de desenho (colunas da esquerda para a direita): (tipo, texto ou rótulo)."""
        out = [] if out is None else out
        children = getattr(node, "children", None)
        if getattr(node, "type", "") == "expander":
            out.append(("expander", node.label))
        elif not children:
            value = getattr(node, "value", "")
            out.append((getattr(node, "type", ""), value if isinstance(value, str) else ""))
        for child in (children or {}).values():
            self.sequence(child, out)
        return out

    def assert_first_fold_order(self, app):
        """TUI-02 P1.1: nível gravado → mapa e evolução | área de busca e ficha → Top 5 → F07 → RF → limitações.

        DEC-031 (10/11): a evolução passou para baixo do mapa (coluna esquerda) para equilibrar as colunas."""
        items = self.sequence(app.main)

        def at(kind, text):
            return next(i for i, (k, v) in enumerate(items) if k == kind and text in v)

        steps = [at("markdown", 'class="aq-header"'), at("markdown", 'class="aq-note"'),
                 at("caption", "Instante exibido "), at("markdown", 'class="aq-risk '),
                 at("markdown", 'class="aq-strip"'), at("plotly_chart", ""),
                 at("markdown", "Evolução nas amostras liberadas"), at("markdown", 'class="aq-alert search"'),
                 at("markdown", "Ficha rápida"),
                 at("expander", "Prioridade preventiva gravada nesta avaliação · Top 5 F07 e RF"),
                 at("markdown", "Priorização preventiva · F07"), at("expander", "Modelo treinado F07"),
                 at("expander", "Limitações e método da avaliação agendada")]
        self.assertEqual(steps, sorted(steps))
        self.assertEqual(len(set(steps)), len(steps))
        self.assertFalse([m for m in app.metric if m.label in ("Total de tubulações", "Extensão monitorada",
                                                               "Instante simulado", "Amostra liberada", "Horizonte")])

    def test_reproducao_executando_vira_padrao_com_ao_vivo_ligado(self):
        self.tick(0, "start")
        # Atividade do worker logo antes da execução (serviço parado = sem tick há mais de STALL_IDLE_S).
        self.worker.transition(self.replay_id, "tick", at=datetime.now(timezone.utc))
        app = self.app(select=False)
        self.assertEqual(app.selectbox(key="replay_choice").value, self.replay_id)
        self.assertTrue(app.toggle(key="live_follow").value)
        self.assertIn("Ao vivo · 1 h simulada a cada 30 s", self.text(app))
        self.assertTrue(any("Última amostra liberada há" in c.value for c in app.caption))

    def test_nova_amostra_aparece_sem_clicar_so_com_ao_vivo_ligado(self):
        self.tick(0, "start")
        app = self.app()
        self.assertTrue(app.toggle(key="live_follow").value)
        selected = app.selectbox(key="pipe_choice").options[3]
        app.selectbox(key="pipe_choice").select(selected).run()
        self.assertEqual(self.shown(app), 0)
        before_values = self.card(app)
        self.tick(30)
        released = self.reader.status(self.replay_id)
        app.run()  # execução seguinte, como a disparada pelo fragmento; sem clicar em "Atualizar consulta"
        self.assertFalse(app.exception)
        self.assertEqual(self.shown(app), 1)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        values = self.card(app)
        self.assertEqual(values["Identificador"], selected)
        link = next(l for l in self.reader.sample(self.replay_id, 1)["links"] if l["link_id"] == selected)
        self.assertEqual(values["Vazão (L/s)"], str(link["flow_ls"]) + " L/s")
        self.assertNotEqual(values, before_values)
        self.assertEqual(self.reader.status(self.replay_id), released)  # a tela não avança nem escreve
        app.toggle(key="live_follow").set_value(False).run()
        self.tick(60)
        app.run()
        self.assertEqual(self.shown(app), 1)
        self.assertTrue(any("Acompanhamento ao vivo desligado" in c.value for c in app.caption))
        self.assertNotIn("Ao vivo · 1 h simulada", self.text(app))
        app.button(key="refresh_snapshot").click().run()
        self.assertEqual(self.shown(app), 2)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)

    def test_pausa_interrompe_o_acompanhamento(self):
        self.tick(0, "start")
        app = self.app()
        self.tick(31, "pause")
        app.run()
        self.assertEqual(app.session_state["monitoring_snapshot"]["status"]["state"], "pausada")
        self.assertEqual(self.shown(app), 1)
        self.assertTrue(any("acompanhamento ao vivo parado" in c.value for c in app.caption))
        self.assertIn("Monitoramento Operacional · reprodução pausada", self.text(app))

    def test_painel_mostra_nivel_gravado_e_ver_no_mapa_seleciona_trecho(self):
        from src.services.risk_monitor import MODEL_ID, RiskMonitor
        self.tick(0, "start")
        self.tick(150)  # amostras 0..5 a 30 s/h
        summary = RiskMonitor(self.replay_id, self.dataset_id, batch_size=6).run_once()
        self.assertEqual(summary["recorded"], 6)
        self.tick(151, "pause")
        app = self.app()
        current = self.query.risk_overview(self.replay_id, MODEL_ID, 5)["current"]
        self.assertEqual((current["sample_index"], current["level"]), (5, "acionar_equipe"))
        text = self.text(app)
        self.assertIn("Situações mais críticas · avaliação agendada", text)
        self.assertIn("Acionar equipe técnica", text)
        self.assertIn(current["payload"]["reason"], text)
        self.assertIn("Prioridade preventiva · 12 meses (lista separada, não soma ao nível)", text)
        self.assertIn(current["payload"]["priorities_f07"]["items"][0]["pipe_id"], text)
        self.assertEqual(text.count('class="aq-strip"'), 1)
        self.assertEqual(text.count("title=\"Amostra "), 5)  # faixa curta: só as 5 últimas
        self.assertIn("Últimas 5 amostras de 6", text)
        history = text[text.index('class="aq-history"'):]  # "Ver histórico": as 6, com queda e nó gravados
        self.assertEqual(history.count("<li"), 6)
        self.assertIn("na tela", history)
        self.assertIn(f"Maior queda: {theme.number(truncated(current['payload']['pressure_point']['drop_mca']), 2)} mca "
                      f"no nó {current['payload']['pressure_point']['node_id']}", history)
        self.assertIn("Sem média para comparar", history)  # amostra 0
        self.assertTrue(any("não modelo treinado" in c.value for c in app.caption))
        self.assertTrue(any("sintéticos" in c.value for c in app.caption))
        self.assertTrue(any("Limitações e método" in e.label for e in app.expander))
        # Top 5 F07 com rótulo acentuado e a classe da categoria (ponto na mesma cor da camada do mapa).
        first = current["payload"]["priorities_f07"]["items"][0]
        self.assertIn(f'class="aq-badge f07-{first["category"]}">{theme.F07_LABEL[first["category"]]}<', text)
        self.assert_first_fold_order(app)
        # Um só conjunto de botões de trecho candidato (F04 + avaliação gravada), no bloco "Área de busca".
        self.assertFalse([b for b in app.button if (b.key or "").startswith("risk-pipe-")])
        before = self.reader.status(self.replay_id)
        target = current["payload"]["pressure_point"]["candidate_pipes"][-1]
        app.button(key="candidate-" + target).click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox(key="pipe_choice").value, target)
        self.assertEqual(self.card(app)["Identificador"], target)
        traces = json.loads(app.get("plotly_chart")[0].proto.spec)["data"]
        self.assertEqual([t["name"] for t in traces if t["line"]["color"] == "#f5b83d"], [target])
        self.assertTrue(any("Ponto de atenção investigativo · nó" in m.value for m in app.markdown))
        self.assertEqual(self.reader.status(self.replay_id), before)

    def test_sem_avaliacao_gravada_explica_como_iniciar(self):
        self.tick(0, "start")
        app = self.app()
        self.assertIn("Sem avaliação agendada gravada para esta reprodução", self.text(app))
        self.assertIn("tools/demo_ao_vivo.py", self.text(app))

    def test_falha_nas_consultas_ao_vivo_degrada_so_o_painel(self):
        from unittest.mock import patch
        from src.services.network_query import NetworkQueryService
        self.tick(0, "start")
        app = self.app()
        self.tick(30)
        failure = RuntimeError("falha sintética de consulta")
        with patch.object(NetworkQueryService, "risk_overview", side_effect=failure), \
                patch.object(NetworkQueryService, "run_status", side_effect=failure):
            app.run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(self.shown(app), 0)  # sem status, mantém o instante exibido
        self.assertTrue(any("Avaliações agendadas indisponíveis" in item.value for item in app.info))
        self.assertTrue(any("banco temporariamente indisponível" in c.value for c in app.caption))
        self.assertTrue(app.get("plotly_chart"))
        app.run()
        self.assertEqual(self.shown(app), 1)

    def test_servico_parado_vira_aviso_e_nao_e_padrao(self):
        from src.ui.live_monitor import default_replay as choose
        self.t = datetime.now(timezone.utc) - timedelta(seconds=120)  # liberou a amostra 0 há 2 min e parou
        self.tick(0, "start")
        status = self.query.run_status(self.replay_id)
        self.assertTrue(status["stalled"])
        self.assertNotEqual(choose(self.query.replays()), self.replay_id)
        self.assertGreater(status["worker_idle_s"], 100)
        app = self.app()
        self.assertIn('class="aq-pill stalled"><i></i>Ao vivo · sem atividade — serviço de reprodução parado?', self.text(app))
        self.assertNotIn("Ao vivo · 1 h simulada a cada", self.text(app))
        self.assertTrue(any("sem atividade há" in c.value and "pode estar parado" in c.value for c in app.caption))

    def test_pausar_e_retomar_com_servico_ativo_nao_e_servico_parado(self):
        """Revisão r2: o tempo desde a última liberação inclui a pausa; o critério é a atividade do worker."""
        self.t = datetime.now(timezone.utc) - timedelta(seconds=120)
        self.tick(0, "start")  # amostra 0 liberada há 2 min
        self.tick(5, "pause")
        self.worker.transition(self.replay_id, "resume", at=datetime.now(timezone.utc))  # serviço rodando: retomou agora
        status = self.query.run_status(self.replay_id)
        self.assertEqual(status["state"], "executando")
        self.assertGreater(status["since_release_s"], 100)  # antes: > 30 + 15 s virava "serviço parado?"
        self.assertLess(status["worker_idle_s"], 15)
        self.assertFalse(status["stalled"])
        app = self.app()
        # Sem serviço real no teste: um tick injetado faz o papel do worker ativo antes da execução conferida.
        self.worker.transition(self.replay_id, "tick", at=datetime.now(timezone.utc))
        app.run()
        self.assertFalse(app.exception)
        self.assertNotIn("serviço de reprodução parado?", self.text(app))
        self.assertIn("Ao vivo · 1 h simulada a cada 30 s", self.text(app))

    def test_caminho_do_fragmento_recarrega_a_pagina(self):
        from unittest.mock import patch
        from src.ui import live_monitor
        self.tick(0, "start")
        app = self.app()
        self.tick(30)
        real = live_monitor.read_status
        calls = []

        def first_check_blind(service, replay, model_id=None):
            calls.append(replay)
            # 1ª chamada = verificação da execução completa: devolve None (não recarrega ali);
            # a do fragmento vê a amostra nova e precisa disparar st.rerun da página.
            return None if len(calls) == 1 else real(service, replay, model_id)

        with patch.object(live_monitor, "read_status", side_effect=first_check_blind):
            app.run()
        self.assertFalse(app.exception)
        self.assertGreaterEqual(len(calls), 3)  # verificação + fragmento + verificação após o st.rerun
        self.assertEqual(self.shown(app), 1)
        self.assertNotIn("live_reload", app.session_state)

    def test_expander_aberto_continua_aberto_na_recarga_ao_vivo(self):
        self.tick(0, "start")
        app = self.app()
        app.session_state["exp_card_table"] = True  # equivale a abrir "Valores da ficha em tabela"
        app.run()
        self.tick(30)
        app.run()
        self.assertEqual(self.shown(app), 1)
        self.assertTrue(app.session_state["exp_card_table"])
        self.assertTrue(any(e.label == "Valores da ficha em tabela" for e in app.expander))

    def test_ida_e_volta_da_tela2_mantem_origem_fixa(self):
        self.tick(0, "start")
        app = self.app()
        selected = app.selectbox(key="pipe_choice").options[5]
        app.selectbox(key="pipe_choice").select(selected).run()
        app.toggle(key="priority_layer").set_value(True).run()
        app.button(key="open-scenario").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["screen"], "simulacao")
        origin = app.session_state["scenario_origin"]
        self.assertEqual((origin["sample_index"], origin["pipe_id"]), (0, selected))
        self.tick(30)
        app.run()
        self.assertEqual(app.session_state["screen"], "simulacao")
        self.assertEqual(app.session_state["scenario_origin"], origin)
        app.button(key="back-monitoring").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(self.shown(app), 1)
        self.assertEqual(app.session_state["scenario_origin"], origin)
        self.assertEqual(app.selectbox(key="pipe_choice").value, selected)
        self.assertTrue(app.toggle(key="priority_layer").value)
        self.assertTrue(app.toggle(key="live_follow").value)

    def test_evolucao_do_trecho_sem_amostra_futura(self):
        self.tick(0, "start")
        self.tick(90)  # cursor 3
        pipe, nodes = "329", ["61", "123"]
        through_two = self.query.pipe_history(self.replay_id, pipe, nodes, 2)
        self.assertEqual([p["sample_index"] for p in through_two["points"]], [0, 1, 2])
        future = self.query.pipe_history(self.replay_id, pipe, nodes, 10)
        self.assertEqual([p["sample_index"] for p in future["points"]], [0, 1, 2, 3])
        for point in future["points"]:
            released = self.reader.sample(self.replay_id, point["sample_index"])
            link = next(l for l in released["links"] if l["link_id"] == pipe)
            self.assertEqual(point["flow_ls"], link["flow_ls"])
            for node in nodes:
                self.assertEqual(point["pressures"][node], next(n for n in released["nodes"] if n["node_id"] == node)["pressure_mca"])
        app = self.app()
        app.selectbox(key="pipe_choice").select(pipe).run()
        chart = next(c for c in app.get("plotly_chart")
                     if any(t.get("name") == "Vazão (L/s)" for t in json.loads(c.proto.spec)["data"]))
        traces = json.loads(chart.proto.spec)["data"]
        flow = next(t for t in traces if t["name"] == "Vazão (L/s)")
        self.assertEqual(flow["y"], [p["flow_ls"] for p in future["points"]])
        self.assertEqual(sorted(t["name"] for t in traces), ["Pressão nó 123 (mca)", "Pressão nó 61 (mca)", "Vazão (L/s)"])
        layout = json.loads(chart.proto.spec)["layout"]
        self.assertEqual(layout["separators"], ",.")  # vírgula decimal nos eixos (pt-BR)
        kind, ends = layout["uirevision"].split(":", 1)  # por trecho, estável entre recargas ao vivo
        self.assertEqual((kind, sorted(ends.split(","))), ("pipe-history", sorted(nodes)))


if __name__ == "__main__":
    unittest.main()
