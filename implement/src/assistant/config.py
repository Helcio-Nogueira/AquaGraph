"""F09 (DEC-032, provisória): configuração do assistente por variáveis de ambiente e `.env` da raiz.

Variáveis (padrões entre parênteses):
- `AQUAGRAPH_ASSISTANT` — `on`/`off` (`off`). Desligado, o assistente responde só no modo roteirizado.
  O padrão é desligado porque o provedor padrão é em nuvem: enviar o contexto da tela para fora da máquina
  exige opção explícita (DEC-032).
- `AQUAGRAPH_LLM_PROVIDER` — `groq` ou `ollama` (`groq`).
- `AQUAGRAPH_LLM_URL` — base da API (`https://api.groq.com/openai/v1` para groq; `http://localhost:11434`
  para ollama, DEC-010).
- `AQUAGRAPH_LLM_MODEL` — (`openai/gpt-oss-120b` para groq; `nemotron-3-nano:4b` para ollama).
- `AQUAGRAPH_LLM_TIMEOUT_S` — segundos por requisição (20; limitado a 1–120).
- `AQUAGRAPH_LLM_TOOLS` — `on`/`off` (`on`): `off` não envia `tools` e pede a saída JSON alternativa.
- `AQUAGRAPH_LLM_API_KEY` — credencial do provedor. **Nunca** sai deste módulo: `load_settings` informa só
  `has_key`, e o cabeçalho de autorização é montado no momento da requisição por `api_key()`.

O `.env` é lido com um parser mínimo da biblioteca padrão (sem python-dotenv) e **não sobrescreve** variáveis já
definidas no ambiente. Linhas aceitas: `CHAVE=valor`, `export CHAVE=valor`, comentários `#` e aspas simples ou
duplas em volta do valor.
"""
import os
from pathlib import Path

ROOT_DOTENV = Path(__file__).resolve().parents[3] / ".env"
PROVIDERS = ("groq", "ollama")
DEFAULTS = {
    "groq": {"url": "https://api.groq.com/openai/v1", "model": "openai/gpt-oss-120b", "label": "IA (Groq)"},
    "ollama": {"url": "http://localhost:11434", "model": "nemotron-3-nano:4b", "label": "IA (Ollama)"},
}
TIMEOUT_DEFAULT_S = 20.0
TIMEOUT_RANGE_S = (1.0, 120.0)
KEY_VARIABLE = "AQUAGRAPH_LLM_API_KEY"
_loaded: set[Path] = set()


def parse_dotenv(text: str) -> dict[str, str]:
    """Pares `CHAVE=valor` de um `.env`; ignora linhas inválidas sem levantar exceção."""
    pairs: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        name, value = line.split("=", 1)
        name, value = name.strip(), value.strip()
        if not name or not all(char.isalnum() or char == "_" for char in name):
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
            value = value[1:-1]
        elif " #" in value:  # comentário no fim da linha (valor sem aspas)
            value = value.split(" #", 1)[0].rstrip()
        pairs[name] = value
    return pairs


def load_dotenv(path: Path | str | None = None, environ=None) -> list[str]:
    """Copia para `environ` (padrão `os.environ`) as variáveis do `.env` ainda não definidas.

    Devolve só os **nomes** aplicados (nunca valores). Arquivo ausente ou ilegível: nada muda.
    """
    target = os.environ if environ is None else environ
    try:
        text = Path(path or ROOT_DOTENV).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError):
        return []
    applied = []
    for name, value in parse_dotenv(text).items():
        if name not in target:
            target[name] = value
            applied.append(name)
    return applied


def _ensure_dotenv():
    path = ROOT_DOTENV.resolve()
    if path not in _loaded:
        _loaded.add(path)
        load_dotenv(path)


def _on(value: str | None, default: bool) -> bool:
    if value is None or not value.strip():
        return default
    return value.strip().lower() in ("on", "1", "true", "sim", "yes", "ligado")


def _timeout(value: str | None) -> float:
    try:
        seconds = float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return TIMEOUT_DEFAULT_S
    if seconds != seconds:  # NaN
        return TIMEOUT_DEFAULT_S
    low, high = TIMEOUT_RANGE_S
    return min(max(seconds, low), high)


def api_key(environ=None) -> str | None:
    """Credencial do provedor, lida no momento do uso. Não registrar, não exibir, não devolver para a interface."""
    if environ is None:
        _ensure_dotenv()
        environ = os.environ
    value = (environ.get(KEY_VARIABLE) or "").strip()
    return value or None


def load_settings(environ=None) -> dict:
    """{"enabled", "provider", "url", "model", "timeout_s", "tools", "has_key", "label"} — nunca a chave.

    Sem `environ`, lê o `.env` da raiz (uma vez por processo, sem sobrescrever) e depois `os.environ`.
    """
    if environ is None:
        _ensure_dotenv()
        environ = os.environ
    provider = (environ.get("AQUAGRAPH_LLM_PROVIDER") or "groq").strip().lower()
    if provider not in PROVIDERS:
        provider = "groq"
    defaults = DEFAULTS[provider]
    url = (environ.get("AQUAGRAPH_LLM_URL") or defaults["url"]).strip().rstrip("/")
    return {
        "enabled": _on(environ.get("AQUAGRAPH_ASSISTANT"), False),
        "provider": provider,
        "url": url,
        "model": (environ.get("AQUAGRAPH_LLM_MODEL") or defaults["model"]).strip(),
        "timeout_s": _timeout(environ.get("AQUAGRAPH_LLM_TIMEOUT_S")),
        "tools": _on(environ.get("AQUAGRAPH_LLM_TOOLS"), True),
        "has_key": api_key(environ) is not None,
        "label": defaults["label"],
    }
