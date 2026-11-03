"""T00-11 (RNF-001; DEC-025, item 3; DEC-027): pins, lock e verificação do ambiente."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REQUIREMENTS = ROOT / "requirements.txt"
LOCK = ROOT / "requirements-lock.txt"
BOMS = (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")
DIRETAS_DO_M0 = {
    "wntr": "1.5.0", "numpy": "2.5.4", "pandas": "3.1.0", "scipy": "1.18.1", "networkx": "3.7",
    "matplotlib": "3.11.2", "six": "1.17.0", "python-dateutil": "4.0.0", "streamlit": "1.66.1",
}
# Diretas acrescentadas depois do M0, cada uma no commit que a instala e testa (DEC-027).
DIRETAS_POSTERIORES = {
    "psycopg": "3.3.6", "sqlalchemy": "2.1.6",              # M1, TOP-04
    "alembic": "1.20.1",                                    # M1, TOP-05
    "apscheduler": "3.11.3",                                # M2, TOP-06.c
    "websockets": "17.4",                                   # M2, TUI-08
}
FORA_DO_LOCK = ("pytest", "pluggy", "iniconfig")


def carregar_ferramenta(nome):
    """Carrega implement/tools/<nome>.py pelo caminho, sem depender de um pacote `tools`."""
    especificacao = importlib.util.spec_from_file_location(f"aquagraph_{nome}", ROOT / "tools" / f"{nome}.py")
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


verificar_ambiente = carregar_ferramenta("verificar_ambiente")
gerar_lock = carregar_ferramenta("gerar_lock")


class ArquivosDeRequisitosTests(unittest.TestCase):
    def test_requirements_e_lock_bytes_sem_bom_nul_nem_cr_aceitos(self):
        for caminho in (REQUIREMENTS, LOCK):
            with self.subTest(arquivo=caminho.name):
                conteudo = caminho.read_bytes()
                self.assertTrue(conteudo, "arquivo vazio")
                for bom in BOMS:
                    self.assertFalse(conteudo.startswith(bom), f"BOM {bom!r} em {caminho.name}")
                self.assertNotIn(b"\x00", conteudo, f"byte NUL em {caminho.name} (UTF-16?)")
                self.assertNotIn(b"\r", conteudo, f"CR em {caminho.name}: o .gitattributes exige LF")
                conteudo.decode("utf-8")

    def test_requirements_diretas_do_primeiro_commit_de_ambiente_fixadas(self):
        pins = verificar_ambiente.ler_pins(REQUIREMENTS)
        self.assertEqual(pins, DIRETAS_DO_M0 | DIRETAS_POSTERIORES)
        for pacote in FORA_DO_LOCK:
            self.assertNotIn(pacote, pins)

    def test_lock_contem_as_diretas_com_a_mesma_versao_e_sem_pytest(self):
        diretas = verificar_ambiente.ler_pins(REQUIREMENTS)
        travados = verificar_ambiente.ler_pins(LOCK)
        for pacote, versao in diretas.items():
            self.assertEqual(travados.get(pacote), versao, pacote)
        for pacote in FORA_DO_LOCK:
            self.assertNotIn(pacote, travados)

    def test_ler_pins_linha_sem_pin_exato_rejeitada(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-pins-") as pasta:
            caminho = Path(pasta) / "requirements.txt"
            caminho.write_bytes(b"# comentario\npsycopg[binary]==3.3.6\nPython_DateUtil==4.0.0\n")
            self.assertEqual(verificar_ambiente.ler_pins(caminho),
                             {"psycopg": "3.3.6", "python-dateutil": "4.0.0"})
            caminho.write_bytes(b"wntr>=1.5.0\n")
            with self.assertRaises(ValueError):
                verificar_ambiente.ler_pins(caminho)


class VerificarAmbienteTests(unittest.TestCase):
    def test_verificar_versao_divergente_ou_ausente_reprovado(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-pins-") as pasta:
            caminho = Path(pasta) / "requirements.txt"
            caminho.write_bytes(b"six==0.0.1\npacote-inexistente-aquagraph==1.0\n")
            relatorio = verificar_ambiente.verificar(caminho, importar=False)
        self.assertFalse(relatorio["ok"])
        por_pacote = {item["pacote"]: item for item in relatorio["pins"]}
        self.assertEqual(por_pacote["six"]["instalada"], "1.17.0")
        self.assertFalse(por_pacote["six"]["ok"])
        self.assertIsNone(por_pacote["pacote-inexistente-aquagraph"]["instalada"])
        self.assertEqual(len(relatorio["divergencias"]), 2)

    def test_verificar_python_fora_da_312_reprovado(self):
        relatorio = verificar_ambiente.verificar(REQUIREMENTS, importar=False, versao_python=(3, 13, 0))
        self.assertFalse(relatorio["ok"])
        self.assertFalse(relatorio["python"]["ok"])

    def test_cli_ambiente_de_trabalho_com_lock_aprovado(self):
        processo = subprocess.run(
            [sys.executable, "-B", str(ROOT / "tools" / "verificar_ambiente.py"), "--lock"],
            capture_output=True, timeout=300)
        relatorio = json.loads(processo.stdout.decode("utf-8"))
        self.assertEqual(processo.returncode, 0, relatorio["divergencias"])
        self.assertTrue(relatorio["ok"])
        self.assertTrue(relatorio["python"]["versao"].startswith("3.12."))
        importados = {item["modulo"]: item for item in relatorio["imports"]}
        self.assertTrue(importados["wntr"]["ok"])
        self.assertTrue(importados["streamlit"]["ok"])
        self.assertEqual(relatorio["site_packages_concorrentes"], [])


class GerarLockTests(unittest.TestCase):
    def test_formatar_lock_utf8_lf_ordenado_aceito_e_sem_pin_rejeitado(self):
        conteudo = gerar_lock.formatar_lock(
            ["six==1.17.0\r", "jsonschema-specifications==2025.9.1", "Jinja2==3.1.6", "jsonschema==4.26.0", ""],
            "3.12.0", "win32")
        self.assertFalse(conteudo.startswith(b"\xef\xbb\xbf"))
        self.assertNotIn(b"\r", conteudo)
        self.assertTrue(conteudo.endswith(b"\n"))
        pins = [linha for linha in conteudo.decode("utf-8").splitlines() if not linha.startswith("#")]
        self.assertEqual(pins, ["Jinja2==3.1.6", "jsonschema==4.26.0",
                                "jsonschema-specifications==2025.9.1", "six==1.17.0"])
        with self.assertRaises(ValueError):
            gerar_lock.formatar_lock(["wntr @ file:///c:/wntr"], "3.12.0", "win32")


if __name__ == "__main__":
    unittest.main()
