"""TUI-08 (RNF-005; cap. 4 §4.10.4; DEC-026, item 6; DEC-027): `tools/capturar_telas.py`, a ferramenta de capturas
de tela da UI por CDP sobre a pilha local real (schema `aquagraph_capturas`).

Sem navegador e sem banco (a execução de verdade, com worker, agendador, Web App e Chrome/Edge headless, gera a
evidência em `reports/evidencias/M2/ui/` e não é teste de unidade):
- o roteiro versionado é válido (`--validar-roteiro` sai com 0 sem procurar navegador nem tocar no banco), com
  cursores-alvo em ordem crescente, textos resolvidos de `textos.py` e as três resoluções do cap. 4 §4.10.4; roteiros
  inválidos saem com 2;
- sem navegador, a ferramenta termina com aviso (saída 3) antes de tocar no banco e sem criar a pasta de saída;
- orçamento de conexões (DEC-026, item 6): com app, worker ou agendador ativos (lançador ou `pg_stat_activity`),
  termina com aviso (saída 3) sem preparar o schema, subir processos nem abrir o navegador; banco indisponível sai
  com 2, só com o tipo do erro (sem a mensagem do servidor);
- as verificações da faixa contra o estado do banco (`replay_ctl status`) que vão para o `capturas.json`;
- o `websockets` (DEC-027) é só desta ferramenta: nenhum módulo de `src/` o importa.
"""

import ast
import contextlib
import copy
from datetime import datetime, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import sqlalchemy as sa

from apoio import IMPLEMENT, rastreia
from src.ui.components import textos
from src.ui.components.replay_bar import rotulo_instante


FERRAMENTA = IMPLEMENT / "tools" / "capturar_telas.py"
ROTEIRO = IMPLEMENT / "tools" / "roteiro_capturas.json"
RESOLUCOES_DO_CAP_4 = {(1600, 1250), (1366, 768), (1536, 864)}


def carregar_ferramenta():
    especificacao = importlib.util.spec_from_file_location("aquagraph_capturar_telas", FERRAMENTA)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


capturar_telas = carregar_ferramenta()


def executar(*argumentos):
    """`main(argumentos)` com o stdout capturado: (código, JSON da última linha, saída inteira)."""
    impresso = io.StringIO()
    with contextlib.redirect_stdout(impresso):
        codigo = capturar_telas.main([str(argumento) for argumento in argumentos])
    linhas = [linha for linha in impresso.getvalue().splitlines() if linha.strip()]
    return codigo, json.loads(linhas[-1]), impresso.getvalue()


def proibido(nome):
    """Dublê que reprova o teste se for chamado (ex.: tocar no banco antes da hora)."""
    return mock.Mock(side_effect=AssertionError(f"{nome} não deveria ser chamado"))


def estado_do_banco(estado="pausada", cursor=1, processamento="ativo"):
    """O JSON de `replay_ctl status` (só as chaves que a ferramenta lê)."""
    instante = datetime(2026, 11, 1, tzinfo=timezone.utc).replace(hour=max(cursor, 0))
    return {"replay": {"state": estado, "cursor": cursor, "sample_count": 169,
                       "instante_simulado_cursor": instante.isoformat()},
            "processamento": processamento}


def faixa_exibida(estado="pausada", cursor=1, processamento="ativo"):
    """O texto da faixa (`.ag-replay`) como o navegador o devolve: os textos canônicos colados (desde a DF-02, numa
    linha: o modo, o estado, a amostra, o instante e o processamento; o selo fica no popover e os dias são divisas)."""
    instante = datetime(2026, 11, 1, cursor, tzinfo=timezone.utc)
    return (textos.FAIXA_MODO + textos.ESTADOS_REPRODUCAO[estado]
            + textos.AMOSTRA.format(numero=cursor + 1, total=169) + rotulo_instante(instante)
            + textos.PROCESSAMENTO[processamento])


class ResultadoFalso:
    def __init__(self, linhas=(), escalar=None):
        self._linhas, self._escalar = list(linhas), escalar

    def all(self):
        return self._linhas

    def scalar_one(self):
        return self._escalar


class EngineFalso:
    """Engine com as três consultas de `conferir_pilha_de_trabalho_parada`; `falha` simula banco indisponível."""

    def __init__(self, sessoes=(), falha=None):
        self.sessoes, self.falha, self.descartado = list(sessoes), falha, False

    @contextlib.contextmanager
    def connect(self):
        if self.falha is not None:
            raise self.falha
        yield self

    def execute(self, consulta, parametros=None):
        sql = str(consulta)
        if "GROUP BY application_name" in sql:
            self.nomes_procurados = parametros["nomes"]
            return ResultadoFalso(linhas=self.sessoes)
        if "server_version" in sql:
            return ResultadoFalso(escalar="17.11")
        return ResultadoFalso(escalar=len(self.sessoes))

    def dispose(self):
        self.descartado = True


class PilhaFalsa:
    """Substitui `Pilha` (que leria a configuração e subiria processos); registra o que a ferramenta pediu."""

    def __init__(self, engine, logs):
        self._engine, self.logs = engine, logs
        self.banco = SimpleNamespace(nome="aquagraph_dev")
        self.processos, self.subidos, self.encerrada = {}, [], False

    def engine(self):
        return self._engine

    def subir(self, nome, *argumentos, **opcoes):
        self.subidos.append(nome)

    def status(self):
        raise AssertionError("a ferramenta não deveria consultar a reprodução")

    def encerrar(self):
        self.encerrada = True


# --------------------------------------------------------------------------------------------------
# Roteiro


class RoteiroTests(unittest.TestCase):
    @rastreia("RNF-005", "TUI-08")
    def test_roteiro_versionado_alvos_crescentes_textos_canonicos_e_resolucoes_aceito(self):
        roteiro = capturar_telas.carregar_roteiro(ROTEIRO, textos)
        self.assertEqual((roteiro.cenario, roteiro.preparacao), ("net3-reference-v1", "data/prepared/net3/reference-v1"))
        cursores = [alvo.cursor for alvo in roteiro.alvos]
        self.assertEqual(cursores, sorted(set(cursores)))
        self.assertGreaterEqual(cursores[0], 0)
        passos = [passo for alvo in roteiro.alvos for passo in alvo.passos]
        self.assertEqual(len({passo.id for passo in passos}), len(passos))
        self.assertTrue(RESOLUCOES_DO_CAP_4 <= {resolucao for passo in passos for resolucao in passo.resolucoes})
        # um alvo pausado (pausar, capturar, retomar) e a faixa avançando sem recarregar (evidência do M2, §5.6)
        self.assertTrue(any(alvo.pausar for alvo in roteiro.alvos))
        self.assertTrue(any(not alvo.pausar and any(acao["tipo"] == "esperar_avanco" for passo in alvo.passos
                                                    for acao in passo.acoes) for alvo in roteiro.alvos))
        # "textos:NOME" vira a constante de textos.py (nada de strings copiadas)
        resolvidos = [texto for passo in passos for texto in (*passo.contem, *passo.nao_contem)]
        resolvidos += [acao["texto"] for passo in passos for acao in passo.acoes if acao["tipo"] == "clicar"]
        self.assertFalse([texto for texto in resolvidos if texto.startswith("textos:")])
        self.assertIn(textos.TELA_1, passos[0].contem)
        self.assertIn(textos.PROVENIENCIA, resolvidos)

    def test_validar_roteiro_versionado_sai_zero_sem_procurar_navegador_nem_tocar_no_banco(self):
        with mock.patch.object(capturar_telas, "Pilha", proibido("Pilha")), \
                mock.patch.object(capturar_telas, "localizar_navegador", proibido("localizar_navegador")):
            codigo, resultado, _ = executar("--validar-roteiro")
        self.assertEqual(codigo, capturar_telas.SAIDA_OK)
        self.assertEqual(resultado["resultado"], "roteiro_valido")
        self.assertEqual(resultado["alvos"], [alvo.cursor for alvo in capturar_telas.carregar_roteiro(ROTEIRO, textos).alvos])

    def test_roteiro_invalido_rejeitado_com_saida_2(self):
        original = json.loads(ROTEIRO.read_text(encoding="utf-8"))

        def alvo(dados, indice=0):
            return dados["alvos"][indice]

        mutacoes = {
            "cursores fora de ordem": lambda d: alvo(d, 1).update(cursor=alvo(d, 0)["cursor"]),
            "id de passo repetido": lambda d: alvo(d, 1)["passos"][0].update(id=alvo(d)["passos"][0]["id"]),
            "texto fora de textos.py": lambda d: alvo(d)["passos"][0].update(contem=["textos:NAO_EXISTE"]),
            "esperar_avanco num alvo pausado": lambda d: alvo(d)["passos"][0].update(
                acoes=[{"tipo": "esperar_avanco", "prazo_s": 100}]),
            "resolução inválida": lambda d: alvo(d)["passos"][0].update(resolucoes=["1366*768"]),
            "chave desconhecida no passo": lambda d: alvo(d)["passos"][0].update(seletor=".x"),
            "ação desconhecida": lambda d: alvo(d)["passos"][0].update(acoes=[{"tipo": "rolar"}]),
            "rota sem barra": lambda d: alvo(d)["passos"][0].update(rota="simulacao"),
            "versão desconhecida": lambda d: d.update(versao=2),
            "preparação inexistente": lambda d: d.update(preparacao="data/prepared/net3/nao-existe"),
            "alvo sem passos": lambda d: alvo(d).update(passos=[]),
        }
        with tempfile.TemporaryDirectory(prefix="aquagraph-roteiro-") as pasta:
            for nome, mutar in mutacoes.items():
                with self.subTest(nome):
                    dados = copy.deepcopy(original)
                    mutar(dados)
                    caminho = Path(pasta) / "roteiro.json"
                    caminho.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
                    with self.assertRaises(capturar_telas.ErroCaptura):
                        capturar_telas.carregar_roteiro(caminho, textos)
                    codigo, resultado, _ = executar("--roteiro", caminho, "--validar-roteiro")
                    self.assertEqual(codigo, capturar_telas.SAIDA_ERRO)
                    self.assertEqual(resultado["resultado"], "erro")
                    self.assertIn("roteiro", resultado["motivo"])

    def test_nome_arquivo_leva_a_resolucao_so_com_mais_de_uma(self):
        uma = capturar_telas.Passo("m2-x", "/", ((1600, 1250),), (), (), (), "")
        duas = capturar_telas.Passo("m2-y", "/", ((1600, 1250), (1366, 768)), (), (), (), "")
        self.assertEqual(capturar_telas.nome_arquivo(uma, (1600, 1250)), "m2-x.png")
        self.assertEqual(capturar_telas.nome_arquivo(uma, (1600, 1250), "antes"), "m2-x-antes.png")
        self.assertEqual(capturar_telas.nome_arquivo(duas, (1366, 768)), "m2-y-1366x768.png")


# --------------------------------------------------------------------------------------------------
# Sem navegador e orçamento de conexões: aviso (saída 3) sem alterar nada


class SemNavegadorTests(unittest.TestCase):
    @rastreia("RNF-005", "TUI-08")
    def test_sem_navegador_aviso_e_saida_3_sem_tocar_no_banco_nem_criar_a_saida(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-capturas-") as pasta:
            saida = Path(pasta) / "ui"
            with mock.patch.object(capturar_telas, "localizar_navegador", return_value=None), \
                    mock.patch.object(capturar_telas, "Pilha", proibido("Pilha")) as pilha:
                codigo, resultado, impresso = executar("--preparar", "--saida", saida)
            self.assertFalse(saida.exists(), "a pasta de saída não pode ser criada sem navegador")
        self.assertEqual(codigo, capturar_telas.SAIDA_AVISO)
        self.assertEqual(resultado["resultado"], "nao_executada")
        self.assertIn("navegador", resultado["motivo"])
        self.assertIn("AppTest", resultado["motivo"])
        self.assertIn("aviso:", impresso)
        pilha.assert_not_called()

    def test_localizar_navegador_auto_tenta_chrome_e_depois_edge_e_sem_nenhum_devolve_none(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-navegador-") as pasta:
            chrome, edge = Path(pasta) / "chrome.exe", Path(pasta) / "msedge.exe"
            caminhos = {"chrome": (str(chrome),), "edge": (str(edge),)}
            with mock.patch.dict(capturar_telas.NAVEGADORES, caminhos), \
                    mock.patch.object(capturar_telas.shutil, "which", return_value=None):
                self.assertIsNone(capturar_telas.localizar_navegador("auto"))
                edge.write_bytes(b"")
                self.assertEqual(capturar_telas.localizar_navegador("auto"), ("edge", edge))
                self.assertIsNone(capturar_telas.localizar_navegador("chrome"))
                chrome.write_bytes(b"")
                self.assertEqual(capturar_telas.localizar_navegador("auto"), ("chrome", chrome))


class OrcamentoDeConexoesTests(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory(prefix="aquagraph-capturas-")
        self.addCleanup(pasta.cleanup)
        self.pasta = Path(pasta.name)
        self.saida = self.pasta / "ui"

    def executar_com(self, engine):
        """`main(--preparar --saida …)` com navegador "encontrado", a `Pilha` falsa e o lançador ausente (só o
        `pg_stat_activity` decide); preparar o schema e abrir o navegador reprovam o teste."""
        pilha = PilhaFalsa(engine, self.pasta / "logs")
        with mock.patch.object(capturar_telas, "localizar_navegador", return_value=("chrome", Path("chrome.exe"))), \
                mock.patch.object(capturar_telas, "Pilha", lambda python: pilha), \
                mock.patch.object(capturar_telas, "LANCADOR", self.pasta / "sem-lancador.ps1"), \
                mock.patch.object(capturar_telas, "preparar_schema", proibido("preparar_schema")), \
                mock.patch.object(capturar_telas, "Navegador", proibido("Navegador")):
            codigo, resultado, impresso = executar("--preparar", "--saida", self.saida)
        return codigo, resultado, impresso, pilha

    @rastreia("RNF-005", "TUI-08")
    def test_pilha_de_trabalho_ativa_aviso_e_saida_3_sem_preparar_nem_subir_processos(self):
        engine = EngineFalso(sessoes=[("aquagraph-agendador", 1), ("aquagraph-worker", 2)])
        codigo, resultado, _, pilha = self.executar_com(engine)
        self.assertEqual(codigo, capturar_telas.SAIDA_AVISO)
        self.assertEqual(resultado["resultado"], "nao_executada")
        self.assertIn("aquagraph-worker: 2 sessão(ões)", resultado["motivo"])
        self.assertIn("DEC-026, item 6", resultado["motivo"])
        self.assertEqual(set(engine.nomes_procurados), {"aquagraph-app", "aquagraph-worker", "aquagraph-worker-filho",
                                                         "aquagraph-agendador", "aquagraph-agendador-trava"})
        self.assertTrue(engine.descartado)
        self.assertEqual(pilha.subidos, [])
        self.assertFalse(self.saida.exists())
        self.assertFalse((self.pasta / "logs").exists())

    def test_banco_indisponivel_saida_2_so_com_o_tipo_do_erro(self):
        falha = sa.exc.OperationalError("SELECT 1", {}, Exception("mensagem do servidor com detalhes"))
        engine = EngineFalso(falha=falha)
        codigo, resultado, impresso, pilha = self.executar_com(engine)
        self.assertEqual(codigo, capturar_telas.SAIDA_ERRO)
        self.assertEqual(resultado, {"ferramenta": "capturar_telas", "schema": capturar_telas.SCHEMA,
                                     "resultado": "erro", "motivo": "banco: OperationalError"})
        self.assertNotIn("mensagem do servidor", impresso)
        self.assertNotIn("Traceback", impresso)
        self.assertTrue(engine.descartado)
        self.assertEqual(pilha.subidos, [])
        self.assertTrue(pilha.encerrada)

    def test_pilha_parada_conferida_pelo_lancador_e_pelo_pg_stat_activity(self):
        status = {"parada": "app: parado\nworker: parado\nagendador: parado\n",
                  "worker ativo": "app: parado\nworker: ativo (PID 4242, desde 2026-11-03T09:00:00Z); log w.log\n"
                                  "agendador: parado\n"}
        for nome, saida_do_lancador in status.items():
            with self.subTest(nome):
                chamadas = []

                def lancador(argumentos, **opcoes):
                    chamadas.append(argumentos)
                    return SimpleNamespace(returncode=0, stdout=saida_do_lancador, stderr="")

                engine = EngineFalso()
                pilha = PilhaFalsa(engine, self.pasta / "logs")
                with mock.patch.object(capturar_telas, "subprocess", SimpleNamespace(run=lancador)):
                    if nome == "parada":
                        conferencia = capturar_telas.conferir_pilha_de_trabalho_parada(pilha)
                    else:
                        with self.assertRaises(capturar_telas.NaoExecutada) as erro:
                            capturar_telas.conferir_pilha_de_trabalho_parada(pilha)
                if os.name != "nt":
                    self.assertEqual(chamadas, [])          # o lançador é PowerShell: só no Windows
                    continue
                self.assertIn("-Componente", chamadas[0])
                self.assertEqual(chamadas[0][chamadas[0].index("-Acao") + 1], "Status")
                if nome == "parada":
                    self.assertEqual(conferencia, {"lancador": "conferido", "sessoes_da_pilha": 0, "outras_sessoes": 0,
                                                   "postgresql": "17.11"})
                else:
                    self.assertIn("worker (lançador)", str(erro.exception))
                    self.assertNotIn("app (lançador)", str(erro.exception))


# --------------------------------------------------------------------------------------------------
# Verificações da faixa (vão para o capturas.json)


class VerificacoesDaFaixaTests(unittest.TestCase):
    def conferir(self, faixa, *estados):
        conferencia = capturar_telas.Conferencia()
        capturar_telas.conferir_faixa(conferencia, faixa, list(estados), textos, rotulo_instante)
        return {item["nome"]: item["resultado"] for item in conferencia.itens}, conferencia.reprovadas

    @rastreia("RNF-005", "TUI-08")
    def test_conferir_faixa_igual_ao_banco_passa_e_divergente_reprova(self):
        resultados, reprovadas = self.conferir(faixa_exibida(cursor=1), estado_do_banco(cursor=1),
                                               estado_do_banco(cursor=1))
        self.assertEqual(reprovadas, 0)
        self.assertEqual(resultados, {"faixa_presente": "passou", "faixa_amostra": "passou",
                                      "faixa_instante": "passou", "faixa_estado": "passou",
                                      "faixa_processamento": "passou"})
        # o banco já está numa amostra adiante da exibida: amostra e instante reprovam
        resultados, reprovadas = self.conferir(faixa_exibida(cursor=1), estado_do_banco(cursor=2))
        self.assertEqual((reprovadas, resultados["faixa_amostra"], resultados["faixa_instante"]),
                         (2, "reprovou", "reprovou"))
        # processamento indisponível no banco e "ativo" na tela: reprova (CA-042: falha nunca vira normal)
        _, reprovadas = self.conferir(faixa_exibida(), estado_do_banco(processamento="indisponivel"))
        self.assertEqual(reprovadas, 1)
        # em andamento, uma liberação pode cair entre as leituras do banco: vale qualquer um dos dois estados
        _, reprovadas = self.conferir(faixa_exibida("executando", cursor=2), estado_do_banco("executando", cursor=2),
                                      estado_do_banco("executando", cursor=3))
        self.assertEqual(reprovadas, 0)

    def test_conferir_faixa_ausente_reprova_e_antes_da_primeira_amostra_nao_se_aplica(self):
        resultados, reprovadas = self.conferir(None, estado_do_banco())
        self.assertEqual((resultados, reprovadas), ({"faixa_presente": "reprovou"}, 1))
        antes = estado_do_banco("pendente", cursor=-1)
        resultados, reprovadas = self.conferir(textos.FAIXA_MODO + textos.REPRODUCAO_NAO_INICIADA
                                               + textos.PROCESSAMENTO["ativo"], antes)
        self.assertEqual(reprovadas, 0)
        self.assertEqual((resultados["faixa_amostra"], resultados["faixa_instante"]), ("nao_aplicavel", "nao_aplicavel"))

    def test_amostra_exibida_le_o_numero_da_faixa_e_o_padrao_do_navegador_e_o_mesmo(self):
        faixa = faixa_exibida(cursor=23)
        self.assertEqual(capturar_telas.amostra_exibida(faixa, textos), 24)
        self.assertIsNone(capturar_telas.amostra_exibida(textos.REPRODUCAO_NAO_INICIADA, textos))
        self.assertIsNone(capturar_telas.amostra_exibida(None, textos))
        # o padrão enviado ao navegador (RegExp do JavaScript) tem a mesma leitura em Python
        self.assertEqual(re.search(capturar_telas.amostra_regex_js(textos), faixa).group(1), "24")


# --------------------------------------------------------------------------------------------------
# Dependência só da ferramenta (DEC-027)


class DependenciaTests(unittest.TestCase):
    def test_websockets_so_na_ferramenta_de_capturas_nenhum_modulo_de_src_o_importa(self):
        def importa_websockets(arquivo):
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"), filename=str(arquivo))
            for no in ast.walk(arvore):
                nomes = ([alias.name for alias in no.names] if isinstance(no, ast.Import)
                         else [no.module or ""] if isinstance(no, ast.ImportFrom) else [])
                if any(nome.split(".")[0] == "websockets" for nome in nomes):
                    return True
            return False

        self.assertEqual([arquivo.relative_to(IMPLEMENT).as_posix() for arquivo in (IMPLEMENT / "src").rglob("*.py")
                          if importa_websockets(arquivo)], [])
        self.assertTrue(importa_websockets(FERRAMENTA))


if __name__ == "__main__":
    unittest.main()
