"""Seção "Onde instalar sensores" (DEC-031): hipóteses declaradas e limitadas, cobertura por ponto e ordem.

Séries sintéticas (sem simulação) conferem a contagem; um caso com WNTR real (2 hipóteses, amostra 5 da
série preparada, sem banco) confere a ligação com F05/F06 e que nada além do resumo fica guardado.
"""
import unittest

from src.services.scenario_service import ScenarioBlocked
from src.services.sensor_evaluation import FLOW, PRESSURE, Thresholds
from src.services.sensor_placement import (MAX_HYPOTHESES, MAX_SEARCH_PIPES, TOP_POINTS, compute, coverage,
                                           hypothesis_plan, reduce_hypothesis)
from test_scenario_from_monitoring import prepared_snapshot
from test_sensor_no_gain import synthetic_hypotheses


def hypotheses_with(pressure: dict[str, float], flow: dict[str, float]) -> dict:
    """H1 = 0; H2 = pico no segundo instante (pressão em mca, vazão em L/s)."""
    data = synthetic_hypotheses(pressure)
    data["flow_ls"] = {ident: [[0.0, 0.0, 0.0], [0.0, value, 0.0]] for ident, value in flow.items()}
    return data


class PlanTests(unittest.TestCase):
    def test_area_de_busca_primeiro_depois_f07_sem_repetir_e_no_limite(self):
        ranked = [str(n) for n in range(100, 130)]
        plan = hypothesis_plan(["105", "101"], ranked, set(ranked))
        pipes = [item["pipe_id"] for item in plan["items"]]
        self.assertEqual(len(pipes), MAX_HYPOTHESES)
        self.assertEqual(pipes[:2], ["105", "101"])
        self.assertEqual(len(set(pipes)), len(pipes))
        self.assertEqual([item["source"] for item in plan["items"][:2]], ["área de busca"] * 2)
        self.assertEqual(plan["items"][2]["label"], "F07 1º")  # 100 é a 1ª posição do ranking
        self.assertNotIn("105", pipes[2:])

    def test_area_de_busca_limitada_e_trecho_sem_vazamento_fica_de_fora_com_motivo(self):
        search = ["1", "2", "3", "4", "5", "6"]
        plan = hypothesis_plan(search, ["7", "8"], {"2", "3", "4", "5", "6", "7", "8"})
        sources = [item["source"] for item in plan["items"]]
        self.assertEqual(sources.count("área de busca"), MAX_SEARCH_PIPES)
        self.assertEqual([item["pipe_id"] for item in plan["items"]], ["2", "3", "4", "5", "7", "8"])
        self.assertEqual([item["pipe_id"] for item in plan["skipped"]], ["1"])
        self.assertIn("não aceita vazamento", plan["skipped"][0]["reason"])

    def test_sem_avaliacao_usa_so_o_ranking(self):
        plan = hypothesis_plan([], ["9", "8"], {"8", "9"})
        self.assertEqual([item["pipe_id"] for item in plan["items"]], ["9", "8"])


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.thresholds = Thresholds()  # 0,5 mca e 1,0 L/s (DEC-030)

    def evaluated(self):
        # Três hipóteses sintéticas; limiar 0,5 mca / 1,0 L/s.
        cases = {
            "H-a": hypotheses_with({"10": 0.6, "11": 2.0, "12": 0.1}, {"20": 1.5}),
            "H-b": hypotheses_with({"10": 0.7, "11": 0.4, "12": 0.1}, {"20": 3.0}),
            "H-c": hypotheses_with({"10": 0.2, "11": 0.3, "12": 0.49}, {"20": 1.0}),
        }
        return [{"pipe_id": name, "points": reduce_hypothesis(data, self.thresholds)} for name, data in cases.items()]

    def test_contagem_de_cobertura_pelo_limiar(self):
        result = coverage(self.evaluated())
        by_point = {(p["grandeza"], p["elemento_id"]): p for p in result["points"]}
        self.assertEqual(by_point[(FLOW, "20")]["cobertura"], 3)  # 1,0 L/s atinge o limiar (|Δ| ≥ L)
        self.assertEqual(by_point[(FLOW, "20")]["detecta_em"], ["H-a", "H-b", "H-c"])
        self.assertEqual(by_point[(PRESSURE, "10")]["cobertura"], 2)
        self.assertEqual(by_point[(PRESSURE, "11")]["cobertura"], 1)
        self.assertNotIn((PRESSURE, "12"), by_point)  # 0,49 mca < 0,5 mca: não detecta nenhuma
        summary = result["summary"]
        self.assertEqual((summary["hypotheses"], summary["points_total"], summary["points_detecting"]), (3, 4, 3))
        self.assertEqual(summary["points_all"], 1)
        self.assertEqual(summary["best"]["elemento_id"], "20")

    def test_ordem_por_cobertura_e_desempate_pelo_delta_relativo(self):
        evaluated = [{"pipe_id": "H-a", "points": reduce_hypothesis(
            hypotheses_with({"10": 0.6, "11": 2.0, "12": 1.0}, {"20": 1.2}), self.thresholds)}]
        points = coverage(evaluated)["points"]
        # Todos cobrem 1 de 1; desempate por |Δ|/L: 11 (4,0) > 12 (2,0) > 20 (1,2) > 10 (1,2) — vazão antes.
        self.assertEqual([p["elemento_id"] for p in points], ["11", "12", "20", "10"])
        self.assertEqual([p["posicao"] for p in points], [1, 2, 3, 4])
        self.assertAlmostEqual(points[0]["razao_max"], 4.0)
        self.assertEqual(points[0]["pico_hipotese"], "H-a")

    def test_lista_limitada_aos_melhores(self):
        pressure = {str(n): 1.0 + n / 100 for n in range(30)}
        evaluated = [{"pipe_id": "H", "points": reduce_hypothesis(hypotheses_with(pressure, {}), self.thresholds)}]
        result = coverage(evaluated)
        self.assertEqual(len(result["points"]), TOP_POINTS)
        self.assertEqual(result["points"][0]["elemento_id"], "29")

    def test_limiar_maior_reduz_cobertura(self):
        evaluated = [{"pipe_id": "H", "points": reduce_hypothesis(hypotheses_with({"10": 0.7}, {}), Thresholds(0.8, 1.0))}]
        self.assertEqual(coverage(evaluated)["summary"]["points_detecting"], 0)
        self.assertIsNone(coverage(evaluated)["summary"]["best"])


class ComputeTests(unittest.TestCase):
    def test_hipotese_bloqueada_fica_registrada_e_as_demais_seguem(self):
        snapshot = prepared_snapshot(5)
        calls = []

        def fake(origin, pair, horizon):
            calls.append((origin["pipe_id"], pair.modalidade, pair.vazao_ls, horizon))
            if origin["pipe_id"] == "105":
                raise ScenarioBlocked("motor recusou")
            return hypotheses_with({"10": 0.6}, {"20": 2.0})

        result = compute(snapshot, "replay-teste", "dataset-teste", ["101", "105"], ["111", "101"], simulate=fake)
        self.assertEqual(calls, [("101", "sem_evento_x_vazamento", 10.0, 6), ("105", "sem_evento_x_vazamento", 10.0, 6),
                                 ("111", "sem_evento_x_vazamento", 10.0, 6)])
        self.assertEqual([h["status"] for h in result["hypotheses"]], ["avaliada", "bloqueada", "avaliada"])
        self.assertEqual(result["hypotheses"][1]["reason"], "motor recusou")
        self.assertEqual(result["summary"]["hypotheses"], 2)
        self.assertEqual(result["sample_index"], 5)
        self.assertEqual(len(result["timings"]["per_hypothesis_s"]), 3)

    def test_sem_amostra_recusa(self):
        with self.assertRaises(ScenarioBlocked):
            compute({"sample": None}, "r", "d", ["101"], [])


class ComputeWntrTests(unittest.TestCase):
    """Duas hipóteses reais (WNTR/EPANET 2.2): a área de busca e a 1ª do ranking, a partir da amostra 5."""

    def test_cobertura_real_em_duas_hipoteses(self):
        result = compute(prepared_snapshot(5), "replay-teste", "dataset-teste", ["101"], ["101", "161"])
        self.assertEqual([h["pipe_id"] for h in result["hypotheses"]], ["101", "161"])
        self.assertEqual([h["status"] for h in result["hypotheses"]], ["avaliada", "avaliada"])
        self.assertEqual(result["summary"]["hypotheses"], 2)
        self.assertEqual(result["summary"]["points_total"], 92 + 117)
        self.assertGreater(result["summary"]["points_detecting"], 0)
        best = result["points"][0]
        self.assertTrue(all(best["cobertura"] >= p["cobertura"] for p in result["points"]))
        self.assertLessEqual(len(result["points"]), TOP_POINTS)
        self.assertNotIn("pressure_mca", result)  # séries descartadas: só o resumo fica na sessão
        print(f"\n[secao-sensores] 2 hipóteses reais em {result['timings']['total_s']:.2f} s "
              f"({', '.join(f'{t:.2f}' for t in result['timings']['per_hypothesis_s'])} s)")


if __name__ == "__main__":
    unittest.main()
