"""F07 T07-07 / CA-009: cadastro incompleto não reduz a prioridade preventiva.

Fixtures sintéticos explícitos (T-015 do critério canônico) e o dataset mock
complementar versionado; sem banco. Heurística transparente, não modelo treinado.
"""
from datetime import datetime, timezone
import json
from pathlib import Path
import unittest

from src.domain.models import AvaliacaoPrioridade
from src.services.priority_service import (CONSERVATIVE, ELEVATED_BADGE, MODEL_ID, WEIGHTS, evaluate,
                                           prioritize)

ROOT = Path(__file__).resolve().parents[1]
MOCKS = ROOT.parent / "mocks/net3-complementar/v1"
AT = datetime(2026, 11, 1, 5, tzinfo=timezone.utc)


def asset(material="PVC", year=2015, age=11, origin="cadastro", quality="cadastro"):
    return {"material": material, "material_origem": origin, "ano_instalacao": year, "idade_anos": age,
            "qualidade_cadastro": quality}


def event(kind):
    return {"kind": "eventos", "data": {"tipo": kind}}


INSPECTION = {"kind": "inspecoes", "data": {"resultado": "normal"}}


class PriorityIncompleteTests(unittest.TestCase):
    def sector(self):
        assets = {
            "T-001": asset("ferro fundido", 1960, 66),
            "T-002": asset("PVC", 2018, 8),
            "T-003": asset("PEAD", 2020, 6),
            "T-004": asset("ferro ductil", 2000, 26),
            "T-015": asset(material=None, year=None, age=None, origin="desconhecido", quality="parcial"),
        }
        history = {"T-001": [event("rompimento"), event("vazamento")], "T-002": [INSPECTION],
                   "T-003": [INSPECTION], "T-004": [INSPECTION, event("vazamento")]}
        pressure = {"T-001": 70.0, "T-002": 30.0, "T-003": 25.0, "T-004": 50.0, "T-015": 30.0}
        return evaluate(sorted(assets), assets, history, pressure, evaluated_at=AT, dataset_id="fixture-ca009")

    def test_ca009_trecho_sem_material_ano_e_historico_nao_vai_para_o_fim(self):
        ranking = self.sector()
        ids = [item.trecho_id for item in ranking]
        t015 = next(item for item in ranking if item.trecho_id == "T-015")
        self.assertIsInstance(t015, AvaliacaoPrioridade)
        # 1. não é jogado para o final nem para a menor faixa
        self.assertNotEqual(ids[-1], "T-015")
        self.assertNotIn(t015.categoria, ("baixa", "insignificante"))
        lowest = min(ranking, key=lambda item: item.score_prioridade)
        self.assertGreater(t015.score_prioridade, lowest.score_prioridade)
        # 2. ajuste_incerteza calculado e positivo
        adjustment = next(f for f in t015.fatores if f.nome == "ajuste_incerteza")
        self.assertGreater(adjustment.valor, 0)
        # 3. fatores ausentes nominais e rótulo de incerteza elevada
        for name in ("Material", "Ano de Instalação", "Histórico de Falhas"):
            self.assertIn(name, t015.fatores_ausentes)
        self.assertEqual(t015.incerteza_cadastral, "alta")
        self.assertIn("Incerteza Alta — Dados Insuficientes", t015.recomendacao)
        # 4. justificativa orienta cadastro/inspeção e explicita que ausência ≠ ausência de risco
        self.assertIn("cadastro em campo ou inspeção exploratória", t015.recomendacao)
        self.assertIn("Ausência de histórico não equivale a ausência de risco", t015.recomendacao)
        self.assertEqual(ELEVATED_BADGE, "Incerteza Elevada — Cadastro Incompleto")

    def test_omitir_dado_nunca_reduz_o_indice(self):
        # Mesmo trecho com fatores conhecidos favoráveis versus desconhecidos.
        complete = {"P": asset("PEAD", 2024, 2)}
        unknown = {"P": asset(material=None, year=None, age=None, origin="desconhecido", quality="parcial")}
        low = evaluate(["P"], complete, {"P": [INSPECTION]}, {"P": 20.0}, evaluated_at=AT, dataset_id="d")[0]
        high = evaluate(["P"], unknown, {}, {"P": 20.0}, evaluated_at=AT, dataset_id="d")[0]
        self.assertGreater(high.score_prioridade, low.score_prioridade)
        self.assertEqual(low.incerteza_cadastral, "baixa")

    def test_sem_cadastro_e_indeterminada_e_explicavel(self):
        result = evaluate(["X"], {}, {}, {}, evaluated_at=AT, dataset_id="d")[0]
        self.assertEqual(result.incerteza_cadastral, "indeterminada")
        self.assertEqual(result.fatores_ausentes, list(WEIGHTS))
        self.assertGreaterEqual(result.score_prioridade, CONSERVATIVE)
        self.assertEqual(result.modelo_id, MODEL_ID)
        self.assertEqual(result.horizonte_meses, 12)
        contributions = [f for f in result.fatores if f.nome in WEIGHTS]
        self.assertTrue(all("imputação conservadora" in f.descricao for f in contributions))

    def test_ranking_do_dataset_mock_com_snapshot(self):
        """Dataset mock versionado: mesma estrutura dos registros liberados do snapshot."""
        records = []
        for kind in ("atributos", "eventos", "inspecoes", "intervencoes"):
            for row in json.loads((MOCKS / f"{kind}.json").read_text(encoding="utf-8")):
                records.append({"kind": kind, "trecho_id": row["trecho_id"], "data": row,
                                "sem_vinculo": False, "conflito": False})
        layout = {row["trecho_id"]: {"start_node_id": "A", "end_node_id": "B"}
                  for row in json.loads((MOCKS / "atributos.json").read_text(encoding="utf-8"))}
        snapshot = {"sample": {"simulated_at": AT.isoformat()}, "records": records,
                    "pressure_stats": [{"node_id": "A", "mean_pressure_mca": 40.0}, {"node_id": "B", "mean_pressure_mca": 50.0}]}
        ranking = prioritize(snapshot, layout, "mock")
        self.assertEqual(len(ranking), 117)
        self.assertEqual([r.score_prioridade for r in ranking], sorted((r.score_prioridade for r in ranking), reverse=True))
        incomplete = [r for r in ranking if {"Material", "Ano de Instalação"} <= set(r.fatores_ausentes)]
        self.assertTrue(incomplete)
        self.assertTrue(all(r.categoria not in ("baixa", "insignificante") for r in incomplete))
        # Mock é estimativa: nenhum trecho recebe incerteza “baixa”.
        self.assertNotIn("baixa", {r.incerteza_cadastral for r in ranking})


if __name__ == "__main__":
    unittest.main()
