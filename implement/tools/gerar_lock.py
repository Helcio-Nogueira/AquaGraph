"""Gera requirements-lock.txt a partir de requirements.txt num venv descartável (DEC-027, T00-11).

Passos: cria um venv limpo fora do repositório (diretório temporário do sistema), instala
`requirements.txt`, captura o `pip freeze` por subprocess e grava o lock em UTF-8 sem BOM, com LF.
Só usa a biblioteca padrão. Nunca gere o lock com o redirecionamento ">" do PowerShell 5.1, que
grava UTF-16LE ou UTF-8 com BOM.

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\gerar_lock.py --saida requirements-lock.txt
"""

import argparse
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import venv


IMPLEMENT = Path(__file__).resolve().parents[1]
REPOSITORIO = IMPLEMENT.parent
PIN_FREEZE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*==[^\s;#]+$")
CABECALHO = (
    "# -*- coding: utf-8 -*-",
    "# AquaGraph: lock completo (pip freeze) de um venv limpo instalado só a partir de requirements.txt.",
    "# Gerado por tools/gerar_lock.py (DEC-027): UTF-8 sem BOM, LF. Não edite à mão; regenere.",
)


def formatar_lock(linhas_freeze, versao_python, plataforma):
    """Monta o conteúdo do lock em bytes UTF-8 sem BOM e com LF; rejeita linha sem pin exato."""
    pins = []
    for linha in linhas_freeze:
        linha = linha.strip()
        if not linha:
            continue
        if not PIN_FREEZE.match(linha):
            raise ValueError(f"linha do pip freeze sem pin exato: {linha!r}")
        pins.append(linha)
    if not pins:
        raise ValueError("pip freeze vazio")
    pins.sort(key=lambda pin: re.sub(r"[-_.]+", "-", pin.split("==")[0]).lower())  # nome PEP 503
    cabecalho = CABECALHO + (f"# Gerado com Python {versao_python} ({plataforma}).",)
    return ("\n".join(cabecalho + tuple(pins)) + "\n").encode("utf-8")


def _python_do_venv(diretorio):
    if sys.platform == "win32":
        return diretorio / "Scripts" / "python.exe"
    return diretorio / "bin" / "python"


def _dentro_do_repositorio(caminho):
    try:
        caminho.resolve().relative_to(REPOSITORIO)
        return True
    except ValueError:
        return False


def gerar_lock(requirements, saida, manter_venv=False):
    """Cria o venv descartável, instala `requirements`, grava o lock em `saida` e devolve o venv usado."""
    if sys.version_info[:2] != (3, 12):
        raise SystemExit(f"Python 3.12 exigido (DEC-025); encontrado {platform.python_version()}")
    requirements = Path(requirements).resolve()
    saida = Path(saida).resolve()
    if not requirements.is_file():
        raise SystemExit(f"requirements não encontrado: {requirements}")
    descartavel = Path(tempfile.mkdtemp(prefix="aquagraph-lock-"))
    if _dentro_do_repositorio(descartavel):
        shutil.rmtree(descartavel, ignore_errors=True)
        raise SystemExit(f"o venv descartável não pode ficar dentro do repositório: {descartavel}")
    try:
        venv.create(descartavel, with_pip=True, clear=True)
        python = _python_do_venv(descartavel)
        pip = [str(python), "-m", "pip", "--disable-pip-version-check", "--no-input"]
        subprocess.run(pip + ["install", "-r", str(requirements)], check=True)
        subprocess.run(pip + ["check"], check=True)
        congelado = subprocess.run(pip + ["freeze"], check=True, capture_output=True,
                                   text=True, encoding="utf-8")
        versao = subprocess.run([str(python), "-c", "import platform; print(platform.python_version())"],
                                check=True, capture_output=True, text=True, encoding="utf-8").stdout.strip()
        conteudo = formatar_lock(congelado.stdout.splitlines(), versao, sys.platform)
        saida.write_bytes(conteudo)
    finally:
        if not manter_venv:
            shutil.rmtree(descartavel, ignore_errors=True)
    return descartavel


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--saida", type=Path, required=True, help="arquivo do lock (ex.: requirements-lock.txt)")
    parser.add_argument("--requirements", type=Path, default=IMPLEMENT / "requirements.txt")
    parser.add_argument("--manter-venv", action="store_true", help="não apagar o venv descartável (diagnóstico)")
    args = parser.parse_args()
    usado = gerar_lock(args.requirements, args.saida, manter_venv=args.manter_venv)
    estado = "mantido" if args.manter_venv else "apagado"
    print(f"lock gravado em {args.saida.resolve()} (venv descartável {usado}, {estado})")
