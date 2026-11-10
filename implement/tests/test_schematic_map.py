"""Traçado de desenho e hit-points visuais; não é cálculo hidráulico."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import json

from src.adapters.net3_inventory import pipe_layout, pipe_inventory
from src.ui import theme
from src.ui.schematic_map import legend_items, map_figure

ROOT = Path(__file__).resolve().parents[1]
NET = ROOT / "data/reference/net3"


class SchematicMapTests(unittest.TestCase):
    def test_layout_real_somente_pipes_sem_mutar_referencia(self):
        inp = NET / "Net3.inp"
        before = inp.read_bytes()
        layout, digest = pipe_layout(inp, NET / "provenance.json")
        ids, _ = pipe_inventory(inp, NET / "provenance.json")
        self.assertEqual(set(layout), set(ids))
        self.assertEqual(len(layout), 117)
        self.assertEqual(hashlib.sha256(before).hexdigest(), digest)
        self.assertEqual(inp.read_bytes(), before)

    def test_vertices_do_inp_preservados_em_fixture_geometrico(self):
        # INP mínimo sintético, apenas para exercitar [VERTICES]; não simula.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            inp = path / "drawing.inp"
            inp.write_text('[JUNCTIONS]\n1 0 0\n2 0 0\n[RESERVOIRS]\nR 10\n[PIPES]\nP 1 2 100 100 100 0\nQ R 1 100 100 100 0\n[COORDINATES]\n1 0 0\n2 10 10\nR -5 0\n[VERTICES]\nP 0 10\n[OPTIONS]\nUNITS LPS\n[END]\n', encoding="utf-8")
            provenance = path / "provenance.json"
            provenance.write_text(json.dumps({"model":{"sha256":hashlib.sha256(inp.read_bytes()).hexdigest()}}),encoding="utf-8")
            layout, _ = pipe_layout(inp, provenance)
            self.assertEqual(layout["P"]["coordinates"], [[0.0,0.0],[0.0,10.0],[10.0,10.0]])

    def test_polilinha_selecionavel_no_interior_sem_cortar_vertice(self):
        layout = {"P": {"coordinates": [[0,0],[0,10],[10,10]]}, "Q":{"coordinates":[[10,10],[15,10]]}}
        figure = map_figure(layout, "P")
        trace = next(t for t in figure.data if t.name == "P")
        points = list(zip(trace.x,trace.y))
        self.assertIn((0.0,10.0),points)
        self.assertGreater(len(points), 3)
        self.assertTrue(all(x == 0 or y == 10 for x,y in points))
        self.assertEqual(set(trace.customdata), {"P"})
        self.assertEqual([t.name for t in figure.data if t.line.width == 6], ["P"])
        self.assertNotIn("geo", figure.to_plotly_json()["data"][0])

    def test_halo_da_area_de_busca_so_com_camada_f07_e_sem_clique(self):
        layout = {ident: {"coordinates": [[n, 0], [n, 10]]} for n, ident in enumerate(("A", "B", "C", "S"))}
        priority = {ident: ("baixa", False) for ident in layout}
        plain = map_figure(layout, "S", candidates=("A", "S"))
        self.assertFalse([t for t in plain.data if (t.name or "").startswith("Área de busca")])
        self.assertEqual(next(t for t in plain.data if t.name == "A").line.color, theme.CANDIDATE)
        layered = map_figure(layout, "S", candidates=("A", "S"), priority=priority)
        halos = [t for t in layered.data if (t.name or "").startswith("Área de busca")]
        self.assertEqual([t.name for t in halos], ["Área de busca · A"])  # o selecionado fica só dourado
        self.assertEqual((halos[0].line.color, halos[0].line.width, halos[0].hoverinfo), (theme.SEARCH_HALO, 9, "skip"))
        self.assertIsNone(halos[0].customdata)  # não seleciona tubulação no clique
        names = [t.name for t in layered.data]
        self.assertLess(names.index("Área de busca · A"), names.index("A"))  # halo por baixo da cor F07
        self.assertEqual(next(t for t in layered.data if t.name == "A").line.color, theme.F07["baixa"])

    def test_legenda_em_chips_so_do_modo_ativo(self):
        base = legend_items(False, True)
        self.assertIn((theme.CANDIDATE, "Área de busca: trechos candidatos e anel no nó", "line"), base)
        self.assertFalse([item for item in base if item[1].startswith("F07")])
        layered = legend_items(True, True)
        self.assertEqual([item[0] for item in layered if item[1].startswith("F07")], list(theme.F07.values()))
        self.assertIn("F07 crítica", [item[1] for item in layered])
        self.assertIn("halo", [item[2] for item in layered])
        self.assertNotIn("halo", [item[2] for item in legend_items(True, False)])
        self.assertNotIn(theme.PIPE, [item[0] for item in layered])  # azul base não aparece com a camada ligada


if __name__ == "__main__":
    unittest.main()
