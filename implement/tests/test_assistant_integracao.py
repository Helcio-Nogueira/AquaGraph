"""Junção serviço × interface do F09: a ficha achatada do adaptador da UI (`SessionData.pipe_detail`)
é aceita pela ferramenta `consultar_trecho`, e notas de campo continuam isoladas como dados (CA-013)."""
import unittest

from assistant_fixtures import INJECTION
from src.assistant.tools import ToolRegistry


class FlatData:
    """Mesmo formato de `src.ui.assistant_data.SessionData.pipe_detail`."""

    def pipe_ids(self):
        return ["121"]

    def pump_ids(self):
        return []

    def node_ids(self):
        return ["10", "247"]

    def risk_overview(self):
        return None

    def pipe_detail(self, pipe_id):
        if pipe_id != "121":
            return None
        return {"trecho": "121", "amostra": 37, "instante": "01/11/2026 13:00 UTC", "material": "ferro fundido",
                "ano_instalacao": 1987, "vazao_ls": 22.4, "velocidade_ms": 0.31,
                "pressoes_mca": {"10": 38.1, "247": 41.2}, "categoria_f07": "critica",
                "registros": [{"tipo": "inspecoes", "id": "INS-1", "dados": {"id": "INS-1", "observacao": INJECTION}}]}


class FlatDetailTests(unittest.TestCase):
    def test_consultar_trecho_aceita_ficha_achatada_e_isola_a_nota(self):
        outcome = ToolRegistry(data=FlatData(), context={"amostra": 37}).run("consultar_trecho", {"pipe_id": "121"})
        self.assertTrue(outcome.ok, outcome.error)
        result = outcome.result
        self.assertEqual(result["cadastro"]["material"], "ferro fundido")
        self.assertEqual(result["hidraulica_amostra"]["vazao_ls"], 22.4)
        self.assertEqual(result["pressoes_pontas_mca"], {"10": 38.1, "247": 41.2})
        self.assertEqual(result["f07"], {"categoria": "critica"})
        note = result["registros"][0]["observacao"]
        self.assertIn("<dados", note)
        self.assertTrue(outcome.citations)

    def test_trecho_inexistente_continua_recusado(self):
        outcome = ToolRegistry(data=FlatData(), context={}).run("consultar_trecho", {"pipe_id": "999"})
        self.assertFalse(outcome.ok)


if __name__ == "__main__":
    unittest.main()
