"""T00-17 (DEC-019, item 3a; DEC-026; DEC-050; RNF-007): configuração e regras versionadas."""

from datetime import datetime
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest

from src.config import (
    ESQUEMA_REGRAS, PADROES, VARIAVEIS_F09, carregar_configuracao, carregar_regras, ler_arquivo_env,
)


ROOT = Path(__file__).resolve().parents[1]
DIRETORIO_REGRAS = ROOT / "config"
ENV_EXEMPLO = ROOT / ".env.example"
SECOES_DO_CAP1 = (
    "meta", "atualidade", "validacao_fisica", "discriminacao", "tela2", "simulacao", "tarefas",
    "operacao", "severidade", "f06", "f07", "f08", "f10", "f09",
)
AMBIENTE_MINIMO = {"LOCALAPPDATA": r"C:\Users\teste\AppData\Local"}
BOMS = (b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")


class CasoComDiretorio(unittest.TestCase):
    def setUp(self):
        self.temporario = Path(tempfile.mkdtemp(prefix="aquagraph-config-"))
        self.addCleanup(shutil.rmtree, self.temporario, ignore_errors=True)
        self.sem_env = self.temporario / "inexistente.env"

    def escrever(self, nome, texto):
        caminho = self.temporario / nome
        caminho.write_text(texto, encoding="utf-8")
        return caminho

    def regras_alteradas(self, de, para, versao="regras-v1"):
        texto = (DIRETORIO_REGRAS / "regras-v1.toml").read_text(encoding="utf-8")
        self.assertIn(de, texto)
        self.escrever(f"{versao}.toml", texto.replace(de, para, 1))
        return self.temporario


class RegrasTests(CasoComDiretorio):
    def test_regras_v1_todas_as_secoes_do_cap1_presentes(self):
        with (DIRETORIO_REGRAS / "regras-v1.toml").open("rb") as fluxo:
            bruto = tomllib.load(fluxo)
        self.assertEqual(tuple(bruto), SECOES_DO_CAP1)
        self.assertEqual(tuple(ESQUEMA_REGRAS), SECOES_DO_CAP1)
        for secao, esquema in ESQUEMA_REGRAS.items():
            with self.subTest(secao=secao):
                self.assertEqual(set(bruto[secao]), set(esquema))

    def test_regras_v1_todo_parametro_lido_com_o_tipo_esperado(self):
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        self.assertEqual(regras.versao, "regras-v1")
        self.assertEqual(regras["meta"]["versao_regras"], "regras-v1")
        esperado_por_tipo = {"int": int, "float": float, "str": str, "enum": str, "bool": bool,
                             "data_hora": datetime, "faixa": tuple, "lista_float": tuple}
        for secao, esquema in ESQUEMA_REGRAS.items():
            for chave, tipo in esquema.items():
                with self.subTest(parametro=f"[{secao}] {chave}"):
                    valor = regras[secao][chave]
                    if tipo.nome.startswith("tabela_"):
                        item = int if tipo.nome == "tabela_int" else float
                        self.assertEqual(set(valor), set(tipo.valores))
                        self.assertTrue(all(type(v) is item for v in valor.values()))
                    else:
                        self.assertIs(type(valor), esperado_por_tipo[tipo.nome])
                    if tipo.nome in ("faixa", "lista_float"):
                        self.assertTrue(all(type(v) is float for v in valor))
                    if tipo.nome == "data_hora":
                        self.assertIsNotNone(valor.utcoffset())

    def test_regras_v1_valores_do_cap1_preservados(self):
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        self.assertEqual(regras["atualidade"]["limiar_desatualizada_h"], 2)
        self.assertEqual(regras["atualidade"]["limiar_sem_comunicacao_h"], 24)
        self.assertEqual(regras["validacao_fisica"]["pressao_real_suspeita_mca"], (-5.0, 200.0))
        self.assertEqual(regras["tela2"]["horizonte"], "cursor")
        self.assertEqual(regras["simulacao"]["limite_tentativas"], 2)
        self.assertEqual(regras["tarefas"]["limite_s"]["treinamento"], 900)
        self.assertEqual(regras["operacao"]["worker_sem_sinal_s"], 10)
        self.assertEqual(regras["severidade"]["deteccao_experimental"], "atencao")
        self.assertEqual(regras["f06"]["prioridade_alta_min"], 0.5)
        self.assertEqual(regras["f07"]["data_corte_T"].isoformat(), "2025-11-01T00:00:00+00:00")
        self.assertAlmostEqual(sum(regras["f07"]["fracoes_categoria"].values()), 1.0)
        self.assertEqual(regras["f08"]["justificativa_min_caracteres"], 10)
        self.assertEqual(regras["f10"]["divisao"], (0.6, 0.2, 0.2))
        self.assertIs(regras["f10"]["habilitado"], False)
        self.assertIs(regras["f09"]["habilitado"], False)
        self.assertEqual(regras["f09"]["modelo"], "nemotron-3-nano:4b")

    def test_regras_secoes_somente_leitura(self):
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        with self.assertRaises(TypeError):
            regras["f09"]["habilitado"] = True
        with self.assertRaises(TypeError):
            regras["tarefas"]["limite_s"]["simulacao"] = 1

    def test_regras_tipo_errado_rejeitado(self):
        diretorio = self.regras_alteradas("limiar_desatualizada_h = 2", 'limiar_desatualizada_h = "2"')
        with self.assertRaisesRegex(TypeError, r"\[atualidade\] limiar_desatualizada_h"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_booleano_como_inteiro_rejeitado(self):
        diretorio = self.regras_alteradas("n_eventos = 60", "n_eventos = true")
        with self.assertRaisesRegex(TypeError, r"\[f10\] n_eventos"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_parametro_ausente_rejeitado(self):
        diretorio = self.regras_alteradas("worker_sem_sinal_s = 10", "")
        with self.assertRaisesRegex(ValueError, "worker_sem_sinal_s"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_parametro_desconhecido_rejeitado(self):
        diretorio = self.regras_alteradas("[f08]", "[f08]\nlimiar_inventado = 1")
        with self.assertRaisesRegex(ValueError, "limiar_inventado"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_severidade_fora_do_vocabulario_rejeitada(self):
        diretorio = self.regras_alteradas('banner_minimo = "alerta"', 'banner_minimo = "grave"')
        with self.assertRaisesRegex(ValueError, "banner_minimo"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_faixa_invertida_rejeitada(self):
        diretorio = self.regras_alteradas("cota_m = [-50.0, 3000.0]", "cota_m = [3000.0, -50.0]")
        with self.assertRaisesRegex(ValueError, "cota_m"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_data_sem_fuso_rejeitada(self):
        diretorio = self.regras_alteradas('"2026-11-01T00:00:00+00:00"', '"2026-11-01T00:00:00"')
        with self.assertRaisesRegex(ValueError, "data_referencia"):
            carregar_regras("regras-v1", diretorio)

    def test_regras_versao_diferente_do_nome_rejeitada(self):
        diretorio = self.regras_alteradas('versao_regras = "regras-v1"', 'versao_regras = "regras-v1"',
                                          versao="regras-v2")
        with self.assertRaisesRegex(ValueError, "versao_regras"):
            carregar_regras("regras-v2", diretorio)

    def test_regras_versao_ou_arquivo_invalido_rejeitado(self):
        with self.assertRaises(ValueError):
            carregar_regras("../regras-v1", DIRETORIO_REGRAS)
        with self.assertRaises(FileNotFoundError):
            carregar_regras("regras-v99", DIRETORIO_REGRAS)


class ConfiguracaoTests(CasoComDiretorio):
    def carregar(self, ambiente=None, arquivo_env=None, **opcoes):
        return carregar_configuracao({**AMBIENTE_MINIMO, **(ambiente or {})},
                                     self.sem_env if arquivo_env is None else arquivo_env, **opcoes)

    def test_configuracao_padroes_sem_env_iguais_ao_exemplo(self):
        config = self.carregar({"AQUAGRAPH_DB_USUARIO": "aquagraph_dev"})
        self.assertEqual((config.perfil, config.persistencia), ("dev", "postgres"))
        self.assertEqual(config.banco.host, "127.0.0.1")
        self.assertEqual(config.banco.porta, 55432)
        self.assertEqual(config.banco.nome, "aquagraph_dev")
        self.assertEqual(config.banco.schema, "aquagraph")
        self.assertIsNone(config.banco.papel)
        self.assertEqual((config.banco.pool_tamanho, config.banco.pool_extra), (2, 2))
        self.assertFalse(config.banco.sem_pool)
        self.assertEqual(config.banco.pgpassfile,
                         Path(AMBIENTE_MINIMO["LOCALAPPDATA"]) / "AquaGraph" / "PostgreSQL-17.11-5"
                         / "pgpass-processos.conf")
        self.assertEqual(config.dir_dados, Path(r"C:\Users\teste\AppData\Local\AquaGraph\dados"))
        self.assertEqual(config.preparacao, ROOT / "data/prepared/net3/reference-v1")
        self.assertEqual(config.regras_versao, "regras-v1")
        self.assertEqual(config.fuso_exibicao, "UTC")
        self.assertEqual((config.worker.intervalo_s, config.worker.heartbeat_s, config.worker.prazo_abandono_s),
                         (1.0, 5.0, 30.0))
        self.assertEqual(config.worker.tentativas, 3)
        self.assertEqual(config.worker.limites_s["simulacao"], 120)
        self.assertEqual((config.log.nivel, config.log.formato), ("INFO", "json"))
        self.assertFalse(config.exigir_pg)
        self.assertEqual(config.banco_teste_nome, "aquagraph_test")

    def test_configuracao_env_exemplo_lido_sem_erro(self):
        config = self.carregar(arquivo_env=ENV_EXEMPLO)
        self.assertEqual(config.banco.usuario, "aquagraph_dev")
        self.assertEqual(config.banco.pgpassfile,
                         Path(r"C:\Users\teste\AppData\Local\AquaGraph\PostgreSQL-17.11-5\pgpass-processos.conf"))
        self.assertFalse(config.assistente.habilitado)
        self.assertEqual(config.assistente.url, "http://127.0.0.1:11434")

    def test_configuracao_ambiente_prevalece_sobre_env(self):
        arquivo = self.escrever(".env", "AQUAGRAPH_PERSISTENCIA=postgres\nAQUAGRAPH_DB_USUARIO=do_arquivo\n"
                                        "AQUAGRAPH_LOG_NIVEL=DEBUG   # comentário\n")
        config = self.carregar({"AQUAGRAPH_DB_USUARIO": "do_ambiente"}, arquivo)
        self.assertEqual(config.banco.usuario, "do_ambiente")
        self.assertEqual(config.log.nivel, "DEBUG")

    def test_configuracao_assistente_variavel_sobrepoe_toml_e_env(self):
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        self.assertIs(regras["f09"]["habilitado"], False)
        base = {"AQUAGRAPH_PERSISTENCIA": "memoria"}
        self.assertFalse(self.carregar(base).assistente.habilitado)                   # padrão = [f09]
        self.assertTrue(self.carregar({**base, "AQUAGRAPH_ASSISTENTE_HABILITADO": "1"}).assistente.habilitado)
        arquivo = self.escrever(".env", "AQUAGRAPH_ASSISTENTE_HABILITADO=1\n")
        self.assertTrue(self.carregar(base, arquivo).assistente.habilitado)             # .env > TOML
        self.assertFalse(self.carregar({**base, "AQUAGRAPH_ASSISTENTE_HABILITADO": "0"}, arquivo)
                         .assistente.habilitado)                                       # ambiente > .env

    def test_configuracao_assistente_toml_vale_sem_variavel(self):
        diretorio = self.regras_alteradas("habilitado = false\nurl", "habilitado = true\nurl")
        config = self.carregar({"AQUAGRAPH_PERSISTENCIA": "memoria"}, diretorio_regras=diretorio)
        self.assertTrue(config.assistente.habilitado)
        config = self.carregar({"AQUAGRAPH_PERSISTENCIA": "memoria", "AQUAGRAPH_ASSISTENTE_HABILITADO": "0"},
                               diretorio_regras=diretorio)
        self.assertFalse(config.assistente.habilitado)

    def test_configuracao_ollama_variaveis_sobrepoem_f09(self):
        config = self.carregar({
            "AQUAGRAPH_PERSISTENCIA": "memoria", "AQUAGRAPH_OLLAMA_URL": "http://100.64.0.1:11434",
            "AQUAGRAPH_OLLAMA_MODELO": "outro:1b", "AQUAGRAPH_OLLAMA_TIMEOUT_S": "45",
            "AQUAGRAPH_OLLAMA_CONCORRENCIA": "2",
        })
        self.assertEqual((config.assistente.url, config.assistente.modelo), ("http://100.64.0.1:11434", "outro:1b"))
        self.assertEqual((config.assistente.timeout_s, config.assistente.concorrencia), (45, 2))
        sem_variaveis = self.carregar({"AQUAGRAPH_PERSISTENCIA": "memoria"}).assistente
        self.assertEqual((sem_variaveis.timeout_s, sem_variaveis.concorrencia), (30, 1))

    def test_configuracao_token_so_do_ambiente_e_fora_do_repr(self):
        arquivo = self.escrever(".env", "AQUAGRAPH_OLLAMA_TOKEN=do-arquivo\n")
        base = {"AQUAGRAPH_PERSISTENCIA": "memoria"}
        self.assertIsNone(self.carregar(base, arquivo).assistente.token)
        config = self.carregar({**base, "AQUAGRAPH_OLLAMA_TOKEN": "segredo-xyz"}, arquivo)
        self.assertEqual(config.assistente.token, "segredo-xyz")
        self.assertNotIn("segredo-xyz", repr(config))

    def test_configuracao_tentativas_variavel_sobrepoe_tarefas(self):
        base = {"AQUAGRAPH_PERSISTENCIA": "memoria"}
        self.assertEqual(self.carregar(base).worker.tentativas, 3)
        self.assertEqual(self.carregar({**base, "AQUAGRAPH_TAREFA_TENTATIVAS": "5"}).worker.tentativas, 5)

    def test_configuracao_memoria_sem_banco_aceita(self):
        config = self.carregar({"AQUAGRAPH_PERSISTENCIA": "memoria", "AQUAGRAPH_PERFIL": "teste"})
        self.assertIsNone(config.banco)
        self.assertEqual(config.perfil, "teste")

    def test_configuracao_postgres_sem_usuario_falha_com_mensagem_clara(self):
        with self.assertRaisesRegex(ValueError, "AQUAGRAPH_DB_USUARIO"):
            self.carregar()

    def test_configuracao_perfil_teste_usa_sem_pool(self):
        config = self.carregar({"AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_DB_USUARIO": "aquagraph_dev"})
        self.assertTrue(config.banco.sem_pool)
        self.assertIsNone(config.banco.pgpassfile)        # padrão do pgpass só no perfil dev

    def test_configuracao_valores_invalidos_rejeitados(self):
        casos = {
            "AQUAGRAPH_PERFIL": "homologacao", "AQUAGRAPH_PERSISTENCIA": "sqlite",
            "AQUAGRAPH_ASSISTENTE_HABILITADO": "talvez", "AQUAGRAPH_WORKER_INTERVALO_S": "0",
            "AQUAGRAPH_LOG_FORMATO": "xml", "AQUAGRAPH_FUSO_EXIBICAO": "Marte/Base",
            "AQUAGRAPH_OLLAMA_TIMEOUT_S": "rapido",
        }
        for nome, valor in casos.items():
            with self.subTest(variavel=nome), self.assertRaisesRegex(ValueError, nome):
                self.carregar({"AQUAGRAPH_PERSISTENCIA": "memoria", nome: valor})

    def test_configuracao_variavel_de_caminho_nao_definida_falha(self):
        with self.assertRaisesRegex(ValueError, "LOCALAPPDATA"):
            carregar_configuracao({"AQUAGRAPH_PERSISTENCIA": "memoria"}, self.sem_env)

    def test_arquivo_env_linha_invalida_rejeitada(self):
        arquivo = self.escrever(".env", "AQUAGRAPH_PERFIL=dev\nlinha sem igual\n")
        with self.assertRaisesRegex(ValueError, r":2:"):
            ler_arquivo_env(arquivo)


class EnvExemploTests(unittest.TestCase):
    def test_env_exemplo_bytes_utf8_sem_bom_nem_nul(self):
        conteudo = ENV_EXEMPLO.read_bytes()
        for bom in BOMS:
            self.assertFalse(conteudo.startswith(bom))
        self.assertNotIn(b"\x00", conteudo)
        conteudo.decode("utf-8")

    def test_env_exemplo_coerente_com_padroes_e_f09(self):
        exemplo = ler_arquivo_env(ENV_EXEMPLO)
        for nome, padrao in PADROES.items():
            with self.subTest(variavel=nome):
                self.assertEqual(exemplo.get(nome), padrao)
        f09 = carregar_regras("regras-v1", DIRETORIO_REGRAS)["f09"]
        self.assertEqual(exemplo["AQUAGRAPH_ASSISTENTE_HABILITADO"], "1" if f09["habilitado"] else "0")
        for nome, chave in VARIAVEIS_F09.items():
            if chave != "habilitado":
                self.assertEqual(exemplo[nome], str(f09[chave]))

    def test_env_exemplo_e_regras_sem_segredos(self):
        exemplo = ler_arquivo_env(ENV_EXEMPLO)
        self.assertNotIn("AQUAGRAPH_OLLAMA_TOKEN", exemplo)
        for nome in exemplo:
            self.assertIsNone(re.search(r"SENHA|PASSWORD|SECRET|TOKEN|PGPASSWORD", nome), nome)
        self.assertTrue(exemplo["PGPASSFILE"].endswith("pgpass-processos.conf"))
        for caminho in (ENV_EXEMPLO, DIRETORIO_REGRAS / "regras-v1.toml"):
            texto = caminho.read_text(encoding="utf-8")
            with self.subTest(arquivo=caminho.name):
                self.assertIsNone(re.search(r"(?i)(senha|password|secret|token)\s*=\s*\S", texto))
                self.assertIsNone(re.search(r"(?i)postgres(ql)?://[^/\s]*:[^@\s]*@", texto))

    def test_env_real_ignorado_pelo_git(self):
        git = shutil.which("git")
        if git is None:
            self.skipTest("git indisponível no PATH")
        resultado = subprocess.run([git, "check-ignore", "-q", ".env"], cwd=ROOT, capture_output=True)
        if resultado.returncode == 128:
            self.skipTest("fora de um repositório git")
        self.assertEqual(resultado.returncode, 0, "implement/.env deveria ser ignorado pelo Git")
        resultado = subprocess.run([git, "check-ignore", "-q", ".env.example"], cwd=ROOT, capture_output=True)
        self.assertEqual(resultado.returncode, 1, "implement/.env.example deve ser versionável")


if __name__ == "__main__":
    unittest.main()
