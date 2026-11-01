"""Verificações T01-09 com dados exclusivamente sintéticos, sem arquivos mock."""

from dataclasses import replace
from datetime import datetime, timedelta, timezone
import math
import unittest

from src.domain import models as m
from src.persistence.data_store import DataStore


def entities():
    now = datetime(2026, 10, 31, tzinfo=timezone.utc)
    provenance = dict(fonte="teste_sintetico", atualizado_em=now)
    point = dict(type="Point", coordinates=[-46.65, -23.55])
    return [
        m.Setor(id="setor", nome="Setor de teste", **provenance),
        m.No(id="no", setor_id="setor", coordenadas=point,
             elevacao_origem="desconhecida", tipo="junção",
             qualidade_cadastro="parcial", **provenance),
        m.Trecho(id="trecho", setor_id="setor", no_montante_id="no",
                 no_jusante_id="outro-no", material_origem="desconhecido",
                 geometria=dict(type="LineString", coordinates=[[-46.65, -23.55], [-46.64, -23.54]]),
                 qualidade_cadastro="parcial", **provenance),
        m.Sensor(id="sensor", tipo="pressao", grandeza_observada="pressão",
                 unidade="mca", coordenadas=point, status_comunicacao="ativo",
                 fonte="teste_sintetico", virtual=False, localizacao_no_id="no"),
        m.Leitura(id="leitura", sensor_id="sensor", timestamp=now,
                  valor=12.5, unidade="mca", origem="medida",
                  disponibilidade="disponivel", validade="valida",
                  atualidade="desatualizada", atualidade_regra="regra_teste",
                  fonte="teste_sintetico"),
        m.EventoOperacional(id="evento", setor_id="setor", tipo="outro",
                            descricao="Teste", timestamp_inicio=now,
                            severidade="informativo", **provenance),
        m.Ocorrencia(id="ocorrencia", setor_id="setor", tipo="outro",
                     descricao="Teste", status="aberta", timestamp_deteccao=now,
                     evidencias=[m.Evidencia(tipo="leitura", referencia_id="leitura",
                                             descricao="Teste", timestamp=now)], **provenance),
        m.Inspecao(id="inspecao", trecho_id="trecho", data_inspecao=now,
                   tipo_inspecao="visual", resultado="inconclusivo",
                   descricao="Teste", responsavel="Teste", **provenance),
        m.Intervencao(id="intervencao", trecho_id="trecho", tipo="reparo_pontual",
                      descricao="Teste", data_inicio=now, status="planejada",
                      responsavel="Teste", **provenance),
        m.Cenario(id="cenario", nome="Teste", descricao="Teste", tipo="referencia",
                  setor_id="setor", timestamp_referencia=now, status="rascunho",
                  criado_em=now, atualizado_em=now),
        m.ResultadoSimulacao(id="resultado", cenario_id="cenario",
                            timestamp_simulacao=now, motor_simulacao="teste_sintetico",
                            convergiu=False, resultados_nos=[], resultados_trechos=[],
                            fonte="teste_sintetico"),
        m.RecomendacaoSensor(id="recomendacao", tipo_recomendacao="instalacao",
                            grandeza="pressão", justificativa="Teste",
                            cenarios_avaliados=["cenario"], prioridade="alta",
                            criado_em=now, localizacao_sugerida_no_id="no"),
        m.AvaliacaoPrioridade(id="avaliacao", trecho_id="trecho", score_prioridade=0.9,
                             fatores=[], categoria="alta", recomendacao="Teste",
                             data_avaliacao=now, validade_ate=now + timedelta(days=1),
                             fonte="teste_sintetico", modelo_id="teste", dataset_id="teste",
                             horizonte_meses=12, propensao_falha_12m=0.8,
                             fatores_ausentes=["material"], incerteza_cadastral="alta"),
    ]


class DataStoreTests(unittest.TestCase):
    def test_armazena_e_recupera_as_13_entidades_por_id(self):
        store = DataStore()
        records = entities()
        self.assertEqual(len(records), 13)
        for entity in records:
            store.add(entity)
        for entity in records:
            with self.subTest(tipo=type(entity).__name__):
                recovered = store.get(type(entity), entity.id)
                self.assertEqual(recovered, entity)
                self.assertIsNot(recovered, entity)
                self.assertEqual(store.list_entities(type(entity)), [entity])

    def test_ausencia_e_isolamento_entre_instancias(self):
        first, second = DataStore(), DataStore()
        first.add(entities()[0])
        self.assertIsNone(first.get(m.Setor, "ausente"))
        self.assertIsNone(first.get(m.Sensor, "setor"))
        self.assertIsNone(second.get(m.Setor, "setor"))
        self.assertEqual(second.list_entities(m.Setor), [])

    def test_duplicata_nao_sobrescreve_mesmo_entre_tipos(self):
        store = DataStore()
        setor, no = entities()[:2]
        store.add(setor)
        for duplicate in (setor, replace(setor, nome="Outro"), replace(no, id=setor.id)):
            with self.subTest(tipo=type(duplicate).__name__, nome=getattr(duplicate, "nome", None)):
                with self.assertRaises(ValueError):
                    store.add(duplicate)
        self.assertEqual(store.get(m.Setor, setor.id), setor)
        self.assertEqual(store.list_entities(m.No), [])

    def test_copias_profundas_na_entrada_e_nas_consultas(self):
        store = DataStore()
        no = entities()[1]
        store.add(no)
        no.id = "alterado"
        no.coordenadas["coordinates"][0] = 0
        recovered = store.get(m.No, "no")
        self.assertEqual(recovered.coordenadas["coordinates"][0], -46.65)
        recovered.coordenadas["coordinates"][0] = 1
        listed = store.list_entities(m.No)
        listed[0].coordenadas["coordinates"][0] = 2
        listed.clear()
        self.assertEqual(store.get(m.No, "no").coordenadas["coordinates"][0], -46.65)
        self.assertIsNone(store.get(m.No, "alterado"))

    def test_cenario_nao_modifica_cadastro(self):
        store = DataStore()
        trecho = entities()[2]
        base = entities()[9]
        store.add(trecho)
        store.add(base)
        scenario = replace(base, id="hipotese", tipo="hipotese_vazamento",
                           cenario_base_id=base.id, alteracoes=[m.Alteracao(
                               componente_tipo="trecho", componente_id=trecho.id,
                               campo="material", valor_original=None,
                               valor_novo="PVC", justificativa="Hipótese sintética")])
        store.add(scenario)
        store.get(m.Cenario, scenario.id).alteracoes[0].valor_novo = "PEAD"
        self.assertEqual(store.get(m.Trecho, trecho.id), trecho)
        self.assertIsNone(store.get(m.Trecho, trecho.id).material)
        self.assertEqual(store.get(m.Cenario, scenario.id).alteracoes[0].valor_novo, "PVC")

    def test_preserva_nan_e_dimensoes_de_qualidade(self):
        store = DataStore()
        leitura = replace(entities()[4], valor=float("nan"), disponibilidade="indisponivel")
        store.add(leitura)
        recovered = store.get(m.Leitura, leitura.id)
        self.assertTrue(math.isnan(recovered.valor))
        for field in ("timestamp", "fonte", "origem", "disponibilidade", "validade",
                      "atualidade", "atualidade_regra", "unidade", "qualidade_notas"):
            self.assertEqual(getattr(recovered, field), getattr(leitura, field))

    def test_rejeita_tipos_nao_suportados_e_modelo_mutado_invalido(self):
        store = DataStore()
        for entity in ({"id": "x"}, object(), m.FatorPrioridade(nome="x", valor=None, descricao="x")):
            with self.assertRaises(TypeError):
                store.add(entity)
        with self.assertRaises(TypeError):
            store.get(dict, "x")
        with self.assertRaises(TypeError):
            store.list_entities(dict)
        with self.assertRaises(TypeError):
            store.get(m.Setor, None)
        setor = entities()[0]
        setor.atualizado_em = datetime(2026, 10, 31)  # timezone removido
        with self.assertRaises(ValueError):
            store.add(setor)
        self.assertEqual(store.list_entities(m.Setor), [])


if __name__ == "__main__":
    unittest.main()
