"""F09 T09-01: clientes de modelo de linguagem atrás de uma interface única.

- `LocalLLMClient` (ABC, nome do plan.md mantido): `generate_response(messages, tools, **hints) -> LLMReply`.
  `messages` no formato de chat compatível com OpenAI; `tools` no formato OpenAI function calling.
- `OpenAICompatibleClient` (alias `GroqClient`, DEC-032): `POST {url}/chat/completions` com
  `Authorization: Bearer <chave>`, `tools` e `tool_choice: "auto"`. A chave é lida de `config.api_key()` no
  momento da requisição e não fica guardada no objeto; mensagens de erro são categorias fixas, sem corpo de
  resposta nem texto da exceção (que poderiam ecoar cabeçalhos).
- `OllamaClient` (DEC-010, atrás de `AQUAGRAPH_LLM_PROVIDER=ollama`): `POST {url}/api/chat`, sem streaming.
- `ScriptedClient`: entende pedidos por palavras-chave e chama as MESMAS ferramentas pelo `ToolRegistry`. É o modo
  de degradação (CA-011) e o cliente dos testes. Não usa rede.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
import json
import re

import requests

from src.assistant import config, prompts, sanitizer
from src.assistant.tools import HORIZONS, normalize_id


class LLMError(Exception):
    """Falha do provedor; `str()` é uma categoria segura para exibir e registrar (nunca contém a chave).

    `availability=True`: o provedor está fora de alcance (rede, tempo, credencial, limite, 5xx) — o serviço deixa
    de tentar por um intervalo. Falso: resposta malformada desta pergunta (a próxima pergunta tenta de novo).
    """

    def __init__(self, message: str, availability: bool = False):
        super().__init__(message)
        self.availability = availability


@dataclass
class ToolCall:
    name: str
    arguments: dict
    id: str = ""


@dataclass
class LLMReply:
    content: str = ""
    tool_calls: list = field(default_factory=list)


class LocalLLMClient(ABC):
    provider = "abstrato"
    model = ""

    @abstractmethod
    def generate_response(self, messages: list[dict], tools: list[dict], **hints) -> LLMReply:
        """Uma rodada do modelo: texto e/ou chamadas de ferramenta. Levanta `LLMError` em falha."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}(provider={self.provider!r}, model={self.model!r})"


LLMClient = LocalLLMClient


def _http_error(status: int) -> LLMError:
    if status in (401, 403):
        return LLMError(f"HTTP {status}: credencial recusada pelo provedor", True)
    if status == 429:
        return LLMError("HTTP 429: limite de uso do provedor", True)
    if status == 400:
        return LLMError("HTTP 400: requisição recusada pelo provedor (p.ex. chamada de ferramenta malformada)")
    if status >= 500:
        return LLMError(f"HTTP {status}: provedor indisponível", True)
    return LLMError(f"HTTP {status}: resposta inesperada do provedor")


def _post(session, url: str, payload: dict, headers: dict, timeout_s: float) -> dict:
    try:
        response = session.post(url, json=payload, headers=headers, timeout=timeout_s)
    except requests.ConnectTimeout:
        raise LLMError(f"tempo esgotado ao conectar ({timeout_s:g} s)", True) from None
    except requests.Timeout:
        raise LLMError(f"tempo esgotado ({timeout_s:g} s)", True) from None
    except requests.ConnectionError:
        raise LLMError("conexão recusada ou rede indisponível", True) from None
    except requests.RequestException:
        raise LLMError("falha de rede", True) from None
    if response.status_code != 200:
        raise _http_error(response.status_code)
    try:
        body = response.json()
    except ValueError:
        raise LLMError("resposta não é JSON válido") from None
    if not isinstance(body, dict):
        raise LLMError("resposta fora do formato esperado")
    return body


def _arguments(raw) -> dict:
    if raw in (None, ""):
        return {}
    if isinstance(raw, dict):
        return raw
    try:
        value = json.loads(raw)
    except (TypeError, ValueError):
        raise LLMError("argumentos de ferramenta não são JSON válido") from None
    if not isinstance(value, dict):
        raise LLMError("argumentos de ferramenta fora do formato esperado")
    return value


def _calls(raw_calls) -> list[ToolCall]:
    calls = []
    for index, raw in enumerate(raw_calls or []):
        function = (raw or {}).get("function") or {}
        name = function.get("name")
        if not isinstance(name, str) or not name:
            raise LLMError("chamada de ferramenta sem nome")
        calls.append(ToolCall(name, _arguments(function.get("arguments")), str(raw.get("id") or f"call_{index}")))
    return calls


class OpenAICompatibleClient(LocalLLMClient):
    """Groq (padrão) ou outro endpoint compatível com a API de chat da OpenAI."""

    provider = "groq"

    def __init__(self, url: str, model: str, timeout_s: float = config.TIMEOUT_DEFAULT_S, *, session=None,
                 key_provider=None, tools_enabled: bool = True):
        self.url = url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self.tools_enabled = tools_enabled
        self._session = session or requests
        self._key_provider = key_provider or config.api_key

    def generate_response(self, messages, tools, **hints) -> LLMReply:
        key = self._key_provider()
        if not key:
            raise LLMError("sem chave do provedor configurada", True)
        payload = {"model": self.model, "messages": messages, "temperature": 0.2, "max_completion_tokens": 1024}
        if "gpt-oss" in self.model:
            payload["reasoning_effort"] = "low"  # respostas curtas; reduz latência
        if tools and self.tools_enabled:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        body = _post(self._session, f"{self.url}/chat/completions", payload,
                     {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, self.timeout_s)
        try:
            message = body["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            raise LLMError("resposta fora do formato esperado") from None
        return LLMReply(str(message.get("content") or ""), _calls(message.get("tool_calls")))


GroqClient = OpenAICompatibleClient


class OllamaClient(LocalLLMClient):
    """Ollama local (DEC-010). Converte as mensagens de ferramenta do formato OpenAI para o do Ollama."""

    provider = "ollama"

    def __init__(self, url: str, model: str, timeout_s: float = config.TIMEOUT_DEFAULT_S, *, session=None,
                 tools_enabled: bool = True):
        self.url = url.rstrip("/")
        self.model = model
        self.timeout_s = timeout_s
        self.tools_enabled = tools_enabled
        self._session = session or requests

    @staticmethod
    def _convert(messages):
        names = {}
        converted = []
        for message in messages:
            item = {"role": message["role"], "content": message.get("content") or ""}
            if message.get("tool_calls"):
                item["tool_calls"] = []
                for call in message["tool_calls"]:
                    function = call["function"]
                    names[call.get("id")] = function["name"]
                    item["tool_calls"].append({"function": {"name": function["name"],
                                                            "arguments": _arguments(function.get("arguments"))}})
            if message["role"] == "tool":
                item["tool_name"] = names.get(message.get("tool_call_id"), "")
            converted.append(item)
        return converted

    def generate_response(self, messages, tools, **hints) -> LLMReply:
        payload = {"model": self.model, "messages": self._convert(messages), "stream": False,
                   "options": {"temperature": 0.2}}
        if tools and self.tools_enabled:
            payload["tools"] = tools
        body = _post(self._session, f"{self.url}/api/chat", payload, {"Content-Type": "application/json"},
                     self.timeout_s)
        message = body.get("message")
        if not isinstance(message, dict):
            raise LLMError("resposta fora do formato esperado")
        return LLMReply(str(message.get("content") or ""), _calls(message.get("tool_calls")))


def build_client(settings: dict, *, session=None, key_provider=None) -> tuple[LocalLLMClient | None, str | None]:
    """(cliente, motivo). Cliente None = modo roteirizado por configuração (desligado ou sem chave)."""
    if not settings.get("enabled"):
        return None, "assistente desligado por configuração (AQUAGRAPH_ASSISTANT=off)"
    if settings.get("provider") == "ollama":
        return OllamaClient(settings["url"], settings["model"], settings["timeout_s"], session=session,
                            tools_enabled=settings.get("tools", True)), None
    if not settings.get("has_key") and key_provider is None:
        return None, "sem chave do provedor (AQUAGRAPH_LLM_API_KEY)"
    return OpenAICompatibleClient(settings["url"], settings["model"], settings["timeout_s"], session=session,
                                  key_provider=key_provider, tools_enabled=settings.get("tools", True)), None


# --- modo roteirizado --------------------------------------------------------------------------------------
def _fmt(value, digits: int = 2) -> str:
    try:
        return f"{float(value):.{digits}f}".replace(".", ",")
    except (TypeError, ValueError):
        return str(value)


def _clock(value) -> str:
    text = str(value or "")
    match = re.search(r"T(\d{2}:\d{2})", text)
    return match.group(1) if match else text


def _find(pattern: str, text: str) -> str | None:
    match = re.search(pattern, text)
    return normalize_id(match.group(1)) if match else None


class ScriptedClient(LocalLLMClient):
    """Respostas por palavras-chave sobre o contexto e os resultados das ferramentas (sem rede, sem modelo).

    Primeira rodada: devolve as chamadas de ferramenta do pedido. Rodada seguinte (com `outcomes`): compõe o texto
    só com fatos do contexto e das ferramentas. Hints esperados: `question`, `context`, `outcomes`.
    """

    provider = "roteirizado"
    model = "roteirizado"

    def generate_response(self, messages, tools, **hints) -> LLMReply:
        question = str(hints.get("question") or "")
        context = hints.get("context") or {}
        outcomes = hints.get("outcomes") or []
        intent, calls = self.plan(question, context)
        if calls and not outcomes:
            return LLMReply("", [ToolCall(name, args, f"roteiro_{i}") for i, (name, args) in enumerate(calls)])
        return LLMReply(self.compose(intent, question, context, outcomes))

    # intenção -> chamadas -------------------------------------------------------------------------------
    def plan(self, question: str, context: dict) -> tuple[str, list[tuple[str, dict]]]:
        text = sanitizer.plain(question)
        pipe = _find(r"\btrecho\s+([\w-]*\d[\w-]*)", text) or _find(r"\btubulac\w*\s+([\w-]*\d[\w-]*)", text)
        node = _find(r"\bno\s+([\w-]*\d[\w-]*)", text)
        pump = _find(r"\bbomba\s+([\w-]*\d[\w-]*)", text)
        if re.search(r"\b(?:envi(?:e|ar|a|em|ou)|mand(?:e|ar|a|em|ou)|despach\w*)\b.*\bequipe", text):  # verbo de envio; "envio de equipes" é a seção
            return "acao", [("enviar_equipe", {"destino": pipe or "ocorrencia"})]
        if re.search(r"\blid[oa]s?\b|ja li", text):
            return "lidas", [("marcar_notificacoes_lidas", {})]
        if re.search(r"\bavis|\balert|me lembr", text):
            target = node or pump or pipe or context.get("no_atencao")
            condition = "chegar a Acionar equipe técnica" if "acionar" in text else "piorar"
            return ("aviso", [("criar_aviso", {"alvo": str(target), "condicao": condition})] if target else [])
        if prompts.is_future_hydraulic(question) or re.search(r"rascunho|cenario|simul", text):
            draft = self._draft(text, pump, pipe)
            return ("hidraulica" if prompts.is_future_hydraulic(question) else "rascunho",
                    [("rascunho_cenario", draft)] if draft else [])
        if re.search(r"area de busca|destaq|candidat", text):
            candidates = context.get("trechos_candidatos") or []
            return "area", [("selecionar_trecho", {"pipe_id": str(candidates[0])})] if candidates else []
        if pipe and re.search(r"detalh|ficha|consulta", text):
            return "trecho_acao", [("abrir_consulta_detalhada", {"pipe_id": pipe})]
        if pipe and re.search(r"selecion|mostr|aponte|no mapa|localiz", text):
            return "trecho_acao", [("selecionar_trecho", {"pipe_id": pipe})]
        if pipe:
            return "trecho", [("consultar_trecho", {"pipe_id": pipe})]
        if re.search(r"historico|evolu|ultimas avaliac|niveis", text):
            return "historico", [("historico_niveis", {"n": 6})]
        if re.search(r"por ?que|motivo|explic|caiu|queda|avaliac|nivel|situac|resum", text):
            return "avaliacao", [("avaliacao_atual", {})]
        if re.search(r"camada|prioridad|f07", text):
            off = bool(re.search(r"deslig|tir[ae]|remov|escond|ocult", text))
            return "acao", [("camada_prioridade", {"ligar": not off})]
        if re.search(r"ao vivo|acompanh", text):
            off = bool(re.search(r"deslig|parar|pare|para de|pausa", text))
            return "acao", [("acompanhar_ao_vivo", {"ligar": not off})]
        for key, pattern in (("sensores", r"sensor"), ("equipes", r"equipe"), ("centro", r"centro")):
            if re.search(pattern, text):
                return "acao", [("ir_para_secao", {"secao": key})]
        return "ajuda", []

    @staticmethod
    def _draft(text: str, pump: str | None, pipe: str | None) -> dict | None:
        horizon = re.search(r"(\d+)\s*h(?:oras?)?\b", text)
        extra = {"horizonte_h": int(horizon.group(1))} if horizon and int(horizon.group(1)) in HORIZONS else {}
        if pump:
            state = ("desligada" if re.search(r"deslig|parar|pare\b|deslg", text)
                     else "ligada" if re.search(r"ligar|ligad|acionar|religa", text) else None)
            return {"tipo": "bomba", "alvo": pump, **({"estado": state} if state else {}), **extra}
        if pipe and "vazamento" in text:
            flow = re.search(r"(\d+(?:[.,]\d+)?)\s*l\s?/\s?s", text)
            return {"tipo": "vazamento", "alvo": pipe, **extra,
                    **({"vazao_ls": float(flow.group(1).replace(",", "."))} if flow else {})}
        return None

    # resultados -> texto --------------------------------------------------------------------------------
    def compose(self, intent: str, question: str, context: dict, outcomes: list) -> str:
        done = [item for item in outcomes if item.ok]
        failed = [item for item in outcomes if not item.ok]
        effects = "; ".join(item.action["efeito"] for item in done if item.action)
        refusal = "; ".join(item.error for item in failed)
        if intent == "hidraulica":
            tail = (f" {draft_sentence(effects)}" if effects else
                    " Diga qual bomba (ex.: bomba 10) ou trecho com vazamento hipotético para eu preparar o rascunho.")
            return prompts.REFUSAL + tail + (f" Não preparei: {refusal}." if refusal else "")
        if intent == "rascunho":
            if effects:
                return draft_sentence(effects)
            return ("Para o rascunho, diga a bomba (ex.: bomba 10 desligada) ou o trecho do vazamento hipotético "
                    "(ex.: vazamento no trecho 121)." + (f" Não preparei: {refusal}." if refusal else ""))
        if intent == "area":
            candidates = context.get("trechos_candidatos") or []
            if not candidates:
                label = context.get("nivel_rotulo") or "sem avaliação"
                return f"A avaliação exibida ({label}) não tem área de busca com trechos candidatos."
            km = f", {_fmt(context['area_km'], 2)} km" if context.get("area_km") is not None else ""
            return (f"Área de busca do nó {context.get('no_atencao')}: trechos {', '.join(map(str, candidates))}{km}. "
                    + (f"Feito: {effects}. " if effects else "")
                    + "Queda de pressão não é vazamento confirmado: a verificação é em campo.")
        if intent == "avaliacao":
            facts = next((item.result for item in done if item.name == "avaliacao_atual"), None) or {}
            return self._assessment(facts, context)
        if intent == "historico":
            rows = next((item.result["niveis"] for item in done if item.name == "historico_niveis"), [])
            if not rows:
                return "Sem histórico de avaliações gravadas até a amostra exibida."
            parts = [f"{row.get('amostra')} ({_clock(row.get('instante'))}) {row.get('nivel_rotulo') or row.get('nivel')}"
                     for row in rows]
            return "Últimas avaliações gravadas: " + "; ".join(parts) + "."
        if intent == "trecho":
            item = next((item for item in done if item.name == "consultar_trecho"), None)
            return self._pipe(item) if item else f"Não consegui consultar o trecho: {refusal}."
        if intent in ("trecho_acao", "acao", "lidas", "aviso"):
            if effects:
                extra = " O aviso vale nesta sessão e é conferido a cada amostra nova." if intent == "aviso" else ""
                return f"Pronto. Na tela: {effects}.{extra}"
            if intent == "aviso" and not outcomes:
                return "Sobre qual nó, bomba ou trecho você quer o aviso? Ex.: “me avise se o nó 247 piorar”."
            return f"Não apliquei: {refusal}." if refusal else "Nada a aplicar."
        return ("Estou no modo roteirizado (sem modelo de linguagem). Posso explicar a avaliação atual, mostrar a "
                "área de busca, consultar um trecho (ex.: trecho 121), preparar rascunho de cenário para a Tela 2, "
                "criar um aviso ou marcar as notificações como lidas.")

    @staticmethod
    def _assessment(facts: dict, context: dict) -> str:
        def get(key):
            value = facts.get(key)
            return context.get(key) if value is None else value

        if get("nivel") is None:
            return "Não há avaliação gravada até a amostra exibida."
        sample, instant = get("amostra"), _clock(get("instante"))
        text = f"Amostra {sample} ({instant} simulado): **{get('nivel_rotulo') or get('nivel')}**. {get('motivo') or ''}"
        if get("trechos_candidatos"):
            text += f" Área de busca: trechos {', '.join(map(str, get('trechos_candidatos')))}."
        text += " Queda de pressão não é vazamento confirmado; limiares heurísticos, não calibrados."
        if get("recomendacao"):
            text += f" Recomendação gravada: {get('recomendacao')}"
        return _unescape(text)

    @staticmethod
    def _pipe(outcome) -> str:
        result = outcome.result
        pipe = result["trecho"]
        cadastro = result.get("cadastro") or {}
        parts = []
        if cadastro.get("material"):
            parts.append(f"{_unescape(cadastro['material'])} ({_unescape(cadastro.get('material_origem', '?'))})")
        if cadastro.get("ano_instalacao"):
            parts.append(f"instalado em {cadastro['ano_instalacao']}")
        if cadastro.get("qualidade_cadastro"):
            parts.append(f"cadastro {_unescape(cadastro['qualidade_cadastro'])}")
        text = f"Trecho {pipe}: " + (", ".join(parts) if parts else "sem cadastro visível") + "."
        hydraulics = result.get("hidraulica_amostra") or {}
        if hydraulics.get("vazao_ls") is not None:
            text += f" Na amostra {result.get('amostra')}: vazão {_fmt(hydraulics['vazao_ls'])} L/s registrada."
        f07 = result.get("f07") or {}
        if f07.get("categoria"):
            text += f" F07: categoria {_unescape(f07['categoria'])}."
        records = result.get("registros") or []
        if records:
            text += f" {len(records)} registro(s) de campo."
        quotes = [sanitizer.quote(raw, source) for source, raw in outcome.citations[:2]]
        if quotes:
            text += " " + " ".join(quotes) + "."
        return text


def draft_sentence(effect: str) -> str:
    """Frase do rascunho preparado, a partir do efeito ("preparou rascunho na Tela 2: …")."""
    detail = re.sub(r"^preparou rascunho na Tela 2:\s*", "", effect).replace(" (não executado)", "")
    return (f"Preparei o rascunho na Tela 2 para revisão ({detail}). A simulação só roda quando você clicar em "
            "Executar simulação.")


def _unescape(text) -> str:
    return str(text).replace("&quot;", '"').replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
