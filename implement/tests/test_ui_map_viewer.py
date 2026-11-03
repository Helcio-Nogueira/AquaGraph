"""DF-03 (cap. 4 §4.5, §4.10.1; TUI-01 antecipada: spike S-UI-01 reexecutado no repositório; DEC-029, DEC-034,
DEC-042; CA-004): mapa esquemático da Net3 — `map_layers.vm_mapa`, `map_viewer.deck`, `legend` e `sector_sync`.

Verifica, sobre a topologia e os serviços do perfil `demo` (amostra 48, cursor 47):
- `OrthographicView` com `flipY=false`, sem `mapStyle`/`mapProvider` (sem mapa-base), a rede inteira (97 nós e 119
  ligações) em coordenadas de **desenho** (X 8–44,86; Y 0–31,06), unidades e conjunto de caracteres literais
  (`"pixels"`, `"auto"`, nunca `"@@=…"`), JSON do deck ≤ 150 KiB (orçamento do cap. 4 §4.5.7);
- cores = tokens (domínio fixo da escala; pressão negativa fora da escala, valor preservado no tooltip; vazão pelo
  valor absoluto com o sentido em texto; nenhuma ligação colorida por pressão);
- sobreposições: anéis e sublinhados só para Crítico/Alto/Atenção, com rótulo "ID · nível"; sensores com glifo por
  status ("x" no sem comunicação, CA-004); seleção com halo; centralização no alvo;
- `ref_do_evento` (o AppTest não clica em pydeck) e `ref_de_texto`;
- legenda só do que está visível (unidade e caso `< 0`; estado da camada indisponível; aviso dos candidatos).
"""

import json
import unittest

from apoio import contexto_demo, rastreia
from src.ui.components import legend, map_layers, map_viewer, sector_sync, textos
from src.ui.components.theme import TOKENS
from src.ui.components.vm import RefElemento


def dados_por_id(spec: dict, camada: str) -> list[dict]:
    return next(layer for layer in spec["layers"] if layer["id"] == camada)["data"]


class MapaDemo:
    """Serviços do perfil demo na amostra 48 (cursor 47, Dia 2 · 23:00 UTC), carregados uma vez."""

    @classmethod
    def carregar(cls):
        contexto = contexto_demo(cursor=47)
        consulta = contexto.consulta
        setor = consulta.get_sector_detail("net3")
        alertas = contexto.alertas.derive("net3", setor.instante_referencia)
        locais = {"OCO-2026-001": consulta.get_occurrence_detail("OCO-2026-001").localizacao_ids}
        return contexto, consulta.get_topology(), setor, alertas, locais

    @classmethod
    def vm(cls, camada="pressao", **extras):
        contexto, topologia, setor, alertas, locais = cls.carregar()
        argumentos = dict(camada=camada, sobreposicoes=("alertas", "sensores"),
                          marcas=map_layers.marcas_de_alertas(alertas, locais), sensores=setor.sensores,
                          locais_ocorrencia=locais)
        argumentos.update(extras)
        return map_layers.vm_mapa(topologia, contexto.consulta.get_map_snapshot(camada), **argumentos)


class DeckTests(unittest.TestCase):
    def test_mapa_deck_ortografico_sem_mapa_base_com_a_rede_inteira_em_coordenadas_de_desenho(self):
        spec = map_viewer.especificacao_json(MapaDemo.vm())
        self.assertEqual(spec["views"][0]["@@type"], "OrthographicView")
        self.assertFalse(spec["views"][0]["flipY"])
        self.assertNotIn("mapStyle", spec)
        self.assertNotIn("mapProvider", spec)
        camadas = {layer["id"]: layer for layer in spec["layers"]}
        self.assertEqual([layer["id"] for layer in spec["layers"]],
                         ["destaque-lig", "alerta-lig", "ligacoes", "sensores", "sensores-glifo", "nos", "aneis",
                          "destaque-no", "rotulos", "rotulos-alerta"])           # de baixo para cima (§4.5.3)
        self.assertEqual((len(camadas["nos"]["data"]), len(camadas["ligacoes"]["data"])), (97, 119))
        self.assertTrue(camadas["nos"]["pickable"] and camadas["ligacoes"]["pickable"]
                        and camadas["sensores"]["pickable"])
        self.assertEqual(camadas["nos"]["radiusUnits"], "pixels")            # A2: literal, não "@@=pixels"
        self.assertEqual(camadas["nos"]["lineWidthUnits"], "pixels")         # A3: contorno em pixels
        self.assertEqual(camadas["ligacoes"]["widthUnits"], "pixels")
        self.assertEqual(camadas["rotulos"]["characterSet"], "auto")
        xs = [no["p"][0] for no in camadas["nos"]["data"]]
        ys = [no["p"][1] for no in camadas["nos"]["data"]]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (8.0, 44.86, 0.0, 31.06))
        self.assertIn("{titulo}", map_viewer.TOOLTIP["html"])
        self.assertIn("{prov}", map_viewer.TOOLTIP["html"])

    def test_mapa_json_do_deck_dentro_do_orcamento_de_150_kib(self):
        """Cap. 4 §4.5.7: a única asserção de orçamento é o tamanho do JSON (o tempo vai para benchmark)."""
        for camada in ("pressao", "vazao", "cadastro", "prioridade"):
            with self.subTest(camada=camada):
                tamanho = len(map_viewer.deck(MapaDemo.vm(camada)).to_json().encode("utf-8"))
                self.assertLessEqual(tamanho, map_viewer.LIMITE_JSON_BYTES)

    def test_mapa_pressao_negativa_fora_da_escala_com_valor_preservado_e_cores_dos_tokens(self):
        """DEC-034: o N-10 (−0,7 mca) fica fora da escala, com o valor e a nota no tooltip; nada é recortado. As
        cores são tokens; ligações nunca recebem cor de pressão (cap. 4 §4.5.10)."""
        vm = MapaDemo.vm("pressao")
        nos = {item["ref"]: item for item in vm.camada("nos").dados}
        self.assertEqual(nos["no:N-10"]["c"], map_layers.rgba(TOKENS["mapa.fora"]))
        self.assertIn("−0,7 mca (abaixo de zero; valor do modelo preservado)", nos["no:N-10"]["linha1"])
        self.assertIn("Dia 2 · 23:00 UTC", nos["no:N-10"]["linha1"])
        self.assertEqual(nos["no:N-10"]["prov"], textos.SELO_SIMULADO)
        cores_escala = {tuple(map_layers.rgba(cor)) for cor in legend.ESCALA}
        juncoes = [item for ref, item in nos.items() if ref not in ("no:N-10",) and "linha1" in item
                   and "mca" in item["linha1"] and "abaixo" not in item["linha1"]]
        self.assertTrue(juncoes)
        self.assertTrue(all(tuple(item["c"]) in cores_escala for item in juncoes))
        rede = map_layers.rgba(TOKENS["mapa.rede"])
        self.assertTrue(all(item["c"] == rede for item in vm.camada("ligacoes").dados))   # nunca por pressão
        self.assertEqual(legend.classe_escala(19.99, legend.LIMITES_PRESSAO_MCA), 0)
        self.assertEqual(legend.classe_escala(20, legend.LIMITES_PRESSAO_MCA), 1)
        self.assertEqual(legend.cor_pressao(95.0), TOKENS["mapa.seq.5"])

    def test_mapa_classes_de_pressao_vizinhas_claramente_distinguiveis(self):
        """Revisão da DF-03 (desvio declarado do cap. 4 §4.2.5): 85 dos 92 nós caem em 20–40 e 40–60 mca, então as
        classes vizinhas diferem em luminosidade (≥ 1,2:1; 20–40 × 40–60 ≥ 1,4:1) **e** em matiz — 20–40 é azul (canal azul dominante),
        40–60 é verde-menta (canal verde dominante) —, todas AA sobre o fundo do mapa (≥ 3:1); o nó tem 4 px e a
        pressão negativa, marcador maior com contorno."""
        from src.ui.components import theme

        escala = legend.ESCALA
        for clara, escura in zip(escala[1:], escala):
            self.assertGreaterEqual(theme.contraste(clara, escura), 1.2, (escura, clara))
        self.assertGreaterEqual(theme.contraste(escala[2], escala[1]), 1.4)    # 20–40 × 40–60 (era 1,16:1)
        for cor in escala:
            self.assertGreaterEqual(theme.contraste(cor, TOKENS["surface.map"]), 3.0, cor)
        canais = [map_layers.rgba(cor)[:3] for cor in escala]
        self.assertEqual(max(range(3), key=canais[1].__getitem__), 2)            # 20–40: azul
        self.assertEqual(max(range(3), key=canais[2].__getitem__), 1)            # 40–60: verde
        self.assertTrue(set(escala).isdisjoint({TOKENS[f"sev.{n}"] for n in ("critico", "alto", "atencao")}))
        nos = {item["ref"]: item for item in MapaDemo.vm("pressao").camada("nos").dados}
        self.assertEqual(nos["no:N-15"]["r"], map_layers.RAIO_NO_PX)
        self.assertGreaterEqual(map_layers.RAIO_NO_PX, 4)
        self.assertEqual((nos["no:N-10"]["r"], nos["no:N-10"]["lw"]), (map_layers.RAIO_FORA_DA_ESCALA_PX, 2))

    def test_mapa_vazao_pelo_valor_absoluto_com_sentido_em_texto(self):
        vm = MapaDemo.vm("vazao")
        ligacoes = {item["ref"]: item for item in vm.camada("ligacoes").dados}
        t149 = ligacoes["trecho:T-149"]
        self.assertIn(textos.SENTIDOS["jusante_para_montante"], t149["linha1"])      # vazão negativa no cursor 47
        self.assertIn("−23,4 L/s", t149["linha1"])                                   # valor original mantido
        self.assertEqual(t149["c"], map_layers.rgba(legend.cor_vazao(23.4)))
        neutro = map_layers.rgba(TOKENS["mapa.no"])
        self.assertTrue(all(item["c"] == neutro for item in vm.camada("nos").dados))  # uma camada temática por vez

    def test_mapa_cadastro_por_qualidade_e_prioridade_neutra_sem_valores(self):
        cadastro = {item["ref"]: item for item in MapaDemo.vm("cadastro").camada("ligacoes").dados}
        self.assertEqual(cadastro["trecho:T-169"]["c"], map_layers.rgba(TOKENS["mapa.cad.parcial"]))
        self.assertIn(textos.QUALIDADES_CADASTRO["parcial"], cadastro["trecho:T-169"]["linha1"])
        self.assertEqual(cadastro["trecho:T-169"]["prov"], textos.SELO_SINTETICO)
        self.assertEqual(cadastro["trecho:B-335"]["c"], map_layers.rgba(TOKENS["mapa.rede"]))   # bomba fora
        prioridade = MapaDemo.vm("prioridade")
        self.assertTrue(all(item["linha1"] == "" for item in prioridade.camada("ligacoes").dados))

    @rastreia("CA-004", "TUI-01")
    def test_mapa_alertas_com_anel_e_rotulo_e_sensor_sem_comunicacao_com_x(self):
        """Amostra 48: OCO-2026-001 (Alto) no N-15 (local relatado) e S-002 sem comunicação (Atenção) no T-149; a
        pressão negativa do N-10 é Informativo e fica só na lista (cap. 4 §4.2.2). O S-002 ganha o "x" (CA-004)."""
        vm = MapaDemo.vm()
        aneis = vm.camada("aneis").dados
        self.assertEqual([(item["c"], item["r"]) for item in aneis], [(map_layers.rgba(TOKENS["sev.alto"]), 13)])
        self.assertEqual([item["c"] for item in vm.camada("alerta-lig").dados], [map_layers.rgba(TOKENS["sev.atencao"])])
        self.assertEqual(sorted(item["texto"] for item in vm.camada("rotulos-alerta").dados),
                         ["OCO-2026-001 · Alto", "S-002 · Atenção"])
        glifos = vm.camada("sensores-glifo").dados
        self.assertEqual([item["texto"] for item in glifos], ["x"])
        sensores = {item["ref"]: item for item in vm.camada("sensores").dados}
        self.assertEqual(len(sensores), 6)
        self.assertEqual(sensores["sensor:S-002"]["linha1"], textos.STATUS_SENSOR["sem_comunicacao"])
        self.assertEqual(sensores["sensor:S-002"]["prov"], textos.SELO_SINTETICO)
        sem_sobreposicao = MapaDemo.vm(sobreposicoes=())
        for camada in ("aneis", "alerta-lig", "rotulos-alerta", "sensores", "sensores-glifo"):
            self.assertEqual(sem_sobreposicao.camada(camada).dados, (), camada)

    def test_mapa_selecao_com_halo_e_alvo_centralizado(self):
        trecho = MapaDemo.vm(selecao=RefElemento("trecho", "T-149"), alvo=RefElemento("trecho", "T-149"))
        self.assertEqual(len(trecho.camada("destaque-lig").dados), 1)
        self.assertEqual(trecho.zoom, map_layers.ZOOM_ALVO)
        self.assertNotEqual(trecho.centro, MapaDemo.vm().centro)
        ocorrencia = MapaDemo.vm(selecao=RefElemento("ocorrencia", "OCO-2026-001"))
        self.assertEqual(len(ocorrencia.camada("destaque-no").dados), 1)         # o local relatado (N-15)
        self.assertEqual(MapaDemo.vm().zoom, map_layers.ZOOM_PADRAO)
        self.assertEqual(MapaDemo.vm().alt, textos.MAPA_ALT.format(nos=97, ligacoes=119))

    def test_mapa_textos_do_tooltip_escapados(self):
        for item in MapaDemo.vm().camada("nos").dados:
            for campo in ("titulo", "linha1", "linha2", "prov"):
                self.assertNotRegex(item[campo], r"<[a-zA-Z/]")


class SelecaoPuraTests(unittest.TestCase):
    def test_ref_do_evento_extrai_tipo_e_id_ou_none(self):
        """O AppTest não simula clique em pydeck: a extração do `PydeckState` é pura (cap. 4 §4.5.4)."""
        estado = {"selection": {"indices": {"ligacoes": [3]},
                                "objects": {"ligacoes": [{"ref": "trecho:T-149", "titulo": "x"}]}}}
        self.assertEqual(sector_sync.ref_do_evento(estado), RefElemento("trecho", "T-149"))
        self.assertEqual(sector_sync.ref_do_evento({"selection": {"objects": {"sensores": [{"ref": "sensor:S-002"}]}}}),
                         RefElemento("sensor", "S-002"))
        for vazio in (None, {}, {"selection": {"indices": {}, "objects": {}}},
                      {"selection": {"objects": {"rotulos": [{"ref": "no:N-1"}]}}}):   # camada não selecionável
            self.assertIsNone(sector_sync.ref_do_evento(vazio))

    def test_ref_de_texto_valida_tipo_e_id(self):
        self.assertEqual(sector_sync.ref_de_texto("no:N-15"), RefElemento("no", "N-15"))
        self.assertEqual(sector_sync.texto_de_ref(RefElemento("ocorrencia", "OCO-2026-001")), "ocorrencia:OCO-2026-001")
        for invalido in (None, "", "N-15", "bomba:B-335", "no:", 3):
            self.assertIsNone(sector_sync.ref_de_texto(invalido))


class LegendaTests(unittest.TestCase):
    def test_legenda_so_do_que_esta_visivel_com_unidade_e_caso_negativo(self):
        contexto = contexto_demo(cursor=47)
        pressao = legend.vm_legenda(contexto.consulta.get_map_snapshot("pressao"), "pressao",
                                    sobreposicoes=("alertas", "sensores"), severidades_alerta={"alto", "atencao"},
                                    status_sensores={"ativo", "sem_comunicacao"},
                                    instante=contexto.replay.estado_ativo().instante_simulado_cursor)
        self.assertEqual(pressao.titulo, "Pressão (mca)")
        self.assertEqual([item.rotulo for item in pressao.itens],
                         ["< 20", "20–40", "40–60", "60–80", "≥ 80", textos.PRESSAO_NEGATIVA_LEGENDA])
        self.assertEqual(pressao.selo.texto, textos.SELO_SIMULADO)
        self.assertIn("Dia 2 · 23:00 UTC", pressao.fonte)
        self.assertEqual([item.rotulo for item in pressao.sobreposicoes],
                         ["Alerta Alto", "Alerta Atenção", "Sensor ativo", "Sensor sem comunicação"])
        corpo = legend.html_legenda(pressao)
        self.assertIn("&lt; 0 mca", corpo)
        self.assertNotIn("Candidatos", corpo)
        prioridade = legend.vm_legenda(contexto.consulta.get_map_snapshot("prioridade"), "prioridade",
                                       sobreposicoes=("candidatos",))
        self.assertEqual((prioridade.estado.tipo, prioridade.estado.titulo),
                         ("indisponivel", textos.PRIORIDADE_INDISPONIVEL))
        self.assertEqual(prioridade.itens, ())
        self.assertEqual(prioridade.avisos, (textos.CANDIDATOS_EM_BREVE,))
        falha = legend.vm_legenda(None, "pressao", falha=True)
        self.assertEqual(falha.estado.tipo, "falha")                             # nunca vazio nem Normal


if __name__ == "__main__":
    unittest.main()
