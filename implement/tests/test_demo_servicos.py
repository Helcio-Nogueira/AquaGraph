"""DF-01 (DEC-033, DEC-034, DEC-035, DEC-036, DEC-042, DEC-054; cap. 2 §2.5.5; cap. 3 §3.6, §3.7 e §3.8.6; cap. 4
§4.6.2; RNF-014): os serviços da base no perfil `demo` — interfaces satisfeitas, rótulos de proveniência por bloco,
nada além do cursor (com guarda estrutural sobre os índices por amostra), sem "agora" sem dado datado, contagens
coerentes com o catálogo, KPIs e banner da Tela 1 e determinismo.

Os comportamentos de regra (atualidade, comunicação, pressão negativa) são verificados **em demonstração**
(Net3 simulada + dados sintéticos), não como validação operacional (AGENTS §2, regra 10).
"""

import dataclasses
import unittest
from datetime import datetime, timedelta, timezone

from apoio import IMPLEMENT, RelogioAjustavel, contexto_demo, contexto_memoria, rastreia
from src.config import DIRETORIO_REGRAS, carregar_regras
from src.demo.dados import carregar_dados_demo
from src.demo.relogio import RelogioDemonstracao
from src.demo.servicos import montar_servicos
from src.services.alert_service import AlertService, Alerta
from src.services.hydraulic_data import AmostraNaoLiberada, HydraulicDataService
from src.services.network_query import ElementoInexistente, NetworkQueryService
from src.services.proveniencia import Proveniencia
from src.services.simulated_telemetry import NOTA_PRESSAO_NEGATIVA, SimulatedTelemetryService


PREPARACAO = IMPLEMENT / "data" / "prepared" / "net3" / "reference-v1"
INICIO_SIMULADO = datetime(2026, 11, 1, tzinfo=timezone.utc)
SENSORES = ("S-001", "S-002", "S-003", "S-004", "S-005", "S-006")
CONJUNTO_DEMO = "demo-net3@1.0.0+s20261101"


def instante(indice: int) -> datetime:
    return INICIO_SIMULADO + timedelta(hours=indice)


def proveniencias(objeto, achadas=None) -> list[Proveniencia]:
    """Todas as `Proveniencia` dentro de um DTO (dataclasses, tuplas e listas aninhadas)."""
    achadas = [] if achadas is None else achadas
    if isinstance(objeto, Proveniencia):
        achadas.append(objeto)
    elif dataclasses.is_dataclass(objeto) and not isinstance(objeto, type):
        for campo in dataclasses.fields(objeto):
            proveniencias(getattr(objeto, campo.name), achadas)
    elif isinstance(objeto, (list, tuple)):
        for item in objeto:
            proveniencias(item, achadas)
    return achadas


class _Guarda(tuple):
    """Sequência por amostra que acusa qualquer acesso a índice além do limite (o cursor esperado)."""

    def __new__(cls, itens, limite):
        guarda = super().__new__(cls, itens)
        guarda.limite = limite
        return guarda

    def __getitem__(self, indice):
        if isinstance(indice, slice) or indice > self.limite():
            raise AssertionError(f"acesso à amostra {indice} além do cursor {self.limite()} (RNF-014)")
        return super().__getitem__(indice)


class ServicosDemoTests(unittest.TestCase):
    def contexto(self, cursor: int):
        return contexto_demo(cursor=cursor)

    # -- interfaces -----------------------------------------------------------------------------

    def test_demo_servicos_satisfazem_as_interfaces_da_base(self):
        contexto = self.contexto(0)
        self.assertIsInstance(contexto.consulta, NetworkQueryService)
        self.assertIsInstance(contexto.alertas, AlertService)
        self.assertIsInstance(contexto.hidraulica, HydraulicDataService)
        self.assertIsInstance(contexto.telemetria, SimulatedTelemetryService)
        self.assertEqual(contexto.repos.replay_leitura.ativo(), None)       # os repositórios ficam vazios
        memoria = contexto_memoria()
        self.assertEqual((memoria.consulta, memoria.alertas, memoria.hidraulica, memoria.telemetria, memoria.replay),
                         (None, None, None, None, None))
        setores = contexto.consulta.get_sectors()
        self.assertEqual([(s.setor_id, s.nome, s.n_nos, s.n_ligacoes) for s in setores],
                         [("net3", "Net3 — setor demonstrativo", 97, 119)])
        with self.assertRaises(ElementoInexistente):
            contexto.consulta.get_sector_detail("setor-alpha")
        with self.assertRaises(ElementoInexistente):
            contexto.alertas.derive("setor-alpha", instante(0))

    # -- rótulos de proveniência ----------------------------------------------------------------

    @rastreia("RNF-013", "RNF-003")
    def test_demo_rotulos_de_proveniencia_por_bloco(self):
        """Cap. 3 §3.6.4: atributos do `.inp` = origem `modelo`, classe `sintetico`, conjunto do modelo, fonte
        `net3_inp`; cadastro complementar, sensores, ocorrência e leitura de borda = `sintetico` do catálogo demo;
        hidráulica e leituras da réplica = `simulado` da preparação, origem `simulada`. Nada `real` nem
        `ilustrativo`."""
        contexto = self.contexto(47)
        dados = carregar_dados_demo(PREPARACAO)
        consulta = contexto.consulta
        trecho = consulta.get_pipe_detail("T-151")
        self.assertEqual((trecho.modelo.fonte, trecho.modelo.proveniencia.classe, trecho.modelo.proveniencia.conjunto_id),
                         ("net3_inp", "sintetico", "net3-wntr-1.5.0-reference"))
        self.assertEqual({a.origem for a in trecho.modelo.atributos}, {"modelo"})
        self.assertEqual((trecho.cadastro.fonte, trecho.cadastro.proveniencia.classe,
                          trecho.cadastro.proveniencia.conjunto_id), ("mock_gis", "sintetico", CONJUNTO_DEMO))
        self.assertEqual({a.origem for a in trecho.cadastro.atributos}, {"cadastro"})
        self.assertEqual((trecho.hidraulica.fonte, trecho.hidraulica.proveniencia.classe,
                          trecho.hidraulica.proveniencia.conjunto_id), ("replay_net3", "simulado", dados.preparacao.id))
        self.assertEqual(trecho.hidraulica.vazao.origem, "simulada")
        leituras = contexto.telemetria.readings("S-002")
        borda, replica = leituras[0], leituras[1:]
        self.assertEqual((borda.id, borda.origem, borda.fonte, borda.proveniencia.classe),
                         ("L-S-002-M24", "estimada", "mock_scada", "sintetico"))
        self.assertEqual({(l.origem, l.fonte, l.proveniencia.classe) for l in replica},
                         {("simulada", "replay_net3", "simulado")})
        sensor = consulta.get_sensor_detail("S-001")
        self.assertEqual((sensor.fonte, sensor.proveniencia.classe, sensor.proveniencia.conjunto_id),
                         ("mock_scada", "sintetico", CONJUNTO_DEMO))
        ocorrencia = consulta.get_occurrence_detail("OCO-2026-001")
        self.assertEqual((ocorrencia.fonte, ocorrencia.proveniencia.classe), ("mock_manutencao", "sintetico"))
        self.assertEqual({a.proveniencia.classe for a in contexto.alertas.derive("net3", instante(47))}, {"sintetico"})
        self.assertEqual(consulta.get_map_snapshot("pressao").proveniencia.classe, "simulado")
        self.assertEqual(consulta.get_map_snapshot("cadastro").proveniencia.classe, "sintetico")
        topologia = consulta.get_topology()
        self.assertEqual((topologia.fonte, topologia.proveniencia.classe), ("net3_inp", "sintetico"))

        todas = proveniencias([consulta.get_sector_detail("net3"), consulta.get_topology(), consulta.get_sectors(),
                               [consulta.get_pipe_detail(e.id) for e in topologia.ligacoes],
                               [consulta.get_node_detail(e.id) for e in topologia.nos],
                               [consulta.get_map_snapshot(c) for c in ("pressao", "vazao", "cadastro", "prioridade")],
                               [contexto.telemetria.readings(s) for s in SENSORES], ocorrencia])
        self.assertGreater(len(todas), 800)
        self.assertEqual({p.classe for p in todas}, {"simulado", "sintetico"})
        self.assertEqual({p.conjunto_id for p in todas if p.classe == "sintetico"},
                         {"net3-wntr-1.5.0-reference", CONJUNTO_DEMO})
        self.assertEqual({p.conjunto_id for p in todas if p.classe == "simulado"}, {dados.preparacao.id})

    # -- nada além do cursor --------------------------------------------------------------------

    @rastreia("RNF-014")
    def test_demo_nada_alem_do_cursor_com_guarda_nos_indices_por_amostra(self):
        """Com as séries por amostra embrulhadas numa guarda que acusa índice > cursor, todas as consultas da base
        passam (inclusive pedindo `ate_indice=168`) e os pedidos explícitos de amostra futura são recusados."""
        dados = carregar_dados_demo(PREPARACAO)
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        limite = [10]

        def guarda(sequencia):
            return _Guarda(sequencia, lambda: limite[0])

        preparacao = dataclasses.replace(dados.preparacao, amostras=guarda(dados.preparacao.amostras))
        guardados = dataclasses.replace(dados, preparacao=preparacao, nos_por_amostra=guarda(dados.nos_por_amostra),
                                        ligacoes_por_amostra=guarda(dados.ligacoes_por_amostra))
        relogio = RelogioAjustavel(datetime(2026, 11, 3, 12, tzinfo=timezone.utc))
        replay = RelogioDemonstracao(preparacao, relogio=relogio, regras=regras)
        relogio.avancar(minutes=10, seconds=59)
        consulta, alertas, hidraulica, telemetria = montar_servicos(guardados, replay, regras)
        replay_id = replay.estado_ativo().replay_id
        with self.assertRaises(AssertionError):                       # a guarda está ativa
            guardados.ligacoes_por_amostra[11]

        setor = consulta.get_sector_detail("net3")
        self.assertEqual(setor.instante_referencia, instante(10))
        for elemento in consulta.get_topology().ligacoes:
            self.assertEqual(consulta.get_pipe_detail(elemento.id).hidraulica.indice_amostra, 10)
            self.assertEqual(hidraulica.series(elemento.id, replay_id, "vazao", ate_indice=168).ate_indice, 10)
        for elemento in consulta.get_topology().nos:
            self.assertEqual(consulta.get_node_detail(elemento.id).hidraulica.indice_amostra, 10)
            self.assertEqual(len(hidraulica.series(elemento.id, replay_id, "carga", ate_indice=168).pontos), 11)
        for camada in ("pressao", "vazao", "cadastro", "prioridade"):
            self.assertIn(consulta.get_map_snapshot(camada).indice_amostra, (10, None))
        for sensor in SENSORES:
            leituras = telemetria.readings(sensor, ate_indice=168)
            self.assertEqual(max(l.indice_amostra for l in leituras if l.indice_amostra is not None), 10)
            self.assertTrue(all(l.timestamp <= instante(10) for l in leituras))
            self.assertEqual(consulta.get_sensor_detail(sensor).status_avaliado_em, instante(10))
        self.assertTrue(all(a.desde <= instante(10) for a in alertas.derive("net3", instante(10))))

        for pedido in (lambda: hidraulica.for_pipe("T-151", replay_id, 11),
                       lambda: hidraulica.for_node("N-15", replay_id, 11),
                       lambda: hidraulica.for_node("N-15", replay_id, -1)):
            with self.assertRaises(AmostraNaoLiberada):
                pedido()
        with self.assertRaises(ValueError):
            alertas.derive("net3", instante(10) + timedelta(minutes=1))
        limite[0] = 11
        relogio.avancar(seconds=1)
        self.assertEqual(hidraulica.for_pipe("T-151", replay_id, 11).indice_amostra, 11)

    @rastreia("RNF-014")
    def test_demo_antes_da_primeira_amostra_sem_agora_e_sem_dado_datado(self):
        """Cap. 3 §3.7.2 e CA-042: reprodução `pendente` → nenhuma leitura, alerta, KPI ou instantâneo hidráulico
        (None ou vazio, nunca zero); só topologia e cadastro, que não são datados."""
        dados = carregar_dados_demo(PREPARACAO)
        regras = carregar_regras("regras-v1", DIRETORIO_REGRAS)
        relogio = RelogioAjustavel(datetime(2026, 11, 3, 12, tzinfo=timezone.utc))
        replay = RelogioDemonstracao(dados.preparacao, relogio=relogio, regras=regras, iniciar=False)
        consulta, alertas, hidraulica, telemetria = montar_servicos(dados, replay, regras)
        relogio.avancar(hours=2)
        estado = replay.estado_ativo()
        self.assertEqual((estado.state, estado.cursor, estado.instante_simulado_cursor), ("pendente", -1, None))
        setor = consulta.get_sector_detail("net3")
        self.assertEqual((setor.instante_referencia, setor.kpis, setor.banner), (None, None, None))
        self.assertEqual({s.status_comunicacao for s in setor.sensores}, {None})
        self.assertEqual([telemetria.readings(s) for s in SENSORES], [[]] * 6)
        self.assertEqual(alertas.derive("net3", instante(0)), [])
        for camada in ("pressao", "vazao"):
            snapshot = consulta.get_map_snapshot(camada)
            self.assertEqual((snapshot.estado, snapshot.valores, snapshot.indice_amostra), ("nao_iniciada", (), None))
        self.assertEqual(consulta.get_map_snapshot("cadastro").estado, "disponivel")
        self.assertIsNone(consulta.get_pipe_detail("T-169").hidraulica)
        self.assertEqual(consulta.get_pipe_detail("T-151").ocorrencias_ids, ())
        with self.assertRaises(AmostraNaoLiberada):
            hidraulica.for_pipe("T-151", estado.replay_id, 0)
        with self.assertRaises(AmostraNaoLiberada):
            hidraulica.series("N-15", estado.replay_id, "pressao")
        with self.assertRaises(ElementoInexistente):
            consulta.get_occurrence_detail("OCO-2026-001")

    # -- KPIs, banner e alertas -----------------------------------------------------------------

    def test_demo_kpis_e_banner_da_tela_1_na_amostra_48(self):
        """Cap. 4 §4.6.2 (wireframe, "Amostra 48 de 169", cursor 47, Dia 2 · 23:00 UTC): Sensores 6 (1 sem
        comunicação), 3 alertas ativos (OCO-2026-001 `alerta`, S-002 sem comunicação `atencao`, pressão negativa do
        N-10 `informativo`), 1 ocorrência aberta; banner = OCO-2026-001 com selo sintético."""
        contexto = self.contexto(47)
        setor = contexto.consulta.get_sector_detail("net3")
        self.assertEqual(setor.instante_referencia, instante(47))
        self.assertEqual((setor.kpis.sensores, setor.kpis.sensores_sem_comunicacao, setor.kpis.alertas_ativos,
                          setor.kpis.ocorrencias_abertas), (6, 1, 3, 1))
        alertas = contexto.alertas.derive("net3", instante(47))
        self.assertEqual([(a.tipo, a.elemento_id, a.severidade) for a in alertas], [
            ("ocorrencia_aberta", "OCO-2026-001", "alerta"),
            ("sensor_sem_comunicacao", "S-002", "atencao"),
            ("leitura_suspeita", "S-006", "informativo")])
        self.assertTrue(all(isinstance(a, Alerta) and a.versao_regras == "regras-v1" and a.regra_id for a in alertas))
        self.assertEqual([a.localizacao_id for a in alertas], [None, "T-149", "N-10"])
        self.assertEqual(setor.banner, alertas[0])
        self.assertEqual(setor.banner.proveniencia.classe, "sintetico")
        self.assertEqual(setor.situacoes_banner, 1)                    # DF-03: "1 situação exige atenção"
        # DF-02 (revisão do DF-01, nota b): o serviço devolve dados, não frases; a UI compõe o texto (DEC-051)
        self.assertFalse(hasattr(alertas[1], "mensagem"))
        self.assertEqual(alertas[1].duracao, timedelta(hours=71))     # Oct 31 00:00 → Nov 2 23:00 (tempo simulado)
        self.assertEqual((alertas[0].estado_item, alertas[0].valor), ("em_investigacao", None))
        self.assertEqual((alertas[1].valor, alertas[1].unidade, alertas[1].estado_item), (None, None, None))
        self.assertLess(alertas[2].valor, 0)                           # pressão negativa do modelo, preservada
        self.assertEqual(alertas[2].unidade, "mca")

    def test_demo_situacoes_do_banner_e_quadrupla_hidraulica_decididas_no_servico(self):
        """DF-03: o número de situações do banner (alertas ≥ `banner_minimo`, DEC-042) e a atualidade e a validade do
        bloco hidráulico vêm do serviço — a UI só formata (AGENTS §3, regra 1)."""
        from src.services.alert_service import contar_situacoes
        from src.services.network_query import SectorDetail

        contexto = self.contexto(47)
        alertas = contexto.alertas.derive("net3", instante(47))
        self.assertEqual(contar_situacoes(alertas, contexto.regras), 1)
        self.assertEqual(contar_situacoes([a for a in alertas if a.tipo != "ocorrencia_aberta"], contexto.regras), 0)
        setor = contexto.consulta.get_sector_detail("net3")
        with self.assertRaises(ValueError):
            dataclasses.replace(setor, situacoes_banner=0)              # banner ⇔ ao menos uma situação
        self.assertIsInstance(setor, SectorDetail)
        replay_id = contexto.replay.estado_ativo().replay_id
        no = contexto.hidraulica.for_node("N-10", replay_id, 47)
        self.assertEqual((no.atualidade, no.validade), ("atual", "suspeita"))       # pressão negativa (DEC-034)
        trecho = contexto.hidraulica.for_pipe("T-169", replay_id, 47)
        self.assertEqual((trecho.atualidade, trecho.validade), ("atual", "valida"))
        antigo = contexto.hidraulica.for_pipe("T-169", replay_id, 44)                # 3 h antes do "agora"
        self.assertEqual(antigo.atualidade, "desatualizada")                         # leitura_max_2h (DEC-036)
        self.assertEqual(contexto.consulta.get_pipe_detail("T-169").hidraulica.atualidade, "atual")
        self.assertEqual(self.contexto(0).consulta.get_sector_detail("net3").situacoes_banner, 1)

    def test_demo_sem_banner_quando_nenhum_alerta_atinge_o_minimo(self):
        """DEC-042: o banner só aparece com severidade ≥ `banner_minimo` (`alerta`)."""
        contexto = self.contexto(1)
        alertas = [a for a in contexto.alertas.derive("net3", instante(1)) if a.tipo != "ocorrencia_aberta"]
        regras = contexto.regras
        from src.services.alert_service import escolher_banner
        self.assertIsNone(escolher_banner(alertas, regras))
        self.assertEqual(escolher_banner(contexto.alertas.derive("net3", instante(1)), regras).id,
                         "ALR-ocorrencia_aberta-OCO-2026-001")

    def test_demo_s003_leitura_desatualizada_nos_cursores_3_a_6(self):
        """DEC-036 em tempo simulado (cap. 3 §3.7.4): na lacuna 1–6 do S-003, a última leitura disponível é a da
        amostra 0; com mais de 2 h (cursores 3–6) ela fica `desatualizada`, o valor e a origem se preservam."""
        contexto = self.contexto(0)
        vistos = {}
        for cursor in range(0, 9):
            if cursor:
                contexto.relogio.avancar(minutes=1)
            alertas = contexto.alertas.derive("net3", instante(cursor))
            vistos[cursor] = any(a.tipo == "leitura_desatualizada" and a.elemento_id == "S-003" for a in alertas)
            sensor = contexto.consulta.get_sensor_detail("S-003")
            if cursor == 4:
                self.assertEqual(sensor.ultima_leitura_disponivel.id, "L-S-003-000")
                self.assertEqual(sensor.ultima_leitura_disponivel.origem, "simulada")
                self.assertEqual(sensor.ultima_leitura_disponivel.atualidade, "desatualizada")
                self.assertIsNotNone(sensor.ultima_leitura_disponivel.valor)
                self.assertEqual((sensor.ultima_leitura.disponibilidade, sensor.ultima_leitura.valor),
                                 ("indisponivel", None))
                self.assertEqual(sensor.status_comunicacao, "ativo")
        self.assertEqual([c for c, ativo in vistos.items() if ativo], [3, 4, 5, 6])

    def test_demo_s002_sem_comunicacao_a_partir_do_cursor_1(self):
        """DEC-036 (cap. 3 §3.7.4): no cursor 0 a idade da leitura de borda é exatamente 24 h (desatualizada, ainda
        com comunicação); a partir do cursor 1, `sem_comunicacao` (CA-004), com o último valor e a ressalva."""
        contexto = self.contexto(0)
        sensor = contexto.consulta.get_sensor_detail("S-002")
        self.assertEqual(sensor.status_comunicacao, "ativo")
        tipos = {a.tipo for a in contexto.alertas.derive("net3", instante(0)) if a.elemento_id == "S-002"}
        self.assertEqual(tipos, {"leitura_desatualizada"})
        contexto.relogio.avancar(minutes=1)
        sensor = contexto.consulta.get_sensor_detail("S-002")
        self.assertEqual((sensor.status_comunicacao, sensor.ultima_comunicacao),
                         ("sem_comunicacao", datetime(2026, 10, 31, tzinfo=timezone.utc)))
        self.assertEqual((sensor.ultima_leitura_disponivel.valor, sensor.ultima_leitura_disponivel.origem,
                          sensor.ultima_leitura_disponivel.atualidade), (39.64, "estimada", "desatualizada"))
        tipos = {a.tipo for a in contexto.alertas.derive("net3", instante(1)) if a.elemento_id == "S-002"}
        self.assertEqual(tipos, {"sensor_sem_comunicacao"})

    def test_demo_pressao_negativa_preservada_como_suspeita(self):
        """DEC-034: pressão simulada negativa do N-10 (S-006) preservada, `suspeita` e com nota, no sensor, no nó e
        no mapa; sem recorte para zero."""
        contexto = self.contexto(47)
        leitura = contexto.consulta.get_sensor_detail("S-006").ultima_leitura
        self.assertEqual((leitura.valor, leitura.validade, leitura.qualidade_notas), (-0.659, "suspeita",
                                                                                      NOTA_PRESSAO_NEGATIVA))
        no = contexto.consulta.get_node_detail("N-10").hidraulica.pressao
        self.assertEqual((no.valor, no.validade), (-0.659, "suspeita"))
        valores = {v.elemento_id: v for v in contexto.consulta.get_map_snapshot("pressao").valores}
        self.assertEqual((valores["N-10"].valor, valores["N-10"].validade), (-0.659, "suspeita"))
        contexto.relogio.avancar(minutes=1)                          # amostra 48: pressão positiva
        self.assertNotIn("leitura_suspeita", {a.tipo for a in contexto.alertas.derive("net3", instante(48))})

    # -- contagens e detalhes -------------------------------------------------------------------

    def test_demo_leituras_da_semana_coerentes_com_o_catalogo(self):
        """Cap. 3 §3.8.6: 6 × 169 = 1.014 leituras da réplica (821 disponíveis, 193 indisponíveis: S-002 169, S-003
        24) + 1 leitura de borda; nenhuma leitura indisponível com valor."""
        contexto = self.contexto(168)
        leituras = [l for s in SENSORES for l in contexto.telemetria.readings(s)]
        replica = [l for l in leituras if l.indice_amostra is not None]
        self.assertEqual((len(replica), len(leituras) - len(replica)), (1014, 1))
        indisponiveis = [l for l in replica if l.disponibilidade == "indisponivel"]
        self.assertEqual((len(replica) - len(indisponiveis), len(indisponiveis)), (821, 193))
        self.assertEqual({l.valor for l in indisponiveis}, {None})
        self.assertEqual(sum(l.sensor_id == "S-003" for l in indisponiveis), 24)
        self.assertEqual(len(contexto.telemetria.readings("S-001", ate_indice=23)), 24)
        self.assertEqual(sum(l.validade == "suspeita" for l in replica), 8)          # N-10: 8 amostras negativas

    def test_demo_detalhes_por_tipo_de_elemento(self):
        """Cap. 4 §4.6.2 e lacunas do cap. 3 §3.8.4: T-169 incompleto (`parcial`, sem zero), N-120 com cota
        estimada e hipótese, tanque com nível (sem pressão), reservatório sem cota, bomba sem velocidade nem cadastro
        de tubulação, ocorrência com candidatos em ordem de ID."""
        contexto = self.contexto(12)
        consulta = contexto.consulta
        t169 = consulta.get_pipe_detail("T-169")
        self.assertEqual(t169.qualidade_cadastro, "parcial")
        cadastro = {a.nome: (a.valor, a.origem) for a in t169.cadastro.atributos}
        self.assertEqual(cadastro, {"material": (None, "desconhecido"), "ano_instalacao": (None, "desconhecido"),
                                    "profundidade_m": (None, "desconhecido")})
        self.assertEqual(t169.modelo.atributo("diametro_mm").valor, 203.2)
        self.assertEqual(t169.modelo.atributo("extensao_m").valor, 1389.89)
        t101 = consulta.get_pipe_detail("T-101")
        self.assertEqual((t101.modelo.atributo("diametro_mm").valor, t101.cadastro.atributo("diametro_cadastral_mm")
                          .valor), (457.2, 400.0))
        n120 = consulta.get_node_detail("N-120")
        elevacao = n120.modelo.atributo("elevacao_m")
        self.assertEqual((elevacao.valor, elevacao.origem, n120.qualidade_cadastro), (0.0, "estimativa", "estimado"))
        self.assertTrue(elevacao.hipotese)
        tanque = consulta.get_node_detail("TQ-1")
        self.assertEqual((tanque.hidraulica.pressao, tanque.hidraulica.nivel.unidade, tanque.sensores_ids),
                         (None, "m", ("S-004",)))
        rio = consulta.get_node_detail("RSV-River")
        self.assertEqual(rio.modelo.atributo("elevacao_m").origem, "desconhecido")
        self.assertEqual(rio.modelo.atributo("carga_reservatorio_m").valor, 67.056)
        bomba = consulta.get_pipe_detail("B-10")
        self.assertEqual((bomba.tipo, bomba.cadastro, bomba.qualidade_cadastro, bomba.hidraulica.velocidade),
                         ("bomba", None, None, None))
        self.assertEqual(consulta.get_pipe_detail("T-149").sensores_ids, ("S-002",))
        self.assertEqual(consulta.get_pipe_detail("T-151").ocorrencias_ids, ("OCO-2026-001",))
        ocorrencia = consulta.get_occurrence_detail("OCO-2026-001")
        self.assertEqual((ocorrencia.status, ocorrencia.severidade, ocorrencia.trechos_candidatos,
                          ocorrencia.localizacao_ids), ("em_investigacao", "alerta", ("T-149", "T-151"), ("N-15",)))
        with self.assertRaises(ElementoInexistente):
            consulta.get_pipe_detail("N-15")
        with self.assertRaises(ElementoInexistente):
            consulta.get_node_detail("T-151")
        with self.assertRaises(ValueError):
            contexto.hidraulica.series("B-10", contexto.replay.estado_ativo().replay_id, "pressao")
        velocidade = contexto.hidraulica.series("B-10", contexto.replay.estado_ativo().replay_id, "velocidade")
        self.assertEqual({p.valor for p in velocidade.pontos}, {None})           # bomba: não se aplica, nunca 0
        cadastro = {v.classe for v in consulta.get_map_snapshot("cadastro").valores}
        self.assertEqual(cadastro, {"completo", "parcial", "estimado"})

    # -- determinismo -----------------------------------------------------------------------------

    @rastreia("RNF-013")
    def test_demo_mesmo_instante_mesmos_dados_em_contextos_independentes(self):
        """Dois contextos demo com o mesmo relógio devolvem os mesmos dados (só o ID da reprodução difere)."""
        a, b = self.contexto(30), self.contexto(30)
        for contexto in (a, b):
            contexto.relogio.agora = a.relogio.agora

        def sem_id(setor):
            return dataclasses.replace(setor, reproducao=None)

        self.assertEqual(sem_id(a.consulta.get_sector_detail("net3")), sem_id(b.consulta.get_sector_detail("net3")))
        self.assertEqual(a.alertas.derive("net3", instante(30)), b.alertas.derive("net3", instante(30)))
        for sensor in SENSORES:
            self.assertEqual(a.telemetria.readings(sensor), b.telemetria.readings(sensor))
        for camada in ("pressao", "vazao", "cadastro"):
            self.assertEqual(a.consulta.get_map_snapshot(camada), b.consulta.get_map_snapshot(camada))


if __name__ == "__main__":
    unittest.main()
