"""Chamados de campo da demonstração mobile: a central (seção 3) envia, o celular da equipe acompanha.

Arquivo JSON local compartilhado entre o Streamlit e o servidor do celular (`src/mobile/server.py`), com
trava por arquivo e gravação atômica. Estado de demonstração, sem cadastro de equipes e sem integração com
sistema operacional real: um chamado é um destino da seção 3 (ocorrência ou manutenção planejada) mais a
etapa em que a equipe está. Por padrão em `implement/data/runtime/campo/` (ignorado pelo Git);
`AQUAGRAPH_FIELD_STORE` aponta outro arquivo (testes).
"""
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import time

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "data/runtime/campo/chamados.json"
STEPS = ("enviado", "recebido", "a_caminho", "no_local", "concluido")
STEP_LABEL = {"enviado": "Enviado ao celular", "recebido": "Recebido pela equipe", "a_caminho": "Equipe a caminho",
              "no_local": "Equipe no local", "concluido": "Concluído", "cancelado": "Cancelado pela central"}
OPEN = ("enviado", "recebido", "a_caminho", "no_local")
LOCK_TIMEOUT_S = 5.0
VIEW = 1000  # lado do quadro do mapa enviado ao celular (coordenadas normalizadas)
IO_RETRIES, IO_PAUSE_S = 15, 0.03  # Windows: arquivo aberto por um leitor recusa a troca por um instante


class DispatchError(ValueError):
    """Pedido inválido (chamado inexistente, etapa fora de ordem ou destino incompleto)."""


def store_path() -> Path:
    return Path(os.environ.get("AQUAGRAPH_FIELD_STORE") or DEFAULT_PATH)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _empty() -> dict:
    return {"versao": 0, "sequencia": 0, "chamados": [], "rede": None}


@contextmanager
def _locked(path: Path):
    """Trava simples entre processos: cria `<arquivo>.lock` em modo exclusivo (descarta trava esquecida)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock = path.with_suffix(path.suffix + ".lock")
    deadline = time.monotonic() + LOCK_TIMEOUT_S
    while True:
        try:
            handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                if time.time() - lock.stat().st_mtime > LOCK_TIMEOUT_S:
                    lock.unlink(missing_ok=True)
                    continue
            except FileNotFoundError:
                continue
            if time.monotonic() > deadline:
                raise TimeoutError("Arquivo de chamados ocupado")
            time.sleep(0.02)
    try:
        yield
    finally:
        os.close(handle)
        lock.unlink(missing_ok=True)


def _read(path: Path) -> dict:
    for attempt in range(IO_RETRIES):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            break
        except (FileNotFoundError, json.JSONDecodeError, UnicodeDecodeError):
            return _empty()
        except PermissionError:  # troca atômica em andamento (Windows)
            if attempt == IO_RETRIES - 1:
                raise
            time.sleep(IO_PAUSE_S)
    return data if isinstance(data, dict) and isinstance(data.get("chamados"), list) else _empty()


def _write(path: Path, data: dict) -> None:
    data["versao"] = int(data.get("versao") or 0) + 1
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".chamados-", suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False)
        for attempt in range(IO_RETRIES):
            try:
                os.replace(temp, path)
                return
            except PermissionError:  # leitor com o arquivo aberto (Windows): espera e tenta de novo
                if attempt == IO_RETRIES - 1:
                    raise
                time.sleep(IO_PAUSE_S)
    finally:
        Path(temp).unlink(missing_ok=True)  # depois da troca não existe mais; em falha não fica sobra


def state(path: Path | None = None) -> dict:
    """Leitura sem trava (a gravação é atômica): {"versao", "chamados", "rede"}."""
    return _read(path or store_path())


def calls(path: Path | None = None) -> list[dict]:
    return state(path)["chamados"]


def target_key(origin: str, target: str) -> str:
    return f"{origin}:{target}"


def open_by_target(path: Path | None = None) -> dict:
    """Chamado em aberto por destino (`origem:alvo`), para o botão da seção 3 mostrar a etapa."""
    return {call["destino"]: call for call in calls(path) if call["status"] in OPEN}


def network_frame(layout: dict, nodes: dict | None = None) -> dict:
    """Traçado esquemático normalizado em um quadro VIEW×VIEW (y para baixo), para o mapa do celular."""
    nodes = {ident: item for ident, item in (nodes or {}).items() if item.get("coordinates")}
    points = [point for item in layout.values() for point in item.get("coordinates") or []]
    points += [item["coordinates"] for item in nodes.values()]
    if not points:
        return {"view": VIEW, "trechos": {}, "nos": {}}
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0
    scale = VIEW * 0.92 / span
    left = (VIEW - (max(xs) - min(xs)) * scale) / 2
    top = (VIEW - (max(ys) - min(ys)) * scale) / 2

    def place(x, y):
        return [round(left + (x - min(xs)) * scale, 1), round(top + (max(ys) - y) * scale, 1)]

    return {"view": VIEW,
            "trechos": {ident: [place(*p[:2]) for p in item.get("coordinates") or []] for ident, item in layout.items()},
            "nos": {ident: {"p": place(*item["coordinates"][:2]), "tipo": item.get("node_type")}
                    for ident, item in nodes.items()}}


def send(order: dict, network: dict | None = None, path: Path | None = None) -> tuple[dict, bool]:
    """Envia um destino ao celular. Devolve (chamado, novo); destino já em aberto devolve o mesmo chamado.

    order: {"origem": "agora"|"planejado", "alvo", "prioridade", "rotulo", "titulo", "local", "motivo",
    "acao", "nota"?, "trechos", "no"?, "amostra", "instante"?, "cor"?}.
    """
    for field in ("origem", "alvo", "titulo", "local"):
        if not order.get(field):
            raise DispatchError(f"Destino sem '{field}'")
    path = path or store_path()
    key = target_key(order["origem"], str(order["alvo"]))
    with _locked(path):
        data = _read(path)
        for call in data["chamados"]:
            if call["destino"] == key and call["status"] in OPEN:
                return call, False
        data["sequencia"] = int(data.get("sequencia") or 0) + 1
        now = _now()
        call = {"id": f"CH-{data['sequencia']:04d}", "destino": key, "origem": order["origem"],
                "alvo": str(order["alvo"]), "prioridade": order.get("prioridade") or "neutral",
                "rotulo": order.get("rotulo") or "", "titulo": order["titulo"], "local": order["local"],
                "motivo": order.get("motivo") or "", "acao": order.get("acao") or "", "nota": order.get("nota") or "",
                "trechos": [str(pipe) for pipe in order.get("trechos") or []],
                "no": None if order.get("no") is None else str(order["no"]), "amostra": order.get("amostra"),
                "instante": order.get("instante"), "cor": order.get("cor"), "status": "enviado",
                "enviado_em": now, "atualizado_em": now, "historico": [{"status": "enviado", "em": now}]}
        data["chamados"].append(call)
        if network:
            data["rede"] = network
        _write(path, data)
    return call, True


def advance(call_id: str, status: str, path: Path | None = None) -> dict:
    """Próxima etapa informada pelo celular (só para a frente, uma por vez) ou cancelamento pela central."""
    if status not in (*STEPS[1:], "cancelado"):
        raise DispatchError(f"Etapa desconhecida: {status}")
    path = path or store_path()
    with _locked(path):
        data = _read(path)
        call = next((item for item in data["chamados"] if item["id"] == call_id), None)
        if call is None:
            raise DispatchError(f"Chamado {call_id} não encontrado")
        if call["status"] not in OPEN:
            raise DispatchError(f"Chamado {call_id} já encerrado")
        if status != "cancelado" and STEPS.index(status) != STEPS.index(call["status"]) + 1:
            raise DispatchError(f"Etapa fora de ordem: {call['status']} → {status}")
        now = _now()
        call["status"], call["atualizado_em"] = status, now
        call["historico"].append({"status": status, "em": now})
        _write(path, data)
    return call


def reset(path: Path | None = None) -> None:
    """Limpa os chamados da demonstração. Mantém o traçado e a numeração: um id nunca é reaproveitado, senão o
    celular aberto tomaria o chamado novo por um que já viu e não mostraria o aviso."""
    path = path or store_path()
    with _locked(path):
        data = _read(path)
        _write(path, {**_empty(), "versao": data.get("versao", 0), "sequencia": data.get("sequencia", 0),
                      "rede": data.get("rede")})
