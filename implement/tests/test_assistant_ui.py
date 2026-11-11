"""F09 (T09-05/T09-06): interface do Assistente AquaGraph — copiloto lateral aberto por um botão.

Serviço FALSO identificado (`FakeService`, contrato de `src.assistant.service.AssistantService`) e leitura falsa
(`FakeQuery`, no lugar do `NetworkQueryService`): estes testes não usam LLM nem chave de API. Os testes sem banco
rodam o painel num script mínimo (`_harness`) que repete a ordem de `app.main()`: ações pendentes antes da página,
página, painel depois. `AppRealTests` (opt-in PostgreSQL) abre o aplicativo real nas três seções.
"""
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import unittest
from unittest.mock import patch
import uuid

from src.ui import assistant_actions, assistant_data, assistant_panel, help_texts, live_monitor, navigation, theme

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "src/ui/app.py")
REPLAY, DATASET = "f09-ui-teste", "ds-teste"
LABELS = {"monitorar": "Monitorar", "atencao": "Atenção do operador", "acionar_equipe": "Acionar equipe técnica"}
LAYOUT = {"121": {"start_node_id": "247", "end_node_id": "249"}, "279": {}, "329": {}}
# Nível gravado por amostra (fixture): 36 monitorar → 37 acionar equipe → 38 atenção.
LEVELS = {35: "monitorar", 36: "monitorar", 37: "acionar_equipe", 38: "atencao", 39: "atencao"}
CRITICAL = {38: ("279",), 39: ("279",)}  # o trecho 279 entra em Crítica do F07 na amostra 38
SCRIPT: dict = {}  # pergunta → resposta do serviço falso


def instant(sample: int) -> str:
    return (datetime(2000, 1, 1, tzinfo=timezone.utc) + timedelta(hours=sample)).isoformat()


def snapshot(sample: int, pump10: int = 1) -> dict:
    return {"status": {"state": "pausada"},
            "sample": {"sample_index": sample, "simulated_at": instant(sample), "network_sha256": "sha-teste"},
            "records": [], "nodes": [{"node_id": "247", "pressure_mca": 38.1}, {"node_id": "249", "pressure_mca": 40.2}],
            "links": [{"link_id": "121", "link_type": "Pipe", "flow_ls": 3.25, "velocity_ms": 0.41,
                       "start_node_id": "247", "end_node_id": "249"},
                      {"link_id": "10", "link_type": "Pump", "status_code": pump10},
                      {"link_id": "335", "link_type": "Pump", "status_code": 1}]}


def overview(sample: int) -> dict:
    level = LEVELS[sample]
    point = {"node_id": "247", "drop_mca": 14.329, "pressure_mca": 38.1, "mean_pressure_mca": 52.4,
             "released_samples": sample + 1, "search_km": 0.62, "total_km": 65.7, "candidate_pipes": ["121", "329"]}
    items = [{"position": 1, "pipe_id": "279", "score": 0.812, "uncertainty": "media",
              "category": "critica" if "279" in CRITICAL.get(sample, ()) else "alta"}]
    return {"current": {"sample_index": sample, "simulated_at": instant(sample), "level": level,
                        "payload": {"level_label": LABELS[level], "reason": "motivo gravado",
                                    "recommendation": "recomendação gravada", "pressure_point": point,
                                    "priorities_f07": {"status": "disponivel", "items": items}}},
            "history": [{"sample_index": index, "simulated_at": instant(index), "level": LEVELS[index],
                         "level_label": LABELS[LEVELS[index]]} for index in range(35, sample + 1)]}


class FakeQuery:
    """Leitura FALSA (papel leitor simulado): avaliações gravadas e traçado da fixture."""
    calls: list = []

    def risk_overview(self, replay, model_id, sample):
        FakeQuery.calls.append(sample)
        return overview(sample)

    def schematic_layout(self, sha):
        return LAYOUT


class FakeService:
    """Serviço FALSO do assistente, com a mesma interface do contrato (status, briefing, process_query)."""

    def __init__(self, client=None, settings=None, data=None):
        self.data, self.briefings, self.queries = data, [], []

    def status(self):
        return {"modo": "roteirizado", "rotulo": "IA roteirizada (teste)", "modelo": None}

    def briefing(self, notifications, context, now_hour):
        self.briefings.append((list(notifications), dict(context)))
        return f"Briefing de teste: {len(notifications)} notificação(ões) na amostra {context['amostra']}."

    def process_query(self, message, context, history, mode="agir"):
        self.queries.append((message, dict(context), list(history)))
        self.modes = getattr(self, "modes", []) + [mode]
        return SCRIPT.get(message, {"texto": "Resposta de teste.", "acoes": [], "modo": "roteirizado", "erro": None})


class BrokenService(FakeService):
    """Serviço FALSO cuja resposta levanta (simula defeito do serviço real, que pelo contrato nunca levanta)."""

    def process_query(self, message, context, history, mode="agir"):
        raise RuntimeError("defeito (fixture)")


class BrokenOpeningService(FakeService):
    """Serviço FALSO cujo estado e briefing levantam."""

    def status(self):
        raise RuntimeError("defeito (fixture)")

    def briefing(self, notifications, context, now_hour):
        raise RuntimeError("defeito (fixture)")


def missing_service(**kwargs):
    raise ImportError("src.assistant ausente (fixture)")


def _harness():
    import streamlit as st
    from src.ui import assistant_panel
    section = st.session_state.setdefault("fx_section", "centro")
    assistant_panel.apply_pending(section)
    root = assistant_panel.slot(section)  # como `app.main`: botão antes da página, selo e painel depois
    st.markdown("Conteúdo da seção " + section)
    assistant_panel.render(section, root)


def _late_snapshot_harness():
    """Como a primeira carga real: a página só põe o snapshot na sessão durante a execução."""
    import streamlit as st
    from src.ui import assistant_panel
    section = st.session_state.setdefault("fx_section", "centro")
    root = assistant_panel.slot(section)
    if "fx_late_snapshot" in st.session_state:
        st.session_state["monitoring_snapshot"] = st.session_state.pop("fx_late_snapshot")
    st.markdown("Conteúdo da seção " + section)
    assistant_panel.render(section, root)


def _busy_harness():
    import streamlit as st
    from src.ui import live_monitor

    class Status:
        def run_status(self, replay, model_id=None):
            return {"state": "executando", "cursor": 9, "latest_assessed": 9, "stalled": False,
                    "since_release_s": 1.0, "next_release_in_s": 20.0, "seconds_per_hour": 30}

    st.session_state["assistant_busy"] = True
    live_monitor.render_status(Status(), "r1", {"cursor": 5, "state": "executando"}, True, "modelo")


def action(tool, efeito, **args):
    return {"ferramenta": tool, "argumentos": args, "efeito": efeito}


class HarnessTests(unittest.TestCase):
    service = FakeService

    def setUp(self):
        SCRIPT.clear()
        FakeQuery.calls = []
        self.went = []
        for target, value in ((assistant_data, ("QUERY_FACTORY", FakeQuery)),
                              (assistant_panel, ("SERVICE_FACTORY", self.service)),
                              (navigation, ("go", self.went.append))):
            patcher = patch.object(target, *value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def app(self, sample=37, section="centro", **state):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_function(_harness, default_timeout=30)
        app.session_state["monitoring_snapshot"] = snapshot(sample)
        app.session_state["monitoring_context"] = (REPLAY, DATASET)
        app.session_state["fx_section"] = section
        state.setdefault("assistant_mode", "agir")  # testes de ações; o modo Conversar tem testes próprios
        for key, value in state.items():
            if value is not None:  # None = deixar a chave fora da sessão
                app.session_state[key] = value
        return app.run()

    def clean(self, app):
        self.assertFalse(app.exception, [item.value for item in app.exception])

    def toggle(self, app):
        return app.button(key="aq-assistant-toggle")

    def badge(self, app):
        return next(item.value for item in app.markdown if "aq-assistant-count" in item.value)

    def is_open(self, app):
        return any(button.key == "aq-assistant-close" for button in app.button)

    def advance(self, app, sample, pump10=1):
        app.session_state["monitoring_snapshot"] = snapshot(sample, pump10)
        return app.run()

    def ask(self, app, text):
        app.chat_input(key=assistant_panel.INPUT_KEY).set_value(text).run()
        self.clean(app)
        return app

    def opened(self, **state):
        app = self.app(**state)
        self.toggle(app).click().run()
        self.clean(app)
        return app


class PanelTests(HarnessTests):
    def test_comeca_fechado_com_botao_discreto_e_selo(self):
        for section in ("centro", "sensores", "equipes"):
            app = self.app(section=section)
            self.clean(app)
            self.assertFalse(app.session_state["assistant_open"])
            self.assertFalse(self.is_open(app))
            # Primeira avaliação vista em "acionar equipe": 1 não lida, sem toast (não chegou agora).
            self.assertEqual(self.toggle(app).label, "Abrir assistente, 1 notificação não lida")
            self.assertIn('class="aq-assistant-count"', self.badge(app))
            self.assertIn(">1<", self.badge(app))
            self.assertFalse(app.toast)

    def test_selo_cinza_quando_zero(self):
        app = self.app(sample=36)  # monitorar: nada a notificar
        self.assertEqual(self.toggle(app).label, "Abrir assistente, sem notificações não lidas")
        self.assertIn('class="aq-assistant-count zero"', self.badge(app))

    def test_notificacao_nova_com_painel_fechado_toast_e_selo_sem_abrir(self):
        app = self.app()
        app = self.advance(app, 38, pump10=0)  # nível muda, bomba 10 desliga, trecho 279 entra em Crítica
        self.clean(app)
        self.assertFalse(app.session_state["assistant_open"])
        self.assertFalse(self.is_open(app))
        self.assertEqual(len(app.toast), 1)
        self.assertIn("Nó 247 passou para Atenção do operador (+2)", app.toast[0].value)
        self.assertEqual(self.toggle(app).label, "Abrir assistente, 4 notificações não lidas")
        ids = list(app.session_state["assistant_notifications"])
        self.assertEqual(ids, [f"{REPLAY}:37:nivel:247", f"{REPLAY}:38:nivel:247", f"{REPLAY}:38:f07:279",
                               f"{REPLAY}:38:bomba:10"])
        app.run()  # o mesmo instante não repete toast nem notificação
        self.assertFalse(app.toast)
        self.assertEqual(len(app.session_state["assistant_notifications"]), 4)
        self.assertEqual(FakeQuery.calls, [37, 38])  # uma leitura por (reprodução, amostra)

    def test_abrir_faz_briefing_uma_vez_por_amostra_e_zera_selo(self):
        app = self.app()
        self.toggle(app).click().run()
        self.clean(app)
        self.assertTrue(self.is_open(app))
        service = app.session_state[assistant_panel.SERVICE_KEY]
        self.assertEqual(len(service.briefings), 1)
        notes, context = service.briefings[0]
        self.assertEqual([note["id"] for note in notes], [f"{REPLAY}:37:nivel:247"])
        self.assertIn("queda de 14,32 mca", notes[0]["texto"])  # fato do payload gravado (truncado)
        self.assertEqual((context["amostra"], context["nivel"], context["no_atencao"]), (37, "acionar_equipe", "247"))
        self.assertEqual(context["trechos_candidatos"], ["121", "329"])
        self.assertEqual(context["top_f07"][0]["trecho"], "279")
        self.assertIn("Briefing de teste: 1", app.session_state["assistant_messages"][0]["content"])
        self.assertEqual(self.toggle(app).label, "Fechar assistente")
        self.assertIn(">0<", self.badge(app))
        texts = " ".join(item.value for item in app.markdown)
        self.assertIn("Assistente AquaGraph", texts)
        self.assertIn("IA roteirizada (teste)", texts)  # rótulo de service.status()
        self.assertIn(help_texts.ASSISTANT_NOTE, texts)
        self.assertLessEqual(len([b for b in app.button if b.key.startswith("aq-assistant-suggestion-")]), 5)
        app.button(key="aq-assistant-close").click().run()
        self.assertFalse(self.is_open(app))
        self.toggle(app).click().run()  # reabrir na mesma amostra: sem segundo briefing
        self.assertEqual(len(service.briefings), 1)
        self.assertEqual(len(app.session_state["assistant_messages"]), 1)

    def test_clique_repetido_logo_apos_abrir_nao_fecha(self):
        app = self.opened()
        self.toggle(app).click().run()  # 2º clique enquanto a página ainda recarregava
        self.assertTrue(self.is_open(app))
        app.session_state[assistant_panel.OPENED_AT_KEY] -= assistant_panel.CLOSE_GUARD_S
        self.toggle(app).click().run()  # depois do intervalo, o botão do canto fecha normalmente
        self.assertFalse(self.is_open(app))

    def test_aberto_antes_da_primeira_amostra_resume_a_amostra_exibida(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_function(_late_snapshot_harness, default_timeout=30)
        app.session_state["assistant_open"] = True  # clique durante a primeira carga, antes do snapshot
        app.session_state["fx_late_snapshot"] = snapshot(37)
        app.session_state["monitoring_context"] = (REPLAY, DATASET)
        app.run()
        self.clean(app)
        messages = app.session_state["assistant_messages"]
        self.assertEqual(len(messages), 1)  # só o briefing, sem mensagem proativa à parte
        service = app.session_state[assistant_panel.SERVICE_KEY]
        notes, context = service.briefings[0]
        self.assertEqual(context["amostra"], 37)
        self.assertEqual([note["id"] for note in notes], [f"{REPLAY}:37:nivel:247"])

    def test_modo_conversar_e_padrao_nao_aplica_acoes_e_sugere_so_leitura(self):
        app = self.opened(assistant_mode=None)  # sessão nova: padrão do painel
        self.assertEqual(app.session_state["assistant_mode"], "conversar")
        control = app.button_group(key="assistant_mode") if hasattr(app, "button_group") else None
        if control is not None:
            self.assertEqual(control.value, "conversar")
        labels = [b.label for b in app.button if b.key.startswith("aq-assistant-suggestion-")]
        self.assertIn("Qual é a situação agora?", labels)
        self.assertNotIn("Mostre a área de busca", labels)
        SCRIPT["faça"] = {"texto": "Feito.", "acoes": [action("selecionar_trecho", "selecionou trecho 121",
                                                              pipe_id="121")], "modo": "llm", "erro": None}
        self.ask(app, "faça")
        service = app.session_state[assistant_panel.SERVICE_KEY]
        self.assertEqual(service.modes[-1], "conversar")
        self.assertNotIn("selected_pipe", app.session_state)  # ação de tela não aplicada no modo Conversar
        self.assertFalse(app.session_state["assistant_messages"][-1]["efeitos"])

    def test_painel_aberto_recebe_mensagem_proativa_e_recuo_no_css(self):
        app = self.opened()
        app.session_state["assistant_watches"] = [{"alvo": "247", "condicao": "piorar"}]
        app = self.advance(app, 38, pump10=0)
        self.clean(app)
        self.assertFalse(app.toast)  # aberto: entra na conversa, sem toast
        last = app.session_state["assistant_messages"][-1]["content"]
        self.assertTrue(last.startswith("Você pediu aviso sobre 247. Nova amostra 38"), last)
        self.assertIn(">0<", self.badge(app))
        # Recuo do conteúdo: regra do tema ativa só com o painel presente (`:has`), ~360 px à direita.
        self.assertIn(".stApp:has(.st-key-aq-assistant-panel) .stMainBlockContainer{padding-right:calc("
                      "var(--aq-assistant-w)", theme.CSS)
        self.assertIn("--aq-assistant-w:360px", theme.CSS)
        self.assertIn("prefers-reduced-motion", theme.CSS)

    def test_tema_sem_cor_literal_nas_regras_do_assistente(self):
        import re
        self.assertFalse(re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", theme.ASSISTANT))


class ActionTests(HarnessTests):
    def run_actions(self, *actions, section="centro", **state):
        SCRIPT["faça"] = {"texto": "Feito.", "acoes": list(actions), "modo": "roteirizado", "erro": None}
        app = self.opened(section=section, **state)
        return self.ask(app, "faça")

    def effects(self, app):
        return app.session_state["assistant_messages"][-1]["efeitos"]

    def test_enviar_equipe_grava_o_chamado_como_o_botao(self):
        from src.ui import dispatch_panel
        sent = []

        def fake_send(destination):
            sent.append(destination)
            return {"id": "CH-0007", "titulo": "Manutenção planejada · trecho 279"}, True

        with patch.object(dispatch_panel, "send_to_field", fake_send):
            app = self.run_actions(action("enviar_equipe", "enviou equipe para o trecho 279", destino="279"))
        self.assertEqual(sent, ["279"])
        self.assertEqual(self.effects(app), ["enviou equipe: CH-0007 · Manutenção planejada · trecho 279"])

    def test_enviar_equipe_destino_fora_da_secao_e_recusado(self):
        from src.ui import dispatch_panel

        def refuse(destination):
            raise LookupError("trecho 125 não está entre os destinos de Envio de equipes")

        with patch.object(dispatch_panel, "send_to_field", refuse):
            app = self.run_actions(action("enviar_equipe", "enviou equipe para o trecho 125", destino="125"))
        self.assertTrue(self.effects(app)[0].endswith("trecho 125 não está entre os destinos de Envio de equipes"))

    def test_selecionar_e_abrir_consulta_no_run_seguinte(self):
        app = self.run_actions(action("selecionar_trecho", "selecionou trecho 121", pipe_id="121"))
        self.assertEqual((app.session_state["selected_pipe"], app.session_state["pipe_choice"]), ("121", "121"))
        self.assertFalse(app.session_state["detail_open"])
        self.assertEqual(self.went, [])  # já está no Centro Operacional
        self.assertIn("↳ selecionou trecho 121", [item.value for item in app.caption])
        app = self.run_actions(action("abrir_consulta_detalhada", "abriu consulta do trecho 329", pipe_id="329"),
                               section="equipes")
        self.assertEqual(app.session_state["selected_pipe"], "329")
        self.assertTrue(app.session_state["detail_open"])
        self.assertEqual(self.went, ["centro"])  # de outra seção: abre o Centro Operacional

    def test_camada_ao_vivo_aviso_e_lidas(self):
        app = self.run_actions(action("camada_prioridade", "ligou a camada F07", ligar=True),
                               action("acompanhar_ao_vivo", "desligou o ao vivo", ligar=False),
                               action("criar_aviso", "aviso sobre o nó 247", alvo="247", condicao="piorar"),
                               action("marcar_notificacoes_lidas", "marcou tudo como lido"))
        self.assertTrue(app.session_state["priority_layer"])
        self.assertFalse(app.session_state[live_monitor.FOLLOW_KEY])
        self.assertEqual(app.session_state["live_follow_for"], REPLAY)
        self.assertEqual(app.session_state["assistant_watches"], [{"alvo": "247", "condicao": "piorar"}])
        self.assertEqual(app.session_state["assistant_read_ids"], set(app.session_state["assistant_notifications"]))
        self.assertEqual(self.effects(app), ["ligou a camada F07", "desligou o ao vivo", "aviso sobre o nó 247",
                                             "marcou tudo como lido"])

    def test_ir_para_secao(self):
        self.run_actions(action("ir_para_secao", "abriu Instalar sensores", secao="sensores"))
        self.assertEqual(self.went, ["sensores"])

    def test_rascunho_de_cenario_abre_tela2_sem_executar(self):
        origin = {"origin_id": "origem-teste", "pipe_id": "121", "sample_index": 37}
        with patch("src.ui.scenario_entry.capture_origin", return_value=origin) as capture, \
                patch("src.ui.scenario_entry.run_scenario") as run_scenario:
            app = self.run_actions(action("rascunho_cenario", "rascunho: religar bomba 10", tipo="bomba", alvo="10",
                                          estado="ligada", horizonte_h=6))
            self.assertEqual(app.session_state["screen"], "simulacao")
            self.assertIsNone(app.session_state["scenario_result"])
            self.assertEqual(app.session_state["scenario_kind"], "Manobra de bomba")
            self.assertEqual((app.session_state["scenario_pump"], app.session_state["scenario_pump_status"]),
                             ("10", "ligada"))
            self.assertEqual(app.session_state["scenario_pump_for"], ("origem-teste", "10"))
            self.assertEqual(app.session_state["scenario_horizon"], 6)
            self.assertEqual(capture.call_args.args[1:], (REPLAY, DATASET, "121"))  # origem = amostra exibida
            app = self.run_actions(action("rascunho_cenario", "rascunho: vazamento no 329", tipo="vazamento",
                                          alvo="329", vazao_ls=15), section="sensores")
            self.assertEqual(app.session_state["selected_pipe"], "329")
            self.assertEqual(app.session_state["scenario_leak_ls"], 15.0)
            self.assertEqual(app.session_state["scenario_kind"], "Vazamento hipotético no trecho")
            self.assertEqual(self.went, ["centro"])
            run_scenario.assert_not_called()  # nunca executa: o operador clica em "Executar simulação"

    def test_ids_inexistentes_sao_recusados(self):
        app = self.run_actions(action("selecionar_trecho", "selecionou trecho 999", pipe_id="999"),
                               action("rascunho_cenario", "rascunho bomba 77", tipo="bomba", alvo="77"),
                               action("criar_aviso", "aviso nó X", alvo="X"),
                               action("ir_para_secao", "abriu Marte", secao="marte"),
                               action("camada_prioridade", "camada", ligar="talvez"))
        self.assertNotEqual(app.session_state["selected_pipe"] if "selected_pipe" in app.session_state else None, "999")
        self.assertNotIn("screen", app.session_state)
        self.assertNotIn("assistant_watches", app.session_state)
        self.assertEqual(self.went, [])
        effects = self.effects(app)
        self.assertEqual(len(effects), 5)
        self.assertTrue(all(effect.startswith("recusado: ") for effect in effects), effects)
        self.assertIn("recusado: trecho 999 não existe nesta rede", effects)
        self.assertIn("↳ recusado: bomba 77 não existe nesta rede", [item.value for item in app.caption])

    def test_leitura_nao_gera_acao_pendente(self):
        app = self.run_actions(action("consultar_trecho", "consultou trecho 121", pipe_id="121"))
        self.assertNotIn(assistant_actions.PENDING_KEY, app.session_state)
        self.assertEqual(self.effects(app), ["consultou trecho 121"])
        service = app.session_state[assistant_panel.SERVICE_KEY]
        message, context, history = service.queries[-1]
        self.assertEqual((message, context["secao"], context["amostra"]), ("faça", "centro", 37))
        self.assertEqual(history[0]["role"], "assistant")  # o briefing entra no histórico

    def test_dados_do_adaptador(self):
        app = self.opened()
        self.assertIsInstance(app.session_state[assistant_panel.SERVICE_KEY].data, assistant_data.SessionData)
        state = {"monitoring_snapshot": snapshot(37), "monitoring_context": (REPLAY, DATASET)}
        data = assistant_data.SessionData(state)
        self.assertEqual(data.pipe_ids(), ["121", "279", "329"])
        self.assertEqual(data.pump_ids(), ["10", "335"])
        self.assertEqual(data.node_ids(), ["247", "249"])
        detail = data.pipe_detail("121")
        self.assertEqual((detail["vazao_ls"], detail["pressoes_mca"]), (3.25, {"247": 38.1, "249": 40.2}))
        self.assertIsNone(data.pipe_detail("999"))
        self.assertEqual(data.pipe_detail("279")["categoria_f07"], "alta")
        self.assertEqual(data.risk_overview()["current"]["sample_index"], 37)


class BusyTests(unittest.TestCase):
    def test_assistente_respondendo_adia_a_recarga_ao_vivo(self):
        from unittest.mock import Mock
        status = {"state": "executando", "cursor": 4, "latest_assessed": 4, "stalled": False}
        service = Mock()
        service.run_status.return_value = status
        view = live_monitor.shown_view({"status": {"state": "executando"}, "sample": {"sample_index": 3}})
        self.assertEqual(live_monitor.poll_decision(service, "r1", view, "m"), ("reload", ""))
        self.assertEqual(live_monitor.poll_decision(service, "r1", view, "m", busy=True),
                         ("defer", live_monitor.DEFERRED_TEXT))

    def test_fragmento_nao_recarrega_com_assistente_ocupado(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_function(_busy_harness, default_timeout=30).run()
        self.assertFalse(app.exception)
        self.assertNotIn("live_reload", app.session_state)
        self.assertIn(live_monitor.DEFERRED_TEXT, [item.value for item in app.caption])


class UnavailableTests(HarnessTests):
    service = staticmethod(missing_service)

    def test_import_falho_mostra_ia_indisponivel(self):
        app = self.opened()
        self.assertIsNone(app.session_state[assistant_panel.SERVICE_KEY])
        texts = " ".join(item.value for item in app.markdown)
        self.assertIn("IA indisponível", texts)
        first = app.session_state["assistant_messages"][0]["content"]
        self.assertIn("1 notificação na amostra 37", first)  # abertura só com os fatos, sem IA
        self.assertIn("queda de 14,32 mca", first)
        self.ask(app, "Por que o nó 247 caiu?")
        self.assertEqual(app.session_state["assistant_messages"][-1]["content"], help_texts.ASSISTANT_UNAVAILABLE_REPLY)
        self.assertFalse(app.session_state["assistant_busy"] if "assistant_busy" in app.session_state else False)


class BrokenServiceTests(HarnessTests):
    service = BrokenService

    def test_excecao_na_resposta_nao_chega_a_tela(self):
        app = self.opened()
        self.assertIn("IA roteirizada (teste)", " ".join(item.value for item in app.markdown))
        self.ask(app, "olá")
        self.assertEqual(app.session_state["assistant_messages"][-1]["content"], help_texts.ASSISTANT_UNAVAILABLE_REPLY)
        self.assertFalse(app.session_state["assistant_busy"])  # o ao vivo volta a recarregar
        self.assertIn("IA indisponível", " ".join(item.value for item in app.markdown))


class BrokenOpeningTests(HarnessTests):
    service = BrokenOpeningService

    def test_excecao_no_estado_e_no_briefing_nao_chega_a_tela(self):
        app = self.opened()
        self.assertIn("IA indisponível", " ".join(item.value for item in app.markdown))
        self.assertIn("IA indisponível: confira", app.session_state["assistant_messages"][0]["content"])


@unittest.skipUnless(os.environ.get("AQUAGRAPH_POSTGRES_TESTS") == "1", "PostgreSQL/AppTest real requer opt-in")
class AppRealTests(unittest.TestCase):
    """Aplicativo real (PostgreSQL): botão nas três seções e IA indisponível sem derrubar nenhuma delas."""

    @classmethod
    def setUpClass(cls):
        from src.services.integration_service import import_complementary, prepare_complementary
        from test_scenario_from_monitoring import MANIFEST
        cls.preparation_id = MANIFEST["id"]
        cls.dataset_id = import_complementary(prepare_complementary(ROOT.parent / "mocks/net3-complementar/v1",
                                                                    ROOT / "data/reference/net3", cls.preparation_id))["id"]

    def setUp(self):
        from src.replay.postgres import ReplayReader, ReplayWorker
        from src.services.risk_monitor import RiskMonitor
        self.worker, self.reader = ReplayWorker(), ReplayReader()
        self.replay_id = "f09-ui-" + uuid.uuid4().hex
        at = datetime(2000, 1, 1, tzinfo=timezone.utc)
        self.worker.create(self.replay_id, self.preparation_id)
        self.worker.transition(self.replay_id, "start", at=at)
        self.worker.transition(self.replay_id, "tick", at=at + timedelta(seconds=301))
        self.worker.transition(self.replay_id, "pause", at=at + timedelta(seconds=302))
        RiskMonitor(self.replay_id, self.dataset_id, batch_size=6).run_once()

    def tearDown(self):
        status = self.reader.status(self.replay_id)
        if status["state"] not in ("falhou", "concluida"):
            self.worker.transition(self.replay_id, "fail",
                                   at=datetime.fromisoformat(status["last_real_at"]) + timedelta(seconds=1))

    def clean(self, app):
        self.assertFalse(app.exception)
        self.assertFalse(app.error)

    def sections(self, factory):
        from streamlit.testing.v1 import AppTest
        with patch.object(assistant_panel, "SERVICE_FACTORY", factory):
            app = AppTest.from_file(APP, default_timeout=120).run()
            app.selectbox(key="replay_choice").select(self.replay_id).run()
            app.selectbox(key="dataset_choice").select(self.dataset_id).run()
            self.clean(app)
            for page in (None, "secoes/sensores.py", "secoes/equipes.py"):
                if page:
                    app.switch_page(page).run()
                self.clean(app)
                toggle = app.button(key="aq-assistant-toggle")
                self.assertTrue(toggle.label.startswith("Abrir assistente"))
            self.assertFalse(app.session_state["assistant_open"])
            toggle.click().run()  # abre na seção 3; o estado aberto vive na sessão
            self.clean(app)
            self.assertTrue(any(button.key == "aq-assistant-close" for button in app.button))
            self.assertIn("AquaGraph · Envio de equipes", " ".join(item.value for item in app.markdown))
            app.switch_page("secoes/sensores.py").run()  # troca de seção com o painel aberto
            self.clean(app)
            self.assertTrue(any(button.key == "aq-assistant-close" for button in app.button))
            return app

    def test_botao_nas_tres_secoes_com_servico_falso(self):
        app = self.sections(FakeService)
        texts = " ".join(item.value for item in app.markdown)
        self.assertIn("IA roteirizada (teste)", texts)
        self.assertEqual(len(app.session_state[assistant_panel.SERVICE_KEY].briefings), 1)

    def test_servico_indisponivel_nao_derruba_as_secoes(self):
        app = self.sections(missing_service)
        self.assertIn("IA indisponível", " ".join(item.value for item in app.markdown))


if __name__ == "__main__":
    unittest.main()
