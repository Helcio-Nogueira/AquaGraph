"""Traçado de desenho e hit-points visuais; não é cálculo hidráulico."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import json

from src.adapters.net3_inventory import pipe_layout, pipe_inventory
from src.ui.schematic_map import map_figure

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


if __name__ == "__main__":
    unittest.main()
