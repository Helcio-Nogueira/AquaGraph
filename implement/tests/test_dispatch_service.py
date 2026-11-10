"""Seção "Envio de equipes" (DEC-031): "Agora" pelo nível gravado, "Planejado" pelo F07, listas separadas."""
from datetime import datetime, timezone
import unittest

from src.services.dispatch_service import ACTIONS, NOTICE, PLANNED_TOP, dispatch, now_orders, planned_orders
from src.services.priority_service import evaluate
from src.services.risk_monitor import LEVEL_LABELS, RECOMMENDATIONS


def overview(level: str, sample: int = 7, drop: float = 21.239, node: str = "215") -> dict:
    point = {"status": "atencao", "node_id": node, "candidate_pipes": ["287", "289"], "search_km": 1.23,
             "total_km": 61.4, "drop_mca": drop}
    return {"current": {"sample_index": sample, "level": level, "simulated_at": "2026-11-01T07:00:00+00:00",
                        "payload": {"level": level, "level_label": LEVEL_LABELS[level], "reason": "motivo gravado",
                                    "recommendation": RECOMMENDATIONS[level], "pressure_point": point}},
            "history": []}


def evaluations():
    assets = {
        "10": {"material": "ferro fundido", "material_origem": "cadastro", "ano_instalacao": 1960, "idade_anos": 66,
               "qualidade_cadastro": "completo"},
        "11": {"material": "pvc", "material_origem": "cadastro", "ano_instalacao": 2015, "idade_anos": 11,
               "qualidade_cadastro": "completo"},
    }
    # "12" sem cadastro: incerteza indeterminada (CA-009).
    return evaluate(["10", "11", "12"], assets, {}, {"10": 30.0, "11": 50.0, "12": None},
                    evaluated_at=datetime(2026, 11, 1, 7, tzinfo=timezone.utc), dataset_id="dataset-teste")


class NowTests(unittest.TestCase):
    def test_acionar_equipe_gera_ordem_de_verificacao_na_area_de_busca(self):
        now = now_orders(overview("acionar_equipe"), 7)
        self.assertEqual(now["status"], "envio")
        order, = now["orders"]
        self.assertEqual((order["node_id"], order["candidate_pipes"]), ("215", ["287", "289"]))
        self.assertEqual(order["search_km"], 1.23)
        self.assertEqual(order["drop_mca"], 21.23)  # truncado como no motivo gravado
        self.assertEqual(order["priority_label"], "Acionar equipe técnica")
        self.assertEqual(order["action"], RECOMMENDATIONS["acionar_equipe"])
        self.assertEqual(order["notice"], NOTICE)
        self.assertIn("não vazamento confirmado", order["notice"])

    def test_atencao_tambem_gera_ordem(self):
        now = now_orders(overview("atencao", drop=12.0), 7)
        self.assertEqual(now["status"], "envio")
        self.assertEqual(now["orders"][0]["priority"], "atencao")
        self.assertEqual(now["orders"][0]["action"], RECOMMENDATIONS["atencao"])

    def test_monitorar_sem_envio_urgente(self):
        now = now_orders(overview("monitorar", drop=3.0), 7)
        self.assertEqual((now["status"], now["orders"]), ("sem_envio", []))
        self.assertIn("Sem envio urgente", now["message"])

    def test_indisponivel_e_sem_avaliacao(self):
        self.assertEqual(now_orders(overview("indisponivel"), 7)["status"], "sem_envio")
        self.assertEqual(now_orders({"current": None, "history": []}, 7)["status"], "sem_avaliacao")
        self.assertEqual(now_orders(None, 7)["status"], "indisponivel")

    def test_avaliacao_de_amostra_futura_nunca_e_usada(self):
        now = now_orders(overview("acionar_equipe", sample=9), 7)
        self.assertEqual((now["status"], now["orders"]), ("sem_avaliacao", []))
        self.assertIn("posterior", now["message"])

    def test_avaliacao_anterior_a_exibida_e_usada(self):
        self.assertEqual(now_orders(overview("acionar_equipe", sample=5), 7)["sample_index"], 5)


class PlannedTests(unittest.TestCase):
    def test_ordem_do_ranking_e_acao_coerente_com_a_recomendacao(self):
        ranked = evaluations()
        items = planned_orders(ranked)
        self.assertEqual([i["pipe_id"] for i in items], [item.trecho_id for item in ranked])
        self.assertEqual([i["position"] for i in items], [1, 2, 3])
        for item in items:
            if item["elevated"]:
                self.assertEqual(item["action"], ACTIONS["elevated"])
                self.assertTrue(item["recommendation"].startswith("Incerteza Alta"))
            elif item["category"] in ("critica", "alta"):
                self.assertEqual(item["action"], ACTIONS["high"])
                self.assertTrue(item["recommendation"].startswith("Priorizar inspeção preventiva"))
        self.assertTrue(any(i["elevated"] for i in items))  # trecho 12 sem cadastro

    def test_limite_do_planejado(self):
        ranked = evaluate([str(n) for n in range(20)], {}, {}, {}, evaluated_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
                          dataset_id="d")
        self.assertEqual(len(planned_orders(ranked)), PLANNED_TOP)

    def test_listas_separadas_nao_se_misturam(self):
        result = dispatch(overview("acionar_equipe"), 7, evaluations())
        now_pipes = {p for order in result["now"]["orders"] for p in order["candidate_pipes"]}
        planned = [i["pipe_id"] for i in result["planned"]["items"]]
        self.assertEqual(now_pipes, {"287", "289"})
        self.assertEqual(planned, [item.trecho_id for item in evaluations()])  # F07 não muda com o nível
        self.assertEqual(dispatch(overview("monitorar"), 7, evaluations())["planned"], result["planned"])
        self.assertFalse(any(i["in_search_area"] for i in result["planned"]["items"]))

    def test_coincidencia_com_a_area_de_busca_so_e_marcada(self):
        ranked = evaluate(["287", "11"], {}, {}, {}, evaluated_at=datetime(2026, 11, 1, tzinfo=timezone.utc), dataset_id="d")
        items = dispatch(overview("acionar_equipe"), 7, ranked)["planned"]["items"]
        self.assertEqual({i["pipe_id"]: i["in_search_area"] for i in items}, {"287": True, "11": False})


if __name__ == "__main__":
    unittest.main()
