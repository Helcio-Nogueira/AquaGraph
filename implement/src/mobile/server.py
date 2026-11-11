"""Servidor do celular da equipe de campo (demonstração): página mobile e API JSON dos chamados.

Só biblioteca padrão (`http.server`), sem dependência nova. Lê e grava o mesmo arquivo de
`src/services/field_dispatch.py` que a seção 3 usa. Rotas:
  GET  /                       página do celular (`campo.html`)
  GET  /api/estado             {"versao", "chamados", "agora"}; `?rede=1` inclui o traçado esquemático
  POST /api/chamados/<id>/etapa {"status": "recebido"|"a_caminho"|"no_local"|"concluido"}
  GET  /saude                  {"ok": true}
Dados sintéticos da rede Net3; não é sistema de despacho real.
"""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import socket
from urllib.parse import parse_qs, urlparse

from src.services import field_dispatch

PAGE = Path(__file__).with_name("campo.html")
DEFAULT_PORT = 8765
MAX_BODY = 2048
STEP_ROUTE = re.compile(r"^/api/chamados/(CH-\d{4,})/etapa$")


def lan_address() -> str:
    """IPv4 desta máquina na rede local (rota padrão; nenhum pacote é enviado)."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        probe.connect(("10.255.255.255", 1))
        return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        probe.close()


class Handler(BaseHTTPRequestHandler):
    server_version = "AquaGraphCampo/1"
    timeout = 5  # cliente lento na rede local não prende a thread

    def log_message(self, format, *args):  # noqa: A002 — só erros no console
        if len(args) > 1 and str(args[1])[:1] in ("4", "5"):
            super().log_message(format, *args)

    def _send(self, status: int, body: bytes, kind: str):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, payload: dict):
        self._send(status, json.dumps(payload, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        if url.path in ("/", "/campo"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif url.path == "/api/estado":
            try:
                data = field_dispatch.state()
            except OSError:
                self._json(503, {"erro": "Arquivo de chamados ocupado"})
                return
            payload = {"versao": data["versao"], "chamados": data["chamados"],
                       "agora": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            if parse_qs(url.query).get("rede") == ["1"]:
                payload["rede"] = data.get("rede")
            self._json(200, payload)
        elif url.path == "/saude":
            self._json(200, {"ok": True})
        else:
            self._json(404, {"erro": "Rota não encontrada"})

    def do_POST(self):  # noqa: N802
        match = STEP_ROUTE.match(urlparse(self.path).path)
        if not match:
            self._json(404, {"erro": "Rota não encontrada"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length < 0 or length > MAX_BODY:
                raise field_dispatch.DispatchError("Pedido grande demais")
            body = json.loads(self.rfile.read(length) or b"{}")
            status = body.get("status") if isinstance(body, dict) else None
            if status == "cancelado":  # só a central cancela
                raise field_dispatch.DispatchError("O celular não cancela chamados")
            call = field_dispatch.advance(match.group(1), str(status or ""))
        except (ValueError, field_dispatch.DispatchError) as error:
            self._json(409 if "não encontrado" not in str(error) else 404, {"erro": str(error)})
            return
        except OSError:  # inclui TimeoutError da trava e PermissionError do Windows
            self._json(503, {"erro": "Arquivo de chamados ocupado; tente de novo"})
            return
        self._json(200, {"chamado": call})


def make_server(host: str = "0.0.0.0", port: int = DEFAULT_PORT) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer((host, port), Handler)
    server.daemon_threads = True
    return server
