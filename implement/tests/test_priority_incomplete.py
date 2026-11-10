"""F07 T07-07 / CA-009: cadastro incompleto não reduz a prioridade preventiva.

Fixtures sintéticos explícitos (T-015 do critério canônico) e o dataset mock
complementar versionado; sem banco. Heurística transparente, não modelo treinado.
"""
from copy import deepcopy
from datetime import datetime, timezone
from itertools import product
import json
from pathlib import Path
import unittest

from src.domain.models import AvaliacaoPrioridade
from src.services.priority_service import (CONSERVATIVE, ELEVATED_BADGE, MODEL_ID, WEIGHTS, evaluate,
                                           prioritize)

ROOT = Path(__file__).resolve().parents[1]
MOCKS = ROOT.parent / "mocks/net3-complementar/v1"
AT = datetime(2026, 11, 1, 5, tzinfo=timezone.utc)


def asset(material="PVC", year=2015, age=11, origin="cadastro", quality="completo"):
    return {"material": material, "material_origem": origin, "ano_instalacao": year, "idade_anos": age,
            "qualidade_cadastro": quality}


def event(kind):
    return {"kind": "eventos", "data": {"tipo": kind}}


INSPECTION = {"kind": "inspecoes", "data": {"resultado": "inconclusivo"}}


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
        low = evaluate(["P"], complete, {"P": [event("rompimento")]}, {"P": 20.0}, evaluated_at=AT, dataset_id="d")[0]
        high = evaluate(["P"], unknown, {}, {"P": 20.0}, evaluated_at=AT, dataset_id="d")[0]
        self.assertGreater(high.score_prioridade, low.score_prioridade)
        self.assertEqual(low.incerteza_cadastral, "baixa")

    def test_ocultar_material_desfavoravel_nao_rebaixa_prioridade(self):
        assets = {ident: asset("PEAD", 1966, 60) for ident in ("P", "A", "B", "C", "D")}
        assets["P"]["material"] = "ferro fundido"
        history = {ident: [event("rompimento")] for ident in assets}
        pressure = dict.fromkeys(assets, 50.0)
        before = {r.trecho_id: r for r in evaluate(list(assets), assets, history, pressure, evaluated_at=AT, dataset_id="d")}["P"]
        incomplete = deepcopy(assets)
        incomplete["P"].update(material=None, material_origem="desconhecido", qualidade_cadastro="parcial")
        after = {r.trecho_id: r for r in evaluate(list(assets), incomplete, history, pressure, evaluated_at=AT, dataset_id="d")}["P"]
        self.assertEqual((before.score_prioridade, before.categoria), (0.6, "alta"))
        self.assertGreaterEqual(after.score_prioridade, before.score_prioridade)
        self.assertIn(after.categoria, ("alta", "critica"))

    def test_omissoes_combinadas_preservam_indice_em_distribuicoes_distintas(self):
        # Matriz adversarial: valores favoráveis/desfavoráveis e todas as 15
        # combinações não vazias de omissão dos quatro fatores do MESMO ativo.
        categories = {name: i for i, name in enumerate(("insignificante", "baixa", "media", "alta", "critica"))}
        for material, age, failures in product(("PEAD", "PVC", "ferro ductil", "ferro fundido"), (0, 60, 120), (1, 2)):
            assets = {"P": asset(material, 2026 - age, age), "A": asset("PEAD", 2026, 0),
                      "B": asset("ferro fundido", 1906, 120)}
            history = {"P": [event("rompimento")] * failures, "A": [event("rompimento")], "B": [event("rompimento")] * 2}
            pressure = {"P": 50.0, "A": 10.0, "B": 90.0}
            before = next(r for r in evaluate(list(assets), assets, history, pressure, evaluated_at=AT, dataset_id="d") if r.trecho_id == "P")
            for omit in product((False, True), repeat=4):
                if not any(omit):
                    continue
                with self.subTest(material=material, age=age, failures=failures, omit=omit):
                    missing_assets, missing_history, missing_pressure = deepcopy(assets), deepcopy(history), dict(pressure)
                    if omit[0]:
                        missing_assets["P"].update(material=None, material_origem="desconhecido")
                    if omit[1]:
                        missing_assets["P"].update(ano_instalacao=None, idade_anos=None)
                    if omit[2]:
                        missing_history["P"] = []
                    if omit[3]:
                        missing_pressure["P"] = None
                    after = next(r for r in evaluate(list(assets), missing_assets, missing_history, missing_pressure,
                                 evaluated_at=AT, dataset_id="d") if r.trecho_id == "P")
                    self.assertGreaterEqual(after.score_prioridade, before.score_prioridade)
                    self.assertGreaterEqual(categories[after.categoria], categories[before.categoria])

    def test_registros_sem_falha_nao_comprovam_zero_falhas(self):
        assets = {"P": asset("ferro fundido", 1966, 60)}
        def assess(records):
            return evaluate(["P"], assets, {"P": records}, {"P": 50.0}, evaluated_at=AT, dataset_id="d")[0]
        unknown = assess([])
        for record in (INSPECTION, {"kind": "intervencoes", "data": {"tipo": "manutencao_preventiva"}},
                       event("manutencao_preventiva")):
            with self.subTest(record=record):
                result = assess([record])
                self.assertEqual(result.score_prioridade, unknown.score_prioridade)
                self.assertIn("Histórico de Falhas", result.fatores_ausentes)
                factor = next(f for f in result.fatores if f.nome == "Histórico de Falhas")
                self.assertIsNone(factor.valor)
        # Uma inspeção inconclusiva também não muda a contagem positiva existente.
        confirmed = assess([event("rompimento")])
        self.assertEqual(assess([event("rompimento"), INSPECTION]).score_prioridade, confirmed.score_prioridade)

    def test_incerteza_usa_qualidade_do_contrato_e_preserva_ausencias(self):
        for quality, expected in (("completo", "baixa"), ("parcial", "media"), ("estimado", "media"), ("desconhecido", "media")):
            with self.subTest(quality=quality):
                result = evaluate(["P"], {"P": asset(quality=quality)}, {"P": [event("rompimento")]},
                                  {"P": 50.0}, evaluated_at=AT, dataset_id="d")[0]
                self.assertEqual(result.incerteza_cadastral, expected)
        missing_pressure = evaluate(["P"], {"P": asset()}, {"P": [event("rompimento")]}, {},
                                    evaluated_at=AT, dataset_id="d")[0]
        self.assertNotEqual(missing_pressure.incerteza_cadastral, "baixa")

    def test_correcao_nao_muda_entradas_e_identifica_nova_versao(self):
        inputs = ({"P": asset()}, {"P": [INSPECTION]}, {"P": 50.0})
        initial = deepcopy(inputs)
        result = evaluate(["P"], *inputs, evaluated_at=AT, dataset_id="d")[0]
        self.assertEqual(inputs, initial)
        self.assertEqual(result.modelo_id, "f07-heuristica-transparente-v2")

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
