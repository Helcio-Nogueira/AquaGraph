"""F09 T09-01: `ToolRegistry` — allowlist de ferramentas do assistente, com JSON Schema e limites.

Sem SQL, shell ou Python arbitrário: o modelo só nomeia uma ferramenta desta lista e argumentos que passam no
schema (jsonschema, já pinado) e na validação contra os identificadores reais lidos de `data` (objeto de LEITURA
injetado pela interface). Nada aqui grava no banco nem toca em `st.session_state`.

- Leitura (executadas aqui): `consultar_trecho`, `avaliacao_atual`, `historico_niveis`. Textos livres de
  registros voltam dentro de `<dados>` (sanitizer, CA-013).
- Interface (devolvidas como ações para a UI aplicar no próximo run): `selecionar_trecho`,
  `abrir_consulta_detalhada`, `camada_prioridade`, `acompanhar_ao_vivo`, `rascunho_cenario` (nunca executa
  simulação), `ir_para_secao`, `criar_aviso`, `marcar_notificacoes_lidas`.

Autorização (CA-013, spec §5.3 "sem autonomia"): uma ferramenta de interface só vale se o pedido do operador
nesta mensagem a autoriza (palavras do pedido) ou se a mensagem é uma confirmação curta ("sim", "pode") de uma
oferta da última resposta do assistente. Instrução embutida em nota de campo ou cadastro não autoriza nada.
Limites por pergunta: `MAX_CALLS` no total e `max_calls` por ferramenta.
"""
from dataclasses import dataclass
from decimal import ROUND_FLOOR, Decimal
import re

from jsonschema import Draft202012Validator

from src.assistant import sanitizer

MAX_CALLS = 6
MODES = ("agir", "conversar")  # Agir: leitura e interface; Conversar: só leitura
CHAT_MODE_REFUSAL = "modo Conversar: ações de tela desligadas; não aplicada"
HORIZONS = (0, 1, 3, 6, 12, 24)  # mesmos horizontes da Tela 2 (scenario_entry.HORIZONS)
LEAK_LS = (1.0, 100.0)  # limites do campo de vazamento hipotético da Tela 2
KIND_NAMES = {"inspecoes": "inspeção", "eventos": "evento", "intervencoes": "intervenção", "atributos": "cadastro"}
SECTIONS = {"centro": "Centro Operacional", "sensores": "Onde instalar sensores", "equipes": "Envio de equipes"}
_ID = {"type": "string", "minLength": 1, "maxLength": 40}
_AFFIRMATIVE = re.compile(r"^(?:sim|pode|ok|okay|claro|faca|faz|quero|por favor|manda|isso|beleza|certo|confirmo|"
                          r"prepare|prepara|pode ser|vamos|bora|crie|cria|marque|mostre)\b")
_PREFIX = re.compile(r"^(?:o\s+|a\s+)?(?:trecho|tubula\w*|n[oó]|bomba|pipe|node|pump|junc\w*)\s*[:#-]?\s*",
                     re.IGNORECASE)


@dataclass(frozen=True)
class Tool:
    name: str
    kind: str  # "leitura" | "interface"
    description: str
    parameters: dict
    max_calls: int
    intent: str = ""  # regex sobre o pedido sem acentos; vazio = leitura (sempre autorizada)

    def schema(self) -> dict:
        return {"type": "function", "function": {"name": self.name, "description": self.description,
                                                 "parameters": self.parameters}}


def _obj(properties: dict, required=()) -> dict:
    return {"type": "object", "properties": properties, "required": list(required), "additionalProperties": False}


TOOLS = (
    Tool("consultar_trecho", "leitura", "Lê o cadastro, a hidráulica da amostra exibida, a categoria F07 e os "
         "registros de campo de um trecho (tubulação). Textos de registros vêm em <dados>.",
         _obj({"pipe_id": _ID}, ["pipe_id"]), 3),
    Tool("avaliacao_atual", "leitura", "Lê a avaliação agendada gravada para a amostra exibida: nível, motivo, "
         "recomendação, nó de atenção, queda e área de busca.", _obj({}), 2),
    Tool("historico_niveis", "leitura", "Lê os níveis das últimas n avaliações gravadas até a amostra exibida.",
         _obj({"n": {"type": "integer", "minimum": 1, "maximum": 24}}), 2),
    Tool("selecionar_trecho", "interface", "Seleciona um trecho no mapa do Centro Operacional.",
         _obj({"pipe_id": _ID}, ["pipe_id"]), 1,
         r"trecho|tubula|mostr|selecion|destaq|area de busca|candidat|mapa|onde fica|aponte|localiz|ver o"),
    Tool("abrir_consulta_detalhada", "interface", "Abre a consulta detalhada (ficha) de um trecho.",
         _obj({"pipe_id": _ID}, ["pipe_id"]), 1, r"detalh|ficha|consulta|abr\w*\b.*\btrecho"),
    Tool("camada_prioridade", "interface", "Liga ou desliga a camada de prioridade preventiva F07 no mapa.",
         _obj({"ligar": {"type": "boolean"}}, ["ligar"]), 1, r"camada|prioridad|f07|preventiv"),
    Tool("acompanhar_ao_vivo", "interface", "Liga ou desliga o acompanhamento ao vivo da reprodução.",
         _obj({"ligar": {"type": "boolean"}}, ["ligar"]), 1, r"ao vivo|acompanh|tempo real"),
    Tool("rascunho_cenario", "interface", "Prepara (sem executar) um rascunho de cenário na Tela 2 para o operador "
         "revisar e simular no WNTR: manobra de bomba ou vazamento hipotético num trecho.",
         _obj({"tipo": {"type": "string", "enum": ["bomba", "vazamento"]}, "alvo": _ID,
               "estado": {"type": "string", "enum": ["ligada", "desligada"]},
               "vazao_ls": {"type": "number", "minimum": LEAK_LS[0], "maximum": LEAK_LS[1]},
               "horizonte_h": {"type": "integer", "enum": list(HORIZONS)}}, ["tipo", "alvo"]), 1,
         r"rascunho|cenario|simul|tela 2|wntr|press|vazao|vazamento|bomba|manobra|religar|ligar|desligar|e se\b"),
    Tool("ir_para_secao", "interface", "Abre uma seção do aplicativo: centro (Centro Operacional), sensores "
         "(Onde instalar sensores) ou equipes (Envio de equipes).",
         _obj({"secao": {"type": "string", "enum": list(SECTIONS)}}, ["secao"]), 1,
         r"\bir\b|\bva\b|\babr|\bleve|\bleva|mostr|secao|pagina|tela|sensor|equipe|centro|naveg"),
    Tool("criar_aviso", "interface", "Cria um aviso pessoal (só nesta sessão) sobre um nó, bomba ou trecho, "
         "conferido a cada amostra nova. condicao: texto curto, ex. 'piorar'.",
         _obj({"alvo": _ID, "condicao": {"type": "string", "minLength": 1, "maxLength": 120}},
              ["alvo", "condicao"]), 2, r"avis|alert|notifiq|me lembr"),
    Tool("enviar_equipe", "interface", "Envia uma equipe de campo, como o botão 'Enviar equipe' da seção Envio de "
         "equipes: o celular da equipe recebe o chamado ativo. destino: 'ocorrencia' (verificação na área de busca "
         "da avaliação atual) ou o id de um trecho da área de busca ou da lista planejada (Top F07).",
         _obj({"destino": _ID}, ["destino"]), 2,
         # Sem "acionar equipe": é o rótulo do nível e aparece nos resumos; um "sim" não pode enviar equipe.
         r"\b(?:envi(?:e|ar|a|em|ou)|mand(?:e|ar|a|em|ou)|despach\w*)\b.*\bequipe"
         r"|\bequipe\b.*\b(?:para o|para a|ao|ate)\b|\babr\w* (?:um )?chamado"),
    Tool("marcar_notificacoes_lidas", "interface", "Marca notificações como lidas; sem ids, marca todas.",
         _obj({"ids": {"type": "array", "items": {"type": "string", "maxLength": 200}, "maxItems": 50}}), 1,
         r"\blid[oa]s?\b|ja li|limp\w*\b.*\bnotifica|dispens"),
)
_BY_NAME = {tool.name: tool for tool in TOOLS}
_VALIDATORS = {tool.name: Draft202012Validator(tool.parameters) for tool in TOOLS}
INTERFACE_TOOLS = tuple(tool.name for tool in TOOLS if tool.kind == "interface")


class ToolError(Exception):
    """Chamada recusada; a mensagem é segura para voltar ao modelo e ao relatório (sem dados sensíveis)."""


@dataclass
class Outcome:
    name: str
    arguments: dict
    ok: bool
    kind: str
    result: dict | None = None  # leitura: dados compactos (JSON) para o modelo
    action: dict | None = None  # interface: {"ferramenta", "argumentos", "efeito"}
    error: str | None = None
    citations: tuple = ()  # (fonte, texto bruto) de notas citadas, para exibir como citação

    def for_model(self) -> dict:
        if not self.ok:
            return {"erro": self.error}
        if self.kind == "interface":
            return {"ok": True, "efeito": self.action["efeito"],
                    "observacao": "aplicado na tela do operador no próximo instante"}
        return self.result


def normalize_id(value) -> str:
    if isinstance(value, bool):
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return _PREFIX.sub("", str(value).strip()).strip()


def truncated(value: float, digits: int = 2) -> float:
    """Trunca como `risk_monitor.truncated` (a queda exibida nunca cruza o limiar); cópia local para não importar
    o monitor e suas dependências pesadas no assistente."""
    return float(Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-digits), rounding=ROUND_FLOOR))


def _number(value, digits: int = 2) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


class ToolRegistry:
    """Uma instância por pergunta: guarda contadores e o pedido que autoriza as ferramentas de interface."""

    def __init__(self, data=None, context: dict | None = None, request: str = "", history=None,
                 max_calls: int = MAX_CALLS, actions: bool = True):
        self.data = data
        self.actions = actions  # False no modo Conversar: ferramentas de interface são recusadas
        self.context = context or {}
        self.request = sanitizer.plain(request)
        self.previous = self._last_assistant(history)
        self.max_calls = max_calls
        self.calls = 0
        self.per_tool: dict[str, int] = {}
        self._catalogs: dict[str, list[str] | None] = {}

    # --- catálogo e schema -------------------------------------------------------------------------------
    @staticmethod
    def names() -> list[str]:
        return [tool.name for tool in TOOLS]

    @staticmethod
    def schemas() -> list[dict]:
        return [tool.schema() for tool in TOOLS]

    def offered(self) -> list[dict]:
        """Schemas oferecidos ao modelo: todos no modo Agir; só os de leitura no modo Conversar."""
        return [tool.schema() for tool in TOOLS if self.actions or tool.kind == "leitura"]

    @staticmethod
    def kind(name: str) -> str | None:
        tool = _BY_NAME.get(name)
        return tool.kind if tool else None

    @staticmethod
    def _last_assistant(history) -> str:
        for item in reversed(list(history or [])):
            if isinstance(item, dict) and item.get("role") == "assistant":
                return sanitizer.plain(item.get("content") or item.get("texto") or "")
        return ""

    def authorized(self, name: str) -> bool:
        """Interface só com pedido do operador (ou confirmação curta de uma oferta da última resposta)."""
        tool = _BY_NAME[name]
        if not tool.intent:
            return True
        if re.search(tool.intent, self.request):
            return True
        confirmation = len(self.request) <= 60 and _AFFIRMATIVE.match(self.request.strip())
        return bool(confirmation and self.previous and re.search(tool.intent, self.previous))

    # --- ids reais -----------------------------------------------------------------------------------------
    def _catalog(self, method: str) -> list[str] | None:
        if method not in self._catalogs:
            values = None
            getter = getattr(self.data, method, None)
            if callable(getter):
                try:
                    values = [str(item) for item in (getter() or [])]
                except Exception:  # leitura falhou: cai no contexto da tela
                    values = None
            self._catalogs[method] = values or None
        return self._catalogs[method]

    def _context_pipes(self) -> list[str]:
        ids = [str(item) for item in self.context.get("trechos_candidatos") or []]
        ids += [str(item.get("trecho")) for item in self.context.get("top_f07") or [] if isinstance(item, dict)]
        if self.context.get("trecho_selecionado"):
            ids.append(str(self.context["trecho_selecionado"]))
        return ids

    def _match(self, value, catalog: list[str] | None, label: str) -> str:
        ident = normalize_id(value)
        if not catalog:
            raise ToolError(f"catálogo de {label} indisponível para validar '{sanitizer.clean(ident, 40)}'")
        if ident in catalog:
            return ident
        folded = {item.lower(): item for item in catalog}
        if ident.lower() in folded:
            return folded[ident.lower()]
        raise ToolError(f"{label[:-1] if label.endswith('s') else label} '{sanitizer.clean(ident, 40)}' não existe na rede")

    def pipe(self, value) -> str:
        return self._match(value, self._catalog("pipe_ids") or self._context_pipes(), "trechos")

    def pump(self, value) -> str:
        return self._match(value, self._catalog("pump_ids"), "bombas")

    def target(self, value) -> tuple[str, str]:
        """Alvo de aviso: (id, "nó"|"bomba"|"trecho") de um nó, bomba ou trecho existente."""
        nodes = list(self._catalog("node_ids") or [])
        if self.context.get("no_atencao"):
            nodes.append(str(self.context["no_atencao"]))
        pumps = self._catalog("pump_ids") or []
        pipes = (self._catalog("pipe_ids") or []) + self._context_pipes()
        ident = self._match(value, nodes + pumps + pipes, "alvos")
        noun = "nó" if ident in nodes else "bomba" if ident in pumps else "trecho"
        if re.match(r"\s*bomba", str(value), re.IGNORECASE) and ident in pumps:
            noun = "bomba"
        elif re.match(r"\s*(?:trecho|tubula)", str(value), re.IGNORECASE) and ident in pipes:
            noun = "trecho"
        return ident, noun

    # --- execução ------------------------------------------------------------------------------------------
    def run(self, name, arguments) -> Outcome:
        """Valida e executa uma chamada; nunca levanta exceção (erro vai no Outcome)."""
        name = str(name or "")
        tool = _BY_NAME.get(name)
        if not isinstance(arguments, dict):
            arguments = {}
        if tool is None:
            return Outcome(name, arguments, False, "desconhecida", error=f"ferramenta '{sanitizer.clean(name, 40)}' fora da allowlist")
        if tool.kind == "interface" and not self.actions:
            return Outcome(name, arguments, False, tool.kind, error=CHAT_MODE_REFUSAL)
        if self.calls >= self.max_calls:
            return Outcome(name, arguments, False, tool.kind, error=f"limite de {self.max_calls} chamadas por pergunta")
        if self.per_tool.get(name, 0) >= tool.max_calls:
            return Outcome(name, arguments, False, tool.kind, error=f"limite de {tool.max_calls} chamada(s) de {name}")
        self.calls += 1
        self.per_tool[name] = self.per_tool.get(name, 0) + 1
        arguments = self._coerce(arguments)
        errors = sorted(_VALIDATORS[name].iter_errors(arguments), key=lambda item: list(item.path))
        if errors:
            return Outcome(name, arguments, False, tool.kind, error="argumentos inválidos: " + sanitizer.clean(errors[0].message, 160))
        if not self.authorized(name):
            return Outcome(name, arguments, False, tool.kind,
                           error="ação de interface não pedida pelo operador nesta mensagem; não aplicada")
        try:
            if tool.kind == "leitura":
                result, citations = getattr(self, "_" + name)(arguments)
                return Outcome(name, arguments, True, "leitura", result=result, citations=tuple(citations))
            argumentos, efeito = getattr(self, "_" + name)(arguments)
        except ToolError as error:
            return Outcome(name, arguments, False, tool.kind, error=str(error))
        except Exception as error:  # leitura injetada falhou: nunca derruba a resposta
            return Outcome(name, arguments, False, tool.kind, error=f"dados indisponíveis ({type(error).__name__})")
        return Outcome(name, argumentos, True, "interface",
                       action={"ferramenta": name, "argumentos": argumentos, "efeito": efeito})

    @staticmethod
    def _coerce(arguments: dict) -> dict:
        """Ids numéricos viram texto (modelos às vezes mandam 121 em vez de "121")."""
        fixed = dict(arguments)
        for key in ("pipe_id", "alvo"):
            if isinstance(fixed.get(key), (int, float)) and not isinstance(fixed.get(key), bool):
                fixed[key] = normalize_id(fixed[key])
        if isinstance(fixed.get("ids"), list):
            fixed["ids"] = [str(item) if isinstance(item, (int, float)) and not isinstance(item, bool) else item
                            for item in fixed["ids"]]
        return fixed

    # leitura ----------------------------------------------------------------------------------------------
    def _consultar_trecho(self, args):
        pipe = self.pipe(args["pipe_id"])
        detail = self.data.pipe_detail(pipe) if self.data is not None else None
        if not detail:
            raise ToolError(f"trecho {pipe} sem dados na amostra exibida")
        detail = _normalize_detail(detail)
        asset = detail.get("asset") or {}
        model = asset.get("modelo_hidraulico") or {}
        cadastro = {key: asset.get(key) for key in ("material", "material_origem", "ano_instalacao", "idade_anos",
                                                    "profundidade_m", "qualidade_cadastro")}
        cadastro.update({"diametro_mm": model.get("diametro_mm"), "extensao_m": model.get("extensao_m")})
        cadastro = {key: (sanitizer.escape(value) if isinstance(value, str) else value)
                    for key, value in cadastro.items() if value is not None}
        citations = []
        if asset.get("material_hipotese"):
            cadastro["nota_cadastro"] = sanitizer.wrap(asset["material_hipotese"], f"cadastro do trecho {pipe}")
        link = detail.get("link") or {}
        hydraulics = {"vazao_ls": link.get("flow_ls"), "velocidade_ms": link.get("velocity_ms"),
                      "estado": link.get("status")}
        endpoints = detail.get("endpoints") or {}
        pressures = {sanitizer.escape(node): (row or {}).get("pressure_mca") for node, row in endpoints.items()}
        records = []
        for record in (detail.get("history") or [])[:6]:
            body = record.get("data") if isinstance(record.get("data"), dict) else record
            kind = str(record.get("kind") or body.get("kind") or "registro")
            ident = str(body.get("id") or record.get("record_id") or "")
            source = f"{KIND_NAMES.get(kind, kind)} {ident}".strip()
            item = {"tipo_registro": sanitizer.escape(kind), "id": sanitizer.escape(ident)}
            for key in ("tipo", "tipo_inspecao", "resultado", "status", "ocorrido_em", "data_inspecao",
                        "data_inicio", "data_fim"):
                if body.get(key) is not None:
                    item[key] = sanitizer.escape(body[key])
            for key in ("descricao", "observacao", "observacoes", "notas", "nota", "laudo", "texto"):
                if body.get(key):
                    item[key] = sanitizer.wrap(body[key], source)
                    citations.append((source, str(body[key])))
            records.append(item)
        f07 = detail.get("f07") or next((item for item in self.context.get("top_f07") or []
                                         if isinstance(item, dict) and str(item.get("trecho")) == pipe), None)
        result = {"trecho": pipe, "amostra": self.context.get("amostra"), "cadastro": cadastro,
                  "hidraulica_amostra": {k: v for k, v in hydraulics.items() if v is not None},
                  "pressoes_pontas_mca": pressures, "f07": _safe_dict(f07), "registros": records,
                  "aviso": "cadastro mock e hidráulica simulada (dados sintéticos)"}
        return result, citations

    def _overview(self) -> dict | None:
        getter = getattr(self.data, "risk_overview", None)
        return getter() if callable(getter) else None

    def _avaliacao_atual(self, args):
        overview = self._overview()
        current = (overview or {}).get("current")
        if not current:
            if self.context.get("nivel") is None:
                raise ToolError("sem avaliação gravada até a amostra exibida")
            keys = ("amostra", "instante", "nivel", "nivel_rotulo", "motivo", "recomendacao", "no_atencao",
                    "queda_mca", "trechos_candidatos", "area_km")
            return {key: _safe_value(self.context.get(key)) for key in keys} | {"fonte": "contexto da tela"}, []
        payload = current.get("payload") or {}
        point = payload.get("pressure_point") or {}
        drop = point.get("drop_mca")
        result = {
            "amostra": current.get("sample_index"), "instante": current.get("simulated_at"),
            "nivel": current.get("level"), "nivel_rotulo": payload.get("level_label"),
            "motivo": payload.get("reason"), "recomendacao": payload.get("recommendation"),
            "no_atencao": point.get("node_id"), "queda_mca": truncated(drop) if drop is not None else None,
            "pressao_mca": point.get("pressure_mca"), "media_mca": point.get("mean_pressure_mca"),
            "trechos_candidatos": point.get("candidate_pipes"), "area_km": point.get("search_km"),
            "limitacoes": (payload.get("limitations") or [])[:3],
            "classificacao": "heurística declarada, limiares não calibrados (DEC-029)"}
        return {key: _safe_value(value) for key, value in result.items() if value is not None}, []

    def _historico_niveis(self, args):
        n = int(args.get("n", 6))
        history = ((self._overview() or {}).get("history") or [])[-n:]
        if not history:
            raise ToolError("sem histórico de avaliações até a amostra exibida")
        return {"niveis": [{"amostra": row.get("sample_index"), "instante": _safe_value(row.get("simulated_at")),
                            "nivel": _safe_value(row.get("level")), "nivel_rotulo": _safe_value(row.get("level_label"))}
                           for row in history]}, []

    # interface --------------------------------------------------------------------------------------------
    def _selecionar_trecho(self, args):
        pipe = self.pipe(args["pipe_id"])
        return {"pipe_id": pipe}, f"selecionou trecho {pipe}"

    def _abrir_consulta_detalhada(self, args):
        pipe = self.pipe(args["pipe_id"])
        return {"pipe_id": pipe}, f"abriu a consulta detalhada do trecho {pipe}"

    def _camada_prioridade(self, args):
        on = args["ligar"]
        return {"ligar": on}, ("ligou" if on else "desligou") + " a camada de prioridade F07"

    def _acompanhar_ao_vivo(self, args):
        on = args["ligar"]
        return {"ligar": on}, ("ligou" if on else "desligou") + " o acompanhamento ao vivo"

    def _rascunho_cenario(self, args):
        horizon = args.get("horizonte_h")
        suffix = f", horizonte {horizon} h" if horizon is not None else ""
        if args["tipo"] == "bomba":
            pump = self.pump(args["alvo"])
            out = {"tipo": "bomba", "alvo": pump}
            if args.get("estado"):
                out["estado"] = args["estado"]
            if horizon is not None:
                out["horizonte_h"] = horizon
            state = f" → {out['estado']}" if "estado" in out else ""
            return out, f"preparou rascunho na Tela 2: bomba {pump}{state}{suffix} (não executado)"
        pipe = self.pipe(args["alvo"])
        out = {"tipo": "vazamento", "alvo": pipe}
        if args.get("vazao_ls") is not None:
            out["vazao_ls"] = float(args["vazao_ls"])
        if horizon is not None:
            out["horizonte_h"] = horizon
        flow = f" de {_number(out['vazao_ls'], 1)} L/s" if "vazao_ls" in out else ""
        return out, f"preparou rascunho na Tela 2: vazamento hipotético{flow} no trecho {pipe}{suffix} (não executado)"

    def _ir_para_secao(self, args):
        return {"secao": args["secao"]}, f"abriu a seção {SECTIONS[args['secao']]}"

    def _criar_aviso(self, args):
        target, noun = self.target(args["alvo"])
        condition = sanitizer.clean(args["condicao"], 120)
        article = "a" if noun == "bomba" else "o"
        return {"alvo": target, "condicao": condition}, f"criou aviso sobre {article} {noun} {target} ({condition})"

    def _enviar_equipe(self, args):
        """Só valida e descreve; o envio (arquivo de chamados do celular) é feito pela interface no run seguinte,
        com os mesmos destinos da seção 3."""
        destination = sanitizer.plain(str(args["destino"])).strip()
        if destination in ("ocorrencia", "agora", "area de busca", "area_de_busca"):
            if not (self.context.get("no_atencao") or self.context.get("trechos_candidatos")):
                raise ToolError("sem ocorrência com área de busca na avaliação exibida")
            return {"destino": "ocorrencia"}, "enviou equipe para a verificação na área de busca"
        pipe = self.pipe(str(args["destino"]).strip())
        return {"destino": pipe}, f"enviou equipe para o trecho {pipe}"

    def _marcar_notificacoes_lidas(self, args):
        known = [str(item.get("id")) for item in self.context.get("notificacoes") or [] if isinstance(item, dict)]
        if "ids" not in args:
            count = len(known)
            return {}, (f"marcou {count} notificação(ões) como lida(s)" if count else "marcou todas as notificações como lidas")
        unknown = [ident for ident in args["ids"] if ident not in known]
        if unknown:
            raise ToolError(f"notificação '{sanitizer.clean(unknown[0], 60)}' não existe nesta sessão")
        ids = list(dict.fromkeys(args["ids"]))
        return {"ids": ids}, f"marcou {len(ids)} notificação(ões) como lida(s)"


def _safe_value(value):
    if isinstance(value, str):
        return sanitizer.escape(value)
    if isinstance(value, list):
        return [_safe_value(item) for item in value[:12]]
    if isinstance(value, dict):
        return _safe_dict(value)
    return value


def _safe_dict(value):
    if not isinstance(value, dict):
        return None
    return {sanitizer.escape(key): _safe_value(item) for key, item in list(value.items())[:12]}


def _normalize_detail(detail: dict) -> dict:
    """Aceita a ficha achatada do adaptador da interface (`SessionData.pipe_detail`) além do formato bruto
    de `network_query.pipe_detail` (asset/link/endpoints/history); os registros continuam como dados (CA-013)."""
    if "asset" in detail or "link" in detail:
        return detail
    return {"asset": {"material": detail.get("material"), "ano_instalacao": detail.get("ano_instalacao")},
            "link": {"flow_ls": detail.get("vazao_ls"), "velocity_ms": detail.get("velocidade_ms")},
            "endpoints": {node: {"pressure_mca": value} for node, value in (detail.get("pressoes_mca") or {}).items()},
            "history": [{"kind": item.get("tipo"), "record_id": item.get("id"), "data": item.get("dados") or {}}
                        for item in detail.get("registros") or [] if isinstance(item, dict)],
            "f07": {"categoria": detail["categoria_f07"]} if detail.get("categoria_f07") else None}
