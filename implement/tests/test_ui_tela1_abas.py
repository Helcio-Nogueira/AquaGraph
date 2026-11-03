"""Tela 1 — abas do ciclo (cap. 4 §4.6.3 e §4.6.4; DEC-054): demonstração visual no perfil `demo` (AppTest).

As cinco abas desenham sem exceção, com o conteúdo de `src/ui/vitrine/tela1.py` e os alertas do serviço; o banner
"Abrir Investigação" abre a aba de ocorrências.
"""

import unittest

from apoio import CasoUI, contexto_demo
from src.ui.components import textos


CURSOR_REFERENCIA = 47                                   # "Amostra 48 de 169", Dia 2 · 23:00 UTC
CHAVE_ABAS = "ag_aba_ciclo"


class Tela1AbasUITests(CasoUI):
    def test_tela1_cinco_abas_do_ciclo_sem_excecao(self):
        at = self.app(contexto_demo(cursor=CURSOR_REFERENCIA))
        at.run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        self.assertEqual([aba.label for aba in at.tabs], [
            "Detecta · Alertas", "Localiza e investiga · Ocorrências", "Prioriza · Fila preventiva",
            "Aprende · Registros de campo", textos.PENDENCIAS_INTEGRACAO])
        corpo = " ".join(elemento.proto.body for elemento in at.html)
        for trecho in ("OCO-2026-001", textos.SELO_EXPERIMENTAL, textos.SELO_NAO_CALIBRADO, "Não validado",
                       textos.SELO_SINTETICO, textos.LISTA_NAO_ORDENADA):
            self.assertIn(trecho, corpo)
        quadros = " ".join(quadro.value.to_string() for quadro in at.dataframe)
        self.assertIn("PIPE-XYZ", quadros)                                   # quarentena (CA-005)
        self.assertIn("T-149", quadros)                                      # fila preventiva
        self.assertNotIn("%", quadros)                                       # nenhuma porcentagem
        at.button(key="ag-acao-setor-abrir_investigacao").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state[CHAVE_ABAS], "Localiza e investiga · Ocorrências")


if __name__ == "__main__":
    unittest.main()
