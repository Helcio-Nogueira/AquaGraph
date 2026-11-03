"""TOP-07 (cap. 2 §2.2.4, §2.5.3, §2.6.4 e §2.7.1; DEC-041, item 4a; DEC-042; CA-019 no backend, CA-052):
`tools/replay_ctl.py`, o controle do replay pelo operador da demonstração.

Sem banco (`ReplayCtlPreparacaoTests`):
- o artefato da preparação é achado pelo cenário (`net3-reference-v1` -> `data/prepared/net3/reference-v1`); nenhum
  ou mais de um é recusado;
- a conferência da partida (DEC-041, item 4a) aceita a preparação igual ao artefato e acusa status ≠ `passed`, hash
  da rede, hash do manifesto, conteúdo divergente, artefato adulterado e artefato de outra preparação;
- os estados aceitos por comando (`ESTADOS_DA_ACAO`) são os do núcleo (`ReplayClock`).

Com PostgreSQL (`ReplayCtlPostgresTests`, schema temporário do `aquagraph_test`, papel `aquagraph_worker`; um worker
real do processo de teste — `Worker` + `InlineExecutor` + `HANDLERS` — aplica os pedidos):
- `iniciar` cria a execução com novo ID e só registra o `controle_replay`: nenhuma amostra é liberada pela ferramenta;
  o worker libera a amostra 0 (CA-019 no backend);
- `pausar`, `retomar` e `encerrar` com `--aguardar`, aplicados pelo worker; comando incompatível com o estado, execução
  inexistente e nenhuma ativa recusados sem registrar;
- pedido recusado pelo worker: a ferramenta mostra o erro da tarefa e o estado atual; o mesmo pedido de novo devolve a
  tarefa que falhou, sem registrar outra (pendência "Pedido de controle com falha definitiva", TOP-06.a);
- preparação divergente: a execução nasce em `falhou` (DEC-041, item 4a); se o `falhar` não gravar, a ferramenta a
  encerra e sai com 2, sem deixá-la ativa (REV-M2.a, achado A6); não importada ou outra ativa: recusado;
- novo início exige novo ID (CA-052) e `listar` mostra as execuções; `iniciar` sem argumentos usa a `reference-v1`
  importada; o login do Web App e o superusuário são recusados, e o login do Web App não grava em `replay_runs`
  (avaliadores só leem, DEC-042, item 3).

As preparações de teste são recortes de 4 amostras de `reference-v1` (`preparacao_sintetica`): dado de teste, não
mock do produto. Nada é criado no `aquagraph_dev`.
"""

import contextlib
import dataclasses
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock
import uuid

from apoio import IMPLEMENT, SEM_ENV, CasoPostgres, banco_pg, contexto_memoria, rastreia, remover_schema
from src.domain.tarefas import ESTADOS_REIVINDICAVEIS
from src.replay.clock import ESTADOS_ATIVOS, ReplayClock
from src.replay.preparacao import carregar_preparacao
from src.services.replay_service import ACOES_CONTROLE, PREFIXO_ID
from test_replay_preparacao import REFERENCIA, preparacao_sintetica, reescrever_manifesto


FERRAMENTA = IMPLEMENT / "tools" / "replay_ctl.py"
PAPEL_WORKER = "aquagraph_worker"
LOGIN_APP = "aquagraph_app_login"
SEM_PRIVILEGIO = "42501"
AMOSTRAS = 4
AGUARDAR = "30"


def carregar_ferramenta():
    especificacao = importlib.util.spec_from_file_location("aquagraph_replay_ctl", FERRAMENTA)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


ferramenta = carregar_ferramenta()


# --------------------------------------------------------------------------------------------------
# Sem banco: localização, conferência da partida e estados aceitos


class ReplayCtlPreparacaoTests(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory(prefix="aquagraph-top-07-")
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)

    def sintetica(self, relativo: str = "net3/prep", **ajustes) -> Path:
        return preparacao_sintetica(self.pasta / relativo, amostras=AMOSTRAS, **ajustes)

    def test_replay_ctl_localiza_reference_v1_pelo_cenario_padrao(self):
        self.assertEqual(ferramenta.CENARIO_PADRAO, "net3-reference-v1")
        self.assertEqual(ferramenta.localizar_preparacao(ferramenta.CENARIO_PADRAO).resolve(), REFERENCIA.resolve())

    def test_replay_ctl_localizar_sem_preparacao_ou_ambigua_recusa(self):
        with self.assertRaises(ferramenta.Recusado) as contexto:
            ferramenta.localizar_preparacao("net3-reference-v1", self.pasta)
        self.assertEqual(contexto.exception.resultado, "preparacao_ausente")
        unica = self.sintetica("net3/a")
        self.assertEqual(ferramenta.localizar_preparacao("net3-reference-v1", self.pasta), unica)
        (self.pasta / "net3" / "lixo").mkdir()
        (self.pasta / "net3" / "lixo" / "manifest.json").write_text("{ não é json", encoding="utf-8")
        self.assertEqual(ferramenta.localizar_preparacao("net3-reference-v1", self.pasta), unica)
        self.sintetica("net3/b")
        with self.assertRaises(ferramenta.Recusado) as contexto:
            ferramenta.localizar_preparacao("net3-reference-v1", self.pasta)
        self.assertEqual(contexto.exception.resultado, "preparacao_ambigua")
        self.assertIn("--preparacao", str(contexto.exception))
        with self.assertRaises(ferramenta.Recusado):
            ferramenta.localizar_preparacao("outro-cenario", self.pasta)
        with self.assertRaises(ferramenta.Recusado) as contexto:
            ferramenta.ler_manifesto(self.pasta / "inexistente")
        self.assertEqual(contexto.exception.resultado, "preparacao_ausente")

    def test_replay_ctl_conferencia_aceita_a_preparacao_igual_ao_artefato(self):
        diretorio = self.sintetica()
        registrada = dataclasses.replace(carregar_preparacao(diretorio), diretorio=None)   # como o repositório devolve
        self.assertIsNone(ferramenta.conferir_preparacao(registrada, diretorio))

    def test_replay_ctl_conferencia_recusa_status_hashes_conteudo_e_artefato_divergentes(self):
        """DEC-041, item 4a: status ≠ `passed` ou hash da rede/manifesto divergente impedem a partida."""
        diretorio = self.sintetica()
        registrada = carregar_preparacao(diretorio)
        casos = {
            "status": dataclasses.replace(registrada, manifest={**registrada.manifest, "status": "failed"}),
            "hash da rede divergente": dataclasses.replace(registrada, network_sha256="0" * 64),
            "hash do manifesto divergente": dataclasses.replace(registrada, manifest_sha256="1" * 64),
            "conteúdo registrado diferente": dataclasses.replace(registrada, amostras=registrada.amostras[:-1]),
        }
        for trecho, divergente in casos.items():
            with self.subTest(trecho=trecho):
                self.assertIn(trecho, ferramenta.conferir_preparacao(divergente, diretorio))
        outra = self.sintetica("net3/outra")
        self.assertIn("não de", ferramenta.conferir_preparacao(registrada, outra))
        adulterada = self.sintetica("net3/adulterada")
        registrada_adulterada = carregar_preparacao(adulterada)
        with open(adulterada / "nodes.csv", "ab") as arquivo:          # o artefato muda depois da importação
            arquivo.write(b"\r\n")
        motivo = ferramenta.conferir_preparacao(registrada_adulterada, adulterada)
        self.assertIn("artefato da preparação recusado", motivo)
        self.assertIn("nodes.csv", motivo)
        reprovada = self.sintetica("net3/reprovada")
        registrada_reprovada = carregar_preparacao(reprovada)
        reescrever_manifesto(reprovada, lambda manifesto: manifesto.update(status="failed"))
        self.assertIn("status", ferramenta.conferir_preparacao(registrada_reprovada, reprovada))

    def test_replay_ctl_estados_aceitos_por_comando_sao_os_do_nucleo(self):
        """A conferência prévia da ferramenta nunca recusa o que o núcleo aceita, nem registra o que ele recusa."""
        self.assertEqual(set(ferramenta.ESTADOS_DA_ACAO), set(ACOES_CONTROLE))
        inicio = datetime(2026, 11, 3, 12, 0, tzinfo=timezone.utc)
        pendente = ReplayClock("replay-teste", "prep-teste", AMOSTRAS)
        executando, _ = pendente.start(inicio)
        pausada, _ = executando.pause(inicio + timedelta(seconds=1))
        relogios = {"pendente": pendente, "executando": executando, "pausada": pausada}
        transicoes = {"iniciar": lambda r, t: r.start(t), "pausar": lambda r, t: r.pause(t),
                      "retomar": lambda r, t: r.resume(t), "encerrar": lambda r, t: r.encerrar(t)}
        agora = inicio + timedelta(seconds=2)
        for acao, transicao in transicoes.items():
            for estado in ESTADOS_ATIVOS:
                with self.subTest(acao=acao, estado=estado):
                    try:
                        transicao(relogios[estado], agora)
                        aceito = True
                    except ValueError:
                        aceito = False
                    self.assertEqual(aceito, estado in ferramenta.ESTADOS_DA_ACAO[acao])


# --------------------------------------------------------------------------------------------------
# Com PostgreSQL: a ferramenta inteira, com o worker do processo de teste aplicando os pedidos


class ReplayCtlPostgresTests(CasoPostgres):
    """`tools/replay_ctl.py` apontada para o schema temporário do `aquagraph_test` (papel `aquagraph_worker`)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            cls._pasta = tempfile.TemporaryDirectory(prefix="aquagraph-top-07-pg-")
            cls.pasta = Path(cls._pasta.name)
            cls.diretorio = preparacao_sintetica(cls.pasta / "net3" / "prep", amostras=AMOSTRAS)
            cls.preparacao = carregar_preparacao(cls.diretorio)
            cls.importar(cls.preparacao)
            base = contexto_memoria()                       # só configuração e regras
            cls.config, cls.regras = base.config, base.regras
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            if getattr(cls, "_pasta", None) is not None:
                cls._pasta.cleanup()
            raise

    @classmethod
    def tearDownClass(cls):
        try:
            super().tearDownClass()
        finally:
            cls._pasta.cleanup()

    @classmethod
    def importar(cls, preparacao):
        from src.persistence.postgres.engine import criar_engine
        from src.persistence.postgres.replay import PreparacoesPostgres

        engine = criar_engine(dataclasses.replace(cls.banco, papel="aquagraph_prep"))
        try:
            PreparacoesPostgres(engine).importar(preparacao)
        finally:
            engine.dispose()

    def setUp(self):
        super().setUp()
        from src.bootstrap import RepositoriosPostgres
        from src.services.replay_service import ReplayService

        self.repos = RepositoriosPostgres(self.novo_engine(papel=PAPEL_WORKER))
        self.servico = ReplayService(self.repos)

    def tearDown(self):
        try:
            # O schema é o da classe: nenhuma execução ativa nem pedido reivindicável sobra para o próximo teste.
            ativa = self.repos.replay_leitura.ativo()
            if ativa is not None and ativa.state in ESTADOS_ATIVOS:
                self.servico.aplicar_controle(ativa.replay_id, "encerrar", solicitado_por="limpeza-do-teste")
            for tarefa in self.repos.tarefas.list_recent(limite=1000):
                if tarefa.estado in ESTADOS_REIVINDICAVEIS:
                    self.repos.tarefas.cancel(tarefa.id, datetime.now(timezone.utc), "limpeza do teste")
        finally:
            super().tearDown()

    # -- auxiliares ----------------------------------------------------------------------------

    def ambiente(self, **ajustes):
        return {
            "AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "postgres",
            "AQUAGRAPH_DB_HOST": self.banco.host, "AQUAGRAPH_DB_PORTA": str(self.banco.porta),
            "AQUAGRAPH_DB_NOME": self.banco.nome, "AQUAGRAPH_DB_USUARIO": self.banco.usuario,
            "AQUAGRAPH_DB_SCHEMA": self.schema, "PGPASSFILE": str(self.banco.pgpassfile),
            "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
            **ajustes,
        }

    def novo_worker(self, handlers=None):
        """Um worker real (laço principal, `InlineExecutor`) sobre a fila do schema de teste, papel `aquagraph_worker`."""
        from src.bootstrap import ContextoAplicacao, RepositoriosPostgres, agora_utc
        from src.tasks.executor import InlineExecutor
        from src.tasks.handlers import HANDLERS, montar_recursos
        from src.tasks.worker import Worker

        handlers = HANDLERS if handlers is None else handlers
        contexto = ContextoAplicacao(config=self.config, regras=self.regras, relogio=agora_utc,
                                     repos=RepositoriosPostgres(self.novo_engine(papel=PAPEL_WORKER)))
        recursos = montar_recursos(contexto)                 # relógio único do banco
        return Worker(contexto, InlineExecutor(recursos, handlers), executor_id=f"worker-top07-{uuid.uuid4().hex[:6]}",
                      relogio=agora_utc, recursos=recursos, handlers=handlers)

    def executar(self, *argv, worker=None, **ajustes) -> tuple[int, str, str, dict]:
        """Roda a ferramenta; com `worker`, cada espera do `--aguardar` é um ciclo dele."""
        saida, erros = io.StringIO(), io.StringIO()
        esperar = (lambda segundos: worker.run_once()) if worker is not None else (lambda segundos: None)
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
            codigo = ferramenta.main(list(argv), ambiente=self.ambiente(**ajustes), arquivo_env=SEM_ENV,
                                     esperar=esperar)
        return codigo, saida.getvalue(), erros.getvalue(), json.loads(saida.getvalue().strip().splitlines()[-1])

    def pedidos(self, replay_id: str) -> list:
        return [tarefa for tarefa in self.repos.tarefas.list_recent(limite=1000)
                if tarefa.tipo == "controle_replay" and tarefa.parametros.get("replay_id") == replay_id]

    def iniciado(self, worker) -> str:
        codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(self.diretorio),
                                                    "--aguardar", AGUARDAR, worker=worker)
        self.assertEqual((codigo, resultado["resultado"]), (0, "aplicada"), erros)
        return resultado["replay_id"]

    # -- iniciar -------------------------------------------------------------------------------

    @rastreia("CA-019", "TOP-07")
    def test_replay_ctl_iniciar_cria_execucao_e_so_registra_o_pedido_o_worker_libera(self):
        """CA-019 (backend): a ferramenta não libera nada; a amostra 0 só sai pelo worker."""
        import sqlalchemy as sa

        with self.novo_engine().begin() as conexao:          # dono do schema: sem sinais de workers de outros testes
            conexao.execute(sa.text("DELETE FROM process_heartbeats"))
        codigo, saida, erros, resultado = self.executar("iniciar", "--preparacao", str(self.diretorio))
        self.assertEqual(codigo, 0, erros)
        self.assertEqual((resultado["resultado"], resultado["papel"]), ("registrada", PAPEL_WORKER))
        replay_id = resultado["replay_id"]
        self.assertTrue(replay_id.startswith(PREFIXO_ID))
        self.assertEqual((resultado["criada"], resultado["preparation_id"]), (replay_id, self.preparacao.id))
        self.assertEqual((resultado["replay"]["state"], resultado["replay"]["cursor"]), ("pendente", -1))
        tarefa = resultado["tarefa"]
        self.assertEqual((tarefa["tipo"], tarefa["origem"], tarefa["estado"]), ("controle_replay", "interface", "pendente"))
        self.assertEqual((tarefa["parametros"]["acao"], tarefa["parametros"]["replay_id"]), ("iniciar", replay_id))
        self.assertEqual(self.repos.replay.liberacoes(replay_id), [])                  # nada liberado pela ferramenta
        self.assertEqual(resultado["processamento"], "indisponivel")                    # nenhum worker ainda
        self.assertIn("nenhum worker ativo", saida)
        self.assertIn(f"reprodução criada: {replay_id}", saida)

        self.novo_worker().run_once()                                                   # o worker aplica o iniciar
        codigo, saida, _, status = self.executar("status")
        self.assertEqual(codigo, 0)
        self.assertEqual((status["replay"]["replay_id"], status["replay"]["state"], status["replay"]["cursor"]),
                         (replay_id, "executando", 0))
        self.assertEqual((status["liberadas"], status["processamento"]), (1, "ativo"))
        self.assertEqual((status["ultimo_pedido"]["id"], status["ultimo_pedido"]["estado"]), (tarefa["id"], "concluida"))
        self.assertIn(f"amostra 1 de {AMOSTRAS} (cursor 0)", saida)
        self.assertIn("processamento ativo", saida)
        self.assertEqual(datetime.fromisoformat(status["replay"]["instante_simulado_cursor"]),
                         self.preparacao.amostras[0].simulated_at)

    def test_replay_ctl_pausar_retomar_e_encerrar_aplicados_pelo_worker(self):
        worker = self.novo_worker()
        replay_id = self.iniciado(worker)
        for acao, esperado in (("pausar", "pausada"), ("retomar", "executando"), ("encerrar", "encerrada")):
            with self.subTest(acao=acao):
                codigo, saida, erros, resultado = self.executar(acao, "--aguardar", AGUARDAR, worker=worker)
                self.assertEqual((codigo, resultado["resultado"], resultado["replay_id"]), (0, "aplicada", replay_id),
                                 erros)
                self.assertEqual(resultado["replay"]["state"], esperado)
                self.assertIsNone(resultado["replay"]["erro"])                       # encerrada não é falha
                self.assertEqual(resultado["tarefa"]["estado"], "concluida")
                self.assertIn(f"{acao} aplicado pelo worker", saida)
        self.assertEqual([t.parametros["acao"] for t in reversed(self.pedidos(replay_id))],
                         ["iniciar", "pausar", "retomar", "encerrar"])
        codigo, _, erros, resultado = self.executar("pausar")                          # nenhuma ativa
        self.assertEqual((codigo, resultado["resultado"]), (1, "sem_reproducao_ativa"))
        self.assertIn("nenhuma reprodução ativa", erros)

    def test_replay_ctl_comando_incompativel_ou_execucao_inexistente_recusados_sem_registrar(self):
        worker = self.novo_worker()
        replay_id = self.iniciado(worker)
        antes = len(self.pedidos(replay_id))
        for argv in (("retomar",), ("iniciar", "--replay-id", replay_id), ("retomar", "--replay-id", replay_id)):
            with self.subTest(argv=argv):
                codigo, _, erros, resultado = self.executar(*argv)
                self.assertEqual((codigo, resultado["resultado"]), (1, "estado_incompativel"), erros)
                self.assertEqual(resultado["replay"]["state"], "executando")
                self.assertIn("nada foi registrado", erros)
        self.assertEqual(len(self.pedidos(replay_id)), antes)
        codigo, _, _, resultado = self.executar("pausar", "--replay-id", "replay-inexistente")
        self.assertEqual((codigo, resultado["resultado"]), (1, "inexistente"))
        codigo, _, _, resultado = self.executar("status", "--replay-id", "replay-inexistente")
        self.assertEqual((codigo, resultado["resultado"]), (1, "inexistente"))
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            ferramenta.main(["iniciar", "--replay-id", replay_id, "--cenario", "net3-reference-v1"],
                            ambiente=self.ambiente(), arquivo_env=SEM_ENV)

    def test_replay_ctl_pedido_recusado_pelo_worker_mostra_o_erro_e_o_estado_atual(self):
        """Pendência da TOP-06.a: o mesmo pedido no mesmo estado devolve a tarefa que falhou; a ferramenta mostra o
        erro dela e o estado atual, sem registrar outra."""
        from src.tasks.handlers import HANDLERS, ErroDefinitivo

        def recusar(recursos, tarefa):
            raise ErroDefinitivo("iniciar recusado: relógio real retrocedeu (simulado no teste)")

        recusador = self.novo_worker({**HANDLERS, "controle_replay": recusar})
        codigo, saida, erros, resultado = self.executar("iniciar", "--preparacao", str(self.diretorio),
                                                        "--aguardar", AGUARDAR, worker=recusador)
        self.assertEqual((codigo, resultado["resultado"]), (1, "falhou"), erros)
        replay_id = resultado["replay_id"]
        self.assertEqual((resultado["tarefa"]["estado"], resultado["replay"]["state"]), ("falhou", "pendente"))
        self.assertIn("relógio real retrocedeu", resultado["tarefa"]["erro_resumido"])
        self.assertIn("iniciar não aplicado", erros)
        self.assertIn("estado atual: reprodução", erros)
        codigo, _, erros, repetido = self.executar("iniciar", "--replay-id", replay_id)
        self.assertEqual((codigo, repetido["resultado"], repetido["tarefa"]["id"]),
                         (1, "falhou", resultado["tarefa"]["id"]))
        self.assertIn("já foi pedido neste estado e o worker o recusou", erros)
        self.assertEqual(len(self.pedidos(replay_id)), 1)                              # nenhum outro registrado
        codigo, saida, _, status = self.executar("status", "--replay-id", replay_id)
        self.assertEqual((codigo, status["ultimo_pedido"]["estado"]), (0, "falhou"))
        self.assertIn("relógio real retrocedeu", saida)
        codigo, _, erros, encerrada = self.executar("encerrar", "--aguardar", AGUARDAR, worker=self.novo_worker())
        self.assertEqual((codigo, encerrada["replay"]["state"]), (0, "encerrada"), erros)

    # -- conferência da preparação e uma execução ativa ---------------------------------------

    def test_replay_ctl_preparacao_divergente_faz_a_execucao_nascer_em_falhou(self):
        """DEC-041, item 4a (spec F11, "Partida com preparação inválida"): a execução nasce em `falhou`, com `erro`."""
        diretorio = preparacao_sintetica(self.pasta / "net3" / f"divergente-{uuid.uuid4().hex[:6]}", amostras=AMOSTRAS)
        self.importar(carregar_preparacao(diretorio))
        with open(diretorio / "links.csv", "ab") as arquivo:                         # artefato alterado depois
            arquivo.write(b"\r\n")
        codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(diretorio))
        self.assertEqual((codigo, resultado["resultado"]), (1, "falhou"), erros)
        replay_id = resultado["replay_id"]
        estado = self.repos.replay.obter(replay_id)
        self.assertEqual((estado.state, estado.cursor), ("falhou", -1))
        self.assertIn("DEC-041, item 4a", estado.erro)
        self.assertIn("links.csv", estado.erro)
        self.assertEqual([(t.de, t.para) for t in self.repos.replay.transicoes(replay_id)],
                         [(None, "pendente"), ("pendente", "falhou")])
        self.assertEqual(self.pedidos(replay_id), [])                                  # nenhum iniciar pedido
        self.assertIn("nenhum iniciar foi pedido", erros)
        codigo, _, erros, nova = self.executar("iniciar", "--preparacao", str(self.diretorio))   # não ficou ativa
        self.assertEqual((codigo, nova["resultado"]), (0, "registrada"), erros)
        self.assertNotEqual(nova["replay_id"], replay_id)

    def test_replay_ctl_falha_na_partida_que_nao_grava_encerra_a_execucao_e_sai_com_2(self):
        """REV-M2.a, achado A6: criar e falhar são duas transações. Se o `falhar` não grava (erro do banco), a execução
        recém-criada não fica `pendente` e ativa bloqueando a próxima: a ferramenta a encerra e sai com 2; se nem o
        encerramento grava, sai com 2 e diz como encerrá-la."""
        from src.services.replay_service import ReplayService

        diretorio = preparacao_sintetica(self.pasta / "net3" / f"sem-falhou-{uuid.uuid4().hex[:6]}", amostras=AMOSTRAS)
        self.importar(carregar_preparacao(diretorio))
        with open(diretorio / "links.csv", "ab") as arquivo:                         # a conferência vai recusar
            arquivo.write(b"\r\n")
        queda = RuntimeError("conexão perdida (simulada)")
        with mock.patch.object(ReplayService, "falhar", side_effect=queda):
            codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(diretorio))
        self.assertEqual((codigo, resultado["resultado"], resultado["encerrada"]), (2, "erro", True), erros)
        self.assertEqual(resultado["erro_falhar"], {"tipo": "RuntimeError", "sqlstate": None})
        replay_id = resultado["replay_id"]
        self.assertEqual(self.repos.replay.obter(replay_id).state, "encerrada")
        self.assertEqual(resultado["replay"]["state"], "encerrada")
        self.assertEqual(self.pedidos(replay_id), [])                                  # nenhum iniciar pedido
        self.assertIn("foi encerrada e não bloqueia uma nova reprodução", erros)
        codigo, _, erros, nova = self.executar("iniciar", "--preparacao", str(self.diretorio))   # não ficou ativa
        self.assertEqual((codigo, nova["resultado"]), (0, "registrada"), erros)
        self.servico.aplicar_controle(nova["replay_id"], "encerrar", solicitado_por="limpeza-do-teste")
        with mock.patch.object(ReplayService, "falhar", side_effect=queda), \
                mock.patch.object(ReplayService, "aplicar_controle", side_effect=queda):
            codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(diretorio))
        self.assertEqual((codigo, resultado["resultado"], resultado["encerrada"]), (2, "erro", False), erros)
        self.assertEqual(resultado["replay"]["state"], "pendente")
        self.assertIn(f"encerre-a com replay_ctl.py encerrar --replay-id {resultado['replay_id']}", erros)

    def test_replay_ctl_preparacao_nao_importada_e_outra_ativa_recusadas_sem_gravar(self):
        nao_importada = preparacao_sintetica(self.pasta / "net3" / f"nova-{uuid.uuid4().hex[:6]}", amostras=AMOSTRAS)
        antes = len(ferramenta.listar_execucoes(self.repos.engine, 1000))
        codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(nao_importada))
        self.assertEqual((codigo, resultado["resultado"]), (1, "nao_importada"), erros)
        self.assertIn("importar_preparacao.py", erros)
        codigo, _, _, resultado = self.executar("iniciar", "--preparacao", str(self.pasta / "inexistente"))
        self.assertEqual((codigo, resultado["resultado"]), (1, "preparacao_ausente"))
        codigo, _, _, resultado = self.executar("iniciar", "--cenario", "outro-cenario",
                                                "--preparacao", str(self.diretorio))
        self.assertEqual((codigo, resultado["resultado"]), (1, "preparacao_ambigua"))
        self.assertEqual(len(ferramenta.listar_execucoes(self.repos.engine, 1000)), antes)
        codigo, _, erros, primeira = self.executar("iniciar", "--preparacao", str(self.diretorio))
        self.assertEqual(codigo, 0, erros)
        codigo, _, erros, resultado = self.executar("iniciar", "--preparacao", str(self.diretorio))
        self.assertEqual((codigo, resultado["resultado"]), (1, "outra_ativa"))
        self.assertEqual(resultado["replay"]["replay_id"], primeira["replay_id"])
        self.assertIn("DEC-042, item 4", erros)
        self.assertEqual(len(ferramenta.listar_execucoes(self.repos.engine, 1000)), antes + 1)

    @rastreia("CA-052", "TOP-07")
    def test_replay_ctl_novo_inicio_exige_novo_id_e_listar_mostra_as_execucoes(self):
        """CA-052: recomeçar é sempre uma execução nova; a encerrada não volta a iniciar."""
        worker = self.novo_worker()
        primeira = self.iniciado(worker)
        codigo, _, erros, _ = self.executar("encerrar", "--aguardar", AGUARDAR, worker=worker)
        self.assertEqual(codigo, 0, erros)
        codigo, _, erros, resultado = self.executar("iniciar", "--replay-id", primeira)
        self.assertEqual((codigo, resultado["resultado"]), (1, "estado_incompativel"))
        segunda = self.iniciado(worker)
        self.assertNotEqual(segunda, primeira)
        codigo, saida, _, lista = self.executar("listar", "--limite", "50")
        self.assertEqual(codigo, 0)
        ids = [execucao["replay_id"] for execucao in lista["execucoes"]]
        self.assertLess(ids.index(segunda), ids.index(primeira))                      # mais recente primeiro
        estados = {execucao["replay_id"]: execucao["state"] for execucao in lista["execucoes"]}
        self.assertEqual((estados[primeira], estados[segunda]), ("encerrada", "executando"))
        self.assertIn(segunda, saida)
        codigo, _, _, um = self.executar("listar", "--limite", "1")
        self.assertEqual([execucao["replay_id"] for execucao in um["execucoes"]], [segunda])
        codigo, _, _, resultado = self.executar("listar", "--limite", "0")
        self.assertEqual((codigo, resultado["resultado"]), (1, "recusada"))

    def test_replay_ctl_iniciar_pelo_cenario_padrao_usa_a_reference_v1_importada(self):
        """A demonstração do M2 (`iniciar --cenario net3-reference-v1`), com a preparação real importada e conferida."""
        referencia = carregar_preparacao(REFERENCIA)
        self.importar(referencia)
        codigo, saida, erros, resultado = self.executar("iniciar", "--cenario", "net3-reference-v1")
        self.assertEqual((codigo, resultado["resultado"]), (0, "registrada"), erros)
        self.assertEqual(resultado["preparation_id"], referencia.id)
        self.assertEqual(Path(resultado["diretorio"]).resolve(), REFERENCIA.resolve())
        self.assertEqual((resultado["replay"]["sample_count"], resultado["replay"]["rede_versao"]),
                         (169, referencia.network_sha256))
        codigo, _, erros, resultado = self.executar("encerrar", "--aguardar", AGUARDAR, worker=self.novo_worker())
        self.assertEqual((codigo, resultado["replay"]["state"]), (0, "encerrada"), erros)

    # -- quem pode usar a ferramenta -----------------------------------------------------------

    def test_replay_ctl_login_do_web_app_so_le_e_superusuario_e_schema_sem_migracao_recusados(self):
        """DEC-042, item 3: avaliadores só leem — o login do Web App é recusado pela ferramenta e não grava em
        `replay_runs` (nem cria nem muda execução); comandos só como tarefas `controle_replay` (modo operador)."""
        import sqlalchemy as sa

        from src.persistence.postgres.engine import criar_engine

        for usuario, trecho in ((LOGIN_APP, "só lê"), ("aquagraph_admin", "superusuário")):
            with self.subTest(usuario=usuario):
                codigo, _, erros, resultado = self.executar("iniciar", AQUAGRAPH_DB_USUARIO=usuario)
                self.assertEqual((codigo, resultado["resultado"]), (2, "erro"))
                self.assertIn(trecho, erros)
        worker = self.novo_worker()
        replay_id = self.iniciado(worker)
        login = criar_engine(dataclasses.replace(banco_pg(usuario=LOGIN_APP), schema=self.schema))
        self.engines.append(login)
        comandos = {
            "INSERT": ("INSERT INTO replay_runs (id, preparation_id, state) VALUES (:id, :p, 'pendente')",
                       {"id": f"replay-web-{uuid.uuid4().hex}", "p": self.preparacao.id}),
            "UPDATE": ("UPDATE replay_runs SET state = 'pausada' WHERE id = :id", {"id": replay_id}),
        }
        for nome, (comando, valores) in comandos.items():
            with self.subTest(comando=nome):
                with self.assertRaises(sa.exc.DBAPIError) as contexto:
                    with login.begin() as conexao:
                        conexao.execute(sa.text(comando), valores)
                self.assertEqual(contexto.exception.orig.sqlstate, SEM_PRIVILEGIO)
        self.assertEqual(self.repos.replay.obter(replay_id).state, "executando")
        codigo, _, erros, resultado = self.executar("status", AQUAGRAPH_DB_SCHEMA=f"t_sem_0002a_{uuid.uuid4().hex[:8]}")
        self.assertEqual((codigo, resultado["resultado"]), (2, "erro"))
        self.assertIn("0002a_status_sistema", erros)
        codigo, _, erros, resultado = self.executar("status", AQUAGRAPH_DB_PAPEL="papel_inexistente_top_07")
        self.assertEqual(codigo, 2)
        self.assertNotIn("Traceback", erros)
        codigo, _, erros, _ = self.executar("status", AQUAGRAPH_PERSISTENCIA="memoria")
        self.assertEqual(codigo, 2)
        self.assertIn("AQUAGRAPH_PERSISTENCIA=postgres", erros)


if __name__ == "__main__":
    unittest.main()
