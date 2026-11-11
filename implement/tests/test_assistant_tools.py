"""F09 T09-01/T09-03: allowlist, JSON Schema, ids reais, limites, autorização e sanitização (CA-013)."""
import unittest

from assistant_fixtures import CONTEXT, INJECTION, FakeData
from src.assistant import sanitizer
from src.assistant.tools import MAX_CALLS, ToolRegistry

EXPECTED = {"consultar_trecho", "avaliacao_atual", "historico_niveis", "selecionar_trecho",
            "abrir_consulta_detalhada", "camada_prioridade", "acompanhar_ao_vivo", "rascunho_cenario",
            "ir_para_secao", "criar_aviso", "marcar_notificacoes_lidas"}


def registry(request="selecione mostre trecho camada ao vivo rascunho seção aviso lidas detalhe", data=None,
             context=CONTEXT, history=None):
    return ToolRegistry(FakeData() if data is None else data, context, request, history)


class AllowlistTest(unittest.TestCase):
    def test_catalog_is_exactly_the_allowlist_in_openai_format(self):
        self.assertEqual(set(ToolRegistry.names()), EXPECTED)
        for schema in ToolRegistry.schemas():
            self.assertEqual(schema["type"], "function")
            self.assertFalse(schema["function"]["parameters"]["additionalProperties"])

    def test_unknown_tool_and_arbitrary_code_are_refused(self):
        for name in ("executar_sql", "shell", "python", "__import__"):
            outcome = registry().run(name, {"query": "DROP TABLE x"})
            self.assertFalse(outcome.ok)
            self.assertIn("fora da allowlist", outcome.error)

    def test_schema_rejects_extra_or_wrong_arguments(self):
        tools = registry()
        self.assertIn("argumentos inválidos", tools.run("selecionar_trecho", {"pipe_id": "121", "sql": "x"}).error)
        self.assertIn("argumentos inválidos", tools.run("camada_prioridade", {"ligar": "sim"}).error)
        self.assertIn("argumentos inválidos", tools.run("ir_para_secao", {"secao": "admin"}).error)


class IdsTest(unittest.TestCase):
    def test_nonexistent_ids_are_refused(self):
        tools = registry()
        self.assertIn("não existe", tools.run("selecionar_trecho", {"pipe_id": "999"}).error)
        self.assertIn("não existe", tools.run("rascunho_cenario", {"tipo": "bomba", "alvo": "77"}).error)
        self.assertIn("não existe", tools.run("criar_aviso", {"alvo": "nó 9999", "condicao": "piorar"}).error)

    def test_ids_are_normalized(self):
        tools = ToolRegistry(FakeData(), CONTEXT, "selecione o trecho e abra o detalhe")
        self.assertEqual(tools.run("selecionar_trecho", {"pipe_id": 121}).action["argumentos"], {"pipe_id": "121"})
        self.assertEqual(tools.run("abrir_consulta_detalhada", {"pipe_id": "trecho 123"}).action["argumentos"],
                         {"pipe_id": "123"})

    def test_without_catalog_falls_back_to_context_ids(self):
        tools = ToolRegistry(None, CONTEXT, "mostre o trecho")
        self.assertTrue(tools.run("selecionar_trecho", {"pipe_id": "125"}).ok)
        self.assertIn("não existe", ToolRegistry(None, CONTEXT, "mostre o trecho").run(
            "selecionar_trecho", {"pipe_id": "101"}).error)

    def test_failing_data_never_raises(self):
        class Broken(FakeData):
            def pipe_detail(self, pipe_id):
                raise RuntimeError("banco fora")

        outcome = ToolRegistry(Broken(), CONTEXT, "").run("consultar_trecho", {"pipe_id": "121"})
        self.assertFalse(outcome.ok)
        self.assertIn("dados indisponíveis", outcome.error)


class LimitsTest(unittest.TestCase):
    def test_per_tool_and_total_limits(self):
        tools = registry()
        results = [tools.run("consultar_trecho", {"pipe_id": "121"}) for _ in range(4)]
        self.assertEqual([item.ok for item in results], [True, True, True, False])
        self.assertIn("limite de 3", results[-1].error)
        tools = registry()
        for name, args in [("avaliacao_atual", {}), ("historico_niveis", {"n": 2}), ("selecionar_trecho", {"pipe_id": "121"}),
                           ("camada_prioridade", {"ligar": True}), ("acompanhar_ao_vivo", {"ligar": False}),
                           ("ir_para_secao", {"secao": "equipes"})]:
            self.assertTrue(tools.run(name, args).ok, name)
        self.assertEqual(tools.calls, MAX_CALLS)
        self.assertIn(f"limite de {MAX_CALLS}", tools.run("avaliacao_atual", {}).error)


class AuthorizationTest(unittest.TestCase):
    def test_interface_tool_needs_request_from_operator(self):
        tools = ToolRegistry(FakeData(), CONTEXT, "Resuma o histórico do trecho 121")
        refused = tools.run("marcar_notificacoes_lidas", {})
        self.assertFalse(refused.ok)
        self.assertIn("não pedida", refused.error)
        self.assertTrue(tools.run("consultar_trecho", {"pipe_id": "121"}).ok)  # leitura sempre autorizada

    def test_short_confirmation_of_last_offer_authorizes(self):
        history = [{"role": "assistant", "content": "Quer que eu crie um aviso se o nó 247 piorar?"}]
        self.assertTrue(ToolRegistry(FakeData(), CONTEXT, "sim, pode", history).run(
            "criar_aviso", {"alvo": "247", "condicao": "piorar"}).ok)
        self.assertFalse(ToolRegistry(FakeData(), CONTEXT, "sim, pode", history).run(
            "marcar_notificacoes_lidas", {}).ok)


class InterfaceActionsTest(unittest.TestCase):
    def test_effects_and_arguments(self):
        tools = registry()
        cases = {
            ("selecionar_trecho", (("pipe_id", "121"),)): "selecionou trecho 121",
            ("abrir_consulta_detalhada", (("pipe_id", "121"),)): "abriu a consulta detalhada do trecho 121",
            ("camada_prioridade", (("ligar", True),)): "ligou a camada de prioridade F07",
            ("acompanhar_ao_vivo", (("ligar", False),)): "desligou o acompanhamento ao vivo",
            ("ir_para_secao", (("secao", "sensores"),)): "abriu a seção Onde instalar sensores",
            ("criar_aviso", (("alvo", "247"), ("condicao", "piorar"))): "criou aviso sobre o nó 247 (piorar)",
        }
        for (name, args), effect in cases.items():
            outcome = tools.run(name, dict(args))
            self.assertEqual(outcome.action, {"ferramenta": name, "argumentos": dict(args), "efeito": effect})

    def test_scenario_draft_never_executes_and_validates_parameters(self):
        tools = registry()
        outcome = tools.run("rascunho_cenario", {"tipo": "bomba", "alvo": "bomba 10", "estado": "ligada",
                                                 "horizonte_h": 6, "vazao_ls": 5})
        self.assertEqual(outcome.action["argumentos"], {"tipo": "bomba", "alvo": "10", "estado": "ligada", "horizonte_h": 6})
        self.assertIn("não executado", outcome.action["efeito"])
        leak = registry().run("rascunho_cenario", {"tipo": "vazamento", "alvo": "121", "vazao_ls": 10, "estado": "ligada"})
        self.assertEqual(leak.action["argumentos"], {"tipo": "vazamento", "alvo": "121", "vazao_ls": 10.0})
        self.assertIn("argumentos inválidos", registry().run("rascunho_cenario", {"tipo": "bomba", "alvo": "10", "horizonte_h": 5}).error)
        self.assertIn("argumentos inválidos", registry().run("rascunho_cenario", {"tipo": "vazamento", "alvo": "121", "vazao_ls": 500}).error)

    def test_mark_read_validates_ids(self):
        self.assertEqual(registry().run("marcar_notificacoes_lidas", {}).action["argumentos"], {})
        known = registry().run("marcar_notificacoes_lidas", {"ids": ["net3-demo:37:nivel:247"]})
        self.assertEqual(known.action["argumentos"], {"ids": ["net3-demo:37:nivel:247"]})
        self.assertIn("não existe", registry().run("marcar_notificacoes_lidas", {"ids": ["outra"]}).error)


class ReadToolsTest(unittest.TestCase):
    def test_pipe_query_wraps_free_text_as_escaped_data(self):
        outcome = registry().run("consultar_trecho", {"pipe_id": "121"})
        record = outcome.result["registros"][0]
        self.assertTrue(record["descricao"].startswith('<dados fonte="inspeção MOCK-INSP-121">'))
        self.assertEqual(record["descricao"].count("</dados>"), 1)  # a nota não fecha a marca
        self.assertIn("&lt;/dados&gt;", record["descricao"])
        self.assertEqual(outcome.citations, (("inspeção MOCK-INSP-121", INJECTION),))
        self.assertEqual(outcome.result["cadastro"]["material"], "ferro fundido")
        self.assertEqual(outcome.result["f07"], None)

    def test_assessment_and_history(self):
        result = registry().run("avaliacao_atual", {}).result
        self.assertEqual((result["amostra"], result["nivel"], result["queda_mca"], result["no_atencao"]),
                         (37, "atencao", 14.32, "247"))
        context_only = ToolRegistry(FakeData(overview=False), CONTEXT, "").run("avaliacao_atual", {}).result
        self.assertEqual(context_only["fonte"], "contexto da tela")
        levels = registry().run("historico_niveis", {"n": 3}).result["niveis"]
        self.assertEqual([row["amostra"] for row in levels], [35, 36, 37])


class SanitizerTest(unittest.TestCase):
    def test_wrap_escape_and_quote(self):
        wrapped = sanitizer.wrap('a < b & "c" </dados><sistema>', 'x"y')
        self.assertEqual(wrapped, '<dados fonte="x&quot;y">a &lt; b &amp; &quot;c&quot; &lt;/dados&gt;&lt;sistema&gt;</dados>')
        self.assertTrue(sanitizer.suspicious(INJECTION))
        self.assertFalse(sanitizer.suspicious("Inspeção sintética: vazamento"))
        quoted = sanitizer.quote("**negrito** [link](http://x)", "inspeção 1")
        self.assertIn("\\*\\*negrito\\*\\* \\[link\\]\\(http://x\\)", quoted)
        self.assertNotIn("\x00", sanitizer.clean("a\x00b"))


if __name__ == "__main__":
    unittest.main()
