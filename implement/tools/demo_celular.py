"""Demonstração mobile da equipe de campo: sobe o servidor do celular na rede local até Ctrl+C.

O celular precisa estar no mesmo Wi-Fi do computador. Na primeira vez, o Windows pode perguntar se o
Python pode receber conexões: permitir em "Redes privadas". A seção 3 (Envio de equipes) mostra o endereço
e o QR code. Dados sintéticos Net3; não é sistema de despacho real.
"""
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.mobile.server import DEFAULT_PORT, lan_address, make_server
from src.services import field_dispatch


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--porta", type=int, default=DEFAULT_PORT, dest="port")
    parser.add_argument("--host", default="0.0.0.0", help="0.0.0.0 = rede local; 127.0.0.1 = só este computador")
    parser.add_argument("--limpar", action="store_true", dest="reset", help="apaga os chamados da demonstração antes")
    args = parser.parse_args()
    if args.reset:
        field_dispatch.reset()
    server = make_server(args.host, args.port)
    where = lan_address() if args.host == "0.0.0.0" else args.host
    print(f"Celular da equipe: http://{where}:{args.port}/  (mesmo Wi-Fi do computador)", flush=True)
    print(f"Chamados em {field_dispatch.store_path()}", flush=True)
    print("Ctrl+C encerra.", flush=True)
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
