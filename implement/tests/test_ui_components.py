"""TUI-03 / DF-02 (cap. 4 §4.2, §4.4, §4.7, §4.8, §4.9 e §4.10.1; docs/plano/06-demo-frontend.md §6.3; DEC-033,
DEC-042, DEC-051; RNF-003; CA-002, CA-003, CA-006, CA-042): biblioteca de componentes da UI.

Cobre o "Pronto quando" da TUI-03 (cap. 4 §4.10.1), equivalente da DF-02:
- textos canônicos: toda string das tabelas da DEC-051 (`docs/decisoes.md`) e do cap. 4 §4.7 existe, exata, em
  `textos.py` (lidas dos próprios documentos, nada copiado à mão);
- ausência nunca vira "0" nem vazio (`Desconhecido`/`Não informado`/`Não se aplica`; KPIs sem dado → nenhum cartão);
- quádrupla de qualidade sempre presente e **sem** a proveniência (que fica no selo do bloco);
- contraste WCAG AA de todos os pares de tokens (`theme.PARES_CONTRASTE`), recalculado a cada execução;
- todo botão primário com a key `ag-cta-*` (texto escuro sobre o acento, cap. 4 §4.3.3, regra 7);
- funções `vm_*`: `alerta` → "Alto"; ordem do serviço preservada; textos dos alertas compostos na UI a partir dos dados
  do serviço (revisão do DF-01, nota b); selo do bloco do `.inp` = `Modelo Net3 — exemplo EPANET`, **nunca**
  `Sintético — dado demonstrativo`;
- formatação pt-BR (vírgula decimal, ponto de milhar, U+2212, unidade separada, durações, instante simulado);
- estados (vazio, carregando, executando, pendente, falha, indisponível, ilustrativo, concluído), selos, chips, cartões
  de KPI, banner e tabela desenhados no `AppTest.from_function` sem exceção;
- os componentes só formatam view-models (AGENTS §3.1): não importam o estado da UI nem consultam serviços.

Os dados reais vêm do perfil `demo` (`contexto_demo`): o T-169 (FX-10, cadastro com lacunas), o S-003 desatualizado
no cursor 4 (CA-003) e a pressão negativa do S-006 no N-10 (DEC-034).
"""

import ast
from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
import html
from pathlib import Path
import re
import unittest

from apoio import IMPLEMENT, REPOSITORIO, CasoUI, contexto_demo, rastreia
from src.services.alert_service import Alerta
from src.services.network_query import KpisSetor
from src.services.proveniencia import Proveniencia
from src.ui.components import badges, cards, formatting, replay_bar, states, tabela, textos, theme
from src.ui.components.vm import (
    NIVEIS_SEVERIDADE, TIPOS_ESTADO, AcaoVM, BannerVM, EstadoVM, KpiVM, QualidadeVM, SeloVM,
)


DECISOES = REPOSITORIO / "docs" / "decisoes.md"
CAP_4 = REPOSITORIO / "docs" / "plano" / "04-visual-telas.md"
COMPONENTES = IMPLEMENT / "src" / "ui" / "components"
INICIO = datetime(2026, 11, 1, tzinfo=timezone.utc)
PRAZO_S = 30


def strings_de_textos() -> set[str]:
    """Todas as strings de `textos.py` (constantes e valores dos mapeamentos)."""
    saida = set()
    for nome in dir(textos):
        if nome.startswith("_"):
            continue
        valor = getattr(textos, nome)
        if isinstance(valor, str):
            saida.add(valor)
        elif isinstance(valor, Mapping):
            saida.update(item for item in valor.values() if isinstance(item, str))
    return saida


def molde(texto: str) -> str:
    """`Dia {dia} · {hora} UTC` e `Dia {n} · {HH:MM} UTC` viram o mesmo molde `Dia {} · {} UTC`."""
    return re.sub(r"\{[^{}]*\}", "{}", texto)


def tabela_markdown(texto: str, inicio: str, fim: str) -> list[list[str]]:
    """Linhas (células) da primeira tabela Markdown entre `inicio` e `fim`."""
    trecho = texto[texto.index(inicio):texto.index(fim, texto.index(inicio))]
    linhas = [linha for linha in trecho.splitlines() if linha.startswith("|") and not linha.startswith("|---")]
    return [[celula.strip() for celula in linha.strip("|").split("|")] for linha in linhas[1:]]


def alerta(tipo="sensor_sem_comunicacao", *, severidade="atencao", elemento_tipo="sensor", elemento_id="S-002",
           localizacao_id="T-149", desde=INICIO, horas=71, classe="sintetico", **extras) -> Alerta:
    return Alerta(id=f"ALR-{tipo}-{elemento_id}", tipo=tipo, severidade=severidade, setor_id="net3",
                  elemento_tipo=elemento_tipo, elemento_id=elemento_id, localizacao_id=localizacao_id, desde=desde,
                  avaliado_em=desde + timedelta(hours=horas), regra_id="regra-teste", versao_regras="regras-v1",
                  proveniencia=Proveniencia(classe=classe, conjunto_id="demo-net3@1.0.0+s20261101",
                                            gerado_por="aquagraph-demo@1.0.0"), **extras)


# --------------------------------------------------------------------------------------------------
# Textos canônicos (DEC-051; cap. 4 §4.7)


class TextosCanonicosTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.textos = strings_de_textos()
        cls.moldes = {molde(texto) for texto in cls.textos}

    def test_textos_toda_string_da_tabela_da_dec_051_existe_exata(self):
        linhas = tabela_markdown(DECISOES.read_text(encoding="utf-8"), "### DEC-051", "- **Acréscimos incorporados")
        self.assertGreaterEqual(len(linhas), 25)
        faltando = []
        for caso, canonico, _origem in linhas:
            for parte in canonico.split(" · "):
                parte = re.sub(r"\s*\([^)]*\)\s*$", "", parte).strip()       # "(atributos do .inp; chip ...)"
                if parte and parte not in self.textos:
                    faltando.append((caso, parte))
        self.assertEqual(faltando, [])

    def test_textos_toda_string_da_tabela_do_cap_4_secao_4_7_existe_exata(self):
        linhas = tabela_markdown(CAP_4.read_text(encoding="utf-8"), "## 4.7 Textos canônicos", "## 4.8 Estados")
        self.assertGreaterEqual(len(linhas), 40)
        faltando = []
        for caso, canonico, _fonte in linhas:
            if caso.startswith("Atalhos do assistente"):                      # chaves de ação, não textos
                continue
            for trecho in re.findall(r"`([^`]+)`", canonico):
                if re.fullmatch(r"[a-z_.]+", trecho):                         # `alta`, `.inp`: enum ou arquivo
                    continue
                if trecho in self.textos or molde(trecho) in self.moldes:
                    continue
                faltando.append((caso, trecho))
        # o banner da DEC-042 ("{N} situação(ões) exige(m) atenção") tem singular e plural separados
        self.assertEqual(faltando, [("Banner", "{N} situação(ões) exige(m) atenção")])
        self.assertEqual(textos.BANNER_UMA_SITUACAO, "1 situação exige atenção")
        self.assertEqual(textos.BANNER_SITUACOES.format(n=3), "3 situações exigem atenção")

    def test_textos_severidade_alerta_aparece_como_alto(self):
        """Cap. 4 §4.2.2: o valor de contrato `alerta` aparece como "Alto" (evita "Alerta: alerta")."""
        self.assertEqual(badges.severidade_ui("alerta"), "alto")
        self.assertEqual(textos.SEVERIDADES[badges.severidade_ui("alerta")], "Alto")
        self.assertEqual({badges.severidade_ui(valor) for valor in ("critico", "alerta", "atencao", "informativo")},
                         {"critico", "alto", "atencao", "informativo"})
        with self.assertRaises(ValueError):
            badges.severidade_ui("normal")                                # "Normal" só o serviço declara (CA-042)
        self.assertEqual(set(textos.SEVERIDADES), set(NIVEIS_SEVERIDADE))

    def test_textos_tela_2_sem_contradicao_com_a_faixa_simulada(self):
        """Achado B4: nada de "Nada é simulado" abaixo de uma faixa de telemetria simulada."""
        self.assertNotIn("Nada é simulado", textos.TELA_2_EM_CONSTRUCAO_DETALHE)
        self.assertTrue(textos.TELA_2_EM_CONSTRUCAO_DETALHE.startswith("Nenhum cenário é executado nesta versão."))


# --------------------------------------------------------------------------------------------------
# Formatação pt-BR (cap. 4 §4.2.9)


class FormatacaoTests(unittest.TestCase):
    def test_formatacao_numeros_pt_br_com_unidade_e_sinal_tipografico(self):
        self.assertEqual(formatting.inteiro(16393), "16.393")
        self.assertEqual(formatting.pressao(42.44), "42,4 mca")
        self.assertEqual(formatting.vazao(12.34), "12,3 L/s")
        self.assertEqual(formatting.velocidade(1.254), "1,25 m/s")
        self.assertEqual(formatting.compacto(305, "mm"), "305 mm")
        self.assertEqual(formatting.compacto(203.2, "mm"), "203,2 mm")
        self.assertEqual(formatting.compacto(1234, "m"), "1.234 m")
        self.assertEqual(formatting.compacto(1389.89, "m"), "1.389,9 m")
        self.assertEqual(formatting.delta(0.42, "mca"), "+0,42 mca")
        self.assertEqual(formatting.delta(-0.42, "mca"), "−0,42 mca")
        self.assertEqual(formatting.delta(0.001, "mca"), "0,00 mca")
        self.assertEqual(formatting.pontuacao(0.8234), "0,82")
        self.assertNotIn("%", formatting.pontuacao(0.82))
        self.assertEqual(formatting.traco(37.4, "Lake"), "37 % de água do Lake")
        self.assertEqual(formatting.numero(-0.04, 1), "0,0")                 # nada de "−0,0"
        for invalido in (float("nan"), float("inf"), None, "1", True):
            with self.subTest(invalido=invalido), self.assertRaises(ValueError):
                formatting.numero(invalido)

    def test_formatacao_pressao_negativa_do_modelo_preservada_com_nota(self):
        """DEC-034: o valor do modelo é preservado e anotado, nunca recortado."""
        self.assertEqual(formatting.pressao(-0.659), "−0,7 mca (abaixo de zero; valor do modelo preservado)")
        self.assertEqual(formatting.pressao(-0.659, nota_negativo=False), "−0,7 mca")

    def test_formatacao_instante_simulado_e_duracoes_naturais(self):
        self.assertEqual(formatting.instante_simulado(INICIO + timedelta(hours=47)), "Dia 2 · 23:00 UTC")
        # DF-03: antes do Dia 1 (histórico sintético) não há "Dia 0" nem "Dia −1": a data (cap. 4 §4.6.3)
        self.assertEqual(formatting.instante_simulado(datetime(2026, 10, 30, 9, tzinfo=timezone.utc)),
                         "30/10 · 09:00 UTC")
        self.assertEqual(formatting.instante_iso(INICIO), "2026-11-01T00:00:00+00:00")
        self.assertEqual(formatting.duracao(timedelta(minutes=45)), "45 min")
        self.assertEqual(formatting.duracao(timedelta(hours=3, minutes=20)), "3 h")
        self.assertEqual(formatting.duracao(timedelta(hours=26)), "26 h")
        self.assertEqual(formatting.duracao(timedelta(hours=51)), "2 d 3 h")
        self.assertEqual(formatting.duracao(timedelta(hours=72)), "3 d")
        with self.assertRaises(ValueError):
            formatting.duracao(timedelta(seconds=-1))
        with self.assertRaises(ValueError):
            formatting.instante_simulado(datetime(2026, 11, 1))           # sem fuso

    def test_formatacao_sem_atualizacao_so_depois_de_90_s(self):
        self.assertEqual(formatting.sem_atualizacao(None), "")
        self.assertEqual(formatting.sem_atualizacao(90), "")
        self.assertEqual(formatting.sem_atualizacao(91), "Sem atualização há 1 min")
        self.assertEqual(formatting.sem_atualizacao(185), "Sem atualização há 3 min")

    @rastreia("CA-002", "TUI-03")
    def test_formatacao_ausencias_nunca_viram_zero_nem_vazio(self):
        self.assertEqual(formatting.ausente("desconhecido"), textos.DESCONHECIDO)
        self.assertEqual(formatting.ausente("nao_informado"), textos.NAO_INFORMADO)
        self.assertEqual(formatting.ausente("nao_aplicavel"), textos.NAO_SE_APLICA)
        for natureza in ("desconhecido", "nao_informado", "nao_aplicavel"):
            texto = html.unescape(re.sub(r"<[^>]+>", "", badges.html_ausente(natureza)))
            self.assertTrue(texto.strip())
            self.assertNotRegex(texto, r"\b0\b")
        self.assertIn('class="ag-desconhecido"', badges.html_ausente("desconhecido"))

    def test_formatacao_identificadores_com_id_canonico_e_epanet(self):
        self.assertEqual(formatting.identificador("tubulacao", "T-101", "101"), "Tubulação T-101 · EPANET 101")
        self.assertEqual(formatting.identificador("reservatório", "RSV-Lake", "RSV-Lake"), "Reservatório RSV-Lake")
        self.assertEqual(formatting.sentido("montante_para_jusante"), "sentido montante→jusante")


# --------------------------------------------------------------------------------------------------
# Selos, atributos e quádrupla (DEC-033; RNF-003; CA-002, CA-003)


class SelosQualidadeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contexto = contexto_demo(cursor=4)

    def test_selo_atributos_do_inp_sao_modelo_e_nunca_sintetico(self):
        """Cap. 4 §4.10.1 (TUI-03): DN, extensão e cota do `.inp` aparecem como `Modelo`/`Modelo Net3 — exemplo
        EPANET`, nunca como `Sintético — dado demonstrativo`, embora a classe do conjunto seja `sintetico`."""
        trecho = self.contexto.consulta.get_pipe_detail("T-169")
        self.assertEqual(trecho.modelo.proveniencia.classe, "sintetico")
        selo = badges.vm_selo_bloco(trecho.modelo)
        self.assertEqual((selo.tipo, selo.texto), ("modelo", textos.SELO_MODELO))
        self.assertNotEqual(selo.texto, textos.SELO_SINTETICO)
        self.assertIn((textos.DETALHE_CONJUNTO, "net3-wntr-1.5.0-reference"), selo.detalhes)
        atributos = {vm.rotulo: vm for vm in map(badges.vm_atributo, trecho.modelo.atributos)}
        self.assertEqual((atributos["Diâmetro"].valor, atributos["Diâmetro"].natureza), ("203,2 mm", "modelo"))
        self.assertEqual((atributos["Extensão"].valor, atributos["Extensão"].natureza), ("1.389,9 m", "modelo"))
        no = self.contexto.consulta.get_node_detail("N-15")
        self.assertEqual(badges.vm_selo_bloco(no.modelo).texto, textos.SELO_MODELO)
        cadastro = badges.vm_selo_bloco(trecho.cadastro)
        self.assertEqual((cadastro.tipo, cadastro.texto), ("sintetico", textos.SELO_SINTETICO))
        self.assertIn((textos.DETALHE_GERADO_POR, "aquagraph-demo@1.0.0"), cadastro.detalhes)

    @rastreia("CA-002", "TUI-03")
    def test_selo_cadastro_com_lacunas_do_t169_sem_zero_nem_vazio(self):
        """FX-10 (`T-169`): material com origem desconhecida → `Desconhecido`; ano e profundidade nulos →
        `Não informado` (DEC-051)."""
        trecho = self.contexto.consulta.get_pipe_detail("T-169")
        atributos = {vm.rotulo: vm for vm in map(badges.vm_atributo, trecho.cadastro.atributos)}
        self.assertEqual((atributos["Material"].valor, atributos["Material"].natureza),
                         (textos.DESCONHECIDO, "desconhecido"))
        self.assertEqual((atributos["Ano de instalação"].valor, atributos["Ano de instalação"].natureza),
                         (textos.NAO_INFORMADO, "nao_informado"))
        self.assertEqual(atributos["Profundidade"].valor, textos.NAO_INFORMADO)
        for vm in atributos.values():
            self.assertTrue(vm.valor.strip())
            self.assertNotRegex(vm.valor, r"^0([,.]0+)?\b")

    def test_selo_por_classe_e_origem(self):
        def prov(classe):
            return Proveniencia(classe=classe, conjunto_id="conjunto-teste")

        self.assertEqual(badges.vm_selo(prov("simulado")).texto, textos.SELO_SIMULADO)
        self.assertEqual(badges.vm_selo(prov("sintetico")).texto, textos.SELO_SINTETICO)
        self.assertEqual(badges.vm_selo(prov("sintetico"), origem="estimativa").texto, textos.SELO_ESTIMADO)
        self.assertEqual(badges.vm_selo(prov("ilustrativo")).texto, textos.SELO_ILUSTRATIVO)
        self.assertEqual(badges.vm_selo(prov("sintetico"), experimental=True).texto, textos.SELO_EXPERIMENTAL)
        with self.assertRaises(ValueError):
            badges.vm_selo(prov("real"))                                      # Etapa C fora do MVP
        selo = badges.html_selo(SeloVM("sintetico", "<b>x</b>"))
        self.assertNotIn("<b>", selo)
        self.assertIn("ag-selo--sintetico", selo)

    @rastreia("RNF-003", "TUI-03")
    def test_qualidade_quadrupla_sempre_presente_e_sem_a_proveniencia(self):
        sensor = self.contexto.consulta.get_sensor_detail("S-001")
        vm = badges.vm_qualidade(sensor.ultima_leitura)
        self.assertEqual((vm.origem, vm.disponibilidade, vm.validade, vm.atualidade),
                         ("Simulada", "Disponível", "Válida", "Atual"))
        linha = badges.html_qualidade(vm)
        self.assertIn("Simulada · Disponível · Válida · Atual", html.unescape(linha))
        self.assertNotIn("ag-selo", linha)
        for selo in textos.SELOS.values():
            self.assertNotIn(selo, html.unescape(linha))                      # a proveniência fica no selo do bloco
        self.assertFalse(hasattr(vm, "proveniencia"))

    @rastreia("CA-003", "TUI-03")
    def test_qualidade_desatualizada_com_duracao_do_servico_e_valor_preservado(self):
        """FX-06/FX-22 (S-003 no cursor 4): a última leitura disponível é a da amostra 0, há 4 h (tempo simulado,
        `LeituraTelemetria.idade`): chip `Desatualizada há 4 h`; origem, valor e instante preservados."""
        disponivel = self.contexto.consulta.get_sensor_detail("S-003").ultima_leitura_disponivel
        self.assertEqual((disponivel.atualidade, disponivel.idade), ("desatualizada", timedelta(hours=4)))
        vm = badges.vm_qualidade(disponivel)
        self.assertEqual(vm.atualidade, textos.ATUALIDADES["desatualizada"])
        self.assertEqual(vm.excecoes, (("desatualizada", "Desatualizada há 4 h"),))
        self.assertIn('class="ag-q ag-q--desatualizada"', badges.html_qualidade(vm))
        self.assertIsNotNone(disponivel.valor)
        lacuna = self.contexto.consulta.get_sensor_detail("S-003").ultima_leitura
        indisponivel = badges.vm_qualidade(lacuna)
        self.assertIn(("indisponivel", "Indisponível"), indisponivel.excecoes)
        self.assertEqual(indisponivel.validade, "Não verificada")

    def test_qualidade_pressao_negativa_suspeita_com_nota_do_servico(self):
        leitura = contexto_demo(cursor=47).consulta.get_sensor_detail("S-006").ultima_leitura
        vm = badges.vm_qualidade(leitura)
        self.assertEqual(vm.validade, "Suspeita")
        self.assertEqual(vm.excecoes[0][0], "suspeita")
        self.assertIn(leitura.qualidade_notas, vm.excecoes[0][1])


# --------------------------------------------------------------------------------------------------
# Cartões, banner e alertas (F02; DEC-042; revisão do DF-01, nota b)


class CartoesBannerTests(unittest.TestCase):
    def test_kpis_tres_cartoes_com_numeros_do_servico_e_nenhum_sem_dado(self):
        setor = contexto_demo(cursor=47).consulta.get_sector_detail("net3")
        kpis = cards.vm_kpis(setor.kpis)
        self.assertEqual([(kpi.rotulo, kpi.valor, kpi.detalhe) for kpi in kpis], [
            (textos.KPI_SENSORES, "6", "1 sem comunicação"),
            (textos.KPI_ALERTAS, "3", ""),
            (textos.KPI_OCORRENCIAS, "1", "")])
        self.assertIsNone(cards.vm_kpis(None))                               # antes da 1ª amostra: nunca "0"
        self.assertEqual(cards.vm_kpis(KpisSetor(sensores=12345, sensores_sem_comunicacao=0, alertas_ativos=0,
                                                 ocorrencias_abertas=0))[0].valor, "12.345")

    def test_alerta_texto_composto_na_ui_com_textos_canonicos(self):
        """Nota b da revisão do DF-01: o serviço devolve dados (tipo, elemento, local, duração, valor, status) e a UI
        compõe o texto com `textos.py` (DEC-051)."""
        sem_comunicacao = cards.vm_linha_alerta(alerta())
        self.assertEqual((sem_comunicacao.severidade, sem_comunicacao.tipo_rotulo), ("atencao", "Sem comunicação"))
        self.assertEqual(sem_comunicacao.texto, "S-002 em T-149 · há 2 d 23 h (simulado)")
        self.assertEqual(sem_comunicacao.quando, "Dia 1 · 00:00 UTC")
        self.assertEqual(sem_comunicacao.ref.tipo, "sensor")
        self.assertEqual(sem_comunicacao.selo.texto, textos.SELO_SINTETICO)
        suspeita = cards.vm_linha_alerta(alerta("leitura_suspeita", severidade="informativo", elemento_id="S-006",
                                                localizacao_id="N-10", horas=0, valor=-0.659, unidade="mca"))
        self.assertEqual(suspeita.texto, "S-006 em N-10 · −0,7 mca (abaixo de zero; valor do modelo preservado)")
        ocorrencia = cards.vm_linha_alerta(alerta("ocorrencia_aberta", severidade="alerta", elemento_tipo="ocorrencia",
                                                  elemento_id="OCO-2026-001", localizacao_id=None, horas=5,
                                                  estado_item="em_investigacao"))
        self.assertEqual((ocorrencia.severidade, ocorrencia.texto), ("alto", "OCO-2026-001 · Em investigação"))
        falha = cards.vm_linha_alerta(alerta("reproducao_falhou", severidade="critico", elemento_tipo="reproducao",
                                             elemento_id="replay-abc", localizacao_id=None, horas=0,
                                             classe="simulado"))
        self.assertEqual(falha.texto, textos.ALERTAS["reproducao_falhou"])
        self.assertNotIn("replay-abc", falha.texto)                          # ID técnico só no popover
        self.assertIsNone(falha.ref)

    def test_alerta_do_servico_demo_vira_texto_sem_frase_do_servico(self):
        contexto = contexto_demo(cursor=47)
        instante = contexto.replay.estado_ativo().instante_simulado_cursor
        textos_linhas = [cards.vm_linha_alerta(item).texto for item in contexto.alertas.derive("net3", instante)]
        self.assertEqual(textos_linhas, ["OCO-2026-001 · Em investigação", "S-002 em T-149 · há 2 d 23 h (simulado)",
                                         "S-006 em N-10 · −0,7 mca (abaixo de zero; valor do modelo preservado)"])

    def test_banner_item_do_servico_com_nivel_titulo_acao_e_selo(self):
        item = alerta("ocorrencia_aberta", severidade="alerta", elemento_tipo="ocorrencia", elemento_id="OCO-2026-001",
                      localizacao_id=None, horas=5, estado_item="em_investigacao")
        vm = cards.vm_banner(item, situacoes=1)
        self.assertEqual((vm.nivel, vm.titulo), ("alto", textos.BANNER_UMA_SITUACAO))
        self.assertEqual(vm.texto, "Ocorrência aberta · OCO-2026-001 · Em investigação")
        self.assertEqual((vm.acao.chave, vm.acao.rotulo), ("abrir_investigacao", "Abrir Investigação"))
        self.assertEqual(vm.selo.texto, textos.SELO_SINTETICO)                # DEC-042: selo do item no banner
        self.assertEqual(cards.vm_banner(item, situacoes=2).titulo, "2 situações exigem atenção")
        self.assertIsNone(cards.vm_banner(None, situacoes=0))
        with self.assertRaises(ValueError):
            cards.vm_banner(item, situacoes=0)
        corpo = cards.html_banner(vm)
        self.assertIn('class="ag-banner ag-sev--alto" role="status"', corpo)
        self.assertIn(">Alto<", corpo)
        self.assertIn(textos.SELO_SINTETICO, html.unescape(corpo))
        self.assertNotRegex(html.unescape(corpo).lower(), r"provável|probabilidade|%")

    @rastreia("CA-042", "TUI-03")
    def test_banner_falha_de_dados_com_borda_neutra_e_nunca_normal(self):
        vm = cards.vm_banner_falha()
        self.assertEqual((vm.nivel, vm.titulo, vm.texto), ("falha", textos.FALHA_DADOS, textos.FALHA_NAO_INDICA))
        corpo = cards.html_banner(vm)
        self.assertIn('class="ag-banner ag-sev--falha" role="alert"', corpo)
        self.assertNotIn("Normal", corpo)
        css = theme.ARQUIVO_CSS.read_text(encoding="utf-8")
        self.assertIn(".ag-sev--falha{--ag-sev:var(--ag-borda-forte)}", css)  # borda neutra, não vermelha


# --------------------------------------------------------------------------------------------------
# Estados (cap. 4 §4.8) e controle da demonstração (função pura)


class EstadosVmTests(unittest.TestCase):
    def test_estados_canonicos_com_texto_e_acoes_exigidas(self):
        self.assertEqual(states.vm_pendente().acoes, ("executar_simulacao", "carregar_ilustrativo"))   # CA-006
        self.assertEqual(states.vm_pendente().titulo, textos.RESULTADO_PENDENTE)
        self.assertEqual((states.vm_falha_dados().tipo, states.vm_falha_dados().acoes),
                         ("falha", ("tentar_novamente",)))
        self.assertEqual(states.vm_falha_dados(com_detalhes=True).acoes, ("tentar_novamente", "ver_detalhes"))
        self.assertEqual(states.vm_processamento_indisponivel().tipo, "falha")                       # achado B3
        self.assertEqual(states.vm_indisponivel().titulo, textos.ASSISTENTE_INDISPONIVEL)            # CA-011
        executando = states.vm_executando(tentativa=1, limite=2, limite_s=120, execucao="EXE-1")     # CA-043
        self.assertEqual(executando.titulo, "Executando simulação · tentativa 1 de 2")
        self.assertIn("limite 120 s · Execução EXE-1", executando.texto)
        self.assertEqual(set(states.ICONES), set(TIPOS_ESTADO))
        for acao in ("tentar_novamente", "ver_detalhes", "executar_simulacao", "carregar_ilustrativo"):
            self.assertIn(acao, textos.ACOES)

    def test_controle_vm_acoes_por_estado_e_velocidades_do_servico(self):
        from src.domain.replay import EstadoOperacionalDTO

        contexto = contexto_demo(cursor=2)
        dto = contexto.replay.estado_operacional()
        vm = replay_bar.vm_controle(dto, velocidade=60, velocidades=(60, 30, 10, 5, 1))
        self.assertEqual([acao.chave for acao in vm.acoes], ["pausar", "reiniciar"])
        self.assertEqual(vm.rotulos_velocidade, ("60 s", "30 s", "10 s", "5 s", "1 s"))
        contexto.replay.pausar(solicitado_por="teste")
        pausado = replay_bar.vm_controle(contexto.replay.estado_operacional(), velocidade=60, velocidades=(60,))
        self.assertEqual([acao.rotulo for acao in pausado.acoes], [textos.ACOES["retomar"], textos.ACOES["reiniciar"]])
        sem = EstadoOperacionalDTO(replay=None, processamento="ativo", segundos_sem_sinal=0.0,
                                   limite_sem_sinal_s=10.0, consultado_em=INICIO)
        self.assertEqual([acao.chave for acao in replay_bar.vm_controle(sem, velocidade=60, velocidades=(60,)).acoes],
                         ["reiniciar"])

    def test_tabela_vm_confere_forma_e_preserva_a_ordem_do_servico(self):
        vm = tabela.vm_tabela(("Trecho", "Pontuação (não calibrada)"), [("T-20", "0,91"), ("T-10", "0,82")],
                              chaves=("T-20", "T-10"))
        self.assertEqual(vm.linhas, (("T-20", "0,91"), ("T-10", "0,82")))     # ordem do serviço, sem reordenar
        for linhas, chaves in (([("T-1", 0.5)], ()), ([("T-1",)], ()), ([("T-1", "a")], ("x", "y")),
                               ([("T-1", "a"), ("T-2", "b")], ("x", "x"))):
            with self.subTest(linhas=linhas, chaves=chaves), self.assertRaises(ValueError):
                tabela.vm_tabela(("Trecho", "Valor"), linhas, chaves=chaves)


# --------------------------------------------------------------------------------------------------
# Contraste WCAG AA dos tokens (cap. 4 §4.2 e §4.9)


class ContrasteTests(unittest.TestCase):
    def test_contraste_aa_de_todos_os_pares_de_tokens(self):
        """Texto ≥ 4,5:1; contornos e marcas ≥ 3:1 (WCAG 2.x 1.4.3 e 1.4.11), recalculados a cada execução."""
        self.assertGreaterEqual(len(theme.PARES_CONTRASTE), 60)
        self.assertEqual(len(set(theme.PARES_CONTRASTE)), len(theme.PARES_CONTRASTE))
        falhas = []
        for frente, fundo, minimo in theme.PARES_CONTRASTE:
            razao = theme.contraste(theme.TOKENS[frente], theme.TOKENS[fundo])
            if razao < minimo:
                falhas.append((frente, fundo, round(razao, 2), minimo))
        self.assertEqual(falhas, [])

    def test_contraste_formula_confere_com_os_valores_do_cap_4(self):
        for frente, fundo, esperado in (("text.primary", "bg.app", 15.61), ("on.accent", "accent", 9.24),
                                        ("text.muted", "surface.2", 5.25), ("border.strong", "surface.1", 3.03),
                                        ("chip.alto.texto", "chip.alto.fundo", 7.91)):
            with self.subTest(par=(frente, fundo)):
                self.assertAlmostEqual(theme.contraste(theme.TOKENS[frente], theme.TOKENS[fundo]), esperado, places=1)
        self.assertAlmostEqual(theme.contraste("#FFFFFF", "#000000"), 21.0)
        with self.assertRaises(ValueError):
            theme.contraste("#FFF", "#000000")


# --------------------------------------------------------------------------------------------------
# Fronteira: os componentes só formatam view-models (AGENTS §3.1; cap. 4 §4.4.2)


class FronteiraComponentesTests(unittest.TestCase):
    @rastreia("AGENTS-3.1", "TUI-03")
    def test_componentes_nao_consultam_servico_nem_estado_da_ui(self):
        """Nenhum componente importa `src.ui.state`, a raiz de composição ou a persistência, nem chama
        `contexto()`; os dados chegam como view-model (ou DTO, só nas funções `vm_*`)."""
        proibidos = ("src.ui.state", "src.bootstrap", "src.persistence", "src.demo", "src.replay", "src.simulation")
        for arquivo in sorted(COMPONENTES.glob("*.py")):
            arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
            for no in ast.walk(arvore):
                nomes = []
                if isinstance(no, ast.Import):
                    nomes = [alias.name for alias in no.names]
                elif isinstance(no, ast.ImportFrom) and no.module:
                    nomes = [no.module]
                for nome in nomes:
                    with self.subTest(arquivo=arquivo.name, importa=nome):
                        self.assertFalse(nome.startswith(proibidos), nome)
                if isinstance(no, ast.Call) and isinstance(no.func, ast.Name):
                    self.assertNotEqual(no.func.id, "contexto", arquivo.name)


# --------------------------------------------------------------------------------------------------
# Componentes desenhados (AppTest.from_function)


def _galeria_de_componentes(kpis, banner, falha, estados_vm, selo, qualidade, tabela_vm, tabela_vazia):
    """Página de teste: todos os componentes com view-models prontos (nenhum serviço)."""
    from src.ui.components import badges, cards, states, tabela, theme

    theme.aplicar_tema()
    cards.linha_kpis(kpis, key="t")
    cards.banner_prioritario(banner, key="banner")
    cards.banner_prioritario(falha, key="falha")
    for indice, vm in enumerate(estados_vm):
        states.estado(vm, key=f"e{indice}")
    badges.selo_proveniencia(selo, key="selo")
    badges.linha_qualidade(qualidade)
    badges.chip_status("Alto", "alto", ajuda="severidade decidida pelo serviço")
    badges.chip_neutro("Em investigação")
    badges.valor_ausente("desconhecido")
    tabela.tabela(tabela_vm, key="tab")
    tabela.tabela(tabela_vazia, key="vazia")


class ComponentesUITests(CasoUI):
    def galeria(self):
        from streamlit.testing.v1 import AppTest

        estados_vm = (states.vm_vazio(textos.NENHUM_SENSOR), EstadoVM("carregando", textos.CARREGANDO),
                      states.vm_executando(tentativa=1, limite=2, limite_s=120, execucao="EXE-1"),
                      states.vm_pendente(), states.vm_falha_dados(com_detalhes=True), states.vm_indisponivel(),
                      states.vm_ilustrativo(), states.vm_concluido(textos.ESTADOS_REPRODUCAO["concluida"]))
        argumentos = (
            (KpiVM(textos.KPI_SENSORES, "6", "1 sem comunicação"), KpiVM(textos.KPI_ALERTAS, "3"),
             KpiVM(textos.KPI_OCORRENCIAS, "1")),
            BannerVM("alto", textos.BANNER_UMA_SITUACAO, "Ocorrência aberta · OCO-2026-001 · Em investigação",
                     AcaoVM("abrir_investigacao", textos.ACOES["abrir_investigacao"], primaria=True),
                     SeloVM("sintetico", textos.SELO_SINTETICO)),
            cards.vm_banner_falha(),
            estados_vm,
            SeloVM("simulado", textos.SELO_SIMULADO, (("Conjunto", "net3-preparation-x"),)),
            QualidadeVM("Simulada", "Disponível", "Válida", "Desatualizada",
                        (("desatualizada", "Desatualizada há 4 h"),)),
            tabela.vm_tabela(("Trecho", "Pontuação (não calibrada)"), [("T-20", "0,91"), ("T-10", "0,82")],
                             chaves=("T-20", "T-10")),
            tabela.vm_tabela(("Trecho",), [], vazio=states.vm_vazio(textos.SEM_LEITURAS)),
        )
        at = AppTest.from_function(_galeria_de_componentes, args=argumentos, default_timeout=PRAZO_S)
        at.run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    def test_componentes_desenhados_sem_excecao_com_textos_e_estados(self):
        at = self.galeria()
        self.assertEqual([(m.label, m.value) for m in at.metric],
                         [(textos.KPI_SENSORES, "6"), (textos.KPI_ALERTAS, "3"), (textos.KPI_OCORRENCIAS, "1")])
        self.assertEqual(at.metric[0].proto.delta, "1 sem comunicação")
        markdowns = [m.value for m in at.markdown]
        for tipo, vm in zip(("vazio", "carregando", "executando", "pendente", "falha", "indisponivel", "concluido"),
                            ("Nenhum sensor neste setor", textos.CARREGANDO, "Executando simulação",
                             textos.RESULTADO_PENDENTE, textos.FALHA_DADOS, textos.ASSISTENTE_INDISPONIVEL,
                             textos.ESTADOS_REPRODUCAO["concluida"])):
            with self.subTest(estado=tipo):
                self.assertTrue(any(m.startswith(states.ICONES[tipo]) and vm in m for m in markdowns), markdowns)
        corpos = [elemento.proto.body for elemento in at.html]
        self.assertTrue(any('class="ag-ilustrativo"' in corpo and textos.SELO_ILUSTRATIVO in corpo for corpo in corpos))
        self.assertTrue(any("ag-banner ag-sev--alto" in corpo for corpo in corpos))
        self.assertTrue(any("ag-banner ag-sev--falha" in corpo for corpo in corpos))
        self.assertTrue(any('class="ag-quadrupla"' in corpo for corpo in corpos))
        self.assertTrue(any(':orange-badge[' in m and "Alto" in m for m in markdowns), markdowns)
        self.assertTrue(any(':gray-badge[' in m and "Em investigação" in m for m in markdowns), markdowns)
        rotulos = [botao.label for botao in at.button]
        for acao in ("executar_simulacao", "carregar_ilustrativo", "tentar_novamente", "ver_detalhes",
                     "abrir_investigacao"):
            self.assertIn(textos.ACOES[acao], rotulos)
        quadro = at.dataframe[0].value
        self.assertEqual(list(quadro.columns), ["Trecho", "Pontuação (não calibrada)"])
        self.assertEqual(quadro.values.tolist(), [["T-20", "0,91"], ["T-10", "0,82"]])
        self.assertEqual(len(at.dataframe), 1)                                 # a vazia vira estado, não tabela
        self.assertIn(textos.SEM_LEITURAS, " ".join(markdowns))

    def test_componentes_todo_botao_primario_com_key_ag_cta(self):
        """Cap. 4 §4.3.3, regra 7: o Streamlit força texto branco no primário (≈1,8:1 sobre o acento); o gancho
        `[class*="st-key-ag-cta-"]` leva o texto a `#04212B` (9,24:1). Todo botão primário precisa da key."""
        at = self.galeria()
        primarios = [botao for botao in at.button if botao.proto.type == "primary"]
        self.assertGreaterEqual(len(primarios), 2)                             # Executar Simulação e o banner
        for botao in primarios:
            self.assertTrue(botao.key.startswith("ag-cta-"), botao.key)
        self.assertIn('[class*="st-key-ag-cta-"] button', theme.ARQUIVO_CSS.read_text(encoding="utf-8"))

    def test_componentes_falha_nunca_aparece_como_vazio_nem_normal(self):
        at = self.galeria()
        falha = [m.value for m in at.markdown if textos.FALHA_DADOS in m.value]
        self.assertEqual(len(falha), 1)
        self.assertTrue(falha[0].startswith(states.ICONES["falha"]))
        self.assertNotIn("Normal", falha[0])
        self.assertNotIn(states.ICONES["vazio"], falha[0])


if __name__ == "__main__":
    unittest.main()
