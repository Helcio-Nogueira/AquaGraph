"""DF-06 / DF-07 (cap. 4 §4.6.5; DEC-054): a Tela 2 do perfil `demo` desenha os dois modos sem exceção (AppTest)."""

import unittest

from apoio import CasoUI, contexto_demo
from src.ui.components import textos


PAGINA_TELA_2 = "pages/tela2_simulacao.py"


class Tela2DemoUITests(CasoUI):
    def test_tela2_demo_renderiza_cenarios_e_sensores_sem_excecao(self):
        at = self.app(contexto_demo(cursor=47))
        at.run()
        at.switch_page(PAGINA_TELA_2).run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        self.assertEqual([cabecalho.value for cabecalho in at.header], [textos.TELA_2])
        self.assertEqual(len(at.get("vega_lite_chart")), 1)            # ΔP: referência × C-ALT-01
        modo = next(controle for controle in at.button_group if controle.key == "ag_t2_modo")
        modo.set_value("sensores").run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        self.assertIn("1 de 1 par ainda não discriminado", [markdown.value for markdown in at.markdown])


if __name__ == "__main__":
    unittest.main()
