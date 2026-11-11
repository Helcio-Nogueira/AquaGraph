"""Demonstração mobile da equipe de campo: chamados (arquivo compartilhado), servidor do celular e faixa da seção 3."""
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from src.mobile.server import make_server
from src.services import field_dispatch
from src.ui import theme

ORDER = {"origem": "agora", "alvo": "10", "prioridade": "alert", "rotulo": "Acionar equipe técnica",
         "titulo": "Verificação na área de busca", "local": "Nó 10 · trechos 121, 329 · 4,33 km de busca",
         "motivo": "Queda de 21,40 mca abaixo da média", "acao": "Verificar a área de busca", "nota": "Heurística.",
         "trechos": ["121", "329"], "no": "10", "amostra": 37, "instante": "2026-11-01T13:00:00+00:00"}
LAYOUT = {"121": {"coordinates": [[0.0, 0.0], [10.0, 0.0]]}, "329": {"coordinates": [[10.0, 0.0], [10.0, 5.0]]}}
NODES = {"10": {"coordinates": [10.0, 0.0], "node_type": "Junction"}, "T1": {"coordinates": [0.0, 5.0], "node_type": "Tank"}}


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / "chamados.json"

    def test_envio_cria_chamado_e_repete_o_mesmo_enquanto_aberto(self):
        call, new = field_dispatch.send(ORDER, field_dispatch.network_frame(LAYOUT, NODES), self.path)
        self.assertTrue(new)
        self.assertEqual((call["id"], call["status"], call["destino"]), ("CH-0001", "enviado", "agora:10"))
        self.assertEqual(call["trechos"], ["121", "329"])
        again, new = field_dispatch.send(ORDER, None, self.path)
        self.assertFalse(new)
        self.assertEqual(again["id"], "CH-0001")
        data = field_dispatch.state(self.path)
        self.assertEqual(len(data["chamados"]), 1)
        self.assertEqual(set(data["rede"]["trechos"]), {"121", "329"})
        self.assertEqual(data["rede"]["nos"]["T1"]["tipo"], "Tank")
        self.assertEqual(field_dispatch.open_by_target(self.path)["agora:10"]["id"], "CH-0001")

    def test_etapas_so_para_frente_e_cancelamento_encerra(self):
        call, _ = field_dispatch.send(ORDER, None, self.path)
        with self.assertRaises(field_dispatch.DispatchError):
            field_dispatch.advance(call["id"], "no_local", self.path)  # pula etapas
        for status in ("recebido", "a_caminho", "no_local", "concluido"):
            call = field_dispatch.advance(call["id"], status, self.path)
        self.assertEqual([item["status"] for item in call["historico"]],
                         ["enviado", "recebido", "a_caminho", "no_local", "concluido"])
        with self.assertRaises(field_dispatch.DispatchError):
            field_dispatch.advance(call["id"], "cancelado", self.path)  # já encerrado
        second, new = field_dispatch.send(ORDER, None, self.path)  # destino encerrado: novo chamado
        self.assertTrue(new)
        self.assertEqual(second["id"], "CH-0002")
        self.assertEqual(field_dispatch.advance("CH-0002", "cancelado", self.path)["status"], "cancelado")
        with self.assertRaises(field_dispatch.DispatchError):
            field_dispatch.advance("CH-0099", "recebido", self.path)

    def test_destino_incompleto_e_arquivo_corrompido(self):
        with self.assertRaises(field_dispatch.DispatchError):
            field_dispatch.send({"origem": "agora"}, None, self.path)
        self.path.write_text("{quebrado", encoding="utf-8")
        self.assertEqual(field_dispatch.calls(self.path), [])

    def test_troca_do_arquivo_recusada_pelo_windows_tenta_de_novo_sem_sobra(self):
        real, calls = os.replace, []

        def flaky(src, dst):
            calls.append(src)
            if len(calls) < 3:
                raise PermissionError(5, "Acesso negado")  # leitor com o arquivo aberto
            real(src, dst)

        with patch.object(field_dispatch.os, "replace", flaky), patch.object(field_dispatch, "IO_PAUSE_S", 0):
            field_dispatch.send(ORDER, None, self.path)
        self.assertEqual(len(calls), 3)
        self.assertEqual(field_dispatch.calls(self.path)[0]["id"], "CH-0001")
        self.assertEqual(list(self.path.parent.glob(".chamados-*.tmp")), [])

        def never(src, dst):
            raise PermissionError(5, "Acesso negado")

        with patch.object(field_dispatch.os, "replace", never), patch.object(field_dispatch, "IO_PAUSE_S", 0):
            with self.assertRaises(PermissionError):
                field_dispatch.advance("CH-0001", "recebido", self.path)
        self.assertEqual(list(self.path.parent.glob(".chamados-*.tmp")), [])
        self.path.write_bytes(bytes([0xFF, 0xFE]) + b" lixo")
        self.assertEqual(field_dispatch.calls(self.path), [])  # bytes inválidos: estado vazio, sem exceção

    def test_quadro_do_mapa_normalizado_com_y_para_baixo(self):
        frame = field_dispatch.network_frame(LAYOUT, NODES)
        points = [p for pts in frame["trechos"].values() for p in pts] + [n["p"] for n in frame["nos"].values()]
        self.assertTrue(all(0 <= value <= frame["view"] for point in points for value in point))
        self.assertLess(frame["nos"]["T1"]["p"][1], frame["nos"]["10"]["p"][1])  # y maior fica mais acima
        self.assertEqual(field_dispatch.network_frame({}, None)["trechos"], {})

    def test_reset_limpa_chamados_e_mantem_traçado(self):
        field_dispatch.send(ORDER, field_dispatch.network_frame(LAYOUT, NODES), self.path)
        field_dispatch.reset(self.path)
        data = field_dispatch.state(self.path)
        self.assertEqual(data["chamados"], [])
        self.assertIsNotNone(data["rede"])
        self.assertEqual(field_dispatch.send(ORDER, None, self.path)[0]["id"], "CH-0002")  # id nunca reaproveitado


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        env = patch.dict(os.environ, {"AQUAGRAPH_FIELD_STORE": str(Path(self.dir.name) / "chamados.json")})
        env.start()
        self.addCleanup(env.stop)
        self.server = make_server("127.0.0.1", 0)
        thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"

    def get(self, path):
        with urlopen(self.base + path, timeout=5) as response:
            return response.status, response.headers.get("Content-Type"), response.read().decode("utf-8")

    def post(self, path, body):
        request = Request(self.base + path, data=json.dumps(body).encode(), method="POST",
                          headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=5) as response:
                return response.status, json.loads(response.read())
        except HTTPError as error:
            return error.code, json.loads(error.read())

    def test_pagina_estado_e_etapas_pelo_celular(self):
        status, kind, page = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", kind)
        self.assertIn("Chamado ativo", page)
        self.assertIn("não é operação real", page)
        status, _, body = self.get("/api/estado")
        self.assertEqual(json.loads(body)["chamados"], [])
        field_dispatch.send(ORDER, field_dispatch.network_frame(LAYOUT, NODES))
        payload = json.loads(self.get("/api/estado")[2])
        self.assertEqual(payload["chamados"][0]["id"], "CH-0001")
        self.assertNotIn("rede", payload)
        self.assertIn("121", json.loads(self.get("/api/estado?rede=1")[2])["rede"]["trechos"])
        self.assertEqual(self.post("/api/chamados/CH-0001/etapa", {"status": "recebido"})[1]["chamado"]["status"],
                         "recebido")
        self.assertEqual(self.post("/api/chamados/CH-0001/etapa", {"status": "concluido"})[0], 409)  # fora de ordem
        self.assertEqual(self.post("/api/chamados/CH-0001/etapa", {"status": "cancelado"})[0], 409)  # só a central
        self.assertEqual(self.post("/api/chamados/CH-0009/etapa", {"status": "recebido"})[0], 404)
        self.assertEqual(self.post("/api/outra", {})[0], 404)
        request = Request(self.base + "/api/chamados/CH-0001/etapa", data=b"{}", method="POST",
                          headers={"Content-Length": "-1"})
        with self.assertRaises(HTTPError) as caught:
            urlopen(request, timeout=5)
        self.assertEqual(caught.exception.code, 409)  # tamanho negativo recusado, sem ler até o fim da conexão
        with patch.object(field_dispatch, "state", side_effect=PermissionError(5, "ocupado")):
            with self.assertRaises(HTTPError) as caught:
                urlopen(self.base + "/api/estado", timeout=5)
        self.assertEqual(caught.exception.code, 503)
        self.assertEqual(json.loads(self.get("/saude")[2]), {"ok": True})


class ChipTests(unittest.TestCase):
    def test_faixa_mostra_etapa_e_escapa_texto(self):
        self.assertIn("Sem equipe enviada", theme.field_chip(None))
        call = {"id": "CH-0003", "status": "a_caminho", "atualizado_em": "2026-11-11T13:42:00+00:00"}
        chip = theme.field_chip(call)
        self.assertIn('class="aq-field go"', chip)
        self.assertIn("Equipe a caminho", chip)
        self.assertIn("<b>CH-0003</b>", chip)
        self.assertIn("&lt;x&gt;", theme.field_chip({**call, "id": "<x>"}))
        self.assertIn("Servidor do celular ligado", theme.field_phone(True, 1, "http://192.168.0.2:8765/"))
        self.assertIn("1 chamado em aberto", theme.field_phone(True, 1, "u"))
        self.assertIn("Servidor do celular desligado", theme.field_phone(False, 2, "u"))
        self.assertIn('[class*="st-key-aq-ordbar-f07-critica-"]', theme.CSS)


if __name__ == "__main__":
    unittest.main()
