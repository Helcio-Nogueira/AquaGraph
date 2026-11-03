"""TNET3-08 (cap. 2 §2.5.1, §2.6.4 e §2.6.7; DEC-041, item 6; spec F11 §6.1 e §8): repositórios no PostgreSQL.

Roda o **mesmo** mixin de contrato da porta `PreparationRepository` (`ContratoPreparacoes`, de
`test_replay_preparacao.py`, que também roda contra a memória) contra `PreparacoesPostgres`, num schema
temporário do `aquagraph_test` migrado pelo `CasoPostgres` (`alembic upgrade head`), com o papel
`aquagraph_prep` (`SET ROLE`; cap. 2 §2.6.4). O mixin das entidades (`ContratoRepositorios`, de
`test_repositorios_memoria.py`) entra aqui na TOP-08, com as tabelas `entity_*` (0003).

Além do mixin:
- `reference-v1` importada inteira (COPY numa transação): hash da rede, hash do manifesto LF (`331762ce…`),
  contagens 169/16.393/20.111 e proveniência registrados (CA-021); reimportação recusada sem nenhum efeito
  (CA-040);
- falha no meio da importação (depois do COPY das amostras e dos nós) → rollback total;
- duas importações concorrentes da mesma preparação → um único efeito;
- o papel de aplicação não importa (`permission denied`); um papel inexistente (`SET ROLE` que falha, 22023)
  sobe como erro do banco, não como `PreparacaoInvalida`, sem gravar (REV-M1);
- `tools/importar_preparacao.py` (a demonstração do M1): importada; o mesmo comando de novo → "recusada:
  preparação já registrada (append-only)", sem efeito; schema sem migração e preparação inválida → recusa;
  desde a REV-M1, erro do banco (permissão negada, `SET ROLE` que falha) → saída 2 com JSON na última linha,
  valor fora da faixa do tipo → saída 1 sem gravar, e os padrões de usuário/papel não encobrem o `.env`.

Nada é criado no `aquagraph_dev`; os schemas temporários são removidos com `DROP SCHEMA … CASCADE`.
"""

import contextlib
import dataclasses
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock
import uuid

import sqlalchemy as sa

from apoio import IMPLEMENT, SEM_ENV, CasoPostgres, rastreia, remover_schema
from src.persistence.postgres.replay import PreparacoesPostgres
from src.replay.preparacao import PreparacaoInvalida, PreparacaoJaRegistrada, carregar_preparacao
from test_replay_preparacao import (
    CONTAGENS_REFERENCIA, MANIFESTO_SHA256_LF, REFERENCIA, ContratoPreparacoes, preparacao_sintetica,
)


PAPEL_PREPARACAO = "aquagraph_prep"
FERRAMENTA = IMPLEMENT / "tools" / "importar_preparacao.py"
TABELAS_PREPARACAO = {           # tabela → coluna do ID da preparação
    "hydraulic_preparations": "id", "hydraulic_samples": "preparation_id",
    "hydraulic_node_results": "preparation_id", "hydraulic_link_results": "preparation_id",
}
SEM_PRIVILEGIO = "42501"
PAPEL_INVALIDO = "22023"         # SET ROLE com papel inexistente (invalid_parameter_value)


def contar_linhas(engine, preparation_id: str) -> dict[str, int]:
    with engine.connect() as conexao:
        return {tabela: conexao.execute(sa.text(f'SELECT count(*) FROM "{tabela}" WHERE "{coluna}" = :id'),
                                        {"id": preparation_id}).scalar_one()
                for tabela, coluna in TABELAS_PREPARACAO.items()}


ZERO = dict.fromkeys(TABELAS_PREPARACAO, 0)


def contagens_esperadas(preparacao) -> dict[str, int]:
    return {"hydraulic_preparations": 1, "hydraulic_samples": len(preparacao.amostras),
            "hydraulic_node_results": len(preparacao.nos), "hydraulic_link_results": len(preparacao.ligacoes)}


# --------------------------------------------------------------------------------------------------
# Mixin de contrato da porta PreparationRepository contra o PostgreSQL


class PreparacoesPostgresTests(ContratoPreparacoes, CasoPostgres):
    """`ContratoPreparacoes` contra `PreparacoesPostgres` (papel `aquagraph_prep`), mais o que é do banco."""

    def criar_preparacoes(self):
        return PreparacoesPostgres(self.novo_engine(papel=PAPEL_PREPARACAO))

    def test_pg_preparacoes_falha_no_meio_da_importacao_rollback_total(self):
        """Erro depois do COPY das amostras e dos nós (na mesma transação): nada fica gravado."""
        preparacao = self.sintetica()
        original, parciais = PreparacoesPostgres._copiar, []

        def falhar_nas_ligacoes(repositorio, conexao, tabela, colunas, linhas):
            if tabela == "hydraulic_link_results":
                parciais.append(conexao.execute(sa.text(
                    "SELECT (SELECT count(*) FROM hydraulic_samples WHERE preparation_id = :id), "
                    "(SELECT count(*) FROM hydraulic_node_results WHERE preparation_id = :id)"),
                    {"id": preparacao.id}).one())
                raise RuntimeError("falha simulada no meio da importação")
            return original(repositorio, conexao, tabela, colunas, linhas)

        with mock.patch.object(PreparacoesPostgres, "_copiar", falhar_nas_ligacoes):
            with self.assertRaisesRegex(RuntimeError, "falha simulada"):
                self.preparacoes.importar(preparacao)
        self.assertEqual(parciais, [(3, 3 * 97)])                  # havia escrita parcial na transação
        self.assertEqual(contar_linhas(self.novo_engine(), preparacao.id), ZERO)
        self.assertIsNone(self.preparacoes.obter(preparacao.id))

    def test_pg_preparacoes_importacoes_concorrentes_um_unico_efeito(self):
        preparacao = self.sintetica()
        repositorios = [PreparacoesPostgres(self.novo_engine(papel=PAPEL_PREPARACAO)) for _ in range(2)]
        barreira, resultados = threading.Barrier(2), []

        def importar(repositorio):
            try:
                barreira.wait(10)
                resultados.append(repositorio.importar(preparacao))
            except BaseException as erro:          # noqa: BLE001 — o resultado é conferido abaixo
                resultados.append(erro)

        fios = [threading.Thread(target=importar, args=(repositorio,)) for repositorio in repositorios]
        for fio in fios:
            fio.start()
        for fio in fios:
            fio.join(60)
        self.assertEqual(len(resultados), 2, resultados)
        sucessos = [r for r in resultados if r == preparacao.id]
        recusas = [r for r in resultados if isinstance(r, PreparacaoJaRegistrada)]
        self.assertEqual((len(sucessos), len(recusas)), (1, 1), resultados)
        self.assertEqual(contar_linhas(self.novo_engine(), preparacao.id), contagens_esperadas(preparacao))

    def test_pg_preparacoes_papel_de_aplicacao_nao_importa(self):
        preparacao = self.sintetica()
        aplicacao = PreparacoesPostgres(self.novo_engine(papel="aquagraph_app"))
        with self.assertRaises(sa.exc.DBAPIError) as contexto:
            aplicacao.importar(preparacao)
        self.assertEqual(contexto.exception.orig.sqlstate, SEM_PRIVILEGIO)
        self.assertEqual(contar_linhas(self.novo_engine(), preparacao.id), ZERO)

    def test_pg_preparacoes_set_role_que_falha_sobe_como_erro_do_banco_sem_gravar(self):
        """REV-M1: papel inexistente (`SET ROLE` no `connect`, SQLSTATE 22023, classe 22) é erro de configuração,
        não `PreparacaoInvalida`: o adaptador só converte os erros dos comandos da importação."""
        preparacao = self.sintetica()
        sem_papel = PreparacoesPostgres(self.novo_engine(papel="papel_inexistente_rev_m1"))
        with self.assertRaises(sa.exc.DBAPIError) as contexto:
            sem_papel.importar(preparacao)
        self.assertNotIsInstance(contexto.exception, PreparacaoInvalida)
        self.assertEqual(contexto.exception.orig.sqlstate, PAPEL_INVALIDO)
        self.assertEqual(contar_linhas(self.novo_engine(), preparacao.id), ZERO)


# --------------------------------------------------------------------------------------------------
# reference-v1 inteira


class ReferenciaV1PostgresTests(CasoPostgres):
    """`reference-v1` importada uma vez no `setUpClass` (papel `aquagraph_prep`, uma transação com COPY)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        try:
            cls.preparacao = carregar_preparacao(REFERENCIA)
            engine = cls._engine(papel=PAPEL_PREPARACAO)
            try:
                cls.id_importado = PreparacoesPostgres(engine).importar(cls.preparacao)
            finally:
                engine.dispose()
        except BaseException:
            remover_schema(cls.banco, cls.schema)
            raise

    @classmethod
    def _engine(cls, **ajustes):
        from src.persistence.postgres.engine import criar_engine

        return criar_engine(dataclasses.replace(cls.banco, **ajustes))

    def registro(self, conexao):
        return conexao.execute(sa.text(
            "SELECT id, scenario_id, network_sha256, manifest_sha256, simulated_start, sample_step_s, sample_count, "
            "source, contract_version, manifest, created_at FROM hydraulic_preparations WHERE id = :id"),
            {"id": self.preparacao.id}).mappings().one()

    @rastreia("CA-021", "TNET3-08")
    def test_pg_reference_v1_registrada_com_hashes_contagens_e_proveniencia(self):
        """CA-021: a preparação fica registrada com hash da rede, hash do manifesto, contagens e proveniência."""
        self.assertEqual(self.id_importado, self.preparacao.id)
        with self.novo_engine().connect() as conexao:
            registro = self.registro(conexao)
            bombas_com_velocidade = conexao.execute(sa.text(
                "SELECT count(*) FROM hydraulic_link_results WHERE link_type = 'Pump' AND velocidade_ms IS NOT NULL"
            )).scalar_one()
            negativas = conexao.execute(sa.text(
                "SELECT count(*) FROM hydraulic_node_results WHERE preparation_id = :id AND pressao_mca < 0"),
                {"id": self.preparacao.id}).scalar_one()
            ultima = conexao.execute(sa.text(
                "SELECT sample_index, elapsed_s, simulated_at FROM hydraulic_samples WHERE preparation_id = :id "
                "ORDER BY sample_index DESC LIMIT 1"), {"id": self.preparacao.id}).one()
        proveniencia = json.loads((IMPLEMENT / "data" / "reference" / "net3" / "provenance.json")
                                  .read_text(encoding="utf-8"))
        self.assertEqual(registro["network_sha256"], proveniencia["model"]["sha256"])
        self.assertEqual(registro["manifest_sha256"], MANIFESTO_SHA256_LF)
        self.assertEqual((registro["sample_count"], registro["sample_step_s"], registro["contract_version"]),
                         (169, 3600, 1))
        self.assertEqual(registro["source"], "simulado")
        self.assertEqual(registro["scenario_id"], "net3-reference-v1")
        self.assertEqual(registro["manifest"]["counts"], CONTAGENS_REFERENCIA)
        self.assertEqual(registro["manifest"]["input_provenance"]["model"]["sha256"], registro["network_sha256"])
        self.assertEqual(registro["manifest"]["temporal_origin"], "demonstracao_sintetica")
        self.assertEqual(registro["manifest"]["files"], self.preparacao.manifest["files"])
        self.assertEqual(contar_linhas(self.novo_engine(), self.preparacao.id), {
            "hydraulic_preparations": 1, "hydraulic_samples": 169,
            "hydraulic_node_results": 16393, "hydraulic_link_results": 20111})
        self.assertEqual(bombas_com_velocidade, 0)
        self.assertEqual(negativas, self.preparacao.manifest["pressure_diagnostics"]["negative_samples"])
        self.assertEqual((ultima.sample_index, ultima.elapsed_s), (168, 168 * 3600))
        self.assertEqual(ultima.simulated_at, self.preparacao.amostras[-1].simulated_at)

    @rastreia("CA-040", "TNET3-08")
    def test_pg_reference_v1_reimportacao_recusada_sem_nenhum_efeito(self):
        """CA-040: reimportar `reference-v1` é recusado (append-only) e nada muda no banco."""
        consulta = self.novo_engine()
        with consulta.connect() as conexao:
            antes = (self.registro(conexao), contar_linhas(consulta, self.preparacao.id))
        repositorio = PreparacoesPostgres(self.novo_engine(papel=PAPEL_PREPARACAO))
        for tentativa in (self.preparacao, carregar_preparacao(REFERENCIA)):
            with self.assertRaisesRegex(PreparacaoJaRegistrada, r"preparação já registrada \(append-only\)"):
                repositorio.importar(tentativa)
        with consulta.connect() as conexao:
            depois = (self.registro(conexao), contar_linhas(consulta, self.preparacao.id))
            total = conexao.execute(sa.text("SELECT count(*) FROM hydraulic_preparations")).scalar_one()
        self.assertEqual(depois, antes)
        self.assertEqual(total, 1)

    def test_pg_reference_v1_obter_igual_a_carregada(self):
        obtida = PreparacoesPostgres(self.novo_engine(papel=PAPEL_PREPARACAO)).obter(self.preparacao.id)
        self.assertEqual(obtida, self.preparacao)
        self.assertEqual(obtida.contagens, CONTAGENS_REFERENCIA)


# --------------------------------------------------------------------------------------------------
# tools/importar_preparacao.py


def carregar_ferramenta():
    especificacao = importlib.util.spec_from_file_location("importar_preparacao_tnet3_08", FERRAMENTA)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


class ImportarPreparacaoFerramentaTests(CasoPostgres):
    """A ferramenta da demonstração do M1, apontada para o schema temporário do `aquagraph_test`."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.ferramenta = carregar_ferramenta()

    def ambiente(self, **ajustes):
        return {
            "AQUAGRAPH_PERFIL": "teste", "AQUAGRAPH_PERSISTENCIA": "postgres",
            "AQUAGRAPH_DB_HOST": self.banco.host, "AQUAGRAPH_DB_PORTA": str(self.banco.porta),
            "AQUAGRAPH_DB_NOME": self.banco.nome, "AQUAGRAPH_DB_USUARIO": self.banco.usuario,
            "AQUAGRAPH_DB_SCHEMA": self.schema, "PGPASSFILE": str(self.banco.pgpassfile),
            "AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes"),
            **ajustes,
        }

    def executar(self, preparacao: Path, **ajustes) -> tuple[int, str, str, dict]:
        saida, erros = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(erros):
            codigo = self.ferramenta.main(["--preparacao", str(preparacao)], ambiente=self.ambiente(**ajustes),
                                          arquivo_env=SEM_ENV)
        ultima = saida.getvalue().strip().splitlines()[-1]
        return codigo, saida.getvalue(), erros.getvalue(), json.loads(ultima)

    @rastreia("CA-040", "TNET3-08")
    def test_ferramenta_importa_reference_v1_e_recusa_a_reimportacao_sem_efeito(self):
        """CA-040 (demonstração do M1): o mesmo comando duas vezes; a segunda é recusada e não muda nada."""
        codigo, saida, erros, resultado = self.executar(REFERENCIA)
        self.assertEqual(codigo, 0, erros)
        self.assertIn("importada: net3-preparation-c27d1b287d984975aaf955f37bf10eed", saida)
        self.assertEqual((resultado["resultado"], resultado["manifest_sha256"], resultado["papel"]),
                         ("importada", MANIFESTO_SHA256_LF, PAPEL_PREPARACAO))
        self.assertEqual(resultado["contagens"], CONTAGENS_REFERENCIA)
        consulta = self.novo_engine()
        antes = contar_linhas(consulta, resultado["id"])
        self.assertEqual(antes, {"hydraulic_preparations": 1, "hydraulic_samples": 169,
                                 "hydraulic_node_results": 16393, "hydraulic_link_results": 20111})

        codigo, saida, erros, resultado = self.executar(REFERENCIA)
        self.assertEqual(codigo, 1)
        self.assertIn("recusada: preparação já registrada (append-only)", erros)
        self.assertEqual(resultado["resultado"], "recusada")
        self.assertEqual(contar_linhas(consulta, resultado["id"]), antes)

    def test_ferramenta_preparacao_invalida_recusada_sem_gravar(self):
        with tempfile.TemporaryDirectory(prefix="aquagraph-tnet3-08-ferramenta-") as pasta:
            diretorio = preparacao_sintetica(Path(pasta) / "falhou",
                                             ajustar_manifesto=lambda m: m.update(status="failed"))
            codigo, _, erros, resultado = self.executar(diretorio)
        self.assertEqual(codigo, 1)
        self.assertIn("recusada: preparação inválida", erros)
        self.assertEqual(resultado["resultado"], "recusada")
        with self.novo_engine().connect() as conexao:
            self.assertEqual(conexao.execute(sa.text(
                "SELECT count(*) FROM hydraulic_preparations WHERE id LIKE 'net3-preparation-teste-%'")).scalar_one(), 0)

    def test_ferramenta_erro_do_banco_sai_com_2_e_json_na_ultima_linha(self):
        """REV-M1: permissão negada (papel do Web App) e falha de `SET ROLE` → saída 2, "erro", SQLSTATE no JSON;
        nada gravado. A saída 1 fica só para a preparação recusada."""
        casos = (("aquagraph_app", "42501"), ("papel_inexistente_rev_m1", "22023"))
        with tempfile.TemporaryDirectory(prefix="aquagraph-rev-m1-ferramenta-") as pasta:
            diretorio = preparacao_sintetica(Path(pasta) / "valida")
            for papel, sqlstate in casos:
                with self.subTest(papel=papel):
                    codigo, saida, erros, resultado = self.executar(diretorio, AQUAGRAPH_DB_PAPEL=papel)
                    self.assertEqual(codigo, 2, erros)
                    self.assertEqual(resultado["resultado"], "erro")
                    self.assertEqual(resultado["papel"], papel)
                    self.assertEqual(resultado["banco_erro"]["sqlstate"], sqlstate)
                    self.assertIn("erro do banco ao importar", erros)
                    self.assertNotIn("Traceback", erros)
                    self.assertEqual(json.loads(saida.strip().splitlines()[-1]), resultado)
                    self.assertEqual(contar_linhas(self.novo_engine(), resultado["id"]), ZERO)

    def test_ferramenta_valor_fora_da_faixa_do_banco_recusado_com_saida_1_sem_gravar(self):
        """REV-M1: `estado_codigo` fora de `smallint` é recusado na validação (saída 1), antes do COPY."""
        def fora_da_faixa(nome, linhas):
            if nome == "links.csv":
                linhas[1][9] = "99999"
            return linhas

        with tempfile.TemporaryDirectory(prefix="aquagraph-rev-m1-ferramenta-") as pasta:
            diretorio = preparacao_sintetica(Path(pasta) / "faixa", ajustar_linhas=fora_da_faixa)
            codigo, _, erros, resultado = self.executar(diretorio)
        self.assertEqual(codigo, 1)
        self.assertIn("fora da faixa -32768..32767", erros)
        self.assertEqual(resultado["resultado"], "recusada")
        with self.novo_engine().connect() as conexao:
            self.assertEqual(conexao.execute(sa.text(
                "SELECT count(*) FROM hydraulic_preparations WHERE id LIKE 'net3-preparation-teste-%'")).scalar_one(), 0)

    def test_ferramenta_schema_sem_migracao_ou_superusuario_recusados_com_saida_2(self):
        codigo, _, erros, resultado = self.executar(REFERENCIA, AQUAGRAPH_DB_SCHEMA=f"t_sem_migracao_{uuid.uuid4().hex[:8]}")
        self.assertEqual(codigo, 2)
        self.assertIn("não tem a revisão 0001_replay_temporal", erros)
        self.assertIn("alembic", erros)
        self.assertEqual(resultado["resultado"], "erro")
        codigo, _, erros, _ = self.executar(REFERENCIA, AQUAGRAPH_DB_USUARIO="aquagraph_admin")
        self.assertEqual(codigo, 2)
        self.assertIn("superusuário", erros)
        codigo, _, erros, _ = self.executar(REFERENCIA, AQUAGRAPH_PERSISTENCIA="memoria")
        self.assertEqual(codigo, 2)
        self.assertIn("AQUAGRAPH_PERSISTENCIA=postgres", erros)


AMBIENTE_SEM_BANCO = {"AQUAGRAPH_DIR_DADOS": str(Path(tempfile.gettempdir()) / "aquagraph-testes")}


class FerramentaPadroesTests(unittest.TestCase):
    """REV-M1: os padrões de usuário e papel da ferramenta não encobrem o `.env` (sem banco)."""

    @classmethod
    def setUpClass(cls):
        cls.ferramenta = carregar_ferramenta()

    def executar(self, ambiente: dict, linhas_env: list[str] | None) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory(prefix="aquagraph-rev-m1-env-") as pasta:
            arquivo_env = Path(pasta) / ".env"
            if linhas_env is not None:
                arquivo_env.write_text("\n".join(linhas_env) + "\n", encoding="utf-8")
            saida = io.StringIO()
            with contextlib.redirect_stdout(saida), contextlib.redirect_stderr(io.StringIO()):
                codigo = self.ferramenta.main(["--preparacao", str(Path(pasta) / "inexistente")],
                                              ambiente={"AQUAGRAPH_PERFIL": "teste", **AMBIENTE_SEM_BANCO,
                                                        **ambiente},
                                              arquivo_env=arquivo_env)
        return codigo, json.loads(saida.getvalue().strip().splitlines()[-1])

    def test_ferramenta_padroes_valores_do_env_prevalecem_sobre_os_padroes(self):
        codigo, resultado = self.executar(
            {}, ["AQUAGRAPH_DB_USUARIO=usuario_do_env", "AQUAGRAPH_DB_PAPEL=papel_do_env"])
        self.assertEqual(codigo, 1)                              # preparação inexistente, depois da configuração
        self.assertEqual((resultado["usuario"], resultado["papel"]), ("usuario_do_env", "papel_do_env"))

    def test_ferramenta_padroes_ambiente_prevalece_sobre_o_env(self):
        _, resultado = self.executar({"AQUAGRAPH_DB_PAPEL": "papel_do_ambiente"},
                                     ["AQUAGRAPH_DB_USUARIO=usuario_do_env", "AQUAGRAPH_DB_PAPEL=papel_do_env"])
        self.assertEqual((resultado["usuario"], resultado["papel"]), ("usuario_do_env", "papel_do_ambiente"))

    def test_ferramenta_padroes_sem_env_ou_com_valor_vazio_usam_os_padroes(self):
        for linhas in (None, ["AQUAGRAPH_DB_USUARIO=", "AQUAGRAPH_DB_PAPEL=  "]):
            with self.subTest(linhas=linhas):
                _, resultado = self.executar({}, linhas)
                self.assertEqual((resultado["usuario"], resultado["papel"]), ("aquagraph_dev", "aquagraph_prep"))


if __name__ == "__main__":
    unittest.main()
