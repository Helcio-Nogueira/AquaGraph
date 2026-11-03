"""DF-03 (docs/plano/06-demo-frontend.md §6.3; cap. 4 §4.5, §4.6.2, §4.6.7 e §4.10.1; DEC-042, DEC-054; CA-002,
CA-003, CA-004, CA-019, CA-042; RNF-014): Tela 1 — mapa e detalhes no perfil `demo` (AppTest).

Interações verificadas (o AppTest não clica em pydeck: a seleção nativa entra pela injeção de `ag_selecao`, e a
externa pela busca e pelo banner; cap. 4 §4.5.4):
- banner e os 3 KPIs na mesma linha, na amostra 48 (cursor 47): Sensores 6 (1 sem comunicação), Alertas ativos 3,
  Ocorrências abertas 1, banner "1 situação exige atenção" com o selo sintético (DF-01);
- troca de camada (`st.segmented_control`) muda o deck; Prioridade sem serviço → estado honesto; Candidatos → aviso;
- seleção sincronizada: mapa (injeção) → painel + halo + busca; busca → painel + nova key do mapa centralizada;
  banner → resumo da ocorrência; `?elemento=` → seleção;
- painel por tipo: trecho (Modelo Net3, Cadastro complementar com ausências canônicas, hidráulica com a quádrupla e a
  série), nó (pressão negativa preservada), sensor (status, última comunicação e último valor com ressalva — CA-004),
  ocorrência (resumo e `Abrir Investigação` desabilitado com o motivo);
- série: nada além do cursor; reexecutar a página e abrir sessão nova não avançam a reprodução;
- falha de uma consulta vira estado de falha do bloco; perfis sem os serviços mantêm o aviso da casca;
- `deve_reexecutar` (pura): refaz a página só quando cursor, estado ou processamento mudam, nunca com diálogo aberto.
"""

from datetime import datetime, timezone
import html
import json
import re
import unittest
from unittest import mock

from apoio import CasoUI, contexto_demo, contexto_memoria, rastreia
from src.services.hydraulic_data import HydraulicDataService
from src.services.network_query import NetworkQueryService
from src.ui.components import pipe_inspector, reading_timeline, replay_bar, sector_sync, textos
from src.ui.components.vm import RefElemento


CURSOR_REFERENCIA = 47                                   # "Amostra 48 de 169", Dia 2 · 23:00 UTC (cap. 4 §4.6.2)


def texto(at) -> str:
    partes = []
    for elemento in at.html:
        corpo = elemento.proto.body
        if corpo.lstrip().startswith("<style") or "<script" in corpo:
            continue
        partes.append(html.unescape(re.sub(r"<[^>]+>", " ", corpo)))
    partes += [m.value for m in at.markdown] + [c.value for c in at.caption]
    return re.sub(r"\s+", " ", "\n".join(partes))


def painel(at) -> str:
    """Texto do painel de detalhes (do cabeçalho "Detalhes" ao rodapé)."""
    corpo = texto(at)
    return corpo[corpo.index(textos.DETALHES):]


def deck(at) -> dict:
    decks = at.get("deck_gl_json_chart")
    if len(decks) != 1:
        raise AssertionError(f"esperado 1 mapa, obtidos {len(decks)}")
    return json.loads(decks[0].proto.json)


def camada(spec: dict, id_: str) -> list[dict]:
    return next(layer for layer in spec["layers"] if layer["id"] == id_)["data"]


camada_ = camada


class Tela1DemoUITests(CasoUI):
    def rodar(self, contexto=None, *, selecao: RefElemento | None = None):
        at = self.app(contexto or contexto_demo(cursor=CURSOR_REFERENCIA))
        if selecao is not None:
            at.session_state[sector_sync.CHAVE_SELECAO] = selecao
        at.run()
        self.assertEqual(len(at.exception), 0, [excecao.value for excecao in at.exception])
        return at

    # -- KPIs, banner e camadas ----------------------------------------------------------------------------------

    @rastreia("CA-004", "TUI-03")
    def test_tela1_banner_e_tres_kpis_na_mesma_linha_na_amostra_48(self):
        at = self.rodar()
        self.assertEqual([(m.label, m.value, m.proto.delta) for m in at.metric], [
            (textos.KPI_SENSORES, "6", "1 sem comunicação"), (textos.KPI_ALERTAS, "3", ""),
            (textos.KPI_OCORRENCIAS, "1", "")])
        self.assertIn("Dia 2 · 23:00 UTC", at.metric[0].proto.help)              # instante e origem na ajuda
        corpo = texto(at)
        self.assertIn(textos.BANNER_UMA_SITUACAO, corpo)
        self.assertIn("Ocorrência aberta · OCO-2026-001 · Em investigação", corpo)
        self.assertIn(textos.SELO_SINTETICO, corpo)
        setor = next(b for b in _blocos(at.main) if getattr(b, "key", None) == "ag-setor")
        self.assertEqual(len(setor.get("metric")), 3)                             # os 3 KPIs dentro da linha
        self.assertTrue(any("ag-cartao-banner-alto" in (getattr(b, "key", "") or "") for b in _blocos(setor)))

    def test_tela1_controles_do_mapa_nascem_marcados_pelo_default_do_widget(self):
        """Revisão da DF-03, achado 1: o padrão da camada e das sobreposições vai no `default=` dos widgets, não num
        `setdefault` do `session_state` (que valia só na execução que o gravou: uma 1ª execução interrompida por
        amostra nova fazia os controles nascerem desmarcados e o mapa perder anéis e sensores)."""
        at = self.rodar()
        camada = at.segmented_control(key=sector_sync.CHAVE_CAMADA)
        sobrepor = at.pills(key=sector_sync.CHAVE_SOBREPOSICOES)
        self.assertEqual(list(camada.proto.default), [list(textos.CAMADAS).index(sector_sync.CAMADA_PADRAO)])
        self.assertEqual(list(sobrepor.proto.default),
                         [list(textos.SOBREPOSICOES).index(item) for item in sector_sync.SOBREPOSICOES_PADRAO])
        from streamlit.testing.v1 import AppTest

        def so_inicializar():
            import streamlit as st
            from src.ui.components import sector_sync as sync

            sync.inicializar()
            st.write(sorted(k for k in st.session_state if k.startswith("ag_")))

        inicial = AppTest.from_function(so_inicializar).run()
        self.assertNotIn(sector_sync.CHAVE_CAMADA, inicial.session_state)
        self.assertNotIn(sector_sync.CHAVE_SOBREPOSICOES, inicial.session_state)
        # sessão nova cuja 1ª execução já tem amostra nova (o relógio andou): os controles seguem marcados
        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        at = self.rodar(contexto)
        contexto.relogio.avancar(seconds=contexto.config.demo_s_por_amostra)
        at.run()
        self.assertEqual(at.segmented_control(key=sector_sync.CHAVE_CAMADA).value, sector_sync.CAMADA_PADRAO)
        self.assertEqual(at.pills(key=sector_sync.CHAVE_SOBREPOSICOES).value, list(sector_sync.SOBREPOSICOES_PADRAO))
        self.assertEqual(len(camada_(deck(at), "aneis")), 1)
        self.assertEqual(len(camada_(deck(at), "sensores")), 6)

    def test_tela1_lista_de_sensores_com_larguras_e_valor_curto(self):
        """Revisão da DF-03, achado 3: colunas de largura fixa (cabem na coluna do mapa em 1366×768) e "Último valor"
        curto — a idade do valor ("há 2 d 23 h"); o Status diz "Sem comunicação" (a ressalva completa fica no
        painel, CA-004); pressão negativa como "suspeita"."""
        from src.ui.components import sector_dashboard

        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        vm = sector_dashboard.vm_lista_sensores(contexto.consulta.get_sector_detail("net3").sensores)
        linhas = {linha[0]: linha for linha in vm.linhas}
        self.assertEqual(linhas["S-002"][3:], (textos.STATUS_SENSOR["sem_comunicacao"], "39,6 L/s · há 2 d 23 h"))
        self.assertEqual(linhas["S-006"][4], "−0,7 mca · suspeita")
        self.assertEqual(vm.larguras, sector_dashboard.LARGURAS_SENSORES)
        self.assertLessEqual(sum(vm.larguras) + 40, 621)                       # coluna do mapa em 1366 (+ seleção)
        at = self.rodar(contexto)
        colunas = json.loads(at.dataframe[0].proto.columns)
        self.assertEqual([colunas[nome]["width"] for nome in textos.COLUNAS_SENSORES],
                         list(sector_dashboard.LARGURAS_SENSORES))

    def test_tela1_camadas_uma_por_vez_e_sobreposicoes(self):
        at = self.rodar()
        self.assertEqual(at.segmented_control(key=sector_sync.CHAVE_CAMADA).value, "pressao")
        self.assertEqual(at.pills(key=sector_sync.CHAVE_SOBREPOSICOES).value, ["alertas", "sensores"])
        self.assertIn("Pressão (mca)", texto(at))
        antes = camada(deck(at), "ligacoes")
        at.segmented_control(key=sector_sync.CHAVE_CAMADA).set_value("vazao").run()
        self.assertEqual(len(at.exception), 0)
        depois = camada(deck(at), "ligacoes")
        self.assertNotEqual([item["c"] for item in antes], [item["c"] for item in depois])
        self.assertIn(textos.LEGENDAS_CAMADA["vazao"], texto(at))
        self.assertNotIn("Pressão (mca)", texto(at))                             # legenda só do que está visível
        at.segmented_control(key=sector_sync.CHAVE_CAMADA).set_value("prioridade").run()
        self.assertIn(textos.PRIORIDADE_INDISPONIVEL, texto(at))                # F07 na DF-05: estado honesto
        at.pills(key=sector_sync.CHAVE_SOBREPOSICOES).set_value(["candidatos"]).run()
        self.assertEqual(len(at.exception), 0)
        self.assertIn(textos.CANDIDATOS_EM_BREVE, texto(at))
        self.assertEqual(camada(deck(at), "aneis"), [])
        self.assertEqual(camada(deck(at), "sensores"), [])

    # -- Seleção sincronizada ------------------------------------------------------------------------------------

    def test_tela1_selecao_no_mapa_sincroniza_painel_halo_e_busca(self):
        at = self.rodar(selecao=RefElemento("trecho", "T-149"))
        self.assertIn("Tubulação T-149 · EPANET 149", painel(at))
        self.assertEqual(len(camada(deck(at), "destaque-lig")), 1)
        self.assertEqual(at.selectbox(key=sector_sync.CHAVE_BUSCA).value, "trecho:T-149")
        chave = at.get("deck_gl_json_chart")[0].proto.id
        self.assertIn(f"{sector_sync.PREFIXO_MAPA}-0", chave)                   # clique nativo: a vista não muda

    def test_tela1_busca_seleciona_externamente_e_centraliza_o_mapa(self):
        at = self.rodar()
        self.assertIn(textos.NENHUM_SELECIONADO, painel(at))
        at.selectbox(key=sector_sync.CHAVE_BUSCA).set_value("sensor:S-002").run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state[sector_sync.CHAVE_SELECAO], RefElemento("sensor", "S-002"))
        self.assertEqual(at.session_state[sector_sync.CHAVE_VERSAO], 1)          # nova key: deck remontado
        self.assertIn("Sensor S-002", painel(at))
        spec = deck(at)
        self.assertEqual(spec["initialViewState"]["zoom"], 5.0)
        self.assertEqual(len(camada(spec, "destaque-no")), 1)

    def test_tela1_banner_abre_o_resumo_da_ocorrencia(self):
        at = self.rodar()
        at.button(key="ag-acao-setor-abrir_investigacao").click().run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state[sector_sync.CHAVE_SELECAO], RefElemento("ocorrencia", "OCO-2026-001"))
        self.assertIn("Ocorrência OCO-2026-001", painel(at))

    def test_tela1_parametro_elemento_na_url_seleciona(self):
        at = self.app(contexto_demo(cursor=CURSOR_REFERENCIA))
        at.query_params[sector_sync.PARAMETRO_ELEMENTO] = "no:N-15"
        at.run()
        self.assertEqual(len(at.exception), 0)
        self.assertEqual(at.session_state[sector_sync.CHAVE_SELECAO], RefElemento("no", "N-15"))
        self.assertNotIn(sector_sync.PARAMETRO_ELEMENTO, at.query_params)

    # -- Painel por tipo -----------------------------------------------------------------------------------------

    @rastreia("CA-002", "TUI-03")
    def test_tela1_painel_trecho_com_modelo_cadastro_hidraulica_quadrupla_e_serie(self):
        """FX-10 (`T-169`): blocos com um selo cada; ausências canônicas (nunca 0); hidráulica com a pressão dos nós
        extremos, a quádrupla e a série até o cursor."""
        at = self.rodar(selecao=RefElemento("trecho", "T-169"))
        corpo = painel(at)
        for trecho in (textos.SECAO_MODELO, textos.SELO_MODELO, "203,2 mm", textos.SECAO_CADASTRO, textos.SELO_SINTETICO,
                       f"Material {textos.DESCONHECIDO}", f"Ano de instalação {textos.NAO_INFORMADO}",
                       textos.SECAO_HIDRAULICA, textos.SELO_SIMULADO, "Pressão em N-125", "Pressão em N-153",
                       "Simulada · Disponível · Válida · Atual", "Vazão (L/s) até Dia 2 · 23:00 UTC"):
            self.assertIn(trecho, corpo)
        self.assertEqual(len(at.get("vega_lite_chart")), 1)

    @rastreia("RNF-014", "TUI-03")
    def test_tela1_serie_nunca_passa_do_cursor(self):
        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        with mock.patch.object(type(contexto.hidraulica), "series", autospec=True,
                               side_effect=type(contexto.hidraulica).series) as series:
            at = self.rodar(contexto, selecao=RefElemento("trecho", "T-149"))
        self.assertEqual(series.call_count, 1)
        self.assertEqual(series.call_args.kwargs["ate_indice"], CURSOR_REFERENCIA)
        self.assertEqual(len(at.get("vega_lite_chart")), 1)
        serie = contexto.hidraulica.series("T-149", contexto.replay.estado_ativo().replay_id, "vazao",
                                           ate_indice=CURSOR_REFERENCIA)
        vm = reading_timeline.vm_serie(serie)
        fim = datetime(2026, 11, 2, 23, 0, tzinfo=timezone.utc)
        self.assertEqual((len(vm.pontos), vm.dominio_x[1]), (CURSOR_REFERENCIA + 1, fim))   # termina no cursor
        dados = list(reading_timeline.grafico(vm).to_dict()["datasets"].values())[0]
        self.assertEqual(len(dados), CURSOR_REFERENCIA + 1)
        self.assertEqual(max(item["instante"] for item in dados), "2026-11-02T23:00:00+00:00")
        self.assertIsInstance(contexto.hidraulica, HydraulicDataService)

    def test_tela1_painel_no_com_pressao_negativa_preservada(self):
        corpo = painel(self.rodar(selecao=RefElemento("no", "N-10")))
        self.assertIn("−0,7 mca (abaixo de zero; valor do modelo preservado)", corpo)
        self.assertIn("Carga", corpo)
        self.assertIn("Demanda", corpo)
        self.assertIn("Simulada · Disponível · Suspeita · Atual", corpo)

    @rastreia("CA-004", "TUI-03")
    def test_tela1_painel_sensor_sem_comunicacao_com_ultimo_valor_e_ressalva(self):
        at = self.rodar(selecao=RefElemento("sensor", "S-002"))
        corpo = painel(at)
        self.assertIn(f"{textos.ULTIMA_COMUNICACAO} 31/10 · 00:00 UTC", corpo)
        self.assertIn("39,6 L/s", corpo)
        self.assertIn(textos.RESSALVA_SEM_COMUNICACAO.format(duracao="2 d 23 h"), corpo)
        self.assertIn("Desatualizada há 2 d 23 h", corpo)
        self.assertTrue(any(textos.STATUS_SENSOR["sem_comunicacao"] in m.value and "sensors_off" in m.value
                            for m in at.markdown))

    @rastreia("CA-003", "TUI-03")
    def test_tela1_painel_sensor_em_lacuna_mostra_ultimo_valor_desatualizado(self):
        corpo = painel(self.rodar(contexto_demo(cursor=4), selecao=RefElemento("sensor", "S-003")))
        self.assertIn(textos.VALOR_AUSENTE_LEITURA, corpo)
        self.assertIn("Desatualizada há 4 h", corpo)

    def test_tela1_painel_ocorrencia_com_resumo_e_investigacao_honesta(self):
        at = self.rodar(selecao=RefElemento("ocorrencia", "OCO-2026-001"))
        corpo = painel(at)
        for trecho in ("Ocorrência OCO-2026-001", "Anomalia de pressão", "Manual (relato)", "30/10 · 09:00 UTC",
                       f"{textos.LOCAL_RELATADO} N-15"):
            self.assertIn(trecho, corpo)
        self.assertNotIn(textos.INVESTIGACAO_EM_BREVE, corpo)      # DEC-054: a aba de investigação já está na tela
        botao = at.button(key="ag-acao-detalhe-abrir_investigacao")
        self.assertFalse(botao.proto.disabled)
        self.assertEqual(botao.label, textos.ACOES["abrir_investigacao"])
        botao.click().run()
        self.assertEqual(at.session_state["ag_aba_ciclo"], "Localiza e investiga · Ocorrências")

    # -- Reprodução, falhas e perfis -----------------------------------------------------------------------------

    @rastreia("CA-019", "TUI-03")
    def test_tela1_reexecutar_e_sessao_nova_nao_avancam_e_o_mapa_acompanha_o_cursor(self):
        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        antes = contexto.replay.estado_ativo()
        at = self.rodar(contexto)
        for _ in range(2):
            at.run()
        self.rodar(contexto)
        depois = contexto.replay.estado_ativo()
        self.assertEqual((depois.cursor, depois.revision), (antes.cursor, antes.revision))
        self.assertEqual(at.session_state[replay_bar.CHAVE_RENDERIZADO], (CURSOR_REFERENCIA, "executando", "ativo"))
        self.assertIn("Dia 2 · 23:00 UTC", texto(at))
        contexto.relogio.avancar(seconds=contexto.config.demo_s_por_amostra)
        at.run()
        self.assertEqual(at.session_state[replay_bar.CHAVE_RENDERIZADO][0], CURSOR_REFERENCIA + 1)
        self.assertIn("Dia 3 · 00:00 UTC", texto(at))

    @rastreia("CA-042", "TUI-03")
    def test_tela1_falha_de_consulta_vira_estado_de_falha_sem_derrubar_a_tela(self):
        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        with mock.patch.object(type(contexto.consulta), "get_topology", side_effect=RuntimeError("x")), \
                self.assertLogs("aquagraph.ui", level="ERROR"):
            at = self.rodar(contexto)
        corpo = texto(at)
        self.assertIn(textos.MAPA_INDISPONIVEL, corpo)
        self.assertEqual(at.get("deck_gl_json_chart"), [])
        self.assertEqual(len(at.metric), 3)                                      # o resto da tela segue
        with mock.patch.object(type(contexto.consulta), "get_sector_detail", side_effect=RuntimeError("x")), \
                self.assertLogs("aquagraph.ui", level="ERROR"):
            at = self.rodar(contexto)
        self.assertIn(textos.FALHA_DADOS, texto(at))
        self.assertEqual(len(at.metric), 0)                                      # nunca zeros inventados
        self.assertIsInstance(contexto.consulta, NetworkQueryService)

    def test_tela1_perfil_sem_servicos_mantem_o_aviso_da_casca(self):
        at = self.rodar(contexto_memoria(cursor=24))
        self.assertIn(textos.TELA_1_EM_CONSTRUCAO, texto(at))
        self.assertEqual(at.get("deck_gl_json_chart"), [])


def _blocos(no):
    filhos = getattr(no, "children", None)
    if isinstance(filhos, dict):
        for filho in filhos.values():
            yield filho
            yield from _blocos(filho)


class DeveReexecutarTests(unittest.TestCase):
    def test_deve_reexecutar_so_quando_cursor_estado_ou_processamento_mudam_e_sem_dialogo(self):
        from src.domain.replay import EstadoOperacionalDTO, EstadoReproducao

        def vm(cursor=47, estado="executando", processamento="ativo"):
            replay = EstadoReproducao(
                replay_id="r", preparation_id="p", scenario_id="s", rede_versao="0" * 64, state=estado,
                cursor=cursor, sample_count=169, started_at=datetime(2026, 11, 1, tzinfo=timezone.utc),
                last_real_at=None, revision=1, erro=None,
                instante_simulado_cursor=datetime(2026, 11, 1, tzinfo=timezone.utc))
            return replay_bar.vm_reproducao(EstadoOperacionalDTO(
                replay=replay, processamento=processamento,
                segundos_sem_sinal=1.0 if processamento == "ativo" else None, limite_sem_sinal_s=10.0,
                consultado_em=datetime.now(timezone.utc)))

        desenhado = replay_bar.chave_renderizada(vm())
        self.assertEqual(desenhado, (47, "executando", "ativo"))
        self.assertFalse(replay_bar.deve_reexecutar(desenhado, vm(), False))     # nada mudou: só a faixa
        self.assertTrue(replay_bar.deve_reexecutar(desenhado, vm(cursor=48), False))
        self.assertTrue(replay_bar.deve_reexecutar(desenhado, vm(estado="pausada"), False))
        self.assertTrue(replay_bar.deve_reexecutar(desenhado, vm(processamento="indisponivel"), False))
        self.assertFalse(replay_bar.deve_reexecutar(desenhado, vm(cursor=48), True))   # diálogo aberto
        self.assertFalse(replay_bar.deve_reexecutar(None, vm(cursor=48), False))       # nada desenhado


class AlertasDoElementoTests(unittest.TestCase):
    def test_alertas_do_elemento_por_id_local_e_local_da_ocorrencia(self):
        contexto = contexto_demo(cursor=CURSOR_REFERENCIA)
        alertas = contexto.alertas.derive("net3", contexto.replay.estado_ativo().instante_simulado_cursor)
        locais = {"OCO-2026-001": ("N-15",)}
        ids = lambda ref: [a.elemento_id for a in pipe_inspector.alertas_do_elemento(ref, alertas, locais)]  # noqa: E731
        self.assertEqual(ids(RefElemento("trecho", "T-149")), ["S-002"])
        self.assertEqual(ids(RefElemento("sensor", "S-002")), ["S-002"])
        self.assertEqual(ids(RefElemento("no", "N-15")), ["OCO-2026-001"])
        self.assertEqual(ids(RefElemento("no", "N-1")), [])


if __name__ == "__main__":
    unittest.main()
