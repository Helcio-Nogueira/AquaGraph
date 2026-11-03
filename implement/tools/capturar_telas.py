"""Capturas de tela da UI sobre a pilha local real (TUI-08; cap. 4 §4.10.4; DEC-026, item 6; DEC-027; DEC-042).

Ferramenta de **evidência**, não de produto: nenhum módulo de `src/` a importa e ela não acrescenta código de teste
em `src/`. O Web App só consulta (DEC-042) e o perfil `memoria` nasce vazio, então as capturas rodam sobre a pilha
local real — worker, agendador e Web App como processos, contra o PostgreSQL local — num schema próprio,
**`aquagraph_capturas`** do `aquagraph_dev`, que nunca é o schema de trabalho `aquagraph`:

1. Confere o roteiro (`--roteiro`, JSON; `--validar-roteiro` só faz isto) e procura o navegador (`--navegador
   auto|chrome|edge`). **Sem navegador, termina com aviso** (saída 3) antes de tocar no banco: o marco usa só AppTest.
2. Orçamento de conexões (DEC-026, item 6: 17 para os processos): confere que app, worker e agendador do schema
   `aquagraph` estão parados — pelo lançador (`tools/aquagraph_dev.ps1 -Componente todos -Acao Status`) e por
   `pg_stat_activity` (nenhuma sessão `aquagraph-app`, `aquagraph-worker*` ou `aquagraph-agendador*`). Se não
   estiverem, termina com aviso (saída 3), sem alterar nada.
3. `--preparar`: `DROP SCHEMA aquagraph_capturas CASCADE` (só este nome; o schema é desta ferramenta e é recriado a
   cada preparação), `alembic upgrade head -x schema=aquagraph_capturas` (como `aquagraph_dev`, dono), importação da
   preparação (`tools/importar_preparacao.py`, papel `aquagraph_prep`) e, com o worker já de pé, `tools/replay_ctl.py
   iniciar` (novo ID, CA-052). A partir do M4, a importação dos mocks entra aqui (T01-12). Sem `--preparar`, usa o
   schema existente, que precisa ter uma reprodução ativa (pausada é retomada).
4. Sobe worker e agendador (`python -B -m src.tasks.worker|scheduler`, usuário `aquagraph_dev` + papel
   `aquagraph_worker`) e o Web App (`python -B -m streamlit run src/ui/app.py --server.address 127.0.0.1` numa porta
   livre, login `aquagraph_app_login`, sem papel), todos com `AQUAGRAPH_DB_SCHEMA=aquagraph_capturas`, `PYTHONUTF8=1`
   e o `PGPASSFILE` dos processos (o `pgpass-processos.conf`; o `pgpass.conf` do setup é recusado pelo engine). O
   lock consultivo do agendador é chaveado pelo schema (DEC-027, item 3), então convive com o do schema `aquagraph`.
   Espera o worker dar sinal (`processamento = ativo`) e `/_stcore/health` = `ok`.
5. Para cada alvo do roteiro (cursores em ordem crescente; 1 amostra por minuto real): espera o cursor-alvo
   (`replay_ctl status`), `replay_ctl pausar` (salvo `"pausar": false`), faz as capturas dos passos do alvo e
   `replay_ctl retomar`. Cada passo abre a rota em cada resolução pedida (padrão: 1600×1250, 1366×768 e 1536×864),
   espera o sentinela `.ag-fim-pagina` (desenhado no rodapé de cada tela) e, se houver mapa, o canvas mais 2 s; mede
   o topo do mapa (meta ≤ 380 px em 1366×768 e 1536×864; sem mapa = "não aplicável"); executa as ações; confere a
   faixa contra o banco e salva `<id>.png` (ou `<id>-<L>x<A>.png` com mais de uma resolução).
6. Grava `capturas.json` na pasta de saída (URL, commit, versões, horário, resolução, **cursor** de cada captura e
   verificações) e, sempre (também em erro ou Ctrl+C): pausa a reprodução (o schema fica para inspeção, sem avançar
   sozinho), fecha o navegador e encerra app, agendador e worker (árvore do processo). Se a execução falha depois de
   aberto o navegador, o `capturas.json` é gravado assim mesmo, com `"resultado": "erro"` (ou `"interrompida"`) e o
   motivo, para que nenhum `capturas.json` antigo fique ao lado de capturas novas. Logs dos processos em
   `<AQUAGRAPH_DIR_DADOS>\\capturas\\<carimbo>\\`, fora do repositório.

Roteiro (`tools/roteiro_capturas.json`, `"versao": 1`): `cenario`, `preparacao` e `alvos`, cada alvo com `cursor`,
`pausar` (padrão true) e `passos`; cada passo com `id` (único, `[a-z0-9-]`), `rota` (`/`, `/simulacao`, com query
params), `resolucoes` (`"LxA"`), `acoes` e `contem`/`nao_contem` (textos; `"textos:NOME"` resolve a constante de
`src/ui/components/textos.py`, sem copiar strings). Ações: `clicar` (botão pelo texto), `aguardar` (segundos),
`capturar` (captura intermediária `<id>-<sufixo>`) e `esperar_avanco` (só com `"pausar": false`: espera, **sem
recarregar a página**, a faixa passar para a amostra seguinte — prova o fragmento de 1 s no navegador real).

Verificações de cada captura: sentinela presente; nenhuma exceção do Streamlit na tela; na faixa, `Amostra k de N`,
estado, `Dia N · HH:MM UTC` e processamento iguais aos do banco (`replay_ctl status` antes e depois da captura;
pausada, os dois coincidem); topo do mapa; textos do roteiro. Credenciais nunca são lidas, impressas nem gravadas.

Saída: 0 = capturas feitas e todas as verificações aprovadas; 1 = capturas feitas com verificação reprovada; 2 =
uso, roteiro, configuração, banco (só o tipo do erro e o SQLSTATE, sem a mensagem do servidor), processo que não
subiu, alvo não alcançado ou interrupção; 3 = não executada, com aviso (sem navegador ou pilha do schema `aquagraph`
ativa; nada foi alterado). A última linha do stdout é um JSON.

Uso, a partir de implement/ (Python do venv; dependência `websockets==17.4`, DEC-027, só desta ferramenta):
    <venv>\\Scripts\\python.exe -B tools\\capturar_telas.py --validar-roteiro
    <venv>\\Scripts\\python.exe -B tools\\capturar_telas.py --preparar --saida reports\\evidencias\\M2\\ui
    <venv>\\Scripts\\python.exe -B tools\\capturar_telas.py --roteiro tools\\roteiro_capturas.json --saida DIR
"""

import argparse
import base64
import contextlib
from collections.abc import Callable, Mapping, Sequence
import dataclasses
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

IMPLEMENT = Path(__file__).resolve().parents[1]
REPOSITORIO = IMPLEMENT.parent
sys.path.insert(0, str(IMPLEMENT))
from src.config import ARQUIVO_ENV_PADRAO, carregar_configuracao, ler_arquivo_env  # noqa: E402


SCHEMA = "aquagraph_capturas"                # schema desta ferramenta (cap. 4 §4.10.4); nunca outro
SCHEMA_DE_TRABALHO = "aquagraph"             # o da demonstração e do lançador: só conferido, nunca tocado
ROTEIRO_PADRAO = IMPLEMENT / "tools" / "roteiro_capturas.json"
LANCADOR = IMPLEMENT / "tools" / "aquagraph_dev.ps1"
APLICACAO = "aquagraph-capturas"
DONO = "aquagraph_dev"                       # dono do schema (migrações) e usuário de worker, agendador e ferramentas
PAPEL_PROCESSOS = "aquagraph_worker"         # worker, agendador e replay_ctl (cap. 2 §2.6.4)
PAPEL_IMPORTACAO = "aquagraph_prep"
LOGIN_WEB_APP = "aquagraph_app_login"        # só lê as views (DEC-042, item 3)
APLICACOES_DA_PILHA = ("aquagraph-app", "aquagraph-worker", "aquagraph-worker-filho", "aquagraph-agendador",
                       "aquagraph-agendador-trava")
"""`application_name` dos processos da aplicação (src/ui/state.py, src/tasks/worker.py, executor.py, scheduler.py)."""
COMPONENTES_DO_LANCADOR = ("app", "worker", "agendador")

RESOLUCOES_PADRAO = ("1600x1250", "1366x768", "1536x864")
RESOLUCOES_NOTEBOOK = ("1366x768", "1536x864")
TOPO_MAPA_MAX_PX = 380                       # meta de dobra (cap. 4 §4.5.7)
SELETOR_SENTINELA = ".ag-fim-pagina"
SELETOR_FAIXA = ".ag-replay"
SELETOR_MAPA = '[data-testid="stDeckGlJsonChart"]'
SELETOR_EXCECAO = '[data-testid="stException"]'
ACOES = ("clicar", "aguardar", "capturar", "esperar_avanco")
ID_PASSO = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
RESOLUCAO = re.compile(r"(?P<largura>[1-9][0-9]{2,3})x(?P<altura>[1-9][0-9]{2,3})")

NAVEGADORES = {
    "chrome": (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
               r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
               r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
    "edge": (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
}
NOMES_NO_PATH = {"chrome": ("chrome", "google-chrome", "chromium"), "edge": ("msedge", "microsoft-edge")}

PRAZO_PARTIDA_S = 8                          # processo que sai antes disso não subiu
PRAZO_WORKER_S = 45                          # até o primeiro sinal de vida do worker
PRAZO_HEALTH_S = 90
PRAZO_SENTINELA_S = 60
PRAZO_PEDIDO_S = 30                          # replay_ctl --aguardar
SEGUNDOS_POR_AMOSTRA = 60                    # DEC-017: 1 h simulada = 1 min real
FOLGA_ALVO_S = 90
INTERVALO_STATUS_S = 2.0
ESPERA_APOS_SENTINELA_S = 2.0
ESPERA_CANVAS_S = 2.0
CRIAR_SEM_JANELA = 0x08000000 | 0x00000200   # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP (Windows)

SAIDA_OK, SAIDA_REPROVADA, SAIDA_ERRO, SAIDA_AVISO = 0, 1, 2, 3


class ErroCaptura(Exception):
    """Erro de uso, roteiro, configuração ou processo (saída 2)."""


class NaoExecutada(Exception):
    """A ferramenta termina com aviso, sem alterar nada (saída 3)."""


def agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def informar(mensagem: str) -> None:
    print(mensagem, flush=True)


# --------------------------------------------------------------------------------------------------
# Roteiro


@dataclasses.dataclass(frozen=True)
class Passo:
    id: str
    rota: str
    resolucoes: tuple[tuple[int, int], ...]
    acoes: tuple[Mapping, ...]
    contem: tuple[str, ...]
    nao_contem: tuple[str, ...]
    descricao: str


@dataclasses.dataclass(frozen=True)
class Alvo:
    cursor: int
    pausar: bool
    passos: tuple[Passo, ...]


@dataclasses.dataclass(frozen=True)
class Roteiro:
    descricao: str
    cenario: str
    preparacao: str
    alvos: tuple[Alvo, ...]


def resolver_texto(valor: str, textos) -> str:
    """`"textos:NOME"` -> a constante `NOME` de `src/ui/components/textos.py`; outro texto, ele mesmo."""
    if not valor.startswith("textos:"):
        return valor
    nome = valor.removeprefix("textos:")
    constante = getattr(textos, nome, None)
    if not isinstance(constante, str) or not nome.isupper():
        raise ErroCaptura(f"roteiro: {valor!r} não é um texto de src/ui/components/textos.py")
    return constante


def _resolucao(texto) -> tuple[int, int]:
    achado = RESOLUCAO.fullmatch(texto) if isinstance(texto, str) else None
    if achado is None:
        raise ErroCaptura(f"roteiro: resolução inválida {texto!r} (esperado LxA, ex.: 1366x768)")
    return int(achado["largura"]), int(achado["altura"])


def _lista_de_textos(bruto, campo: str, textos) -> tuple[str, ...]:
    if not isinstance(bruto, list) or not all(isinstance(item, str) and item for item in bruto):
        raise ErroCaptura(f"roteiro: {campo} deve ser uma lista de textos não vazios")
    return tuple(resolver_texto(item, textos) for item in bruto)


def _acao(bruta, passo_id: str, pausar: bool, textos) -> Mapping:
    if not isinstance(bruta, dict) or bruta.get("tipo") not in ACOES:
        raise ErroCaptura(f"roteiro: passo {passo_id}: ação inválida {bruta!r} (tipos: {', '.join(ACOES)})")
    tipo = bruta["tipo"]
    permitidas = {"clicar": {"tipo", "texto"}, "aguardar": {"tipo", "segundos"},
                  "capturar": {"tipo", "sufixo"}, "esperar_avanco": {"tipo", "prazo_s"}}[tipo]
    if set(bruta) - permitidas:
        raise ErroCaptura(f"roteiro: passo {passo_id}: chaves desconhecidas em {tipo}: {sorted(set(bruta) - permitidas)}")
    if tipo == "clicar" and not (isinstance(bruta.get("texto"), str) and bruta["texto"]):
        raise ErroCaptura(f"roteiro: passo {passo_id}: clicar exige texto")
    if tipo == "aguardar" and not (isinstance(bruta.get("segundos"), (int, float)) and 0 < bruta["segundos"] <= 120):
        raise ErroCaptura(f"roteiro: passo {passo_id}: aguardar exige segundos em (0, 120]")
    if tipo == "capturar" and not (isinstance(bruta.get("sufixo"), str) and ID_PASSO.fullmatch(bruta["sufixo"])):
        raise ErroCaptura(f"roteiro: passo {passo_id}: capturar exige sufixo [a-z0-9-]")
    if tipo == "esperar_avanco":
        if pausar:
            raise ErroCaptura(f"roteiro: passo {passo_id}: esperar_avanco só num alvo com \"pausar\": false")
        prazo = bruta.get("prazo_s", SEGUNDOS_POR_AMOSTRA + 40)
        if not (isinstance(prazo, (int, float)) and SEGUNDOS_POR_AMOSTRA < prazo <= 300):
            raise ErroCaptura(f"roteiro: passo {passo_id}: esperar_avanco exige prazo_s em ({SEGUNDOS_POR_AMOSTRA}, 300]")
    acao = dict(bruta)
    if tipo == "clicar":
        acao["texto"] = resolver_texto(acao["texto"], textos)
    return acao


def carregar_roteiro(caminho: Path, textos) -> Roteiro:
    """Lê e confere o roteiro (formato acima); qualquer divergência é `ErroCaptura`."""
    try:
        dados = json.loads(Path(caminho).read_text(encoding="utf-8"))
    except (OSError, ValueError) as erro:
        raise ErroCaptura(f"roteiro ilegível ({caminho}): {erro}") from erro
    if not isinstance(dados, dict) or dados.get("versao") != 1:
        raise ErroCaptura("roteiro: esperado um objeto com \"versao\": 1")
    desconhecidas = set(dados) - {"versao", "descricao", "cenario", "preparacao", "alvos"}
    if desconhecidas:
        raise ErroCaptura(f"roteiro: chaves desconhecidas {sorted(desconhecidas)}")
    cenario, preparacao = dados.get("cenario"), dados.get("preparacao")
    if not (isinstance(cenario, str) and cenario) or not (isinstance(preparacao, str) and preparacao):
        raise ErroCaptura("roteiro: cenario e preparacao são obrigatórios")
    if not (IMPLEMENT / preparacao / "manifest.json").is_file():
        raise ErroCaptura(f"roteiro: preparação sem manifest.json: {preparacao}")
    alvos_brutos = dados.get("alvos")
    if not isinstance(alvos_brutos, list) or not alvos_brutos:
        raise ErroCaptura("roteiro: alvos deve ser uma lista não vazia")
    alvos, ids, anterior = [], set(), -1
    for alvo_bruto in alvos_brutos:
        if not isinstance(alvo_bruto, dict) or set(alvo_bruto) - {"cursor", "pausar", "passos"}:
            raise ErroCaptura(f"roteiro: alvo inválido {alvo_bruto!r}")
        cursor, pausar = alvo_bruto.get("cursor"), alvo_bruto.get("pausar", True)
        if type(cursor) is not int or cursor < 0 or cursor <= anterior:
            raise ErroCaptura(f"roteiro: cursores-alvo inteiros, não negativos e em ordem crescente (recebido {cursor!r})")
        if type(pausar) is not bool:
            raise ErroCaptura(f"roteiro: alvo {cursor}: pausar deve ser true ou false")
        anterior = cursor
        passos = []
        for passo_bruto in alvo_bruto.get("passos") or ():
            chaves = {"id", "descricao", "rota", "resolucoes", "acoes", "contem", "nao_contem"}
            if not isinstance(passo_bruto, dict) or set(passo_bruto) - chaves:
                raise ErroCaptura(f"roteiro: passo inválido {passo_bruto!r}")
            passo_id = passo_bruto.get("id")
            if not (isinstance(passo_id, str) and ID_PASSO.fullmatch(passo_id)) or passo_id in ids:
                raise ErroCaptura(f"roteiro: id de passo inválido ou repetido: {passo_id!r}")
            ids.add(passo_id)
            rota = passo_bruto.get("rota", "/")
            if not (isinstance(rota, str) and rota.startswith("/") and "//" not in rota):
                raise ErroCaptura(f"roteiro: passo {passo_id}: rota deve começar com / (ex.: /simulacao)")
            resolucoes = tuple(_resolucao(item) for item in passo_bruto.get("resolucoes", RESOLUCOES_PADRAO))
            if not resolucoes or len(set(resolucoes)) != len(resolucoes):
                raise ErroCaptura(f"roteiro: passo {passo_id}: resoluções vazias ou repetidas")
            acoes = tuple(_acao(item, passo_id, pausar, textos) for item in passo_bruto.get("acoes", []))
            sufixos = [acao["sufixo"] for acao in acoes if acao["tipo"] == "capturar"]
            if len(set(sufixos)) != len(sufixos):
                raise ErroCaptura(f"roteiro: passo {passo_id}: sufixos de captura repetidos")
            passos.append(Passo(passo_id, rota, resolucoes, acoes,
                                _lista_de_textos(passo_bruto.get("contem", []), f"{passo_id}.contem", textos),
                                _lista_de_textos(passo_bruto.get("nao_contem", []), f"{passo_id}.nao_contem", textos),
                                str(passo_bruto.get("descricao", ""))))
        if not passos:
            raise ErroCaptura(f"roteiro: alvo {cursor} sem passos")
        alvos.append(Alvo(cursor, pausar, tuple(passos)))
    return Roteiro(str(dados.get("descricao", "")), cenario, preparacao, tuple(alvos))


def nome_arquivo(passo: Passo, resolucao: tuple[int, int], sufixo: str | None = None) -> str:
    base = passo.id if sufixo is None else f"{passo.id}-{sufixo}"
    if len(passo.resolucoes) > 1:
        base += f"-{resolucao[0]}x{resolucao[1]}"
    return base + ".png"


# --------------------------------------------------------------------------------------------------
# Navegador (CDP)


def localizar_navegador(preferencia: str) -> tuple[str, Path] | None:
    """(nome, executável) do Chrome ou do Edge; `auto` tenta o Chrome e depois o Edge. None se não houver."""
    for nome in (("chrome", "edge") if preferencia == "auto" else (preferencia,)):
        candidatos = [Path(os.path.expandvars(caminho)) for caminho in NAVEGADORES[nome]]
        candidatos += [Path(achado) for achado in map(shutil.which, NOMES_NO_PATH[nome]) if achado]
        for caminho in candidatos:
            if caminho.is_file():
                return nome, caminho
    return None


def porta_livre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sonda:
        sonda.bind(("127.0.0.1", 0))
        return sonda.getsockname()[1]


def ler_json_http(url: str, prazo_s: float = 3.0):
    with urllib.request.urlopen(url, timeout=prazo_s) as resposta:      # noqa: S310 (só 127.0.0.1)
        return json.loads(resposta.read().decode("utf-8"))


class SessaoCdp:
    """Uma aba do navegador por Chrome DevTools Protocol (`websockets.sync.client`; cap. 4 §4.10.4)."""

    def __init__(self, url_ws: str) -> None:
        from websockets.sync.client import connect          # só esta ferramenta usa o websockets (DEC-027)

        self._contexto = contextlib.ExitStack()             # o websockets 17 quer connect() como contexto
        self._ws = self._contexto.enter_context(connect(url_ws, max_size=None, open_timeout=15))
        self._id = 0

    def comando(self, metodo: str, prazo_s: float = 30.0, **parametros):
        self._id += 1
        self._ws.send(json.dumps({"id": self._id, "method": metodo, "params": parametros}))
        limite = time.monotonic() + prazo_s
        while True:
            restante = limite - time.monotonic()
            if restante <= 0:
                raise ErroCaptura(f"CDP: {metodo} sem resposta em {prazo_s:g} s")
            mensagem = json.loads(self._ws.recv(timeout=restante))
            if mensagem.get("id") != self._id:
                continue                                       # eventos e respostas antigas
            if "error" in mensagem:
                raise ErroCaptura(f"CDP: {metodo}: {mensagem['error'].get('message')}")
            return mensagem.get("result", {})

    def avaliar(self, expressao: str):
        resultado = self.comando("Runtime.evaluate", expression=expressao, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in resultado:
            raise ErroCaptura(f"CDP: erro de JavaScript: {resultado['exceptionDetails'].get('text')}")
        return resultado.get("result", {}).get("value")

    def fechar(self) -> None:
        try:
            self._contexto.close()
        except Exception:                                      # noqa: BLE001 (fechamento de melhor esforço)
            pass


JS_TEXTO = "(() => {{ const e = document.querySelector({seletor}); return e ? e.textContent : null; }})()"
JS_EXISTE = "!!document.querySelector({seletor})"
JS_CONTAR = "document.querySelectorAll({seletor}).length"
JS_TOPO = ("(() => {{ const e = document.querySelector({seletor}); "
           "return e ? Math.round(e.getBoundingClientRect().top) : null; }})()")
JS_BOTAO = """(() => {{
  const alvo = {texto};
  const botoes = Array.from(document.querySelectorAll('button, [role="button"]'))
    .filter(b => b.offsetParent !== null && (b.textContent || '').includes(alvo));
  if (!botoes.length) return null;
  const r = botoes[0].getBoundingClientRect();
  return {{x: r.left + r.width / 2, y: r.top + r.height / 2}};
}})()"""


class Navegador:
    """Chrome/Edge headless com perfil temporário e porta de depuração local; uma aba controlada por CDP."""

    def __init__(self, executavel: Path, diretorio_logs: Path) -> None:
        self.porta = porta_livre()
        self._perfil = Path(tempfile.mkdtemp(prefix="aquagraph-capturas-perfil-"))
        self._log = open(diretorio_logs / "navegador.log", "ab")
        self._processo = subprocess.Popen(
            [str(executavel), "--headless=new", f"--remote-debugging-port={self.porta}",
             "--remote-debugging-address=127.0.0.1", f"--user-data-dir={self._perfil}", "--no-first-run",
             "--no-default-browser-check", "--disable-extensions", "--hide-scrollbars", "--mute-audio",
             "--window-size=1600,1250", "about:blank"],
            stdout=self._log, stderr=subprocess.STDOUT, creationflags=CRIAR_SEM_JANELA if os.name == "nt" else 0)
        self.versao = ""
        self.sessao: SessaoCdp | None = None
        limite = time.monotonic() + 30
        while self.sessao is None:
            try:
                self.versao = ler_json_http(f"http://127.0.0.1:{self.porta}/json/version").get("Browser", "")
                paginas = [alvo for alvo in ler_json_http(f"http://127.0.0.1:{self.porta}/json/list")
                           if alvo.get("type") == "page"]
                if paginas:
                    self.sessao = SessaoCdp(paginas[0]["webSocketDebuggerUrl"])
                    break
            except Exception:                                  # noqa: BLE001 (porta ainda fechando ou abrindo)
                pass
            if time.monotonic() > limite or self._processo.poll() is not None:
                self.fechar()
                raise ErroCaptura("o navegador headless não abriu a porta de depuração (veja navegador.log)")
            time.sleep(0.3)
        try:
            self.sessao.comando("Page.enable")
        except Exception:
            self.fechar()                                 # o chamador ainda não guardou o navegador
            raise

    def abrir(self, url: str, resolucao: tuple[int, int]) -> None:
        largura, altura = resolucao
        self.sessao.comando("Emulation.setDeviceMetricsOverride", width=largura, height=altura,
                            deviceScaleFactor=1, mobile=False)
        self.sessao.comando("Page.navigate", url=url)

    def esperar(self, expressao: str, prazo_s: float, intervalo_s: float = 0.25) -> bool:
        limite = time.monotonic() + prazo_s
        while time.monotonic() < limite:
            if self.sessao.avaliar(expressao):
                return True
            time.sleep(intervalo_s)
        return False

    def texto(self, seletor: str) -> str | None:
        return self.sessao.avaliar(JS_TEXTO.format(seletor=json.dumps(seletor)))

    def clicar_botao(self, texto: str) -> bool:
        ponto = self.sessao.avaliar(JS_BOTAO.format(texto=json.dumps(texto)))
        if not ponto:
            return False
        for tipo in ("mouseMoved", "mousePressed", "mouseReleased"):
            self.sessao.comando("Input.dispatchMouseEvent", type=tipo, x=ponto["x"], y=ponto["y"],
                                button="left" if tipo != "mouseMoved" else "none", clickCount=1)
        return True

    def capturar(self, destino: Path) -> dict:
        dados = base64.b64decode(self.sessao.comando("Page.captureScreenshot", prazo_s=60, format="png")["data"])
        destino.write_bytes(dados)
        return {"bytes": len(dados), "sha256": hashlib.sha256(dados).hexdigest()}

    def fechar(self) -> None:
        if self.sessao is not None:
            self.sessao.fechar()
        encerrar_arvore(self._processo)
        self._log.close()
        shutil.rmtree(self._perfil, ignore_errors=True)


# --------------------------------------------------------------------------------------------------
# Processos e banco


def encerrar_arvore(processo: subprocess.Popen | None, prazo_s: float = 15) -> None:
    """Encerra o processo e os filhos (o worker tem o filho do executor): `taskkill /T /F` no Windows."""
    if processo is None or processo.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(processo.pid), "/T", "/F"], capture_output=True, check=False)
    else:
        processo.terminate()
    try:
        processo.wait(timeout=prazo_s)
    except subprocess.TimeoutExpired:
        processo.kill()
        processo.wait(timeout=prazo_s)


def definida_no_env(nome: str) -> bool:
    return ARQUIVO_ENV_PADRAO.is_file() and bool((ler_arquivo_env(ARQUIVO_ENV_PADRAO).get(nome) or "").strip())


class Pilha:
    """Configuração e processos da pilha de capturas (schema `aquagraph_capturas`)."""

    def __init__(self, python: str) -> None:
        ambiente = dict(os.environ)
        ambiente.update(AQUAGRAPH_PERSISTENCIA="postgres", AQUAGRAPH_DB_USUARIO=DONO, AQUAGRAPH_DB_SCHEMA=SCHEMA)
        ambiente.pop("AQUAGRAPH_DB_PAPEL", None)
        if definida_no_env("AQUAGRAPH_DB_PAPEL"):
            raise ErroCaptura(f"AQUAGRAPH_DB_PAPEL definido em {ARQUIVO_ENV_PADRAO} recusado: o papel é definido por "
                              "processo (como no lançador); remova a linha")
        try:
            self.config = carregar_configuracao(ambiente)
        except ValueError as erro:
            raise ErroCaptura(f"configuração: {erro}") from erro
        self.banco = dataclasses.replace(self.config.banco, papel=None, sem_pool=True)
        if self.banco.schema != SCHEMA or SCHEMA == SCHEMA_DE_TRABALHO:
            raise ErroCaptura(f"schema efetivo {self.banco.schema!r}; esperado {SCHEMA}")
        self.python = python
        self.logs = Path(self.config.dir_dados) / "capturas" / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self._ambiente = ambiente
        self.processos: dict[str, subprocess.Popen] = {}
        self._arquivos: list = []

    def ambiente(self, *, usuario: str, papel: str | None) -> dict[str, str]:
        """Ambiente de um processo da pilha: o do terminal + schema, usuário, papel, `PYTHONUTF8` e `PGPASSFILE`."""
        ambiente = dict(self._ambiente, PYTHONUTF8="1", PYTHONIOENCODING="utf-8", AQUAGRAPH_DB_USUARIO=usuario)
        if self.banco.pgpassfile is not None:
            ambiente["PGPASSFILE"] = str(self.banco.pgpassfile)
        if papel is None:
            ambiente.pop("AQUAGRAPH_DB_PAPEL", None)
        else:
            ambiente["AQUAGRAPH_DB_PAPEL"] = papel
        return ambiente

    def engine(self):
        from src.persistence.postgres.engine import criar_engine

        return criar_engine(self.banco, aplicacao=APLICACAO)

    def executar(self, argumentos: Sequence[str], *, usuario: str = DONO, papel: str | None = PAPEL_PROCESSOS,
                 prazo_s: float = 300) -> tuple[int, dict, str]:
        """Executa uma ferramenta Python (`-B`) em `implement/`; devolve (código, JSON da última linha, saída)."""
        concluido = subprocess.run([self.python, "-B", *argumentos], cwd=IMPLEMENT, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=prazo_s,
                                   env=self.ambiente(usuario=usuario, papel=papel), check=False)
        saida = (concluido.stdout or "") + (concluido.stderr or "")
        dados = {}
        linhas = [linha for linha in (concluido.stdout or "").splitlines() if linha.strip()]
        if linhas:
            try:
                dados = json.loads(linhas[-1])
            except ValueError:
                dados = {}
        return concluido.returncode, dados, saida

    def replay_ctl(self, *argumentos: str) -> dict:
        codigo, dados, saida = self.executar(["tools/replay_ctl.py", *argumentos])
        if codigo != 0:
            raise ErroCaptura(f"replay_ctl {' '.join(argumentos)} saiu com {codigo}: {saida.strip()[-600:]}")
        return dados

    def status(self) -> dict:
        return self.replay_ctl("status")

    def subir(self, nome: str, argumentos: Sequence[str], *, usuario: str, papel: str | None) -> None:
        log = open(self.logs / f"{nome}.log", "ab")
        self._arquivos.append(log)
        processo = subprocess.Popen([self.python, "-B", *argumentos], cwd=IMPLEMENT, stdout=log,
                                    stderr=subprocess.STDOUT, env=self.ambiente(usuario=usuario, papel=papel),
                                    creationflags=CRIAR_SEM_JANELA if os.name == "nt" else 0)
        self.processos[nome] = processo
        try:
            codigo = processo.wait(timeout=PRAZO_PARTIDA_S)
        except subprocess.TimeoutExpired:
            informar(f"{nome}: iniciado (PID {processo.pid}; usuário {usuario}, papel {papel or 'nenhum'}; "
                     f"schema {SCHEMA})")
            return
        raise ErroCaptura(f"{nome} saiu durante a partida (código {codigo}); veja {self.logs / (nome + '.log')}")

    def encerrar(self) -> None:
        for nome in ("app", "agendador", "worker"):
            processo = self.processos.pop(nome, None)
            if processo is not None:
                encerrar_arvore(processo)
                informar(f"{nome}: encerrado (PID {processo.pid})")
        for arquivo in self._arquivos:
            arquivo.close()
        self._arquivos.clear()


def conferir_pilha_de_trabalho_parada(pilha: Pilha) -> dict:
    """Orçamento de conexões (DEC-026, item 6): app, worker e agendador do schema `aquagraph` precisam estar parados.
    Confere pelo lançador e por `pg_stat_activity`; ativo -> `NaoExecutada`."""
    import sqlalchemy as sa

    ativos = []
    if os.name == "nt" and LANCADOR.is_file():
        concluido = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(LANCADOR),
                                    "-Componente", "todos", "-Acao", "Status"], cwd=IMPLEMENT, capture_output=True,
                                   text=True, encoding="utf-8", errors="replace", timeout=60, check=False)
        if concluido.returncode != 0:
            raise ErroCaptura(f"lançador (Status) saiu com {concluido.returncode}: {concluido.stdout.strip()[-400:]} "
                              f"{concluido.stderr.strip()[-400:]}")
        for componente in COMPONENTES_DO_LANCADOR:
            if re.search(rf"^{componente}: ativo", concluido.stdout, flags=re.MULTILINE):
                ativos.append(f"{componente} (lançador)")
        lancador = "conferido"
    else:
        lancador = "não conferido (sem PowerShell ou sem o lançador)"
    engine = pilha.engine()
    try:
        with engine.connect() as conexao:
            sessoes = conexao.execute(sa.text(
                "SELECT application_name, count(*) FROM pg_stat_activity WHERE application_name = ANY(:nomes) "
                "GROUP BY application_name ORDER BY application_name"), {"nomes": list(APLICACOES_DA_PILHA)}).all()
            total = conexao.execute(sa.text("SELECT count(*) FROM pg_stat_activity WHERE datname IS NOT NULL "
                                            "AND pid <> pg_backend_pid()")).scalar_one()
            versao = conexao.execute(sa.text("SHOW server_version")).scalar_one()
    finally:
        engine.dispose()
    ativos += [f"{nome}: {quantidade} sessão(ões) no PostgreSQL" for nome, quantidade in sessoes]
    if ativos:
        raise NaoExecutada("a pilha do schema aquagraph (ou outra) está ativa — " + "; ".join(ativos) + ". Pare-a "
                           "antes (.\\tools\\aquagraph_dev.ps1 -Componente todos -Acao Parar): o orçamento de conexões "
                           "não comporta as duas pilhas (DEC-026, item 6)")
    return {"lancador": lancador, "sessoes_da_pilha": 0, "outras_sessoes": total, "postgresql": versao}


def preparar_schema(pilha: Pilha, roteiro: Roteiro) -> None:
    """Recria o schema `aquagraph_capturas`: DROP CASCADE, migrações até head e importação da preparação."""
    import sqlalchemy as sa

    if SCHEMA == SCHEMA_DE_TRABALHO or not SCHEMA.startswith("aquagraph_capturas"):
        raise ErroCaptura("recusado: só o schema aquagraph_capturas é recriado por esta ferramenta")
    engine = pilha.engine()
    try:
        with engine.begin() as conexao:
            conexao.execute(sa.text(f'DROP SCHEMA IF EXISTS "{SCHEMA}" CASCADE'))
    finally:
        engine.dispose()
    informar(f"preparar: schema {SCHEMA} removido (se existia)")
    codigo, _, saida = pilha.executar(["-m", "alembic", "-c", "alembic.ini", "-x", f"schema={SCHEMA}", "upgrade",
                                       "head"], papel=None)
    if codigo != 0:
        raise ErroCaptura(f"alembic upgrade head saiu com {codigo}: {saida.strip()[-600:]}")
    informar(f"preparar: migrações aplicadas em {SCHEMA} (alembic upgrade head)")
    codigo, dados, saida = pilha.executar(["tools/importar_preparacao.py", "--preparacao", roteiro.preparacao],
                                          papel=PAPEL_IMPORTACAO, prazo_s=600)
    if codigo != 0:
        raise ErroCaptura(f"importar_preparacao saiu com {codigo}: {saida.strip()[-600:]}")
    informar(f"preparar: preparação importada ({dados.get('id', roteiro.preparacao)})")


def saude_do_app(porta: int) -> str:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{porta}/_stcore/health", timeout=3) as resposta:  # noqa: S310
            return resposta.read().decode("utf-8").strip()
    except (OSError, urllib.error.URLError) as erro:
        return f"indisponível ({type(erro).__name__})"


def esperar(condicao: Callable[[], bool], prazo_s: float, intervalo_s: float) -> bool:
    limite = time.monotonic() + prazo_s
    while time.monotonic() < limite:
        if condicao():
            return True
        time.sleep(intervalo_s)
    return False


def informacoes_do_commit() -> dict:
    def git(*argumentos: str) -> str | None:
        try:
            concluido = subprocess.run(["git", *argumentos], cwd=REPOSITORIO, capture_output=True, text=True,
                                       encoding="utf-8", errors="replace", timeout=30, check=False)
        except OSError:
            return None
        return concluido.stdout.strip() if concluido.returncode == 0 else None

    head = git("rev-parse", "--short", "HEAD")
    src_modificado = git("status", "--porcelain", "--", "implement/src", "implement/.streamlit")
    arvore = git("status", "--porcelain", "--untracked-files=no")
    return {"head": head or "desconhecido",
            "src_igual_ao_commit": None if src_modificado is None else src_modificado == "",
            "arvore_modificada": None if arvore is None else arvore != ""}


def versao_do_pacote(nome: str) -> str:
    try:
        return importlib.metadata.version(nome)
    except importlib.metadata.PackageNotFoundError:
        return "ausente"


def descrever_erro(erro: BaseException) -> str:
    """Motivo de uma falha inesperada. Erro de banco (SQLAlchemy sobre psycopg): só o tipo e o SQLSTATE, sem a
    mensagem do servidor, como no `replay_ctl`."""
    from sqlalchemy.exc import SQLAlchemyError

    if isinstance(erro, SQLAlchemyError):
        sqlstate = getattr(getattr(erro, "orig", None), "sqlstate", None)
        return f"banco: {type(erro).__name__}" + (f" (SQLSTATE {sqlstate})" if sqlstate else "")
    return f"{type(erro).__name__}: {erro}"


# --------------------------------------------------------------------------------------------------
# Verificações


class Conferencia:
    """Verificações de uma captura: (nome, resultado — `passou` | `reprovou` | `nao_aplicavel`, detalhe)."""

    def __init__(self) -> None:
        self.itens: list[dict] = []

    def registrar(self, nome: str, ok: bool | None, detalhe: str) -> None:
        resultado = "nao_aplicavel" if ok is None else ("passou" if ok else "reprovou")
        self.itens.append({"nome": nome, "resultado": resultado, "detalhe": detalhe})

    @property
    def reprovadas(self) -> int:
        return sum(item["resultado"] == "reprovou" for item in self.itens)


def textos_esperados_da_faixa(replay: dict, processamento: str, textos, rotulo_instante) -> dict[str, str]:
    """O que a faixa precisa mostrar para um estado do banco (`replay_ctl status`), pelos textos canônicos."""
    esperados = {"estado": textos.ESTADOS_REPRODUCAO[replay["state"]],
                 "processamento": textos.PROCESSAMENTO[processamento]}
    if replay["cursor"] >= 0:
        esperados["amostra"] = textos.AMOSTRA.format(numero=replay["cursor"] + 1, total=replay["sample_count"])
        esperados["instante"] = rotulo_instante(datetime.fromisoformat(replay["instante_simulado_cursor"]))
    return esperados


def conferir_faixa(conferencia: Conferencia, faixa: str | None, estados: Sequence[dict], textos,
                   rotulo_instante) -> None:
    """A faixa coincide com um dos estados do banco lidos em volta da captura (pausada: o antes e o depois são
    iguais; em andamento, uma liberação pode cair entre as leituras)."""
    if faixa is None:
        conferencia.registrar("faixa_presente", False, "faixa .ag-replay ausente")
        return
    conferencia.registrar("faixa_presente", True, faixa.strip()[:200])
    candidatos = [textos_esperados_da_faixa(estado["replay"], estado["processamento"], textos, rotulo_instante)
                  for estado in estados]
    for chave in ("amostra", "instante", "estado", "processamento"):
        opcoes = sorted({esperado[chave] for esperado in candidatos if chave in esperado})
        if not opcoes:
            conferencia.registrar(f"faixa_{chave}", None, "antes da primeira amostra")
            continue
        achado = next((opcao for opcao in opcoes if opcao in faixa), None)
        conferencia.registrar(f"faixa_{chave}", achado is not None,
                              f"exibido {achado!r} = banco" if achado else f"esperado um de {opcoes}")


def amostra_exibida(faixa: str | None, textos) -> int | None:
    padrao = re.escape(textos.AMOSTRA).replace(r"\{numero\}", r"(?P<numero>\d+)").replace(r"\{total\}", r"\d+")
    achado = re.search(padrao, faixa or "")
    return int(achado["numero"]) if achado else None


# --------------------------------------------------------------------------------------------------
# Execução do roteiro


class Execucao:
    def __init__(self, pilha: Pilha, navegador: Navegador, porta_app: int, saida: Path, textos,
                 rotulo_instante) -> None:
        self.pilha = pilha
        self.navegador = navegador
        self.url_base = f"http://127.0.0.1:{porta_app}"
        self.saida = saida
        self.textos = textos
        self.rotulo_instante = rotulo_instante
        self.capturas: list[dict] = []
        self.reprovadas = 0

    def esperar_alvo(self, alvo: Alvo) -> dict:
        """Espera o cursor chegar ao alvo (1 amostra por minuto); alvo ultrapassado ou não alcançado -> erro."""
        status = self.pilha.status()
        replay = status.get("replay") or {}
        if replay.get("cursor", -1) > alvo.cursor:
            raise ErroCaptura(f"cursor {replay.get('cursor')} já passou do alvo {alvo.cursor} "
                              "(use --preparar para recomeçar)")
        prazo = (alvo.cursor - replay.get("cursor", -1)) * SEGUNDOS_POR_AMOSTRA + FOLGA_ALVO_S
        informar(f"alvo {alvo.cursor}: cursor atual {replay.get('cursor')} ({replay.get('state')}); espera de até "
                 f"{prazo:.0f} s")
        limite = time.monotonic() + prazo
        while True:
            replay = status.get("replay") or {}
            if replay.get("state") not in ("executando", "pausada", "pendente"):
                raise ErroCaptura(f"a reprodução está em {replay.get('state')}; alvo {alvo.cursor} inalcançável")
            if replay.get("cursor", -1) >= alvo.cursor:
                return status
            if time.monotonic() > limite:
                raise ErroCaptura(f"alvo {alvo.cursor} não alcançado em {prazo:.0f} s (cursor {replay.get('cursor')}, "
                                  f"processamento {status.get('processamento')})")
            time.sleep(INTERVALO_STATUS_S)
            status = self.pilha.status()

    def pedir(self, acao: str) -> dict:
        dados = self.pilha.replay_ctl(acao, "--aguardar", str(PRAZO_PEDIDO_S))
        estado = (dados.get("replay") or {}).get("state")
        informar(f"replay_ctl {acao}: {estado} (cursor {(dados.get('replay') or {}).get('cursor')})")
        return dados

    def abrir(self, passo: Passo, resolucao: tuple[int, int], conferencia: Conferencia) -> None:
        self.navegador.abrir(self.url_base + passo.rota, resolucao)
        achou = self.navegador.esperar(JS_EXISTE.format(seletor=json.dumps(SELETOR_SENTINELA)), PRAZO_SENTINELA_S)
        conferencia.registrar("sentinela", achou, f"{SELETOR_SENTINELA} {'presente' if achou else 'ausente'} "
                                                  f"(prazo {PRAZO_SENTINELA_S} s)")
        time.sleep(ESPERA_APOS_SENTINELA_S)
        if self.navegador.sessao.avaliar(JS_EXISTE.format(seletor=json.dumps(SELETOR_MAPA))):
            self.navegador.esperar(JS_EXISTE.format(seletor=json.dumps(SELETOR_MAPA + " canvas")), 20)
            time.sleep(ESPERA_CANVAS_S)
        # marca na janela: se a página recarregar, a marca some (prova de "sem recarregar")
        self.navegador.sessao.avaliar("window.__agCapturas = 'aberta'; true")

    def capturar_e_conferir(self, passo: Passo, resolucao: tuple[int, int], arquivo: str, conferencia: Conferencia,
                            extra: Mapping | None = None) -> None:
        """Lê o banco, confere a tela, captura e lê de novo a faixa e o banco: a faixa precisa coincidir com um dos
        estados lidos em volta da captura (pausada, os dois são iguais) e não pode mudar durante a captura."""
        sessao = self.navegador.sessao
        antes = self.pilha.status()
        excecoes = sessao.avaliar(JS_CONTAR.format(seletor=json.dumps(SELETOR_EXCECAO)))
        conferencia.registrar("sem_excecao", excecoes == 0, f"{excecoes} elemento(s) {SELETOR_EXCECAO}")
        topo = sessao.avaliar(JS_TOPO.format(seletor=json.dumps(SELETOR_MAPA)))
        rotulo = f"{resolucao[0]}x{resolucao[1]}"
        if topo is None:
            conferencia.registrar("topo_do_mapa", None, "sem mapa nesta versão (o mapa entra no M5)")
        elif rotulo in RESOLUCOES_NOTEBOOK:
            conferencia.registrar("topo_do_mapa", topo <= TOPO_MAPA_MAX_PX, f"{topo} px (meta ≤ {TOPO_MAPA_MAX_PX})")
        else:
            conferencia.registrar("topo_do_mapa", None, f"{topo} px (meta só em 1366x768 e 1536x864)")
        corpo = self.navegador.texto("body") or ""
        for texto in passo.contem:
            conferencia.registrar("contem", texto in corpo, texto)
        for texto in passo.nao_contem:
            conferencia.registrar("nao_contem", texto not in corpo, texto)
        faixa = self.navegador.texto(SELETOR_FAIXA)
        resumo = self.navegador.capturar(self.saida / arquivo)
        faixa_depois = self.navegador.texto(SELETOR_FAIXA)
        depois = self.pilha.status()
        conferir_faixa(conferencia, faixa, [antes, depois], self.textos, self.rotulo_instante)
        conferencia.registrar("faixa_igual_durante_a_captura", faixa == faixa_depois,
                              "a faixa não mudou entre a leitura e a captura" if faixa == faixa_depois
                              else "a faixa mudou durante a captura")
        replay_antes, replay_depois = antes.get("replay") or {}, depois.get("replay") or {}
        if replay_antes.get("state") == "pausada":
            conferencia.registrar("cursor_estavel_na_pausa", replay_antes.get("cursor") == replay_depois.get("cursor"),
                                  f"antes {replay_antes.get('cursor')}, depois {replay_depois.get('cursor')}")
        captura = {
            "id": passo.id, "arquivo": arquivo, "descricao": passo.descricao, "url": self.url_base + passo.rota,
            "resolucao": rotulo, "horario": agora_iso(),
            "cursor": replay_depois.get("cursor"), "cursor_antes": replay_antes.get("cursor"),
            "estado": replay_depois.get("state"), "instante_simulado": replay_depois.get("instante_simulado_cursor"),
            "processamento": depois.get("processamento"),
            "amostra_exibida": amostra_exibida(faixa, self.textos), "faixa": " ".join((faixa or "").split())[:300],
            **resumo, **(extra or {}), "verificacoes": list(conferencia.itens),
        }
        self.capturas.append(captura)
        self.reprovadas += conferencia.reprovadas
        situacao = "ok" if conferencia.reprovadas == 0 else f"{conferencia.reprovadas} verificação(ões) reprovada(s)"
        informar(f"captura {arquivo}: cursor {captura['cursor']}, amostra exibida {captura['amostra_exibida']} — "
                 f"{situacao}")

    def executar_passo(self, passo: Passo, resolucao: tuple[int, int]) -> None:
        conferencia = Conferencia()
        self.abrir(passo, resolucao, conferencia)
        extra: dict = {}
        for acao in passo.acoes:
            tipo = acao["tipo"]
            if tipo == "clicar":
                clicou = self.navegador.clicar_botao(acao["texto"])
                conferencia.registrar("clicar", clicou, f"botão {acao['texto']!r}")
                time.sleep(1.0)
            elif tipo == "aguardar":
                time.sleep(float(acao["segundos"]))
            elif tipo == "capturar":
                intermediaria = Conferencia()
                intermediaria.itens.extend(conferencia.itens)
                self.capturar_e_conferir(passo, resolucao, nome_arquivo(passo, resolucao, acao["sufixo"]),
                                         intermediaria, {"etapa": acao["sufixo"]})
            elif tipo == "esperar_avanco":
                extra.update(self.esperar_avanco(float(acao.get("prazo_s", SEGUNDOS_POR_AMOSTRA + 40)), conferencia))
        self.capturar_e_conferir(passo, resolucao, nome_arquivo(passo, resolucao), conferencia, extra)

    def esperar_avanco(self, prazo_s: float, conferencia: Conferencia) -> dict:
        """Sem recarregar a página, espera a faixa mostrar a amostra seguinte (fragmento de 1 s; DEC-017)."""
        inicial = amostra_exibida(self.navegador.texto(SELETOR_FAIXA), self.textos)
        inicio = time.monotonic()
        avancou = inicial is not None and self.navegador.esperar(
            f"(() => {{ const e = document.querySelector({json.dumps(SELETOR_FAIXA)}); if (!e) return false; "
            f"const m = e.textContent.match({json.dumps(amostra_regex_js(self.textos))}); "
            f"return !!m && Number(m[1]) > {inicial or 0}; }})()", prazo_s, intervalo_s=0.5)
        final = amostra_exibida(self.navegador.texto(SELETOR_FAIXA), self.textos)
        sem_recarga = self.navegador.sessao.avaliar("window.__agCapturas === 'aberta'")
        conferencia.registrar("faixa_avancou", bool(avancou),
                              f"amostra {inicial} -> {final} em {time.monotonic() - inicio:.0f} s (prazo {prazo_s:g} s)")
        conferencia.registrar("sem_recarregar", bool(sem_recarga),
                              "marca da janela preservada: a página não foi recarregada" if sem_recarga
                              else "a página foi recarregada durante a espera")
        return {"amostra_inicial": inicial, "amostra_final": final,
                "segundos_ate_avancar": round(time.monotonic() - inicio, 1)}

    def executar_alvo(self, alvo: Alvo) -> None:
        self.esperar_alvo(alvo)
        pausou = False
        if alvo.pausar:
            dados = self.pedir("pausar")
            pausou = (dados.get("replay") or {}).get("state") == "pausada"
            if not pausou:
                raise ErroCaptura(f"pausar não foi aplicado no alvo {alvo.cursor}")
            cursor = (dados.get("replay") or {}).get("cursor")
            if cursor != alvo.cursor:
                informar(f"aviso: pausado no cursor {cursor}, não no alvo {alvo.cursor} (liberação entre a espera e a "
                         "pausa); as verificações usam o cursor do banco")
        try:
            for passo in alvo.passos:
                for resolucao in passo.resolucoes:
                    self.executar_passo(passo, resolucao)
        finally:
            if pausou:
                self.pedir("retomar")


def amostra_regex_js(textos) -> str:
    """O mesmo padrão de `amostra_exibida`, em sintaxe de RegExp do JavaScript (fonte para `String.match`)."""
    return re.escape(textos.AMOSTRA).replace(r"\{numero\}", r"(\d+)").replace(r"\{total\}", r"\d+")


# --------------------------------------------------------------------------------------------------
# Programa


def gravar_json(caminho: Path, dados: Mapping) -> None:
    caminho.write_bytes((json.dumps(dados, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def _argumentos(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Capturas de tela da UI por CDP sobre a pilha local real "
                                                 f"(schema {SCHEMA}; TUI-08, cap. 4 §4.10.4).")
    parser.add_argument("--roteiro", type=Path, default=ROTEIRO_PADRAO, help="roteiro JSON (padrão: %(default)s)")
    parser.add_argument("--saida", type=Path, help="pasta das capturas e do capturas.json (ex.: reports/evidencias/M2/ui)")
    parser.add_argument("--preparar", action="store_true",
                        help=f"recria o schema {SCHEMA} (migrações, preparação) e inicia uma reprodução nova")
    parser.add_argument("--navegador", choices=("auto", "chrome", "edge"), default="auto")
    parser.add_argument("--validar-roteiro", action="store_true", help="só confere o roteiro e sai")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):                     # console cp1252 do Windows: nunca falhar ao imprimir
        sys.stdout.reconfigure(errors="backslashreplace")
    args = _argumentos(argv)
    resultado: dict = {"ferramenta": "capturar_telas", "schema": SCHEMA}
    try:
        from src.ui.components import textos
        from src.ui.components.replay_bar import rotulo_instante

        roteiro_caminho = args.roteiro if args.roteiro.is_absolute() else (Path.cwd() / args.roteiro)
        roteiro = carregar_roteiro(roteiro_caminho, textos)
        passos = sum(len(passo.resolucoes) for alvo in roteiro.alvos for passo in alvo.passos)
        informar(f"roteiro: {len(roteiro.alvos)} alvo(s), cursores {[alvo.cursor for alvo in roteiro.alvos]}, "
                 f"{passos} abertura(s) de tela")
        if args.validar_roteiro:
            resultado.update(resultado="roteiro_valido", alvos=[alvo.cursor for alvo in roteiro.alvos])
            print(json.dumps(resultado, ensure_ascii=False))
            return SAIDA_OK
        if args.saida is None:
            raise ErroCaptura("--saida é obrigatória (ex.: reports/evidencias/M2/ui)")
        navegador_encontrado = localizar_navegador(args.navegador)
        if navegador_encontrado is None:
            raise NaoExecutada(f"nenhum navegador ({args.navegador}) encontrado: sem capturas; o marco usa só AppTest "
                               "(cap. 4 §4.10.4)")
    except NaoExecutada as aviso:
        informar(f"aviso: {aviso}")
        print(json.dumps({**resultado, "resultado": "nao_executada", "motivo": str(aviso)}, ensure_ascii=False))
        return SAIDA_AVISO
    except ErroCaptura as erro:
        informar(f"erro: {erro}")
        print(json.dumps({**resultado, "resultado": "erro", "motivo": str(erro)}, ensure_ascii=False))
        return SAIDA_ERRO

    saida = args.saida if args.saida.is_absolute() else (Path.cwd() / args.saida)
    inicio = agora_iso()
    pilha = navegador = execucao = None
    relatorio: dict = {}
    codigo = SAIDA_ERRO
    try:
        pilha = Pilha(sys.executable)
        logs = pilha.logs
        conferencia_inicial = conferir_pilha_de_trabalho_parada(pilha)
        logs.mkdir(parents=True, exist_ok=True)
        informar(f"pilha: banco {pilha.banco.nome}, schema {SCHEMA}; logs em {logs}")
        informar(f"pilha do schema {SCHEMA_DE_TRABALHO}: parada (lançador {conferencia_inicial['lancador']}; "
                 "nenhuma sessão de app, worker ou agendador no PostgreSQL)")
        if args.preparar:
            preparar_schema(pilha, roteiro)
        pilha.subir("worker", ["-m", "src.tasks.worker"], usuario=DONO, papel=PAPEL_PROCESSOS)
        pilha.subir("agendador", ["-m", "src.tasks.scheduler"], usuario=DONO, papel=PAPEL_PROCESSOS)
        if not esperar(lambda: pilha.status().get("processamento") == "ativo", PRAZO_WORKER_S, INTERVALO_STATUS_S):
            raise ErroCaptura(f"o worker não deu sinal de vida em {PRAZO_WORKER_S} s (veja {logs / 'worker.log'})")
        informar("worker: processamento ativo (sinal de vida no banco)")
        replay = pilha.status().get("replay")
        if args.preparar:
            dados = pilha.replay_ctl("iniciar", "--cenario", roteiro.cenario, "--aguardar", str(PRAZO_PEDIDO_S))
            replay = dados.get("replay") or {}
            informar(f"replay_ctl iniciar: {replay.get('replay_id')} em {replay.get('state')} "
                     f"(cursor {replay.get('cursor')})")
        elif replay is None or replay.get("state") not in ("executando", "pausada"):
            raise ErroCaptura(f"o schema {SCHEMA} não tem reprodução em andamento ou pausada: use --preparar")
        elif replay.get("state") == "pausada":
            replay = pilha.replay_ctl("retomar", "--aguardar", str(PRAZO_PEDIDO_S)).get("replay") or {}
            informar(f"replay_ctl retomar: {replay.get('state')} (cursor {replay.get('cursor')})")
        porta_app = porta_livre()
        pilha.subir("app", ["-m", "streamlit", "run", "src/ui/app.py", "--server.address", "127.0.0.1",
                            "--server.port", str(porta_app), "--server.headless", "true",
                            "--browser.gatherUsageStats", "false"], usuario=LOGIN_WEB_APP, papel=None)
        if not esperar(lambda: saude_do_app(porta_app) == "ok", PRAZO_HEALTH_S, 1.0):
            raise ErroCaptura(f"/_stcore/health não respondeu ok em {PRAZO_HEALTH_S} s (veja {logs / 'app.log'})")
        saude_inicio = saude_do_app(porta_app)
        informar(f"app: /_stcore/health = {saude_inicio} em http://127.0.0.1:{porta_app}")
        navegador = Navegador(navegador_encontrado[1], logs)
        informar(f"navegador: {navegador.versao} (headless, CDP na porta {navegador.porta})")
        saida.mkdir(parents=True, exist_ok=True)
        execucao = Execucao(pilha, navegador, porta_app, saida, textos, rotulo_instante)
        relatorio = {
            "ferramenta": "tools/capturar_telas.py", "tarefa": "TUI-08",
            "roteiro": {"arquivo": roteiro_caminho.resolve().relative_to(IMPLEMENT).as_posix()
                        if roteiro_caminho.resolve().is_relative_to(IMPLEMENT) else roteiro_caminho.name,
                        # bytes LF, como os manifestos (DEC-041): o mesmo hash com core.autocrlf=true
                        "sha256_lf": hashlib.sha256(roteiro_caminho.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
                        "descricao": roteiro.descricao},
            "inicio": inicio, "fim": None,
            "commit": informacoes_do_commit(),
            "versoes": {"python": platform.python_version(), "streamlit": versao_do_pacote("streamlit"),
                        "websockets": versao_do_pacote("websockets"), "navegador": navegador.versao,
                        "postgresql": conferencia_inicial["postgresql"]},
            "pilha": {
                "banco": pilha.banco.nome, "schema": SCHEMA, "preparada_nesta_execucao": args.preparar,
                "cenario": replay.get("scenario_id"), "preparacao": replay.get("preparation_id"),
                "replay_id": replay.get("replay_id"), "url_base": f"http://127.0.0.1:{porta_app}",
                "health": {"inicio": saude_inicio, "fim": None},
                "processos": {"worker": {"usuario": DONO, "papel": PAPEL_PROCESSOS},
                              "agendador": {"usuario": DONO, "papel": PAPEL_PROCESSOS},
                              "app": {"usuario": LOGIN_WEB_APP, "papel": None}},
                "pilha_de_trabalho_parada": {"schema": SCHEMA_DE_TRABALHO, **{k: v for k, v in
                                             conferencia_inicial.items() if k != "postgresql"}},
                "logs": f"%AQUAGRAPH_DIR_DADOS%\\capturas\\{logs.name} (fora do repositório)",
            },
        }
        for alvo in roteiro.alvos:
            execucao.executar_alvo(alvo)
        relatorio["pilha"]["health"]["fim"] = saude_do_app(porta_app)
        codigo = SAIDA_OK if execucao.reprovadas == 0 else SAIDA_REPROVADA
        resultado.update(resultado="aprovado" if execucao.reprovadas == 0 else "reprovado",
                         capturas=len(execucao.capturas), reprovadas=execucao.reprovadas, saida=str(saida))
    except NaoExecutada as aviso:
        informar(f"aviso: {aviso}")
        resultado.update(resultado="nao_executada", motivo=str(aviso))
        codigo = SAIDA_AVISO
    except (ErroCaptura, subprocess.TimeoutExpired, OSError) as erro:
        informar(f"erro: {erro}")
        resultado.update(resultado="erro", motivo=str(erro))
        codigo = SAIDA_ERRO
    except KeyboardInterrupt:
        informar("interrompido (Ctrl+C)")
        resultado.update(resultado="interrompida")
        codigo = SAIDA_ERRO
    except Exception as erro:                                   # noqa: BLE001 (banco ou falha inesperada: saída 2)
        informar(f"erro: {descrever_erro(erro)}")
        resultado.update(resultado="erro", motivo=descrever_erro(erro))
        codigo = SAIDA_ERRO
    finally:
        if relatorio and execucao is not None:                  # também em erro: nada de capturas.json antigo
            relatorio.update(fim=agora_iso(), capturas=execucao.capturas, reprovadas=execucao.reprovadas,
                             resultado=resultado.get("resultado", "erro"))
            if "motivo" in resultado:
                relatorio["motivo"] = resultado["motivo"]
            try:
                gravar_json(saida / "capturas.json", relatorio)
                informar(f"capturas.json gravado em {saida} ({len(execucao.capturas)} captura(s), "
                         f"{execucao.reprovadas} verificação(ões) reprovada(s); {relatorio['resultado']})")
            except OSError as erro:
                informar(f"aviso: capturas.json não gravado: {erro}")
        if navegador is not None:
            navegador.fechar()
        if pilha is not None:
            if "worker" in pilha.processos:
                try:                                            # o schema fica para inspeção, sem avançar sozinho
                    estado = (pilha.status().get("replay") or {}).get("state")
                    if estado == "executando":
                        pilha.replay_ctl("pausar", "--aguardar", str(PRAZO_PEDIDO_S))
                        informar("replay_ctl pausar: reprodução de capturas pausada ao terminar")
                except (ErroCaptura, subprocess.TimeoutExpired, OSError) as erro:
                    informar(f"aviso: não foi possível pausar a reprodução ao terminar: {erro}")
            pilha.encerrar()
    print(json.dumps(resultado, ensure_ascii=False))
    return codigo


if __name__ == "__main__":
    sys.exit(main())
