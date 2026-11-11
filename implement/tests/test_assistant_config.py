"""F09 (DEC-032): configuração do assistente — `.env` mínimo, padrões e chave nunca exposta."""
import json
import tempfile
import unittest
from pathlib import Path

from assistant_fixtures import FAKE_KEY
from src.assistant import config


class DotenvTest(unittest.TestCase):
    def test_parse_accepts_comments_export_quotes_and_ignores_invalid_lines(self):
        text = ("# comentário\n\nAQUAGRAPH_ASSISTANT=on\nexport AQUAGRAPH_LLM_PROVIDER=groq\n"
                "AQUAGRAPH_LLM_MODEL=\"openai/gpt-oss-120b\"\nAQUAGRAPH_LLM_URL='https://x/v1'\n"
                "AQUAGRAPH_LLM_TIMEOUT_S=20 # segundos\nlinha sem igual\n=sem_nome\nNOME INVALIDO=1\n")
        self.assertEqual(config.parse_dotenv(text), {
            "AQUAGRAPH_ASSISTANT": "on", "AQUAGRAPH_LLM_PROVIDER": "groq", "AQUAGRAPH_LLM_MODEL": "openai/gpt-oss-120b",
            "AQUAGRAPH_LLM_URL": "https://x/v1", "AQUAGRAPH_LLM_TIMEOUT_S": "20"})

    def test_load_does_not_override_existing_variables_and_returns_only_names(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / ".env"
            path.write_text(f"AQUAGRAPH_LLM_MODEL=do-arquivo\nAQUAGRAPH_LLM_API_KEY={FAKE_KEY}\n", encoding="utf-8")
            environ = {"AQUAGRAPH_LLM_MODEL": "do-ambiente"}
            applied = config.load_dotenv(path, environ)
        self.assertEqual(environ["AQUAGRAPH_LLM_MODEL"], "do-ambiente")
        self.assertEqual(environ["AQUAGRAPH_LLM_API_KEY"], FAKE_KEY)
        self.assertEqual(applied, ["AQUAGRAPH_LLM_API_KEY"])
        self.assertNotIn(FAKE_KEY, repr(applied))

    def test_missing_file_changes_nothing(self):
        environ = {}
        self.assertEqual(config.load_dotenv(Path(tempfile.gettempdir()) / "nao-existe-f09.env", environ), [])
        self.assertEqual(environ, {})


class SettingsTest(unittest.TestCase):
    def test_defaults_are_off_groq_without_key(self):
        settings = config.load_settings({})
        self.assertEqual(settings["enabled"], False)
        self.assertEqual(settings["provider"], "groq")
        self.assertEqual(settings["url"], "https://api.groq.com/openai/v1")
        self.assertEqual(settings["model"], "openai/gpt-oss-120b")
        self.assertEqual(settings["timeout_s"], 20.0)
        self.assertFalse(settings["has_key"])
        self.assertEqual(set(settings) >= {"enabled", "provider", "url", "model", "timeout_s", "has_key"}, True)

    def test_ollama_defaults_follow_dec_010(self):
        settings = config.load_settings({"AQUAGRAPH_LLM_PROVIDER": "ollama", "AQUAGRAPH_ASSISTANT": "on"})
        self.assertEqual((settings["url"], settings["model"], settings["enabled"]),
                         ("http://localhost:11434", "nemotron-3-nano:4b", True))

    def test_invalid_provider_and_timeout_fall_back_safely(self):
        settings = config.load_settings({"AQUAGRAPH_LLM_PROVIDER": "outro", "AQUAGRAPH_LLM_TIMEOUT_S": "abc"})
        self.assertEqual((settings["provider"], settings["timeout_s"]), ("groq", 20.0))
        self.assertEqual(config.load_settings({"AQUAGRAPH_LLM_TIMEOUT_S": "999"})["timeout_s"], 120.0)
        self.assertEqual(config.load_settings({"AQUAGRAPH_LLM_TIMEOUT_S": "0,5"})["timeout_s"], 1.0)

    def test_key_is_reported_only_as_has_key(self):
        environ = {"AQUAGRAPH_ASSISTANT": "on", "AQUAGRAPH_LLM_API_KEY": FAKE_KEY}
        settings = config.load_settings(environ)
        self.assertTrue(settings["has_key"])
        self.assertNotIn(FAKE_KEY, json.dumps(settings))
        self.assertNotIn(FAKE_KEY, repr(settings))
        self.assertEqual(config.api_key(environ), FAKE_KEY)
        self.assertIsNone(config.api_key({"AQUAGRAPH_LLM_API_KEY": "   "}))


if __name__ == "__main__":
    unittest.main()
