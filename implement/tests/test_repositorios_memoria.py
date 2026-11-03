"""T00-18 (cap. 2 §2.4, §2.5.1, §2.5.8 e §2.6.7; DEC-040; RNF-009): portas, memória, motores e bootstrap.

- `ContratoRepositorios` é o **mixin de contrato** das portas de `src/persistence/ports.py`: não é
  `TestCase` e não roda sozinho. Cada implementação o combina com `unittest.TestCase` e define
  `criar_repositorios(relogio)`. Aqui roda contra `RepositoriosMemoria`; o `test_pg_repositorios.py`
  (TNET3-08; ampliado na TOP-08) roda o **mesmo** mixin contra o PostgreSQL. Cada fatia que
  acrescentar uma porta acrescenta os testes dela ao mixin.
- Os motores de `src/services/motores.py` são conferidos contra `contracts/README.md` §5.2 (nomes) e
  contra a tabela de assinaturas v2 do cap. 3 §3.3.17 (`docs/plano/03-contrato-dados.md`).
- A raiz de composição é exercitada pelo perfil `memoria` (`contexto_memoria` de `tests/apoio.py`).

Todos os dados são sintéticos (`fonte="teste_sintetico"`), criados aqui; nenhum mock do produto é lido.
"""

from datetime import datetime, timedelta, timezone
import inspect
import json
from pathlib import Path
import re
import tempfile
import threading
import typing
import unittest

from apoio import contexto_memoria, fixture, rastreia
from src import bootstrap
from src.config import carregar_configuracao
from src.domain import models as m
from src.persistence.memory import RepositoriosMemoria
from src.persistence.ports import PROVENIENCIAS, EntityRepository, Repositorios, VersaoEntidade
from src.services import motores


REPOSITORIO = Path(__file__).resolve().parents[2]
CONTRATO = REPOSITORIO / "contracts" / "README.md"
CAP3 = REPOSITORIO / "docs" / "plano" / "03-contrato-dados.md"
DOMINIO = REPOSITORIO / "implement" / "src" / "domain"

INICIO = datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc)
PONTO = dict(type="Point", coordinates=[0.0, 0.0])


class RelogioManual:
    """Relógio injetável (cap. 2 §2.5): devolve `agora` até ser avançado."""

    def __init__(self, inicio=INICIO):
        self.agora = inicio

    def __call__(self):
        return self.agora

    def avancar(self, **intervalo):
        self.agora += timedelta(**intervalo)


def setor(id_="SET-T1", **campos):
    return m.Setor(**{"id": id_, "nome": "Setor sintético", "fonte": "teste_sintetico",
                      "atualizado_em": INICIO, **campos})


def no(id_="N-T1", setor_id="SET-T1", **campos):
    return m.No(**{"id": id_, "setor_id": setor_id, "coordenadas": dict(PONTO),
                   "elevacao_origem": "desconhecida", "tipo": "junção", "fonte": "teste_sintetico",
                   "atualizado_em": INICIO, "qualidade_cadastro": "parcial", **campos})


def inspecao(id_="INSP-T1", **campos):
    return m.Inspecao(**{"id": id_, "trecho_id": "T-T1", "data_inspecao": INICIO, "tipo_inspecao": "acustica",
                         "resultado": "inconclusivo", "descricao": "Laudo sintético", "responsavel": "Equipe T",
                         "fonte": "teste_sintetico", "atualizado_em": INICIO, **campos})


REGISTRO = dict(proveniencia="sintetico", motivo="carga sintética de teste", registrado_por="teste")


# --------------------------------------------------------------------------------------------------
# Mixin de contrato das portas (memória aqui; PostgreSQL no test_pg_repositorios.py)


class ContratoRepositorios:
    """Bateria única das portas de persistência. A subclasse define `criar_repositorios(relogio)`."""

    def criar_repositorios(self, relogio):
        raise NotImplementedError

    def setUp(self):
        super().setUp()
        self.relogio = RelogioManual()
        self.repos = self.criar_repositorios(self.relogio)
        self.entidades = self.repos.entidades

    # -- forma -------------------------------------------------------------------------------

    def test_repositorios_implementacao_satisfaz_portas(self):
        self.assertIsInstance(self.repos, Repositorios)
        self.assertIsInstance(self.repos.entidades, EntityRepository)

    # -- add / get ---------------------------------------------------------------------------

    def test_entidades_add_get_devolve_copia_igual(self):
        original = no()
        self.entidades.add(original, **REGISTRO)
        lido = self.entidades.get(m.No, "N-T1")
        self.assertEqual(lido, original)
        self.assertIsNot(lido, original)

    def test_entidades_get_inexistente_ou_outro_tipo_devolve_none(self):
        self.entidades.add(no(), **REGISTRO)
        self.assertIsNone(self.entidades.get(m.No, "N-XX"))
        self.assertIsNone(self.entidades.get(m.Setor, "N-T1"))

    def test_entidades_alterar_entrada_ou_saida_nao_altera_repositorio(self):
        original = no()
        self.entidades.add(original, **REGISTRO)
        original.coordenadas["coordinates"][0] = 99.0
        lido = self.entidades.get(m.No, "N-T1")
        lido.coordenadas["coordinates"][1] = 77.0
        self.assertEqual(self.entidades.get(m.No, "N-T1").coordenadas["coordinates"], [0.0, 0.0])
        self.entidades.history(m.No, "N-T1")[0].entidade.coordenadas["coordinates"][0] = 55.0
        self.assertEqual(self.entidades.get(m.No, "N-T1").coordenadas["coordinates"], [0.0, 0.0])

    def test_entidades_id_repetido_entre_tipos_recusado_sem_efeito(self):
        self.entidades.add(setor("X-1"), **REGISTRO)
        with self.assertRaises(ValueError):
            self.entidades.add(no("X-1"), **REGISTRO)
        with self.assertRaises(ValueError):
            self.entidades.add(setor("X-1", nome="Outro"), **REGISTRO)
        self.assertIsNone(self.entidades.get(m.No, "X-1"))
        self.assertEqual(self.entidades.get(m.Setor, "X-1").nome, "Setor sintético")
        self.assertEqual(len(self.entidades.history(m.Setor, "X-1")), 1)

    def test_entidades_proveniencia_fora_da_dec033_recusada(self):
        for proveniencia in ("estimado", "mock", "", "SIMULADO"):
            with self.subTest(proveniencia=proveniencia), self.assertRaises(ValueError):
                self.entidades.add(no(), **{**REGISTRO, "proveniencia": proveniencia})
        self.assertEqual(self.entidades.list_entities(m.No), [])

    def test_entidades_add_aceita_as_quatro_proveniencias(self):
        for indice, proveniencia in enumerate(PROVENIENCIAS):
            self.entidades.add(no(f"N-P{indice}"), **{**REGISTRO, "proveniencia": proveniencia})
            self.assertEqual(self.entidades.history(m.No, f"N-P{indice}")[0].proveniencia, proveniencia)

    def test_entidades_motivo_ou_autor_vazio_recusado(self):
        for campo in ("motivo", "registrado_por"):
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                self.entidades.add(no(), **{**REGISTRO, campo: "  "})
        with self.assertRaises(ValueError):
            self.entidades.add(no(), **REGISTRO, lote_id="")
        self.assertIsNone(self.entidades.get(m.No, "N-T1"))

    def test_entidades_tipo_nao_suportado_recusado(self):
        with self.assertRaises(TypeError):
            self.entidades.add(m.Evidencia(tipo="relato", referencia_id="EV-1", descricao="x", timestamp=INICIO),
                               **REGISTRO)
        with self.assertRaises(TypeError):
            self.entidades.get(m.Evidencia, "EV-1")

    def test_entidades_invariante_violada_recusada_sem_efeito(self):
        invalido = no()
        invalido.elevacao_m = 10.0  # elevação conhecida com origem "desconhecida"
        with self.assertRaises(ValueError):
            self.entidades.add(invalido, **REGISTRO)
        self.assertIsNone(self.entidades.get(m.No, "N-T1"))

    def test_entidades_relogio_sem_timezone_recusado_sem_efeito(self):
        self.relogio.agora = datetime(2026, 10, 31, 12, 0)
        with self.assertRaises(ValueError):
            self.entidades.add(no(), **REGISTRO)
        self.assertIsNone(self.entidades.get(m.No, "N-T1"))

    @rastreia("RNF-009", "T00-18")
    def test_entidades_versao1_registra_metadados_de_proveniencia(self):
        self.entidades.add(no(), **REGISTRO, lote_id="LOTE-T1")
        [versao] = self.entidades.history(m.No, "N-T1")
        self.assertIsInstance(versao, VersaoEntidade)
        self.assertEqual((versao.versao, versao.proveniencia, versao.motivo, versao.registrado_por,
                          versao.registrado_em, versao.lote_id),
                         (1, "sintetico", "carga sintética de teste", "teste", INICIO, "LOTE-T1"))

    # -- append_version / history ------------------------------------------------------------

    @rastreia("AGENTS-3.5", "RNF-009", "T00-18")
    def test_entidades_append_version_preserva_versoes_anteriores(self):
        """Correção é nova versão; a anterior continua consultável (append-only; F08)."""
        self.entidades.add(inspecao(), **REGISTRO, lote_id="LOTE-T1")
        self.relogio.avancar(hours=1)
        corrigida = inspecao(descricao="Laudo corrigido", resultado="normal")
        self.assertEqual(self.entidades.append_version(corrigida, motivo="correção do laudo",
                                                       registrado_por="Equipe T"), 2)
        self.relogio.avancar(hours=1)
        self.assertEqual(self.entidades.append_version(inspecao(descricao="Terceira"), motivo="revisão",
                                                       registrado_por="Equipe T"), 3)
        historico = self.entidades.history(m.Inspecao, "INSP-T1")
        self.assertEqual([v.versao for v in historico], [1, 2, 3])
        self.assertEqual([v.entidade.descricao for v in historico], ["Laudo sintético", "Laudo corrigido", "Terceira"])
        self.assertEqual([v.registrado_em for v in historico], [INICIO, INICIO + timedelta(hours=1),
                                                                 INICIO + timedelta(hours=2)])
        self.assertEqual([v.proveniencia for v in historico], ["sintetico"] * 3)   # herdada
        self.assertEqual([v.lote_id for v in historico], ["LOTE-T1", None, None])
        self.assertEqual(historico[1].motivo, "correção do laudo")
        self.assertEqual(self.entidades.get(m.Inspecao, "INSP-T1").descricao, "Terceira")

    def test_entidades_append_version_inexistente_recusada(self):
        with self.assertRaises(ValueError):
            self.entidades.append_version(no(), motivo="x", registrado_por="teste")
        self.assertEqual(self.entidades.history(m.No, "N-T1"), [])

    def test_entidades_append_version_com_outro_tipo_recusada(self):
        self.entidades.add(setor("X-1"), **REGISTRO)
        with self.assertRaises(ValueError):
            self.entidades.append_version(no("X-1"), motivo="x", registrado_por="teste")
        self.assertEqual(len(self.entidades.history(m.Setor, "X-1")), 1)

    def test_entidades_append_version_invalida_recusada_sem_efeito(self):
        self.entidades.add(no(), **REGISTRO)
        invalido = no()
        invalido.elevacao_m = 3.0
        with self.assertRaises(ValueError):
            self.entidades.append_version(invalido, motivo="x", registrado_por="teste")
        with self.assertRaises(ValueError):
            self.entidades.append_version(no(), motivo="", registrado_por="teste")
        self.assertEqual(len(self.entidades.history(m.No, "N-T1")), 1)

    def test_entidades_history_inexistente_lista_vazia(self):
        self.assertEqual(self.entidades.history(m.No, "N-XX"), [])

    # O filtro `ate` (instante simulado, não-futuro, pelo instante de referência do evento) entra
    # no mixin na TOP-08.b, junto com `instante_referencia` (cap. 2 §2.5.1 e §2.6.3).

    # -- list_entities ----------------------------------------------------------------------

    def test_entidades_list_entities_ordem_de_registro_e_filtro_por_setor(self):
        self.entidades.add(no("N-B", setor_id="SET-T1"), **REGISTRO)
        self.entidades.add(no("N-A", setor_id="SET-T2"), **REGISTRO)
        self.entidades.add(no("N-C", setor_id="SET-T1"), **REGISTRO)
        self.entidades.append_version(no("N-A", setor_id="SET-T1"), motivo="mudança de setor", registrado_por="t")
        self.assertEqual([n.id for n in self.entidades.list_entities(m.No)], ["N-B", "N-A", "N-C"])
        self.assertEqual([n.id for n in self.entidades.list_entities(m.No, setor_id="SET-T1")], ["N-B", "N-A", "N-C"])
        self.assertEqual(self.entidades.list_entities(m.No, setor_id="SET-T2"), [])
        self.assertEqual(self.entidades.list_entities(m.Setor), [])

    def test_entidades_list_entities_setor_em_tipo_sem_setor_recusado(self):
        with self.assertRaises(TypeError):
            self.entidades.list_entities(m.Inspecao, setor_id="SET-T1")

    # -- transacao ---------------------------------------------------------------------------

    @rastreia("RNF-009", "T00-18")
    def test_transacao_excecao_desfaz_todas_as_escritas_do_bloco(self):
        self.entidades.add(inspecao(), **REGISTRO)
        with self.assertRaisesRegex(RuntimeError, "falha simulada"):
            with self.repos.transacao() as repos:
                repos.entidades.add(no(), **REGISTRO)
                repos.entidades.append_version(inspecao(descricao="v2"), motivo="x", registrado_por="t")
                raise RuntimeError("falha simulada")
        self.assertIsNone(self.entidades.get(m.No, "N-T1"))
        self.assertEqual(len(self.entidades.history(m.Inspecao, "INSP-T1")), 1)
        self.entidades.add(no(), **REGISTRO)   # o ID desfeito volta a estar livre
        self.assertIsNotNone(self.entidades.get(m.No, "N-T1"))

    def test_transacao_sucesso_confirma_escritas(self):
        with self.repos.transacao() as repos:
            repos.entidades.add(no(), **REGISTRO)
            repos.entidades.add(setor(), **REGISTRO)
        self.assertIsNotNone(self.entidades.get(m.No, "N-T1"))
        self.assertIsNotNone(self.entidades.get(m.Setor, "SET-T1"))

    def test_transacao_aninhada_falha_interna_preserva_escritas_externas(self):
        with self.repos.transacao() as externa:
            externa.entidades.add(setor(), **REGISTRO)
            with self.assertRaises(ValueError):
                with externa.transacao() as interna:
                    interna.entidades.add(no(), **REGISTRO)
                    interna.entidades.add(no(), **REGISTRO)   # ID repetido
        self.assertIsNotNone(self.entidades.get(m.Setor, "SET-T1"))
        self.assertIsNone(self.entidades.get(m.No, "N-T1"))


class RepositoriosMemoriaTests(ContratoRepositorios, unittest.TestCase):
    """Mixin de contrato contra `RepositoriosMemoria`, mais o que é específico da memória."""

    def criar_repositorios(self, relogio):
        return RepositoriosMemoria(relogio=relogio)

    def test_memoria_instancias_independentes(self):
        outra = RepositoriosMemoria(relogio=self.relogio)
        self.entidades.add(no(), **REGISTRO)
        self.assertIsNone(outra.entidades.get(m.No, "N-T1"))
        outra.entidades.add(no(), **REGISTRO)   # sem conflito de ID entre instâncias

    def test_memoria_ate_nao_suportado_ate_top08b_recusado(self):
        """`ate` é o instante simulado aplicado ao carimbo do evento (TOP-08.b), nunca o de registro."""
        self.entidades.add(inspecao(), **REGISTRO)
        for instante in (INICIO, INICIO + timedelta(days=1)):
            with self.assertRaisesRegex(NotImplementedError, "TOP-08.b"):
                self.entidades.get(m.Inspecao, "INSP-T1", ate=instante)
            with self.assertRaisesRegex(NotImplementedError, "TOP-08.b"):
                self.entidades.list_entities(m.Inspecao, ate=instante)
        self.assertEqual(self.entidades.get(m.Inspecao, "INSP-T1", ate=None).id, "INSP-T1")
        self.assertEqual([i.id for i in self.entidades.list_entities(m.Inspecao, ate=None)], ["INSP-T1"])

    def test_memoria_transacao_bloqueia_outra_thread_ate_terminar(self):
        """O RLock emula FOR UPDATE: a escrita de outra thread espera o fim da transação."""
        dentro, liberar, ordem = threading.Event(), threading.Event(), []

        def concorrente():
            dentro.wait(5)
            self.entidades.add(setor("SET-OUTRA"), **REGISTRO)
            ordem.append("concorrente")

        fio = threading.Thread(target=concorrente)
        fio.start()
        with self.repos.transacao() as repos:
            repos.entidades.add(no(), **REGISTRO)
            dentro.set()
            fio.join(0.2)
            self.assertTrue(fio.is_alive())        # bloqueada pela transação
            ordem.append("transacao")
        fio.join(5)
        self.assertFalse(fio.is_alive())
        self.assertEqual(ordem, ["transacao", "concorrente"])
        self.assertIsNotNone(self.entidades.get(m.Setor, "SET-OUTRA"))


# --------------------------------------------------------------------------------------------------
# Raiz de composição (src/bootstrap.py, perfil memoria)


class BootstrapTests(unittest.TestCase):
    def test_bootstrap_perfil_memoria_monta_contexto_com_repositorios_vazios(self):
        relogio = RelogioManual()
        contexto = contexto_memoria(relogio=relogio)
        self.assertIsInstance(contexto, bootstrap.ContextoAplicacao)
        self.assertEqual((contexto.config.perfil, contexto.config.persistencia), ("teste", "memoria"))
        self.assertIsNone(contexto.config.banco)
        self.assertEqual(contexto.regras.versao, contexto.config.regras_versao)
        self.assertIsInstance(contexto.repos, RepositoriosMemoria)
        self.assertIs(contexto.relogio, relogio)
        self.assertEqual(contexto.repos.entidades.list_entities(m.No), [])
        contexto.repos.entidades.add(no(), **REGISTRO)
        self.assertEqual(contexto.repos.entidades.history(m.No, "N-T1")[0].registrado_em, INICIO)

    def test_bootstrap_contextos_memoria_independentes(self):
        primeiro, segundo = contexto_memoria(), contexto_memoria()
        primeiro.repos.entidades.add(no(), **REGISTRO)
        self.assertIsNone(segundo.repos.entidades.get(m.No, "N-T1"))

    def test_bootstrap_relogio_padrao_utc_com_timezone(self):
        agora = bootstrap.agora_utc()
        self.assertEqual(agora.utcoffset(), timedelta(0))
        self.assertIs(contexto_memoria().relogio, bootstrap.agora_utc)

    def test_bootstrap_perfil_postgres_monta_replay_e_fila_sem_conectar_e_recusa_o_resto_ate_top08(self):
        """TOP-06.d: o perfil `postgres` monta as portas com implementação PostgreSQL sobre um engine do processo,
        sem conectar ao nascer (porta 1: conectar falharia); entidades e `transacao()` entram na TOP-08."""
        from src.persistence.postgres.replay import PreparacoesPostgres, ReplayLeituraPostgres, ReplayPostgres
        from src.persistence.postgres.tarefas import ArtefatosPostgres, TarefasPostgres

        config = carregar_configuracao(
            {"LOCALAPPDATA": tempfile.gettempdir(), "AQUAGRAPH_PERSISTENCIA": "postgres",
             "AQUAGRAPH_DB_USUARIO": "aquagraph_dev", "AQUAGRAPH_DB_PORTA": "1"},
            Path(tempfile.gettempdir()) / "aquagraph-testes-sem-env" / ".env",
        )
        contexto = bootstrap.criar_contexto(config, papel="aquagraph_worker", aplicacao="aquagraph-worker")
        repos = contexto.repos
        try:
            self.assertIsInstance(repos, bootstrap.RepositoriosPostgres)
            self.assertEqual(
                [type(parte) for parte in (repos.preparacoes, repos.replay, repos.replay_leitura, repos.tarefas,
                                           repos.artefatos)],
                [PreparacoesPostgres, ReplayPostgres, ReplayLeituraPostgres, TarefasPostgres, ArtefatosPostgres])
            self.assertEqual((repos.engine.url.username, repos.engine.url.port, repos.engine.url.password),
                             ("aquagraph_dev", 1, None))                     # sem senha na URL (DEC-026, item 4)
            self.assertEqual(repos.engine.pool.checkedout(), 0)
            with self.assertRaisesRegex(NotImplementedError, "TOP-08"):
                repos.entidades.list_entities(m.No)
            with self.assertRaisesRegex(NotImplementedError, "TOP-08"):
                repos.transacao()
        finally:
            repos.fechar()
        with self.assertRaises(ValueError):
            bootstrap.criar_engine_banco(config.banco, aplicacao=" ")

    def test_bootstrap_repos_injetado_e_usado_e_invalido_recusado(self):
        config = contexto_memoria().config
        repos = RepositoriosMemoria(relogio=RelogioManual())
        self.assertIs(bootstrap.criar_contexto(config, repos=repos).repos, repos)
        with self.assertRaises(TypeError):
            bootstrap.criar_contexto(config, repos=object())
        with self.assertRaises(TypeError):
            bootstrap.criar_contexto(config, relogio=INICIO)

    def test_bootstrap_papel_vazio_recusado_e_ignorado_na_memoria(self):
        config = contexto_memoria().config
        self.assertIsInstance(bootstrap.criar_repositorios(config, papel="aquagraph_app"), RepositoriosMemoria)
        with self.assertRaises(ValueError):
            bootstrap.criar_repositorios(config, papel=" ")


# --------------------------------------------------------------------------------------------------
# Motores do contrato como Protocolos (src/services/motores.py; cap. 2 §2.4)


def _secao(texto, inicio, fim):
    comeco = texto.index(inicio)
    return texto[comeco:texto.index(fim, comeco + len(inicio))]


def _parametros(assinatura):
    """`metodo(a: T, b: Literal["x","y"]) -> R` → ("metodo", [("a", "T"), ("b", 'Literal["x","y"]')], "R")."""
    nome, resto = assinatura.split("(", 1)
    corpo, retorno = resto.rsplit(")", 1)
    partes, atual, profundidade = [], "", 0
    for caractere in corpo:
        if caractere == "," and profundidade == 0:
            partes.append(atual)
            atual = ""
            continue
        if caractere in "[(":
            profundidade += 1
        elif caractere in "])":
            profundidade -= 1
        atual += caractere
    partes.append(atual)
    parametros = []
    for parte in filter(str.strip, partes):
        nome_parametro, _, tipo = parte.partition(":")
        parametros.append((nome_parametro.strip(), tipo.strip() or None))
    return nome.strip(), parametros, retorno.replace("->", "").strip()


def _normalizar(tipo):
    return None if tipo is None else re.sub(r"\s+", "", str(tipo)).replace("'", '"')


def assinaturas_do_contrato():
    """Motor → assinatura em `contracts/README.md` §5.2 (texto vigente, v1)."""
    secao = _secao(CONTRATO.read_text(encoding="utf-8"), "### 5.2 ", "### 5.3 ")
    blocos = re.findall(r"#### [A-E]\. [^\n]*\(`(\w+)`\)\n- \*\*Assinatura:\*\* `([^`]+)`", secao)
    return dict(blocos)


def assinaturas_v2():
    """Motor → assinatura v2 da tabela do cap. 3 §3.3.17 ("Inalterada" → a do contrato)."""
    secao = _secao(CAP3.read_text(encoding="utf-8"), "### 3.3.17 ", "### 3.3.18 ")
    resultado = {}
    for nome, celula in re.findall(r"^\| `(\w+Engine)` \| ([^|]+) \|", secao, flags=re.M):
        celula = celula.strip()
        resultado[nome] = celula.strip("`") if celula.startswith("`") else None
    return resultado


class MotoresTests(unittest.TestCase):
    def test_motores_cinco_protocolos_com_os_nomes_do_contrato(self):
        contrato = assinaturas_do_contrato()
        self.assertEqual(set(contrato), {"DiagnosticEngine", "ObservabilityEngine", "RiskEngine",
                                         "LeakDetectionEngine", "SimulationEngine"})
        self.assertEqual(set(motores.MOTORES), set(contrato))
        self.assertEqual(set(motores.EQUIVALENCIA), set(contrato))
        for nome, assinatura in contrato.items():
            with self.subTest(motor=nome):
                metodo = _parametros(assinatura)[0]
                self.assertTrue(callable(getattr(motores.MOTORES[nome], metodo, None)))

    def test_motores_assinaturas_iguais_as_v2_do_cap3(self):
        contrato, v2 = assinaturas_do_contrato(), assinaturas_v2()
        self.assertEqual(set(v2), set(contrato))
        for nome, protocolo in motores.MOTORES.items():
            with self.subTest(motor=nome):
                metodo, esperados, retorno = _parametros(v2[nome] or contrato[nome])
                assinatura = inspect.signature(getattr(protocolo, metodo))
                obtidos = [(p.name, p.annotation) for p in assinatura.parameters.values() if p.name != "self"]
                self.assertEqual([n for n, _ in obtidos], [n for n, _ in esperados])
                for (parametro, tipo), (_, anotacao) in zip(esperados, obtidos):
                    if tipo is not None:   # a tabela v2 omite o tipo de alguns parâmetros
                        self.assertEqual(_normalizar(anotacao), _normalizar(tipo), parametro)
                self.assertEqual(_normalizar(assinatura.return_annotation), _normalizar(retorno))

    def test_motores_anotacoes_sem_resolver_so_tipos_pendentes(self):
        provisorios = {nome: type(nome, (), {}) for nome in motores.TIPOS_PENDENTES}
        for nome, protocolo in motores.MOTORES.items():
            metodo = next(valor for chave, valor in vars(protocolo).items() if callable(valor) and not chave.startswith("_"))
            with self.subTest(motor=nome):
                typing.get_type_hints(metodo, globalns=vars(motores), localns=provisorios)

    def test_motores_tipos_pendentes_ainda_ausentes_do_dominio(self):
        """Quando a TCV criar o tipo em src/domain/, ele deve ser importado em motores.py (e sair da lista)."""
        definidos = {nome for arquivo in DOMINIO.glob("*.py")
                     for nome in re.findall(r"^class (\w+)", arquivo.read_text(encoding="utf-8"), flags=re.M)}
        self.assertEqual(set(motores.TIPOS_PENDENTES) & definidos, set())

    def test_motores_implementacao_ficticia_satisfaz_protocolo(self):
        class SimulacaoFicticia:
            def run_simulation(self, cenario_id, limite_amostra):
                raise NotImplementedError

        self.assertIsInstance(SimulacaoFicticia(), motores.SimulationEngine)
        self.assertNotIsInstance(SimulacaoFicticia(), motores.RiskEngine)


# --------------------------------------------------------------------------------------------------
# fixture() de tests/apoio.py (DEC-037, item 6)


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.temporaria = tempfile.TemporaryDirectory(prefix="aquagraph_fixture_")
        self.addCleanup(self.temporaria.cleanup)
        self.catalogo = Path(self.temporaria.name) / "catalogo_fixtures.json"

    def gravar(self, dados):
        self.catalogo.write_text(json.dumps(dados), encoding="utf-8")

    def test_fixture_papel_resolvido_no_catalogo(self):
        self.gravar({"fixtures": [{"id": "FX-07", "elemento": "N-SINT-1"}, {"id": "FX-08", "elemento": "N-SINT-2"}]})
        self.assertEqual(fixture("FX-07", catalogo=self.catalogo), {"id": "FX-07", "elemento": "N-SINT-1"})
        self.gravar([{"id": "FX-08", "elemento": "N-SINT-2"}])
        self.assertEqual(fixture("FX-08", catalogo=self.catalogo)["elemento"], "N-SINT-2")

    def test_fixture_papel_invalido_ausente_ou_repetido_recusado(self):
        self.gravar([{"id": "FX-07"}, {"id": "FX-09"}, {"id": "FX-09"}])
        for papel in ("FX-7", "N-60", "fx-07", 7):
            with self.subTest(papel=papel), self.assertRaises(ValueError):
                fixture(papel, catalogo=self.catalogo)
        with self.assertRaises(KeyError):
            fixture("FX-08", catalogo=self.catalogo)
        with self.assertRaises(ValueError):
            fixture("FX-09", catalogo=self.catalogo)

    def test_fixture_catalogo_ausente_erro_explicito_nao_pulo(self):
        with self.assertRaisesRegex(FileNotFoundError, "TMOCK-01"):
            fixture("FX-07", catalogo=Path(self.temporaria.name) / "inexistente.json")
