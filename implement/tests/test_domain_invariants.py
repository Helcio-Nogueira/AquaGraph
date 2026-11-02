"""Invariantes do modelo de domínio validadas na construção (T01-11, complemento da T01-01).

Cobre as invariantes das seções 2.2–2.13 de `contracts/README.md` que `src/domain/models.py`
verifica no `__post_init__` (contrato v1): No (`elevacao_m` × `elevacao_origem`), Trecho (nó
montante ≠ jusante; `material` nulo exige `desconhecido`; `estimativa` exige `material_hipotese`),
Sensor (exatamente uma localização; unidade compatível com a grandeza, tabela da seção 1),
geometria GeoJSON (Point/LineString/Polygon, faixas WGS84, anel fechado), ordem de datas
(EventoOperacional, Intervencao, AvaliacaoPrioridade; timezone obrigatório), Cenario (referência
sem base nem alterações; derivado com base), RecomendacaoSensor (ao menos um cenário; instalação
com localização) e as faixas [0, 1] (`confianca`, `score`, `ganho_observabilidade`,
`score_prioridade`, `propensao_falha_12m`).

Invariantes que dependem de contexto (unicidade de `id`, FKs, unidade da leitura igual à do
sensor) não são do modelo e ficam fora deste arquivo (docstring de `models.py`).

Todos os dados são **sintéticos** (fonte `teste_sintetico`, IDs `teste-*`): nenhum representa
medição, cadastro ou ativo real. A única exceção rotulada são duas coordenadas de desenho copiadas
de `data/reference/net3/Net3.inp` ([COORDINATES], nós 10 e 15), usadas para registrar uma
limitação conhecida (ver `GeometriaInvariantesTests`).

Só biblioteca padrão e `src.domain.models`; sem alterar `models.py` nem o contrato. Quando um passo
TCV mudar uma invariante (ex.: TCV-02, geometria esquemática), este arquivo muda no mesmo commit
(`docs/plano/05-marcos.md` §5.4.4).
"""

from datetime import datetime, timedelta, timezone
import math
import unittest

from src.domain.models import (
    Alteracao,
    AvaliacaoPrioridade,
    Cenario,
    EventoOperacional,
    Hipotese,
    Inspecao,
    Intervencao,
    No,
    RecomendacaoSensor,
    Sensor,
    Setor,
    Trecho,
    TrechoCandidato,
)


FONTE = "teste_sintetico"
INSTANTE = datetime(2026, 10, 31, 12, 0, tzinfo=timezone.utc)
SAO_PAULO = timezone(timedelta(hours=-3))
MAIS_TRES = timezone(timedelta(hours=3))
INSTANTE_SEM_FUSO = datetime(2026, 10, 31, 12, 0)

PONTO = {"type": "Point", "coordinates": [-46.60, -23.50]}
LINHA = {"type": "LineString", "coordinates": [[-46.60, -23.50], [-46.59, -23.49]]}
ANEL = [[-46.61, -23.51], [-46.59, -23.51], [-46.59, -23.49], [-46.61, -23.49], [-46.61, -23.51]]
POLIGONO = {"type": "Polygon", "coordinates": [ANEL]}

VALORES_DENTRO_DA_FAIXA = (0, 0.0, 0.5, 1, 1.0)
VALORES_FORA_DA_FAIXA = (-0.01, 1.01, -1, 2, math.nan, math.inf, -math.inf)


def dados_setor(**alteracoes):
    dados = dict(id="teste-setor", nome="Setor sintético", fonte=FONTE, atualizado_em=INSTANTE)
    return {**dados, **alteracoes}


def dados_no(**alteracoes):
    dados = dict(
        id="teste-no", setor_id="teste-setor", coordenadas=PONTO, elevacao_origem="medida",
        tipo="junção", fonte=FONTE, atualizado_em=INSTANTE, qualidade_cadastro="completo",
        elevacao_m=750.0,
    )
    return {**dados, **alteracoes}


def dados_trecho(**alteracoes):
    dados = dict(
        id="teste-trecho", setor_id="teste-setor", no_montante_id="teste-no-a",
        no_jusante_id="teste-no-b", geometria=LINHA, material_origem="cadastro", fonte=FONTE,
        atualizado_em=INSTANTE, qualidade_cadastro="completo", material="PVC",
    )
    return {**dados, **alteracoes}


def dados_sensor(**alteracoes):
    dados = dict(
        id="teste-sensor", tipo="pressao", grandeza_observada="pressão", unidade="mca",
        coordenadas=PONTO, status_comunicacao="ativo", fonte=FONTE, virtual=False,
        localizacao_no_id="teste-no",
    )
    return {**dados, **alteracoes}


def dados_inspecao(**alteracoes):
    dados = dict(
        id="teste-inspecao", trecho_id="teste-trecho", data_inspecao=INSTANTE,
        tipo_inspecao="visual", resultado="normal", descricao="Inspeção sintética",
        responsavel="teste", fonte=FONTE, atualizado_em=INSTANTE,
    )
    return {**dados, **alteracoes}


def dados_evento(**alteracoes):
    dados = dict(
        id="teste-evento", setor_id="teste-setor", tipo="outro", descricao="Evento sintético",
        timestamp_inicio=INSTANTE, severidade="informativo", fonte=FONTE, atualizado_em=INSTANTE,
    )
    return {**dados, **alteracoes}


def dados_intervencao(**alteracoes):
    dados = dict(
        id="teste-intervencao", trecho_id="teste-trecho", tipo="reparo_pontual",
        descricao="Intervenção sintética", data_inicio=INSTANTE, status="planejada",
        responsavel="teste", fonte=FONTE, atualizado_em=INSTANTE,
    )
    return {**dados, **alteracoes}


def dados_avaliacao(**alteracoes):
    dados = dict(
        id="teste-avaliacao", trecho_id="teste-trecho", score_prioridade=0.5, fatores=[],
        categoria="media", recomendacao="Recomendação sintética", data_avaliacao=INSTANTE,
        validade_ate=INSTANTE + timedelta(days=30), fonte=FONTE, modelo_id="teste-modelo",
        dataset_id="teste-dataset", horizonte_meses=12, propensao_falha_12m=0.5,
        fatores_ausentes=[], incerteza_cadastral="baixa",
    )
    return {**dados, **alteracoes}


def dados_cenario(**alteracoes):
    dados = dict(
        id="teste-cenario", nome="Cenário sintético", descricao="Cenário sintético",
        tipo="referencia", setor_id="teste-setor", timestamp_referencia=INSTANTE,
        status="rascunho", criado_em=INSTANTE, atualizado_em=INSTANTE,
    )
    return {**dados, **alteracoes}


def dados_recomendacao(**alteracoes):
    dados = dict(
        id="teste-recomendacao", tipo_recomendacao="instalacao", grandeza="pressão",
        justificativa="Recomendação sintética", cenarios_avaliados=["teste-cenario"],
        prioridade="media", criado_em=INSTANTE, localizacao_sugerida_no_id="teste-no",
    )
    return {**dados, **alteracoes}


def alteracao_sintetica():
    return Alteracao(
        componente_tipo="trecho", componente_id="teste-trecho", campo="diametro_mm",
        valor_novo=150.0, justificativa="Alteração hipotética sintética",
    )


class NoInvariantesTests(unittest.TestCase):
    """Contrato 2.2: `elevacao_m` nulo ⇔ `elevacao_origem == "desconhecida"`."""

    def test_no_elevacao_presente_com_origem_medida_ou_estimada_aceita(self):
        for origem in ("medida", "estimada"):
            with self.subTest(origem=origem):
                no = No(**dados_no(elevacao_m=750.0, elevacao_origem=origem))
                self.assertEqual((no.elevacao_m, no.elevacao_origem), (750.0, origem))

    def test_no_elevacao_ausente_com_origem_desconhecida_aceita(self):
        no = No(**dados_no(elevacao_m=None, elevacao_origem="desconhecida"))
        self.assertIsNone(no.elevacao_m)

    def test_no_elevacao_ausente_com_origem_medida_ou_estimada_rejeita(self):
        for origem in ("medida", "estimada"):
            with self.subTest(origem=origem):
                with self.assertRaisesRegex(ValueError, "elevacao_m e elevacao_origem"):
                    No(**dados_no(elevacao_m=None, elevacao_origem=origem))

    def test_no_elevacao_presente_com_origem_desconhecida_rejeita(self):
        with self.assertRaisesRegex(ValueError, "elevacao_m e elevacao_origem"):
            No(**dados_no(elevacao_m=750.0, elevacao_origem="desconhecida"))

    def test_no_elevacao_zero_nao_e_tratada_como_ausente(self):
        """Elevação 0,0 m é um valor, não ausência: vale com origem medida e não com desconhecida."""
        self.assertEqual(No(**dados_no(elevacao_m=0.0, elevacao_origem="medida")).elevacao_m, 0.0)
        with self.assertRaisesRegex(ValueError, "elevacao_m e elevacao_origem"):
            No(**dados_no(elevacao_m=0.0, elevacao_origem="desconhecida"))


class TrechoInvariantesTests(unittest.TestCase):
    """Contrato 2.3: nós distintos; material nulo ⇒ `desconhecido`; `estimativa` ⇒ hipótese."""

    def test_trecho_nos_montante_e_jusante_distintos_aceita(self):
        trecho = Trecho(**dados_trecho())
        self.assertNotEqual(trecho.no_montante_id, trecho.no_jusante_id)

    def test_trecho_mesmo_no_montante_e_jusante_rejeita(self):
        with self.assertRaisesRegex(ValueError, "nó a si mesmo"):
            Trecho(**dados_trecho(no_montante_id="teste-no-a", no_jusante_id="teste-no-a"))

    def test_trecho_material_nulo_com_origem_desconhecido_aceita(self):
        trecho = Trecho(**dados_trecho(material=None, material_origem="desconhecido"))
        self.assertIsNone(trecho.material)

    def test_trecho_material_nulo_com_origem_cadastro_ou_estimativa_rejeita(self):
        """Mesmo com hipótese preenchida, `estimativa` sem `material` viola a regra do material nulo."""
        for origem in ("cadastro", "estimativa"):
            with self.subTest(origem=origem):
                with self.assertRaisesRegex(ValueError, "material ausente exige origem desconhecido"):
                    Trecho(**dados_trecho(
                        material=None, material_origem=origem,
                        material_hipotese="Hipótese sintética",
                    ))

    def test_trecho_material_presente_com_qualquer_origem_aceita(self):
        """O contrato só restringe o material nulo; material presente não exige uma origem específica."""
        for origem, hipotese in (("cadastro", None), ("desconhecido", None),
                                 ("estimativa", "Idade da rede sintética")):
            with self.subTest(origem=origem):
                trecho = Trecho(**dados_trecho(
                    material="PVC", material_origem=origem, material_hipotese=hipotese,
                ))
                self.assertEqual(trecho.material_origem, origem)

    def test_trecho_estimativa_com_hipotese_aceita(self):
        trecho = Trecho(**dados_trecho(
            material="ferro_fundido", material_origem="estimativa",
            material_hipotese="Época de implantação sintética",
        ))
        self.assertEqual(trecho.material_hipotese, "Época de implantação sintética")

    def test_trecho_estimativa_sem_hipotese_ou_hipotese_em_branco_rejeita(self):
        for hipotese in (None, "", "   ", "\t\n"):
            with self.subTest(hipotese=hipotese):
                with self.assertRaisesRegex(ValueError, "material estimado exige hipótese"):
                    Trecho(**dados_trecho(
                        material="ferro_fundido", material_origem="estimativa",
                        material_hipotese=hipotese,
                    ))

    def test_trecho_cadastro_sem_hipotese_aceita(self):
        self.assertIsNone(Trecho(**dados_trecho(material_hipotese=None)).material_hipotese)


class SensorInvariantesTests(unittest.TestCase):
    """Contrato 2.4: exatamente uma localização; unidade compatível com a grandeza (seção 1)."""

    UNIDADES_PADRAO = {
        "pressão": "mca", "vazão": "L/s", "velocidade": "m/s", "comprimento": "m",
        "extensão": "m", "diâmetro": "mm", "profundidade": "m", "elevação": "m",
    }

    def test_sensor_localizacao_so_no_ou_so_trecho_aceita(self):
        casos = (
            dict(localizacao_no_id="teste-no", localizacao_trecho_id=None),
            dict(localizacao_no_id=None, localizacao_trecho_id="teste-trecho"),
        )
        for localizacao in casos:
            with self.subTest(**localizacao):
                sensor = Sensor(**dados_sensor(**localizacao))
                self.assertEqual(
                    (sensor.localizacao_no_id, sensor.localizacao_trecho_id),
                    (localizacao["localizacao_no_id"], localizacao["localizacao_trecho_id"]),
                )

    def test_sensor_sem_localizacao_rejeita(self):
        with self.assertRaisesRegex(ValueError, "exatamente uma localização"):
            Sensor(**dados_sensor(localizacao_no_id=None, localizacao_trecho_id=None))

    def test_sensor_com_duas_localizacoes_rejeita(self):
        with self.assertRaisesRegex(ValueError, "exatamente uma localização"):
            Sensor(**dados_sensor(
                localizacao_no_id="teste-no", localizacao_trecho_id="teste-trecho",
            ))

    def test_sensor_unidade_padrao_da_grandeza_aceita(self):
        for grandeza, unidade in self.UNIDADES_PADRAO.items():
            with self.subTest(grandeza=grandeza):
                sensor = Sensor(**dados_sensor(grandeza_observada=grandeza, unidade=unidade))
                self.assertEqual(sensor.unidade, unidade)

    def test_sensor_unidade_incompativel_com_grandeza_rejeita(self):
        """Sem conversão nem normalização de grafia: a unidade precisa ser a canônica, exata."""
        casos = (
            ("pressão", "bar"), ("pressão", "kPa"), ("pressão", "m"), ("vazão", "m3/h"),
            ("vazão", "l/s"), ("velocidade", "km/h"), ("extensão", "km"), ("diâmetro", "m"),
            ("diâmetro", "pol"), ("profundidade", "mm"), ("elevação", "ft"), ("pressão", ""),
        )
        for grandeza, unidade in casos:
            with self.subTest(grandeza=grandeza, unidade=unidade):
                with self.assertRaisesRegex(ValueError, f"unidade de {grandeza} deve ser"):
                    Sensor(**dados_sensor(grandeza_observada=grandeza, unidade=unidade))

    def test_sensor_grandeza_fora_da_tabela_nao_tem_unidade_verificada(self):
        """Comportamento atual do v1: grandeza fora da tabela da seção 1 não é conferida.

        Inclui a grafia sem acento ("pressao"), que escapa da tabela; registrado como limitação
        (a tabela `UNIDADES` do v2 é tratada nos passos TCV, cap. 3 §3.3.1).
        """
        for grandeza, unidade in (("temperatura", "°C"), ("pressao", "bar")):
            with self.subTest(grandeza=grandeza):
                sensor = Sensor(**dados_sensor(grandeza_observada=grandeza, unidade=unidade))
                self.assertEqual(sensor.unidade, unidade)


class GeometriaInvariantesTests(unittest.TestCase):
    """GeoJSON do contrato v1: estrutura por tipo, faixas WGS84 (seção 1) e anel fechado (2.1).

    Point em `No.coordenadas`, `Sensor.coordenadas` e `Inspecao.coordenadas_achado`; LineString em
    `Trecho.geometria`; Polygon em `Setor.geometria_contorno`.
    """

    def test_geometria_point_valido_aceita(self):
        self.assertEqual(No(**dados_no()).coordenadas, PONTO)
        self.assertEqual(Sensor(**dados_sensor()).coordenadas, PONTO)
        self.assertEqual(Inspecao(**dados_inspecao(coordenadas_achado=PONTO)).coordenadas_achado, PONTO)
        self.assertIsNone(Inspecao(**dados_inspecao()).coordenadas_achado)

    def test_geometria_limites_da_faixa_wgs84_aceita(self):
        for posicao in ([-180, -90], [180, 90], [0, 0], [-180.0, 90.0]):
            with self.subTest(posicao=posicao):
                No(**dados_no(coordenadas={"type": "Point", "coordinates": posicao}))

    def test_geometria_point_fora_da_faixa_wgs84_rejeita(self):
        for posicao in ([180.0001, 0], [-180.0001, 0], [0, 90.0001], [0, -90.0001],
                        [-23.5, -146.6], [500.0, 7000.0]):
            with self.subTest(posicao=posicao):
                with self.assertRaisesRegex(ValueError, "coordenadas WGS84 inválidas"):
                    No(**dados_no(coordenadas={"type": "Point", "coordinates": posicao}))

    def test_geometria_point_com_menos_de_duas_posicoes_rejeita(self):
        for posicao in ([], [-46.6]):
            with self.subTest(posicao=posicao):
                with self.assertRaisesRegex(ValueError, "coordenadas WGS84 inválidas"):
                    No(**dados_no(coordenadas={"type": "Point", "coordinates": posicao}))

    def test_geometria_coordenada_nao_numerica_rejeita(self):
        for posicao in (["-46.6", "-23.5"], [True, -23.5], [None, -23.5]):
            with self.subTest(posicao=posicao):
                with self.assertRaises(TypeError):
                    No(**dados_no(coordenadas={"type": "Point", "coordinates": posicao}))

    def test_geometria_estrutura_ou_tipo_divergente_rejeita(self):
        casos = (
            ("tipo de outra geometria", LINHA),
            ("tipo em minúsculas", {"type": "point", "coordinates": [-46.6, -23.5]}),
            ("sem type", {"coordinates": [-46.6, -23.5]}),
            ("sem coordinates", {"type": "Point"}),
            ("não é objeto", [-46.6, -23.5]),
            ("None em campo obrigatório", None),
        )
        for rotulo, geometria in casos:
            with self.subTest(rotulo):
                with self.assertRaises((TypeError, ValueError)):
                    No(**dados_no(coordenadas=geometria))

    def test_geometria_linestring_valida_aceita(self):
        self.assertEqual(Trecho(**dados_trecho()).geometria, LINHA)

    def test_geometria_linestring_com_menos_de_dois_pontos_rejeita(self):
        for coordenadas in ([], [[-46.6, -23.5]]):
            with self.subTest(coordenadas=coordenadas):
                with self.assertRaisesRegex(ValueError, "LineString requer pelo menos dois pontos"):
                    Trecho(**dados_trecho(
                        geometria={"type": "LineString", "coordinates": coordenadas},
                    ))

    def test_geometria_linestring_com_ponto_fora_da_faixa_rejeita(self):
        with self.assertRaisesRegex(ValueError, "coordenadas WGS84 inválidas"):
            Trecho(**dados_trecho(geometria={
                "type": "LineString", "coordinates": [[-46.6, -23.5], [-46.6, -95.0]],
            }))

    def test_geometria_polygon_fechado_aceita(self):
        self.assertEqual(Setor(**dados_setor(geometria_contorno=POLIGONO)).geometria_contorno, POLIGONO)
        self.assertIsNone(Setor(**dados_setor()).geometria_contorno)

    def test_geometria_polygon_com_furo_fechado_aceita(self):
        furo = [[-46.605, -23.505], [-46.595, -23.505], [-46.595, -23.495], [-46.605, -23.505]]
        setor = Setor(**dados_setor(geometria_contorno={"type": "Polygon", "coordinates": [ANEL, furo]}))
        self.assertEqual(len(setor.geometria_contorno["coordinates"]), 2)

    def assertPoligonoRejeitado(self, aneis):
        """`Setor.geometria_contorno` é `Polygon | None`: a união mascara o motivo específico.

        O anel inválido não casa com `Polygon` nem com `None`, e a construção sai com TypeError
        "tipo incompatível" (o ValueError do motivo fica dentro da união). Cada caso difere do
        `POLIGONO` aceito só no ponto testado, o que isola o motivo da rejeição.
        """
        with self.assertRaisesRegex(TypeError, "geometria_contorno: tipo incompatível"):
            Setor(**dados_setor(geometria_contorno={"type": "Polygon", "coordinates": aneis}))

    def test_geometria_polygon_anel_aberto_rejeita(self):
        self.assertPoligonoRejeitado([ANEL[:-1]])

    def test_geometria_polygon_furo_aberto_rejeita(self):
        furo_aberto = [[-46.605, -23.505], [-46.595, -23.505], [-46.595, -23.495], [-46.600, -23.495]]
        self.assertPoligonoRejeitado([ANEL, furo_aberto])

    def test_geometria_polygon_anel_com_menos_de_quatro_posicoes_rejeita(self):
        self.assertPoligonoRejeitado([[[-46.61, -23.51], [-46.59, -23.51], [-46.61, -23.51]]])

    def test_geometria_polygon_sem_anel_rejeita(self):
        self.assertPoligonoRejeitado([])

    def test_geometria_polygon_com_posicao_fora_da_faixa_rejeita(self):
        fora = [[-46.61, -23.51], [190.0, -23.51], [-46.59, -23.49], [-46.61, -23.51]]
        self.assertPoligonoRejeitado([fora])

    def test_geometria_point_opcional_invalido_rejeita(self):
        """Mesmo efeito da união em `Inspecao.coordenadas_achado` (`Point | None`)."""
        with self.assertRaisesRegex(TypeError, "coordenadas_achado: tipo incompatível"):
            Inspecao(**dados_inspecao(coordenadas_achado={"type": "Point", "coordinates": [0, 95.0]}))

    def test_geometria_coordenadas_de_desenho_net3_aceitas_como_lon_lat_limitacao_conhecida(self):
        """Limitação conhecida, registrada e não corrigida aqui (`docs/plano/05-marcos.md` §5.3.2, T01-01).

        As coordenadas de desenho da Net3 (x de 8,0 a 44,86 e y de 0,0 a 31,06 em `Net3.inp`) caem
        dentro das faixas WGS84, e `_check_geometry` as aceita como lon/lat sem acusar nada. O
        tratamento (sistema declarado em `Setor.sistema_coordenadas`; checagem só estrutural e de
        finitude no modelo) é da TCV-02 (cap. 3 §3.3.1, DEC-029, C-06), que muda este teste.
        Posições copiadas de `[COORDINATES]` (nós 10 e 15); não são coordenadas geográficas.
        """
        desenho = {"type": "LineString", "coordinates": [[9.000, 27.850], [38.680, 23.760]]}
        trecho = Trecho(**dados_trecho(geometria=desenho))
        self.assertEqual(trecho.geometria, desenho)


class OrdemDatasInvariantesTests(unittest.TestCase):
    """Contrato 2.6, 2.9 e 2.13: fim ≥ início; `validade_ate` > `data_avaliacao`; timezone obrigatório."""

    def test_ordem_datas_evento_fim_posterior_igual_ou_ausente_aceita(self):
        for fim in (INSTANTE + timedelta(hours=2), INSTANTE, None):
            with self.subTest(fim=fim):
                self.assertEqual(EventoOperacional(**dados_evento(timestamp_fim=fim)).timestamp_fim, fim)

    def test_ordem_datas_evento_fim_anterior_ao_inicio_rejeita(self):
        with self.assertRaisesRegex(ValueError, "timestamp_fim anterior ao início"):
            EventoOperacional(**dados_evento(timestamp_fim=INSTANTE - timedelta(seconds=1)))

    def test_ordem_datas_intervencao_fim_posterior_igual_ou_ausente_aceita(self):
        for fim in (INSTANTE + timedelta(days=1), INSTANTE, None):
            with self.subTest(fim=fim):
                self.assertEqual(Intervencao(**dados_intervencao(data_fim=fim)).data_fim, fim)

    def test_ordem_datas_intervencao_fim_anterior_ao_inicio_rejeita(self):
        with self.assertRaisesRegex(ValueError, "data_fim anterior ao início"):
            Intervencao(**dados_intervencao(data_fim=INSTANTE - timedelta(seconds=1)))

    def test_ordem_datas_avaliacao_validade_posterior_aceita(self):
        validade = INSTANTE + timedelta(seconds=1)
        self.assertEqual(AvaliacaoPrioridade(**dados_avaliacao(validade_ate=validade)).validade_ate, validade)

    def test_ordem_datas_avaliacao_validade_igual_ou_anterior_rejeita(self):
        """A desigualdade é estrita: validade igual à data da avaliação também é rejeitada."""
        for validade in (INSTANTE, INSTANTE - timedelta(days=1)):
            with self.subTest(validade=validade):
                with self.assertRaisesRegex(ValueError, "validade_ate deve ser posterior"):
                    AvaliacaoPrioridade(**dados_avaliacao(validade_ate=validade))

    def test_ordem_datas_offsets_diferentes_comparados_pelo_instante(self):
        """A ordem é a dos instantes, não a do relógio local de cada offset."""
        mesmo_instante = INSTANTE.astimezone(SAO_PAULO)  # relógio 09:00-03:00, instante 12:00Z
        antes = datetime(2026, 10, 31, 13, 0, tzinfo=MAIS_TRES)  # relógio 13:00+03:00, instante 10:00Z
        self.assertEqual(EventoOperacional(**dados_evento(timestamp_fim=mesmo_instante)).timestamp_fim, INSTANTE)
        self.assertEqual(Intervencao(**dados_intervencao(data_fim=mesmo_instante)).data_fim, INSTANTE)
        with self.assertRaisesRegex(ValueError, "timestamp_fim anterior ao início"):
            EventoOperacional(**dados_evento(timestamp_fim=antes))
        with self.assertRaisesRegex(ValueError, "data_fim anterior ao início"):
            Intervencao(**dados_intervencao(data_fim=antes))
        with self.assertRaisesRegex(ValueError, "validade_ate deve ser posterior"):
            AvaliacaoPrioridade(**dados_avaliacao(validade_ate=mesmo_instante))

    def test_ordem_datas_timezone_com_offset_nao_utc_aceita(self):
        inicio = datetime(2026, 10, 31, 9, 0, tzinfo=SAO_PAULO)
        evento = EventoOperacional(**dados_evento(
            timestamp_inicio=inicio, timestamp_fim=inicio + timedelta(hours=1),
        ))
        self.assertEqual(evento.timestamp_inicio.utcoffset(), timedelta(hours=-3))

    def test_ordem_datas_datetime_obrigatorio_sem_timezone_rejeita(self):
        casos = (
            (No, dados_no, "atualizado_em"),
            (EventoOperacional, dados_evento, "timestamp_inicio"),
            (Intervencao, dados_intervencao, "data_inicio"),
            (AvaliacaoPrioridade, dados_avaliacao, "data_avaliacao"),
            (AvaliacaoPrioridade, dados_avaliacao, "validade_ate"),
            (Cenario, dados_cenario, "timestamp_referencia"),
            (RecomendacaoSensor, dados_recomendacao, "criado_em"),
        )
        for classe, fabrica, campo in casos:
            with self.subTest(classe=classe.__name__, campo=campo):
                with self.assertRaisesRegex(ValueError, f"{campo}: timezone obrigatório"):
                    classe(**fabrica(**{campo: INSTANTE_SEM_FUSO}))

    def test_ordem_datas_datetime_opcional_sem_timezone_rejeita(self):
        """Em `datetime | None`, o valor sem fuso não casa com nenhuma alternativa: sai TypeError."""
        casos = (
            (Sensor, dados_sensor, "ultima_comunicacao"),
            (EventoOperacional, dados_evento, "timestamp_fim"),
            (Intervencao, dados_intervencao, "data_fim"),
        )
        for classe, fabrica, campo in casos:
            with self.subTest(classe=classe.__name__, campo=campo):
                with self.assertRaisesRegex(TypeError, f"{campo}: tipo incompatível"):
                    classe(**fabrica(**{campo: INSTANTE_SEM_FUSO}))

    def test_ordem_datas_texto_iso_nao_convertido_rejeita(self):
        """Sem coerção: datas chegam como `datetime` com fuso, não como texto ISO 8601."""
        with self.assertRaises(TypeError):
            EventoOperacional(**dados_evento(timestamp_inicio="2026-10-31T12:00:00+00:00"))


class CenarioInvariantesTests(unittest.TestCase):
    """Contrato 2.10: referência sem base e sem alterações; derivado com `cenario_base_id`."""

    TIPOS_DERIVADOS = ("hipotese_vazamento", "hipotese_ruptura", "otimizacao", "manutencao", "outro")

    def test_cenario_referencia_sem_base_e_alteracoes_nulas_ou_vazias_aceita(self):
        for alteracoes in (None, []):
            with self.subTest(alteracoes=alteracoes):
                cenario = Cenario(**dados_cenario(alteracoes=alteracoes))
                self.assertIsNone(cenario.cenario_base_id)

    def test_cenario_referencia_com_base_rejeita(self):
        with self.assertRaisesRegex(ValueError, "referência não admite"):
            Cenario(**dados_cenario(cenario_base_id="teste-cenario-base"))

    def test_cenario_referencia_com_alteracoes_rejeita(self):
        with self.assertRaisesRegex(ValueError, "referência não admite"):
            Cenario(**dados_cenario(alteracoes=[alteracao_sintetica()]))

    def test_cenario_derivado_com_base_aceita(self):
        for tipo in self.TIPOS_DERIVADOS:
            for alteracoes in (None, [], [alteracao_sintetica()]):
                with self.subTest(tipo=tipo, alteracoes=alteracoes):
                    cenario = Cenario(**dados_cenario(
                        tipo=tipo, cenario_base_id="teste-cenario-base", alteracoes=alteracoes,
                    ))
                    self.assertEqual(cenario.cenario_base_id, "teste-cenario-base")

    def test_cenario_derivado_sem_base_rejeita(self):
        for tipo in self.TIPOS_DERIVADOS:
            with self.subTest(tipo=tipo):
                with self.assertRaisesRegex(ValueError, "cenário derivado exige cenário base"):
                    Cenario(**dados_cenario(tipo=tipo, alteracoes=[alteracao_sintetica()]))


class RecomendacaoSensorInvariantesTests(unittest.TestCase):
    """Contrato 2.12: ao menos um cenário avaliado; instalação com ao menos uma localização."""

    TIPOS = ("instalacao", "realocacao", "remocao", "substituicao")

    def test_recomendacao_sem_cenario_avaliado_rejeita(self):
        for tipo in self.TIPOS:
            with self.subTest(tipo=tipo):
                with self.assertRaisesRegex(ValueError, "ao menos um cenário"):
                    RecomendacaoSensor(**dados_recomendacao(tipo_recomendacao=tipo, cenarios_avaliados=[]))

    def test_recomendacao_instalacao_com_localizacao_no_trecho_ou_ambas_aceita(self):
        casos = (
            dict(localizacao_sugerida_no_id="teste-no", localizacao_sugerida_trecho_id=None),
            dict(localizacao_sugerida_no_id=None, localizacao_sugerida_trecho_id="teste-trecho"),
            dict(localizacao_sugerida_no_id="teste-no", localizacao_sugerida_trecho_id="teste-trecho"),
        )
        for localizacao in casos:
            with self.subTest(**localizacao):
                recomendacao = RecomendacaoSensor(**dados_recomendacao(**localizacao))
                self.assertEqual(recomendacao.tipo_recomendacao, "instalacao")

    def test_recomendacao_instalacao_sem_localizacao_rejeita(self):
        with self.assertRaisesRegex(ValueError, "instalação exige ao menos uma localização"):
            RecomendacaoSensor(**dados_recomendacao(
                localizacao_sugerida_no_id=None, localizacao_sugerida_trecho_id=None,
            ))

    def test_recomendacao_outros_tipos_sem_localizacao_aceita(self):
        """A exigência de localização vale só para `instalacao`."""
        for tipo in ("realocacao", "remocao", "substituicao"):
            with self.subTest(tipo=tipo):
                recomendacao = RecomendacaoSensor(**dados_recomendacao(
                    tipo_recomendacao=tipo, localizacao_sugerida_no_id=None,
                ))
                self.assertIsNone(recomendacao.localizacao_sugerida_no_id)


class FaixasZeroUmInvariantesTests(unittest.TestCase):
    """Faixas [0, 1] do modelo atual, fechadas nos dois extremos; NaN e ±inf ficam fora."""

    def campos(self):
        return (
            ("Hipotese.confianca", lambda valor: Hipotese(
                id="teste-hipotese", tipo="outro", descricao="Hipótese sintética", confianca=valor)),
            ("TrechoCandidato.score", lambda valor: TrechoCandidato(
                trecho_id="teste-trecho", score=valor, justificativa="Candidato sintético")),
            ("RecomendacaoSensor.ganho_observabilidade", lambda valor: RecomendacaoSensor(
                **dados_recomendacao(ganho_observabilidade=valor))),
            ("AvaliacaoPrioridade.score_prioridade", lambda valor: AvaliacaoPrioridade(
                **dados_avaliacao(score_prioridade=valor))),
            ("AvaliacaoPrioridade.propensao_falha_12m", lambda valor: AvaliacaoPrioridade(
                **dados_avaliacao(propensao_falha_12m=valor))),
        )

    def test_faixas_valores_entre_zero_e_um_inclusive_aceita(self):
        for rotulo, construir in self.campos():
            campo = rotulo.split(".")[1]
            for valor in VALORES_DENTRO_DA_FAIXA:
                with self.subTest(campo=rotulo, valor=valor):
                    self.assertEqual(getattr(construir(valor), campo), valor)

    def test_faixas_valores_fora_de_zero_um_ou_nao_finitos_rejeita(self):
        for rotulo, construir in self.campos():
            campo = rotulo.split(".")[1]
            for valor in VALORES_FORA_DA_FAIXA:
                with self.subTest(campo=rotulo, valor=valor):
                    with self.assertRaisesRegex(ValueError, f"{campo} deve estar em \\[0, 1\\]"):
                        construir(valor)

    def test_faixas_valor_nao_numerico_rejeita_sem_coercao(self):
        for rotulo, construir in self.campos():
            for valor in ("0.5", True, [0.5]):
                with self.subTest(campo=rotulo, valor=valor):
                    with self.assertRaises(TypeError):
                        construir(valor)

    def test_faixas_ganho_observabilidade_ausente_aceita(self):
        """`ganho_observabilidade` é opcional (Nulável ✅ no contrato 2.12); os demais são obrigatórios."""
        self.assertIsNone(RecomendacaoSensor(**dados_recomendacao()).ganho_observabilidade)
        for rotulo, construir in self.campos():
            if rotulo.endswith("ganho_observabilidade"):
                continue
            with self.subTest(campo=rotulo):
                with self.assertRaises(TypeError):
                    construir(None)


if __name__ == "__main__":
    unittest.main()
