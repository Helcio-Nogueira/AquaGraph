"""Verifica o ambiente Python do AquaGraph (DEC-025, item 3; DEC-027; T00-11).

Confere: Python 3.12; pins exatos de requirements.txt (e, com --lock, de requirements-lock.txt)
contra `importlib.metadata.version`; `import wntr` (pega a falta do six, que o `pip check` não
detecta) e `import streamlit`, mais psycopg, sqlalchemy, alembic, apscheduler e sklearn quando
estiverem fixados; ausência de pacotes `src`/`tests` concorrentes no site-packages (R6).
Imprime um JSON e sai com código 1 se houver divergência.

PostgreSQL acessível e migrações em head ainda não são verificados: entram com o M1 (TOP-04/TOP-05).

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\verificar_ambiente.py [--lock]
"""

import argparse
import importlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import sys
import sysconfig


IMPLEMENT = Path(__file__).resolve().parents[1]
REQUIREMENTS = IMPLEMENT / "requirements.txt"
LOCK = IMPLEMENT / "requirements-lock.txt"
PYTHON_EXIGIDO = (3, 12)
PIN = re.compile(r"^(?P<nome>[A-Za-z0-9][A-Za-z0-9._-]*)(?:\[[^\]]+\])?==(?P<versao>[^\s;#]+)\s*(?:#.*)?$")
IMPORTS_SEMPRE = ("wntr", "streamlit")
# pacote fixado (nome normalizado) -> módulo importado quando o pin existir (DEC-025, item 3)
IMPORTS_QUANDO_FIXADO = {
    "psycopg": "psycopg",
    "sqlalchemy": "sqlalchemy",
    "alembic": "alembic",
    "apscheduler": "apscheduler",
    "scikit-learn": "sklearn",
}
NAO_VERIFICADO = (
    "PostgreSQL acessível — a partir do M1 (TOP-04)",
    "migrações em head — a partir do M1 (TOP-05)",
)


def normalizar(nome):
    """Nome de distribuição normalizado (PEP 503)."""
    return re.sub(r"[-_.]+", "-", nome).lower()


def ler_pins(caminho):
    """Lê `nome==versão` de um arquivo de requisitos; rejeita linha que não seja pin exato."""
    pins = {}
    texto = Path(caminho).read_text(encoding="utf-8")
    for numero, linha in enumerate(texto.splitlines(), start=1):
        linha = linha.strip()
        if not linha or linha.startswith("#"):
            continue
        casamento = PIN.match(linha)
        if not casamento:
            raise ValueError(f"{caminho}:{numero}: linha sem pin exato: {linha!r}")
        nome = normalizar(casamento["nome"])
        if nome in pins:
            raise ValueError(f"{caminho}:{numero}: pacote repetido: {nome}")
        pins[nome] = casamento["versao"]
    return pins


def _versao_instalada(nome):
    try:
        return importlib.metadata.version(nome)
    except importlib.metadata.PackageNotFoundError:
        return None


def _conferir_pins(pins, origem):
    resultado = []
    for nome, esperada in pins.items():
        instalada = _versao_instalada(nome)
        resultado.append({"pacote": nome, "origem": origem, "esperada": esperada,
                          "instalada": instalada, "ok": instalada == esperada})
    return resultado


def _importar(modulo):
    try:
        importado = importlib.import_module(modulo)
    except Exception as erro:  # qualquer falha de import é divergência, com o motivo no JSON
        return {"modulo": modulo, "ok": False, "erro": f"{type(erro).__name__}: {erro}"}
    return {"modulo": modulo, "ok": True, "versao": getattr(importado, "__version__", None)}


def _concorrentes_no_site_packages():
    diretorios = {Path(sysconfig.get_paths()[chave]) for chave in ("purelib", "platlib")}
    encontrados = []
    for diretorio in sorted(diretorios):
        for nome in ("src", "tests", "src.py", "tests.py"):
            if (diretorio / nome).exists():
                encontrados.append(str(diretorio / nome))
    return encontrados


def verificar(requirements=REQUIREMENTS, lock=None, importar=True, versao_python=None):
    """Executa as verificações e devolve o relatório (dict serializável em JSON)."""
    versao_python = tuple(versao_python or sys.version_info[:3])
    divergencias = []
    python_ok = versao_python[:2] == PYTHON_EXIGIDO
    if not python_ok:
        divergencias.append(f"Python {'.'.join(map(str, versao_python))}; exigido 3.12.x (DEC-025)")

    pins = ler_pins(requirements)
    conferidos = _conferir_pins(pins, "requirements")
    if lock is not None:
        pins_lock = ler_pins(lock)
        conferidos += _conferir_pins(pins_lock, "lock")
        for nome, versao in pins.items():
            if pins_lock.get(nome) != versao:
                divergencias.append(f"{nome}: requirements {versao} × lock {pins_lock.get(nome)}")
    for item in conferidos:
        if not item["ok"]:
            divergencias.append(f"{item['pacote']} ({item['origem']}): esperada {item['esperada']}, "
                                f"instalada {item['instalada']}")

    modulos = list(IMPORTS_SEMPRE) + [modulo for nome, modulo in IMPORTS_QUANDO_FIXADO.items() if nome in pins]
    imports = [_importar(modulo) for modulo in modulos] if importar else []
    for item in imports:
        if not item["ok"]:
            divergencias.append(f"import {item['modulo']}: {item['erro']}")

    concorrentes = _concorrentes_no_site_packages()
    for caminho in concorrentes:
        divergencias.append(f"pacote concorrente no site-packages: {caminho}")

    return {
        "ok": not divergencias,
        "python": {"versao": ".".join(map(str, versao_python)), "exigido": "3.12", "ok": python_ok,
                   "executavel": sys.executable},
        "plataforma": platform.platform(),
        "requirements": str(Path(requirements)),
        "lock": str(Path(lock)) if lock is not None else None,
        "pins": conferidos,
        "imports": imports if importar else "não executado (importar=False)",
        "site_packages_concorrentes": concorrentes,
        "divergencias": divergencias,
        "nao_verificado": list(NAO_VERIFICADO),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--requirements", type=Path, default=REQUIREMENTS)
    parser.add_argument("--lock", action="store_true",
                        help="também confere todos os pins de requirements-lock.txt")
    parser.add_argument("--arquivo-lock", type=Path, default=LOCK)
    args = parser.parse_args(argv)
    try:
        relatorio = verificar(args.requirements, args.arquivo_lock if args.lock else None)
    except (OSError, ValueError) as erro:
        relatorio = {"ok": False, "divergencias": [f"{type(erro).__name__}: {erro}"]}
    sys.stdout.reconfigure(encoding="utf-8")  # JSON em UTF-8 também no console cp1252 do Windows
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0 if relatorio["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
