"""Contrato aprovado na DEC-014; dados de teste explicitamente sintéticos."""

from datetime import datetime, timedelta, timezone
import unittest

from src.domain.models import AvaliacaoPrioridade


class IncertezaCadastralTests(unittest.TestCase):
    def dados(self):
        instante = datetime(2026, 10, 31, tzinfo=timezone.utc)
        return dict(
            id="teste-avaliacao", trecho_id="teste-trecho", score_prioridade=0.9,
            fatores=[], categoria="alta", recomendacao="Investigar cadastro",
            data_avaliacao=instante, validade_ate=instante + timedelta(days=1),
            fonte="teste_sintetico", modelo_id="teste-modelo", dataset_id="teste-dataset",
            horizonte_meses=12, propensao_falha_12m=0.8,
            fatores_ausentes=["material"],
        )

    def test_valores_validos_preservam_prioridade(self):
        for valor in ("baixa", "media", "alta", "indeterminada"):
            with self.subTest(valor=valor):
                avaliacao = AvaliacaoPrioridade(**self.dados(), incerteza_cadastral=valor)
                self.assertEqual(avaliacao.incerteza_cadastral, valor)
                self.assertEqual(avaliacao.score_prioridade, 0.9)
                self.assertEqual(avaliacao.categoria, "alta")
                self.assertEqual(avaliacao.propensao_falha_12m, 0.8)

    def test_valores_invalidos_rejeitados_sem_coercao(self):
        for valor in ("", " ", "desconhecida", "Alta", "média", " alta ", None, 0, True, []):
            with self.subTest(valor=valor):
                with self.assertRaises((ValueError, TypeError)):
                    AvaliacaoPrioridade(**self.dados(), incerteza_cadastral=valor)

    def test_campo_obrigatorio_sem_default(self):
        with self.assertRaises(TypeError):
            AvaliacaoPrioridade(**self.dados())


if __name__ == "__main__":
    unittest.main()
