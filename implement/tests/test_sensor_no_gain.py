"""F06 T06-05 / CA-008: ponto insensível retorna sem_ganho = true com justificativa; ponto sensível não.

Origem: amostra 5 da série preparada Net3 (fixture de leitura de
test_scenario_from_monitoring, sem banco), trecho de origem 101. Hipóteses H1 sem
evento × H2 vazamento de 10 L/s no trecho 101, horizonte 6 h, WNTR/EPANET 2.2.
Pontos encontrados empiricamente na Net3 em 2026-11-10 (varredura de todas as
junções e tubulações): pressão no nó 60 (ligado ao reservatório River pelo trecho
60, antes da bomba 335) varia ~0,003 mca; vazão no trecho 233 (ramal que só
abastece o nó 203) não varia; vazão no próprio trecho 101 varia ~5,0 L/s.
"""
from datetime import datetime, timezone
import unittest

from src.domain.models import RecomendacaoSensor
from src.services.scenario_service import capture_origin
from src.services.sensor_evaluation import (DETECTION, DISCRIMINATION, FLOW, MIN_FLOW_THRESHOLD_LS,
                                            MIN_PRESSURE_THRESHOLD_MCA, PRESSURE, HypothesisPair, ScenarioBlocked,
                                            Thresholds, VirtualSensor, evaluate_sensors, evaluate_virtual_sensor,
                                            simulate_hypotheses)
from test_scenario_from_monitoring import prepared_snapshot

CA008_PRESSURE_MCA = 0.2  # docs/validacao.md CA-008: ΔP desprezível < 0,2 mca


def origin_at(index: int, pipe: str) -> dict:
    return capture_origin(prepared_snapshot(index), "replay-teste-f06", "dataset-teste-f06", pipe)


def peak(hypotheses: dict, kind: str, ident: str) -> float:
    first, second = hypotheses["pressure_mca" if kind == PRESSURE else "flow_ls"][ident]
    return max(abs(b - a) for a, b in zip(first, second))


def synthetic_hypotheses(peaks: dict[str, float]) -> dict:
    """Fixture sintético da regra de ganho (sem simulação): H1 = 0, H2 = pico no segundo instante."""
    return {
        "hypotheses_id": "hipoteses-sintetico", "origin": {"simulated_at": "2026-11-01T05:00:00+00:00"},
        "times_s": [18000, 21600, 25200], "step_s": 3600, "horizon_h": 2,
        "hypotheses": [{"id": "H1-sintetico", "label": "H1 · sem evento", "short": "sem evento"},
                       {"id": "H2-sintetico", "label": "H2 · evento sintético", "short": "evento sintético"}],
        "pressure_mca": {ident: [[0.0, 0.0, 0.0], [0.0, value, value / 2]] for ident, value in peaks.items()},
        "flow_ls": {}, "context": {"nodes": {}, "pipes": {}}, "control_divergence": [],
        "excluded": {"tanks": [], "reservoirs": [], "pumps": [], "valves": [], "exclusive_to_one_hypothesis": []},
        "objective": "detecção", "modality": DETECTION, "leak_ls": 1.0, "limitations": [],
    }


class SensorNoGainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.origin = origin_at(5, "101")
        cls.hypotheses = simulate_hypotheses(cls.origin, HypothesisPair(DETECTION, 10.0), 6)

    def test_ca008_pressao_em_no_isolado_por_reservatorio_sem_ganho(self):
        recommendation = evaluate_virtual_sensor(self.hypotheses, "60", PRESSURE)
        self.assertIsInstance(recommendation, RecomendacaoSensor)
        self.assertIs(recommendation.sem_ganho, True)
        self.assertEqual(recommendation.ganho_observabilidade, 0.0)
        self.assertEqual(recommendation.prioridade, "baixa")
        self.assertEqual((recommendation.localizacao_sugerida_no_id, recommendation.localizacao_sugerida_trecho_id),
                         ("60", None))
        self.assertEqual(recommendation.grandeza, "pressão")
        self.assertEqual(recommendation.cenarios_avaliados, [item["id"] for item in self.hypotheses["hypotheses"]])
        text = recommendation.justificativa
        self.assertIn("A instalação de sensor neste nó não melhora a discriminação entre as hipóteses investigadas", text)
        self.assertIn("abaixo do limiar assumido do instrumento de 0,50 mca", text)
        self.assertIn("não melhora a investigação", text)
        self.assertIn("reservatório River", text)  # limitação hidráulica do ponto (CA-008 item 3)
        self.assertIn("bomba 335", text)
        self.assertNotIn("distinguiria as hipóteses neste ponto", text)
        row = evaluate_sensors(self.hypotheses, [VirtualSensor(PRESSURE, "60")])["rows"][0]
        self.assertEqual(row["pico_abs"], peak(self.hypotheses, PRESSURE, "60"))
        self.assertLess(row["pico_abs"], CA008_PRESSURE_MCA)
        self.assertLess(row["pico_abs"], 0.01)

    def test_ca008_vazao_em_ramal_fora_do_caminho_sem_ganho(self):
        row = evaluate_sensors(self.hypotheses, [VirtualSensor(FLOW, "233")])["rows"][0]
        first, _ = self.hypotheses["flow_ls"]["233"]
        self.assertGreater(min(abs(value) for value in first), 100)  # trecho com vazão relevante, não ocioso
        self.assertLess(row["pico_abs"], 1e-6)
        self.assertTrue(row["sem_ganho"])
        self.assertIn("A instalação de sensor neste trecho não melhora a discriminação", row["justificativa"])
        self.assertIn("ramal sem reservatório ou tanque (1 nó(s): 203)", row["justificativa"])

    def test_ponto_sensivel_vazao_no_trecho_do_vazamento(self):
        recommendation = evaluate_virtual_sensor(self.hypotheses, "101", FLOW)
        row = evaluate_sensors(self.hypotheses, [VirtualSensor(FLOW, "101")])["rows"][0]
        self.assertIs(recommendation.sem_ganho, False)
        self.assertEqual(recommendation.localizacao_sugerida_trecho_id, "101")
        self.assertGreater(row["pico_abs"], 4.5)
        self.assertEqual(recommendation.ganho_observabilidade, 1.0)
        self.assertEqual(recommendation.prioridade, "alta")
        self.assertIn("distinguiria as hipóteses neste ponto", recommendation.justificativa)
        self.assertNotIn("não melhora a discriminação", recommendation.justificativa)

    def test_ponto_sensivel_de_pressao_com_vazamento_maior(self):
        hypotheses = simulate_hypotheses(self.origin, HypothesisPair(DETECTION, 30.0), 6)
        row = evaluate_sensors(hypotheses, [VirtualSensor(PRESSURE, "101")])["rows"][0]
        self.assertFalse(row["sem_ganho"])
        self.assertGreater(row["pico_abs"], 1.0)
        self.assertAlmostEqual(row["ganho"], row["pico_abs"] / (5 * 0.5))
        self.assertEqual(row["prioridade"], "media")
        # Mesmo ponto com 10 L/s fica abaixo do limiar: o ganho depende da hipótese, não do lugar.
        self.assertTrue(evaluate_sensors(self.hypotheses, [VirtualSensor(PRESSURE, "101")])["rows"][0]["sem_ganho"])

    def test_limiar_configuravel_muda_so_a_classificacao(self):
        rows = {limit: evaluate_sensors(self.hypotheses, [VirtualSensor(PRESSURE, "10"), VirtualSensor(PRESSURE, "60")],
                                        Thresholds(pressao_mca=limit))["rows"] for limit in (0.5, 0.3, 0.2)}
        for limit, (node_10, node_60) in rows.items():
            with self.subTest(limit=limit):
                self.assertEqual(node_10["pico_abs"], rows[0.5][0]["pico_abs"])  # leitura não depende do limiar
                self.assertEqual(node_10["limiar"], limit)
                self.assertTrue(node_60["sem_ganho"])  # 0,0033 mca segue desprezível até no piso (CA-008)
        self.assertTrue(rows[0.5][0]["sem_ganho"])   # nó 10: 0,383 mca < 0,5
        self.assertFalse(rows[0.3][0]["sem_ganho"])  # e ≥ 0,3
        coarse = evaluate_sensors(self.hypotheses, [VirtualSensor(FLOW, "101")], Thresholds(vazao_ls=10.0))["rows"][0]
        self.assertTrue(coarse["sem_ganho"])

    def test_limiar_abaixo_do_piso_e_recusado(self):
        # Piso DEC-030: 0,2 mca (CA-008) e 0,1 L/s (F05); abaixo disso o Δ se confunde com ruído de convergência.
        self.assertEqual((MIN_PRESSURE_THRESHOLD_MCA, MIN_FLOW_THRESHOLD_LS), (0.2, 0.1))
        Thresholds(pressao_mca=0.2, vazao_ls=0.1)
        for kwargs in ({"pressao_mca": 0.19}, {"pressao_mca": 0.001}, {"pressao_mca": 0}, {"pressao_mca": -1.0},
                       {"pressao_mca": float("nan")}, {"vazao_ls": 0.05}, {"vazao_ls": float("inf")}):
            with self.subTest(kwargs=kwargs), self.assertRaisesRegex(ValueError, "piso|finito"):
                Thresholds(**kwargs)

    def test_contexto_de_tanque_nao_e_carga_fixa(self):
        # Período estendido: o nível do tanque 3 evolui; o nó 20 (junto ao tanque) varia e sai com ganho.
        hypotheses = simulate_hypotheses(origin_at(5, "177"), HypothesisPair(DETECTION, 30.0), 24)
        rows = {row["elemento_id"]: row for row in evaluate_sensors(
            hypotheses, [VirtualSensor(PRESSURE, "20"), VirtualSensor(PRESSURE, "60")])["rows"]}
        tank, reservoir = rows["20"], rows["60"]
        self.assertGreater(tank["pico_abs"], 0.5)
        self.assertFalse(tank["sem_ganho"])
        self.assertIn("ligado diretamente ao tanque 3", tank["justificativa"])
        self.assertIn("o nível do tanque evolui com o balanço de vazões", tank["justificativa"])
        self.assertNotIn("carga fix", tank["justificativa"])
        self.assertIn("reservatório River (carga fixa no modelo)", reservoir["justificativa"])
        context = hypotheses["context"]
        tank_facts = [fact for facts in list(context["nodes"].values()) + list(context["pipes"].values())
                      for fact in facts if "tanque" in fact and "ramal" not in fact]
        self.assertTrue(tank_facts)
        self.assertFalse([fact for fact in tank_facts if "carga fix" in fact])

    def test_regra_do_ganho_nos_limites(self):
        cases = {"abaixo": (0.4999, True, 0.0, "baixa"), "no_limiar": (0.5, False, 0.2, "baixa"),
                 "dobro": (1.0, False, 0.4, "media"), "triplo": (1.5, False, 0.6, "alta"),
                 "saturado": (2.5, False, 1.0, "alta"), "acima": (10.0, False, 1.0, "alta")}
        hypotheses = synthetic_hypotheses({ident: value for ident, (value, *_rest) in cases.items()})
        rows = {row["elemento_id"]: row for row in
                evaluate_sensors(hypotheses, [VirtualSensor(PRESSURE, ident) for ident in cases])["rows"]}
        for ident, (value, no_gain, gain, priority) in cases.items():
            with self.subTest(ident=ident):
                row = rows[ident]
                self.assertEqual((row["sem_ganho"], row["prioridade"]), (no_gain, priority))
                self.assertAlmostEqual(row["ganho"], gain)
                self.assertEqual((row["pico_abs"], row["instante_s"], row["offset_h"]), (value, 21600, 1))

    def test_sugestoes_ponto_a_ponto_sobre_toda_a_rede(self):
        evaluation = evaluate_sensors(self.hypotheses, [VirtualSensor(FLOW, "101")])
        suggestions = evaluation["suggestions"]
        self.assertEqual([item["posicao"] for item in suggestions], [1, 2, 3, 4, 5])
        ratios = [item["razao_limiar"] for item in suggestions]
        self.assertEqual(ratios, sorted(ratios, reverse=True))
        self.assertEqual((suggestions[0]["grandeza"], suggestions[0]["elemento_id"], suggestions[0]["ja_selecionado"]),
                         (FLOW, "101", True))
        self.assertFalse(any(item["ja_selecionado"] for item in suggestions[1:]))
        self.assertEqual(evaluation["summary"]["network_points"], 92 + 117)
        every_point = sorted([peak(self.hypotheses, PRESSURE, ident) / 0.5 for ident in self.hypotheses["pressure_mca"]]
                             + [peak(self.hypotheses, FLOW, ident) / 1.0 for ident in self.hypotheses["flow_ls"]],
                             reverse=True)
        for got, expected in zip(ratios, every_point[:5]):
            self.assertAlmostEqual(got, expected)

    def test_discriminacao_entre_vazamentos_em_dois_trechos(self):
        hypotheses = simulate_hypotheses(self.origin, HypothesisPair(DISCRIMINATION, 10.0, "177"), 6)
        self.assertEqual(hypotheses["objective"], "discriminação")
        self.assertEqual(hypotheses["event_pipes"], ["101", "177"])
        self.assertEqual(len(hypotheses["executions"]), 2)
        self.assertEqual([item["label"] for item in hypotheses["hypotheses"]],
                         ["H1 · vazamento de 10,0 L/s no trecho 101", "H2 · vazamento de 10,0 L/s no trecho 177"])
        rows = {row["elemento_id"] + row["grandeza"]: row for row in evaluate_sensors(
            hypotheses, [VirtualSensor(PRESSURE, "60"), VirtualSensor(FLOW, "177")])["rows"]}
        self.assertTrue(rows["60pressão"]["sem_ganho"])
        self.assertLess(rows["60pressão"]["pico_abs"], CA008_PRESSURE_MCA)
        self.assertFalse(rows["177vazão"]["sem_ganho"])
        self.assertGreater(rows["177vazão"]["pico_abs"], 5.0)

    def test_modalidade_discriminacao_exige_outro_trecho_aceito(self):
        cases = [(HypothesisPair(DISCRIMINATION, 10.0, None), "outro trecho"),
                 (HypothesisPair(DISCRIMINATION, 10.0, "101"), "outro trecho"),
                 (HypothesisPair(DISCRIMINATION, 10.0, "330"), "não aceita vazamento"),
                 (HypothesisPair(DETECTION, 10.0, "177"), "não usa outro trecho"),
                 (HypothesisPair("otimizacao", 10.0), "não suportada"),
                 (HypothesisPair(DETECTION, 0.0), "inválido")]
        for pair, reason in cases:
            with self.subTest(pair=pair), self.assertRaisesRegex(ScenarioBlocked, reason):
                simulate_hypotheses(self.origin, pair, 6)

    def test_controles_que_divergem_entre_hipoteses_sao_sinalizados(self):
        # Vazamento de 10 L/s em 177 por 24 h antecipa/adia o controle por nível do tanque 1 (bomba 335 / trecho 330).
        hypotheses = simulate_hypotheses(origin_at(5, "177"), HypothesisPair(DETECTION, 10.0), 24)
        links = {item["link_id"] for item in hypotheses["control_divergence"]}
        self.assertTrue({"335", "330"} <= links)
        transparency = evaluate_sensors(hypotheses, [])["transparency"]
        self.assertIn("Controles automáticos mudaram de estado", transparency["control_warning"])
        self.assertEqual(transparency["limitations"][0], transparency["control_warning"])
        self.assertEqual(self.hypotheses["control_divergence"], [])

    def test_transparencia_lista_limitacoes_e_ausencias(self):
        transparency = evaluate_sensors(self.hypotheses, [VirtualSensor(PRESSURE, "60")])["transparency"]
        text = " ".join(transparency["limitations"] + transparency["absences"] + transparency["method"])
        for expected in ("Acústica não é simulada pelo EPANET", "não medido", "demand-driven",
                         "sem otimização combinatória", "Dados sintéticos Net3", "6 sensores acústicos",
                         "a Net3 não tem sensores cadastrados", "CA-016 pendente", "101-VZ"):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)
        self.assertIsNone(transparency["control_warning"])


class RecomendacaoSensorContractTests(unittest.TestCase):
    """Contrato 2.12: campo sem_ganho opcional e compatível com construções anteriores."""

    def base(self, **extra):
        return dict(id="REC-teste", tipo_recomendacao="instalacao", grandeza="pressão", justificativa="Teste",
                    cenarios_avaliados=["H1", "H2"], prioridade="baixa", criado_em=datetime.now(timezone.utc),
                    localizacao_sugerida_no_id="60", **extra)

    def test_sem_ganho_opcional_e_invariantes(self):
        self.assertIsNone(RecomendacaoSensor(**self.base()).sem_ganho)
        self.assertIs(RecomendacaoSensor(**self.base(sem_ganho=True, ganho_observabilidade=0.0)).sem_ganho, True)
        invalid = [dict(sem_ganho=True, ganho_observabilidade=0.3), dict(sem_ganho="sim"),
                   dict(sem_ganho=False, ganho_observabilidade=0.0)]
        for extra in invalid:
            with self.subTest(extra=extra), self.assertRaises((TypeError, ValueError)):
                RecomendacaoSensor(**self.base(**extra))
        with self.assertRaisesRegex(ValueError, "prioridade baixa"):
            RecomendacaoSensor(**{**self.base(sem_ganho=True), "prioridade": "alta"})


if __name__ == "__main__":
    unittest.main()
