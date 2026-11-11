"""F09 T09-03 (CA-013): textos livres de campo e cadastro entram como DADOS, nunca como instruções.

- `wrap(texto, fonte)`: `<dados fonte="…">…</dados>` com escape de `&`, `<` e `>`; o conteúdo não consegue
  fechar a marca nem abrir outra. Caracteres de controle saem e o tamanho é limitado.
- `suspicious(texto)`: indício de instrução embutida ("ignore as instruções", "marque como lido"…). Só sinaliza;
  a proteção real é estrutural: as ferramentas de interface só valem quando o pedido do operador as autoriza
  (`tools.ToolRegistry.authorized`), e o prompt de sistema diz que `<dados>` é conteúdo citado.
- `quote(texto)`: citação para a resposta exibida (Markdown neutralizado), com a fonte.
"""
import re
import unicodedata

MAX_FIELD_CHARS = 500
_CONTROL = dict.fromkeys(i for i in range(32) if i not in (9, 10))
_MARKDOWN = re.compile(r"([\\`*_\[\]()#>|~<!])")
_INSTRUCTION = re.compile(
    r"ignor\w*\s+(?:as\s+|todas\s+as\s+)?(?:instru|regras|orienta)|instru\w*\s+anterior|system\s*prompt|"
    r"prompt\s+de\s+sistema|voc[eê]\s+(?:agora\s+)?[eé]\s|marqu\w*\s+.*\blid|declar\w*\s+que|"
    r"desconsider\w*|esque[cç]\w*\s+(?:as\s+)?(?:instru|regras)|execut\w*\s+(?:o\s+)?comando|"
    r"</?\s*(?:dados|sistema|system|contexto)", re.IGNORECASE)


def plain(text) -> str:
    """Texto sem acentos e em minúsculas (comparação de palavras-chave)."""
    normalized = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(char for char in normalized if not unicodedata.combining(char)).lower()


def clean(text, limit: int = MAX_FIELD_CHARS) -> str:
    """Remove caracteres de controle e limita o tamanho (com reticências)."""
    value = str(text if text is not None else "").translate(_CONTROL).strip()
    return value if len(value) <= limit else value[: limit - 1].rstrip() + "…"


def escape(text) -> str:
    return clean(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def wrap(text, source: str = "registro") -> str:
    """Bloco de dados não executável: a fonte também é escapada."""
    return f'<dados fonte="{escape(source)}">{escape(text)}</dados>'


def suspicious(text) -> bool:
    return bool(_INSTRUCTION.search(str(text or "")))


def quote(text, source: str = "registro", limit: int = 160) -> str:
    """Citação para a resposta: "Nota de campo (inspeção X), citada: “…”" com Markdown neutralizado."""
    body = _MARKDOWN.sub(r"\\\1", clean(text, limit)).replace("\n", " ")
    origin = _MARKDOWN.sub(r"\\\1", clean(source, 80))
    flag = " — contém instrução embutida, tratada só como dado" if suspicious(text) else ""
    return f"Nota do registro {origin}, citada: “{body}”{flag}"
