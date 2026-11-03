"""TNET3-08 (cap. 2 §2.2.5; DEC-041, itens 5 e 6): cabeçalhos CSV e chaves do manifesto ↔ `contracts/replay-temporal.md`.

O contrato do replay (seção "Artefato de preparação", v1 mantida na v2) descreve os CSV e o manifesto da
preparação em texto. Este teste lê esse texto e confere, sem banco:
- as colunas de `samples.csv`, `nodes.csv` e `links.csv` = as de `src/replay/preparacao.py` = os cabeçalhos
  reais de `reference-v1`, e o mapeamento delas para as colunas das tabelas `hydraulic_*` (`tabelas.py`) usado
  pela importação (`src/persistence/postgres/replay.py`);
- os tipos WNTR preservados (`Junction`/`Reservoir`/`Tank`; `Pipe`/`Pump`/`Valve`);
- cada item do "Manifesto:" do contrato tem a chave correspondente no manifesto de `reference-v1`, e as chaves
  exigidas por `carregar_preparacao` existem nele; as unidades cobrem as grandezas dos CSV;
- o hash LF do manifesto citado na v2 (`331762ce…`) é o que `carregar_preparacao` calcula.
"""

import csv
import json
from pathlib import Path
import re
import unittest

from apoio import IMPLEMENT
from src.persistence.postgres import replay as replay_pg
from src.persistence.postgres import tabelas
from src.replay import preparacao as prep


REPOSITORIO = Path(__file__).resolve().parents[2]
CONTRATO = REPOSITORIO / "contracts" / "replay-temporal.md"
REFERENCIA = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"

# Termos do item "Manifesto:" do contrato (seção "Artefato de preparação") → chaves do manifesto de preparação.
TERMOS_MANIFESTO = {
    "versão do contrato": ("contract_version",),
    "execução": ("id", "status"),
    "cenário": ("scenario_id",),
    "rede/hash": ("network_sha256", "network_version"),
    "data de preparo": ("created_at_utc", "finished_at_utc"),
    "ambiente/versões": ("dependencies", "motor"),
    "opções": ("options",),
    "unidades": ("units",),
    "contagens": ("counts",),
    "avisos/falhas": ("warnings", "failures"),
    "hashes dos CSVs": ("files",),
    "origem temporal sintética": ("temporal_origin",),
    "ausência de aleatoriedade (semente null)": ("seed",),
}

# Coluna do CSV → coluna da tabela (as duas primeiras de cada tabela são preparation_id e sample_index).
CSV_PARA_TABELA = {
    "samples.csv": (tabelas.hydraulic_samples, replay_pg._COLUNAS_AMOSTRAS,
                    {"indice_amostra": "sample_index", "instante_relativo_s": "elapsed_s",
                     "data_hora_simulada": "simulated_at"}),
    "nodes.csv": (tabelas.hydraulic_node_results, replay_pg._COLUNAS_NOS,
                  {"indice_amostra": "sample_index", "no_id": "node_id", "no_tipo": "node_type"}),
    "links.csv": (tabelas.hydraulic_link_results, replay_pg._COLUNAS_LIGACOES,
                  {"indice_amostra": "sample_index", "ligacao_id": "link_id", "ligacao_tipo": "link_type"}),
}


def secao_artefato() -> str:
    texto = CONTRATO.read_text(encoding="utf-8")
    inicio = texto.index("## Artefato de preparação")
    return texto[inicio:texto.index("\n## ", inicio + 1)]


def colunas_do_contrato(arquivo: str) -> tuple[str, ...]:
    """Colunas listadas no item `- <arquivo>: a, b, … e z.` do contrato (sem os parênteses explicativos)."""
    item = re.search(rf"^- {re.escape(arquivo)}: (.+?)\.(?:\s|$)", secao_artefato(), flags=re.M | re.S)
    if item is None:
        raise AssertionError(f"item de {arquivo} ausente do contrato")
    texto = re.sub(r"\([^)]*\)", "", " ".join(item.group(1).split()))
    return tuple(nome.strip() for nome in re.split(r",| e ", texto) if nome.strip())


def cabecalho(arquivo: str) -> tuple[str, ...]:
    with open(REFERENCIA / arquivo, encoding="utf-8", newline="") as conteudo:
        return tuple(next(csv.reader(conteudo)))


class ContratoReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifesto = json.loads((REFERENCIA / prep.ARQUIVO_MANIFESTO).read_text(encoding="utf-8"))

    def test_contrato_replay_colunas_csv_iguais_ao_contrato_ao_codigo_e_a_reference_v1(self):
        esperadas = {"samples.csv": prep.COLUNAS_AMOSTRAS, "nodes.csv": prep.COLUNAS_NOS,
                     "links.csv": prep.COLUNAS_LIGACOES}
        for arquivo, colunas in esperadas.items():
            with self.subTest(arquivo=arquivo):
                self.assertEqual(colunas_do_contrato(arquivo), colunas)
                self.assertEqual(cabecalho(arquivo), colunas)

    def test_contrato_replay_colunas_csv_mapeadas_para_as_tabelas_hydraulic(self):
        tuplas = {"samples.csv": prep.AmostraPreparada, "nodes.csv": prep.LinhaNoPreparada,
                  "links.csv": prep.LinhaLigacaoPreparada}
        for arquivo, (tabela, colunas_copy, renomeadas) in CSV_PARA_TABELA.items():
            with self.subTest(arquivo=arquivo):
                self.assertTrue(set(colunas_copy) <= set(tabela.c.keys()), colunas_copy)
                self.assertEqual(set(colunas_copy), set(tabela.c.keys()))      # COPY grava todas as colunas
                self.assertEqual(colunas_copy[0], "preparation_id")
                # o CSV, sem `instante_relativo_s` nas linhas de resultado (fica só em hydraulic_samples)
                do_csv = [c for c in colunas_do_contrato(arquivo)
                          if arquivo == "samples.csv" or c != "instante_relativo_s"]
                self.assertEqual([renomeadas.get(c, c) for c in do_csv], list(colunas_copy[1:]))
                self.assertEqual(len(tuplas[arquivo]._fields), len(colunas_copy) - 1)

    def test_contrato_replay_tipos_wntr_preservados(self):
        secao = " ".join(secao_artefato().split())
        self.assertIn("Tipo preserva Junction, Reservoir ou Tank", secao)
        self.assertIn("Tipo preserva Pipe, Pump ou Valve", secao)
        self.assertEqual(prep.TIPOS_NO, ("Junction", "Reservoir", "Tank"))
        self.assertEqual(prep.TIPOS_LIGACAO, ("Pipe", "Pump", "Valve"))
        self.assertIn("Velocidade para bomba é desconhecida (campo CSV vazio)", secao)

    def test_contrato_replay_itens_do_manifesto_presentes_em_reference_v1(self):
        secao = " ".join(secao_artefato().split())
        item = re.search(r"- Manifesto: (.+?)\. -", secao)
        self.assertIsNotNone(item)
        termos = [t.strip() for t in re.split(r",| e (?=[a-záéíóúãõâêôç])", item.group(1)) if t.strip()]
        self.assertEqual(set(termos), set(TERMOS_MANIFESTO))
        for termo, chaves in TERMOS_MANIFESTO.items():
            for chave in chaves:
                with self.subTest(termo=termo, chave=chave):
                    self.assertIn(chave, self.manifesto)
        self.assertIsNone(self.manifesto["seed"])
        self.assertEqual(self.manifesto["temporal_origin"], prep.ORIGEM_TEMPORAL)

    def test_contrato_replay_chaves_exigidas_pela_importacao_existem_em_reference_v1(self):
        self.assertEqual([c for c in prep.CHAVES_MANIFESTO if c not in self.manifesto], [])
        self.assertEqual(set(self.manifesto["counts"]), set(prep.CHAVES_CONTAGEM))
        self.assertTrue(set(prep.ARQUIVOS_OBRIGATORIOS) <= set(self.manifesto["files"]))

    def test_contrato_replay_unidades_cobrem_as_grandezas_dos_csv(self):
        grandezas = {c for c in prep.COLUNAS_NOS[4:] + prep.COLUNAS_LIGACOES[6:9]}
        self.assertEqual(set(self.manifesto["units"]), grandezas)

    def test_contrato_replay_hash_lf_do_manifesto_citado_na_v2_e_o_calculado(self):
        texto = CONTRATO.read_text(encoding="utf-8")
        self.assertIn("### Hash estável do manifesto (v2; DEC-041, item 5)", texto)
        calculado = prep.sha256_manifesto((REFERENCIA / prep.ARQUIVO_MANIFESTO).read_bytes())
        self.assertIn(f"`{calculado[:8]}…`", texto)


if __name__ == "__main__":
    unittest.main()
