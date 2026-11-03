"""DF-01 (DEC-054; cap. 2 §2.5.5; cap. 3 §3.6, §3.7 e §3.8.6; cap. 4 §4.6.2): os serviços da base no perfil `demo`
— implementações de `NetworkQueryService`, `AlertService`, `HydraulicDataService` e `SimulatedTelemetryService`
sobre os dados em memória (`src/demo/dados.py`) e o relógio de demonstração (`src/demo/relogio.py`).

Adaptador das interfaces (cap. 2 §2.3.1, camada `demo`): não há regra aqui que a implementação real não vá ter; as
regras de atualidade, comunicação, severidade, banner, validade física e qualidade cadastral são as funções puras dos
módulos das interfaces (`src/services/alert_service.py`, `simulated_telemetry.py`, `network_query.py`), com os
limiares de `config/regras-v1.toml`. O que é próprio da demo é a **fonte** dos dados: a `reference-v1` em memória
(hidráulica real Net3/WNTR, classe `simulado`) e o catálogo sintético (classe `sintetico`).

Invariantes verificadas pelos testes (`tests/test_demo_*.py`):
- **nada além do cursor** (RNF-014): toda consulta parte de `RelogioDemonstracao.cursor_de`; índice futuro →
  `AmostraNaoLiberada`; instante futuro → `ValueError`; série e leituras terminam no cursor;
- **sem "agora", sem dado datado**: antes da primeira amostra, leituras, alertas e KPIs não existem (lista vazia ou
  None), nunca zero (CA-042; cap. 3 §3.7.2);
- **rótulos**: cada bloco com a sua `Proveniencia` e `fonte` (cap. 3 §3.6.4).
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.config import Regras
from src.demo.catalogo import LeituraBordaCatalogo, SensorCatalogo, instante_borda
from src.demo.dados import NOME_SETOR, SETOR_ID, DadosDemo
from src.demo.relogio import RelogioDemonstracao
from src.domain.replay import EstadoReproducao
from src.services.alert_service import (
    REGRA_OCORRENCIA_ABERTA, REGRA_REPRODUCAO_FALHOU, REGRA_SENSOR_INTERMITENTE, STATUS_OCORRENCIA_ABERTA, Alerta,
    avaliar_atualidade, avaliar_comunicacao, contar_situacoes, escolher_banner, id_alerta, ordenar_alertas,
    severidade_do_tipo,
)
from src.services.hydraulic_data import (
    GRANDEZAS, GRANDEZAS_LIGACAO, GRANDEZAS_NO, AmostraNaoLiberada, DadosHidraulicos, DadosHidraulicosNo, PontoSerie,
    SerieElemento, ValorComOrigem,
)
from src.services.network_query import (
    Atributo, BlocoAtributos, ElementoInexistente, InstantaneoMapa, KpisSetor, NodeDetail, OccurrenceDetail,
    PipeDetail, SectorDetail, SectorSummary, SensorDetail, TopologiaRede, ValorElemento, CAMADAS,
    qualidade_cadastro_no, qualidade_cadastro_trecho,
)
from src.services.proveniencia import Proveniencia, classe_mais_restritiva
from src.services.simulated_telemetry import GRANDEZAS_SENSOR, LeituraTelemetria, validar_valor_simulado


CASAS_LEITURA = 3
"""Casas decimais das leituras emitidas (cap. 3 §3.8.1: mca e L/s com 3 casas)."""


def _exigir_texto(valor: object, nome: str) -> None:
    if not isinstance(valor, str) or not valor.strip():
        raise ElementoInexistente(f"{nome} deve ser texto não vazio")


def _ligacao(dados: DadosDemo, trecho_id: str):
    _exigir_texto(trecho_id, "trecho_id")
    elemento = dados.elementos.get(trecho_id)
    if elemento is None or elemento.familia != "ligacao":
        raise ElementoInexistente(f"ligação desconhecida: {trecho_id}")
    return elemento


def _no(dados: DadosDemo, no_id: str):
    _exigir_texto(no_id, "no_id")
    elemento = dados.elementos.get(no_id)
    if elemento is None or elemento.familia != "no":
        raise ElementoInexistente(f"nó desconhecido: {no_id}")
    return elemento


@dataclass(frozen=True, kw_only=True)
class _Agora:
    """O "agora" de uma consulta: a reprodução, o cursor e o instante simulado da amostra do cursor."""

    reproducao: EstadoReproducao | None
    cursor: int
    instante: datetime | None


class _BaseDemo:
    def __init__(self, dados: DadosDemo, relogio: RelogioDemonstracao, regras: Regras) -> None:
        self._dados = dados
        self._relogio = relogio
        self._regras = regras

    def _agora(self) -> _Agora:
        reproducao = self._relogio.estado_ativo()
        if reproducao is None or reproducao.cursor < 0:
            return _Agora(reproducao=reproducao, cursor=-1, instante=None)
        return _Agora(reproducao=reproducao, cursor=reproducao.cursor,
                      instante=reproducao.instante_simulado_cursor)

    def _instante(self, indice: int) -> datetime:
        return self._dados.preparacao.amostras[indice].simulated_at

    def _indice_ate(self, instante: datetime, cursor: int) -> int:
        """Maior índice ≤ `cursor` com instante simulado ≤ `instante` (−1 se nenhum)."""
        indice = cursor
        while indice >= 0 and self._instante(indice) > instante:
            indice -= 1
        return indice


# --------------------------------------------------------------------------------------------------
# Telemetria simulada


class TelemetriaDemo(_BaseDemo):
    """`SimulatedTelemetryService` da demo: leituras dos 6 sensores do catálogo a partir da `reference-v1`."""

    def _sensor(self, sensor_id: str) -> SensorCatalogo:
        _exigir_texto(sensor_id, "sensor_id")
        sensor = self._dados.sensores.get(sensor_id)
        if sensor is None:
            raise ElementoInexistente(f"sensor desconhecido: {sensor_id}")
        return sensor

    def _valor(self, sensor: SensorCatalogo, indice: int) -> float:
        if sensor.localizacao_no_id is not None:
            bruto = self._dados.nos_por_amostra[indice][sensor.localizacao_no_id].pressao_mca   # tanque: nível (m)
        else:
            bruto = self._dados.ligacoes_por_amostra[indice][sensor.localizacao_trecho_id].vazao_ls
            if sensor.sentido_positivo == "jusante_para_montante":
                bruto = -bruto
        return round(bruto, CASAS_LEITURA) + 0.0                      # + 0.0: sem "-0.0"

    def _validade(self, sensor: SensorCatalogo, valor: float) -> tuple[str, str | None]:
        no = self._dados.nos_inp.get(sensor.localizacao_no_id) if sensor.localizacao_no_id else None
        return validar_valor_simulado(sensor.tipo, valor, self._regras,
                                      nivel_min_m=getattr(no, "nivel_min_m", None),
                                      nivel_max_m=getattr(no, "nivel_max_m", None))

    def leitura(self, sensor: SensorCatalogo, indice: int, avaliada_em: datetime) -> LeituraTelemetria:
        """Leitura da réplica na amostra `indice` (≤ cursor), com a atualidade avaliada em `avaliada_em`."""
        instante = self._instante(indice)
        unidade = GRANDEZAS_SENSOR[sensor.tipo][1]
        comum = dict(id=f"L-{sensor.id}-{indice:03d}", sensor_id=sensor.id, timestamp=instante, unidade=unidade,
                     origem="simulada",
                     atualidade=avaliar_atualidade(instante, avaliada_em, self._regras),
                     atualidade_regra=self._regras["atualidade"]["regra_atualidade"],
                     atualidade_avaliada_em=avaliada_em, indice_amostra=indice,
                     preparacao_id=self._dados.preparacao.id, fonte="replay_net3",
                     proveniencia=self._dados.proveniencia_hidraulica)
        if sensor.em_lacuna(indice):
            return LeituraTelemetria(valor=None, disponibilidade="indisponivel", validade="nao_verificada",
                                     qualidade_notas=None, **comum)
        valor = self._valor(sensor, indice)
        validade, nota = self._validade(sensor, valor)
        return LeituraTelemetria(valor=valor, disponibilidade="disponivel", validade=validade, qualidade_notas=nota,
                                 **comum)

    def _borda(self, sensor: SensorCatalogo, borda: LeituraBordaCatalogo, avaliada_em: datetime) -> LeituraTelemetria:
        instante = instante_borda(borda)
        valor = self._valor(sensor, borda.indice_origem)
        return LeituraTelemetria(
            id=borda.id, sensor_id=sensor.id, timestamp=instante, valor=valor,
            unidade=GRANDEZAS_SENSOR[sensor.tipo][1], origem="estimada", disponibilidade="disponivel",
            validade="valida", atualidade=avaliar_atualidade(instante, avaliada_em, self._regras),
            atualidade_regra=self._regras["atualidade"]["regra_atualidade"], atualidade_avaliada_em=avaliada_em,
            indice_amostra=None, preparacao_id=None, qualidade_notas=borda.nota, fonte="mock_scada",
            proveniencia=self._dados.proveniencia_sintetica)

    def bordas(self, sensor: SensorCatalogo, avaliada_em: datetime) -> list[LeituraTelemetria]:
        return [self._borda(sensor, borda, avaliada_em) for borda in self._dados.catalogo.leituras_borda
                if borda.sensor_id == sensor.id and instante_borda(borda) <= avaliada_em]

    def readings(self, sensor_id: str, *, ate_indice: int | None = None) -> list[LeituraTelemetria]:
        sensor = self._sensor(sensor_id)
        if ate_indice is not None and (type(ate_indice) is not int or ate_indice < 0):
            raise ValueError("ate_indice deve ser None ou inteiro não negativo")
        agora = self._agora()
        if agora.instante is None:
            return []                                            # sem "agora": nenhuma leitura (cap. 3 §3.7.2)
        limite = agora.cursor if ate_indice is None else min(ate_indice, agora.cursor)
        replica = [self.leitura(sensor, indice, agora.instante) for indice in range(limite + 1)]
        return sorted(self.bordas(sensor, agora.instante), key=lambda leitura: leitura.timestamp) + replica

    def ultimas(self, sensor: SensorCatalogo, cursor: int,
                avaliada_em: datetime) -> tuple[LeituraTelemetria | None, LeituraTelemetria | None]:
        """(última leitura, última leitura disponível) até `cursor`, avaliadas em `avaliada_em`."""
        ultima = self.leitura(sensor, cursor, avaliada_em) if cursor >= 0 else None
        indice = cursor
        while indice >= 0 and sensor.em_lacuna(indice):
            indice -= 1
        if indice >= 0:
            return ultima, self.leitura(sensor, indice, avaliada_em)
        bordas = self.bordas(sensor, avaliada_em)
        disponivel = max(bordas, key=lambda leitura: leitura.timestamp) if bordas else None
        return ultima or disponivel, disponivel


# --------------------------------------------------------------------------------------------------
# Sensores e alertas


class _AvaliadorSensores(_BaseDemo):
    def __init__(self, dados: DadosDemo, relogio: RelogioDemonstracao, regras: Regras,
                 telemetria: TelemetriaDemo) -> None:
        super().__init__(dados, relogio, regras)
        self._telemetria = telemetria

    def _ponto(self, sensor: SensorCatalogo) -> tuple[float, float]:
        if sensor.localizacao_no_id is not None:
            return self._dados.elementos[sensor.localizacao_no_id].pontos[0]
        (x1, y1), *_, (x2, y2) = self._dados.elementos[sensor.localizacao_trecho_id].pontos
        return ((x1 + x2) / 2, (y1 + y2) / 2)

    def detalhe(self, sensor: SensorCatalogo, cursor: int, instante: datetime | None) -> SensorDetail:
        """Status do sensor avaliado em `instante` (amostra `cursor`); sem instante, status None."""
        ultima = disponivel = None
        status = None
        if instante is not None:
            ultima, disponivel = self._telemetria.ultimas(sensor, cursor, instante)
            status = avaliar_comunicacao(None if disponivel is None else disponivel.timestamp, instante,
                                         sensor.status_cadastral, self._regras)
        grandeza, unidade = GRANDEZAS_SENSOR[sensor.tipo]
        return SensorDetail(
            id=sensor.id, tipo=sensor.tipo, grandeza_observada=grandeza, unidade=unidade,
            localizacao_no_id=sensor.localizacao_no_id, localizacao_trecho_id=sensor.localizacao_trecho_id,
            ponto=self._ponto(sensor), sentido_positivo=sensor.sentido_positivo, periodicidade_s=sensor.periodicidade_s,
            tag_scada=sensor.tag_scada, status_cadastral=sensor.status_cadastral, status_comunicacao=status,
            status_avaliado_em=instante, ultima_comunicacao=None if disponivel is None else disponivel.timestamp,
            ultima_leitura=ultima, ultima_leitura_disponivel=disponivel,
            regra_comunicacao=self._regras["atualidade"]["regra_comunicacao"],
            regra_atualidade=self._regras["atualidade"]["regra_atualidade"], versao_regras=self._regras.versao,
            fonte="mock_scada", proveniencia=self._dados.proveniencia_sintetica)

    def todos(self, cursor: int, instante: datetime | None) -> tuple[SensorDetail, ...]:
        return tuple(self.detalhe(sensor, cursor, instante) for sensor in self._dados.catalogo.sensores)


class AlertasDemo(_BaseDemo):
    """`AlertService` da demo (F02): alertas de sensor, de leitura, de ocorrência e de reprodução no instante
    simulado, com as regras puras de `src/services/alert_service.py`."""

    def __init__(self, dados: DadosDemo, relogio: RelogioDemonstracao, regras: Regras,
                 sensores: _AvaliadorSensores) -> None:
        super().__init__(dados, relogio, regras)
        self._sensores = sensores

    def _proveniencia(self, *entradas: Proveniencia) -> Proveniencia:
        classe = classe_mais_restritiva(*(entrada.classe for entrada in entradas))
        conjunto = next(entrada.conjunto_id for entrada in entradas if entrada.classe == classe)
        return Proveniencia(classe=classe, conjunto_id=conjunto, gerado_por=self._dados.catalogo.gerado_por)

    def _alerta(self, tipo: str, elemento_tipo: str, elemento_id: str, *, localizacao_id: str | None,
                desde: datetime, avaliado_em: datetime, regra_id: str, proveniencia: Proveniencia,
                severidade_item: str | None = None, valor: float | None = None, unidade: str | None = None,
                estado_item: str | None = None) -> Alerta:
        """Alerta com **dados** (tipo, elemento, local, valor, status); o texto é composto pela UI (DEC-051)."""
        return Alerta(id=id_alerta(tipo, elemento_id), tipo=tipo,
                      severidade=severidade_do_tipo(tipo, self._regras, severidade_item=severidade_item),
                      setor_id=SETOR_ID, elemento_tipo=elemento_tipo, elemento_id=elemento_id,
                      localizacao_id=localizacao_id, desde=desde, avaliado_em=avaliado_em,
                      regra_id=regra_id, versao_regras=self._regras.versao, proveniencia=proveniencia,
                      valor=valor, unidade=unidade, estado_item=estado_item)

    def _alertas_sensor(self, sensor: SensorDetail, instante: datetime) -> list[Alerta]:
        local = sensor.localizacao_no_id or sensor.localizacao_trecho_id
        atualidade = self._regras["atualidade"]
        alertas = []
        if sensor.status_comunicacao == "sem_comunicacao":
            desde = sensor.ultima_comunicacao or instante
            entradas = [sensor.proveniencia] + ([sensor.ultima_leitura_disponivel.proveniencia]
                                                if sensor.ultima_leitura_disponivel else [])
            alertas.append(self._alerta(
                "sensor_sem_comunicacao", "sensor", sensor.id, localizacao_id=local, desde=desde, avaliado_em=instante,
                regra_id=atualidade["regra_comunicacao"], proveniencia=self._proveniencia(*entradas)))
            return alertas                                      # sem comunicação: a desatualização já está implícita
        if sensor.status_comunicacao == "intermitente":
            alertas.append(self._alerta(
                "sensor_intermitente", "sensor", sensor.id, localizacao_id=local, desde=instante,
                avaliado_em=instante, regra_id=REGRA_SENSOR_INTERMITENTE,
                proveniencia=self._proveniencia(sensor.proveniencia)))
        disponivel = sensor.ultima_leitura_disponivel
        if disponivel is not None and disponivel.atualidade == "desatualizada":
            alertas.append(self._alerta(
                "leitura_desatualizada", "sensor", sensor.id, localizacao_id=local, desde=disponivel.timestamp,
                avaliado_em=instante, regra_id=atualidade["regra_atualidade"],
                proveniencia=self._proveniencia(sensor.proveniencia, disponivel.proveniencia)))
        ultima = sensor.ultima_leitura
        if ultima is not None and ultima.validade in ("suspeita", "invalida"):
            tipo = "leitura_suspeita" if ultima.validade == "suspeita" else "leitura_invalida"
            alertas.append(self._alerta(
                tipo, "sensor", sensor.id, localizacao_id=local, desde=ultima.timestamp, avaliado_em=instante,
                valor=ultima.valor, unidade=ultima.unidade, regra_id=self._regras["validacao_fisica"]["regra_id"],
                proveniencia=self._proveniencia(sensor.proveniencia, ultima.proveniencia)))
        return alertas

    def ocorrencias_abertas(self, instante: datetime) -> list:
        return [ocorrencia for ocorrencia in self._dados.catalogo.ocorrencias
                if ocorrencia.timestamp_deteccao <= instante and ocorrencia.status in STATUS_OCORRENCIA_ABERTA]

    def avaliar(self, cursor: int, instante: datetime,
                reproducao: EstadoReproducao | None) -> tuple[list[Alerta], tuple[SensorDetail, ...]]:
        """Alertas e sensores em (`cursor`, `instante`), já ordenados (uso interno da consulta de rede)."""
        sensores = self._sensores.todos(cursor, instante)
        alertas = [alerta for sensor in sensores for alerta in self._alertas_sensor(sensor, instante)]
        for ocorrencia in self.ocorrencias_abertas(instante):
            alertas.append(self._alerta(
                "ocorrencia_aberta", "ocorrencia", ocorrencia.id, localizacao_id=None,
                desde=ocorrencia.timestamp_deteccao, avaliado_em=instante, severidade_item=ocorrencia.severidade,
                estado_item=ocorrencia.status, regra_id=REGRA_OCORRENCIA_ABERTA,
                proveniencia=self._proveniencia(self._dados.proveniencia_sintetica)))
        if reproducao is not None and reproducao.state == "falhou":
            alertas.append(self._alerta(
                "reproducao_falhou", "reproducao", reproducao.replay_id, localizacao_id=None, desde=instante,
                avaliado_em=instante, regra_id=REGRA_REPRODUCAO_FALHOU,
                proveniencia=self._proveniencia(self._dados.proveniencia_hidraulica)))
        return ordenar_alertas(alertas), sensores

    def derive(self, setor_id: str, instante_referencia: datetime) -> list[Alerta]:
        if setor_id != SETOR_ID:
            raise ElementoInexistente(f"setor desconhecido: {setor_id!r} (contexto único net3, DEC-028)")
        if not isinstance(instante_referencia, datetime) or instante_referencia.utcoffset() is None:
            raise ValueError("instante_referencia deve ser datetime com timezone")
        agora = self._agora()
        if agora.instante is None:
            return []                                            # sem "agora" simulado (cap. 3 §3.7.2)
        if instante_referencia > agora.instante:
            raise ValueError("instante_referencia além do cursor da reprodução (RNF-014)")
        indice = self._indice_ate(instante_referencia, agora.cursor)
        if indice < 0:
            return []
        return self.avaliar(indice, instante_referencia, agora.reproducao)[0]


# --------------------------------------------------------------------------------------------------
# Dados hidráulicos


class DadosHidraulicosDemo(_BaseDemo):
    """`HydraulicDataService` da demo: valores da `reference-v1` só em amostras liberadas."""

    def _liberado(self, replay_id: str, indice: int) -> int:
        """Confere que `indice` está liberado (≤ cursor) e devolve o cursor da reprodução."""
        if type(indice) is not int:
            raise AmostraNaoLiberada("indice deve ser inteiro")
        cursor = self._relogio.cursor_de(replay_id)              # reprodução inexistente → ReproducaoInexistente
        if not 0 <= indice <= cursor:
            raise AmostraNaoLiberada(f"amostra {indice} não liberada (cursor {cursor}; RNF-014)")
        return cursor

    def _atualidade(self, indice: int, cursor: int) -> str:
        """DF-03: atualidade da amostra `indice` no "agora" simulado (instante da amostra `cursor`; DEC-036)."""
        return avaliar_atualidade(self._instante(indice), self._instante(cursor), self._regras)

    def pressao_no(self, no_id: str, indice: int) -> ValorComOrigem | None:
        """Pressão da junção na amostra `indice` (já conferida como liberada); None em tanque e reservatório."""
        if self._dados.elementos[no_id].tipo != "junção":
            return None
        valor = round(self._dados.nos_por_amostra[indice][no_id].pressao_mca, CASAS_LEITURA) + 0.0
        validade, nota = validar_valor_simulado("pressao", valor, self._regras)
        return ValorComOrigem(valor=valor, unidade="mca", validade=validade, nota=nota)

    def for_pipe(self, trecho_id: str, replay_id: str, indice: int) -> DadosHidraulicos:
        elemento = _ligacao(self._dados, trecho_id)
        cursor = self._liberado(replay_id, indice)
        linha = self._dados.ligacoes_por_amostra[indice][trecho_id]
        velocidade = None if linha.velocidade_ms is None else ValorComOrigem(
            valor=round(linha.velocidade_ms, CASAS_LEITURA) + 0.0, unidade="m/s")
        return DadosHidraulicos(
            trecho_id=trecho_id, replay_id=replay_id, indice_amostra=indice, instante_simulado=self._instante(indice),
            no_montante_id=elemento.no_montante_id, no_jusante_id=elemento.no_jusante_id,
            pressao_montante=self.pressao_no(elemento.no_montante_id, indice),
            pressao_jusante=self.pressao_no(elemento.no_jusante_id, indice),
            vazao=ValorComOrigem(valor=round(linha.vazao_ls, CASAS_LEITURA) + 0.0, unidade="L/s"),
            velocidade=velocidade, atualidade=self._atualidade(indice, cursor), fonte="replay_net3",
            proveniencia=self._dados.proveniencia_hidraulica)

    def for_node(self, no_id: str, replay_id: str, indice: int) -> DadosHidraulicosNo:
        elemento = _no(self._dados, no_id)
        cursor = self._liberado(replay_id, indice)
        linha = self._dados.nos_por_amostra[indice][no_id]
        nivel = None
        if elemento.tipo == "tanque":
            no = self._dados.nos_inp[no_id]
            valor = round(linha.pressao_mca, CASAS_LEITURA) + 0.0
            validade, nota = validar_valor_simulado("nivel", valor, self._regras, nivel_min_m=no.nivel_min_m,
                                                    nivel_max_m=no.nivel_max_m)
            nivel = ValorComOrigem(valor=valor, unidade="m", validade=validade, nota=nota)
        return DadosHidraulicosNo(
            no_id=no_id, replay_id=replay_id, indice_amostra=indice, instante_simulado=self._instante(indice),
            pressao=self.pressao_no(no_id, indice), nivel=nivel,
            carga=ValorComOrigem(valor=round(linha.carga_hidraulica_m, CASAS_LEITURA) + 0.0, unidade="m"),
            demanda=ValorComOrigem(valor=round(linha.demanda_ls, CASAS_LEITURA) + 0.0, unidade="L/s"),
            atualidade=self._atualidade(indice, cursor), fonte="replay_net3",
            proveniencia=self._dados.proveniencia_hidraulica)

    def series(self, elemento_id: str, replay_id: str, grandeza: str, *,
               ate_indice: int | None = None) -> SerieElemento:
        if grandeza not in GRANDEZAS:
            raise ValueError(f"grandeza desconhecida: {grandeza!r}")
        if ate_indice is not None and (type(ate_indice) is not int or ate_indice < 0):
            raise ValueError("ate_indice deve ser None ou inteiro não negativo")
        _exigir_texto(elemento_id, "elemento_id")
        elemento = self._dados.elementos.get(elemento_id)
        if elemento is None:
            raise ElementoInexistente(f"elemento desconhecido: {elemento_id}")
        de_no = elemento.familia == "no"
        if (de_no and grandeza not in GRANDEZAS_NO) or (not de_no and grandeza not in GRANDEZAS_LIGACAO):
            raise ValueError(f"{grandeza} não é grandeza de {'nó' if de_no else 'ligação'} (cap. 2 §2.5.5)")
        if de_no and ((grandeza == "pressao" and elemento.tipo != "junção")
                      or (grandeza == "nivel" and elemento.tipo != "tanque")):
            raise ValueError(f"{grandeza} não se aplica a {elemento.tipo} {elemento_id}")
        cursor = self._relogio.cursor_de(replay_id)
        if cursor < 0:
            raise AmostraNaoLiberada("nenhuma amostra liberada ainda (RNF-014)")
        limite = cursor if ate_indice is None else min(ate_indice, cursor)
        pontos = []
        for indice in range(limite + 1):
            valor, validade, nota = self._valor_serie(elemento_id, de_no, grandeza, indice)
            pontos.append(PontoSerie(indice_amostra=indice, instante_simulado=self._instante(indice), valor=valor,
                                     validade=validade, nota=nota))
        return SerieElemento(elemento_id=elemento_id, grandeza=grandeza, unidade=GRANDEZAS[grandeza],
                             replay_id=replay_id, ate_indice=limite, pontos=tuple(pontos), fonte="replay_net3",
                             proveniencia=self._dados.proveniencia_hidraulica)

    def _valor_serie(self, elemento_id: str, de_no: bool, grandeza: str,
                     indice: int) -> tuple[float | None, str | None, str | None]:
        if de_no:
            linha = self._dados.nos_por_amostra[indice][elemento_id]
            bruto = {"pressao": linha.pressao_mca, "nivel": linha.pressao_mca, "carga": linha.carga_hidraulica_m,
                     "demanda": linha.demanda_ls}[grandeza]
        else:
            linha = self._dados.ligacoes_por_amostra[indice][elemento_id]
            bruto = linha.vazao_ls if grandeza == "vazao" else linha.velocidade_ms
        if bruto is None:
            return None, None, None                              # velocidade de bomba: não se aplica (nunca 0)
        valor = round(bruto, CASAS_LEITURA) + 0.0
        if grandeza in ("pressao", "nivel"):
            no = self._dados.nos_inp[elemento_id]
            validade, nota = validar_valor_simulado(grandeza, valor, self._regras, nivel_min_m=no.nivel_min_m,
                                                    nivel_max_m=no.nivel_max_m)
            return valor, validade, nota
        return valor, "valida", None


# --------------------------------------------------------------------------------------------------
# Consulta de rede


class ConsultaRedeDemo(_BaseDemo):
    """`NetworkQueryService` da demo (F02/F03): topologia, resumo do setor (3 KPIs e banner), detalhes e mapa."""

    def __init__(self, dados: DadosDemo, relogio: RelogioDemonstracao, regras: Regras, *,
                 alertas: AlertasDemo, hidraulica: DadosHidraulicosDemo, sensores: _AvaliadorSensores) -> None:
        super().__init__(dados, relogio, regras)
        self._alertas = alertas
        self._hidraulica = hidraulica
        self._sensores = sensores

    def _setor(self, sector_id: str) -> None:
        if sector_id != SETOR_ID:
            raise ElementoInexistente(f"setor desconhecido: {sector_id!r} (contexto único net3, DEC-028)")

    def get_sectors(self) -> list[SectorSummary]:
        topologia = self._dados.topologia
        return [SectorSummary(setor_id=SETOR_ID, nome=NOME_SETOR, sistema_coordenadas=topologia.sistema_coordenadas,
                              versao_topologia=topologia.versao_topologia, n_nos=len(topologia.nos),
                              n_ligacoes=len(topologia.ligacoes), proveniencia=topologia.proveniencia)]

    def get_topology(self) -> TopologiaRede:
        return self._dados.topologia

    def get_replay_status(self) -> EstadoReproducao | None:
        return self._relogio.estado_ativo()

    def get_sector_detail(self, sector_id: str) -> SectorDetail:
        self._setor(sector_id)
        agora = self._agora()
        if agora.instante is None:
            return SectorDetail(setor_id=SETOR_ID, nome=NOME_SETOR, reproducao=agora.reproducao,
                                instante_referencia=None, kpis=None, banner=None, situacoes_banner=0,
                                sensores=self._sensores.todos(-1, None), versao_regras=self._regras.versao)
        alertas, sensores = self._alertas.avaliar(agora.cursor, agora.instante, agora.reproducao)
        ocorrencias = self._alertas.ocorrencias_abertas(agora.instante)
        kpis = KpisSetor(sensores=len(sensores),
                         sensores_sem_comunicacao=sum(s.status_comunicacao == "sem_comunicacao" for s in sensores),
                         alertas_ativos=len(alertas), ocorrencias_abertas=len(ocorrencias))
        return SectorDetail(setor_id=SETOR_ID, nome=NOME_SETOR, reproducao=agora.reproducao,
                            instante_referencia=agora.instante, kpis=kpis,
                            banner=escolher_banner(alertas, self._regras),
                            situacoes_banner=contar_situacoes(alertas, self._regras), sensores=sensores,
                            versao_regras=self._regras.versao)

    def _bloco_modelo(self, atributos: list[Atributo]) -> BlocoAtributos:
        return BlocoAtributos(bloco="modelo_net3", atributos=tuple(atributos), fonte="net3_inp",
                              proveniencia=self._dados.proveniencia_modelo)

    def get_pipe_detail(self, pipe_id: str) -> PipeDetail:
        elemento = _ligacao(self._dados, pipe_id)
        inp = self._dados.ligacoes_inp[pipe_id]
        cadastro = qualidade = None
        if elemento.tipo == "tubulacao":
            modelo = self._bloco_modelo([
                Atributo(nome="diametro_mm", valor=round(inp.diametro_mm, 1), unidade="mm", origem="modelo"),
                Atributo(nome="extensao_m", valor=round(inp.extensao_m, 2), unidade="m", origem="modelo"),
                Atributo(nome="rugosidade", valor=inp.rugosidade, unidade=None, origem="modelo"),
                Atributo(nome="estado_inicial", valor=inp.estado_inicial, unidade=None, origem="modelo"),
            ])
            item = self._dados.cadastro_trechos[pipe_id]
            atributos = [
                Atributo(nome="material", valor=item.material, unidade=None, origem=item.material_origem,
                         hipotese=item.material_hipotese),
                Atributo(nome="ano_instalacao", valor=item.ano_instalacao, unidade=None,
                         origem=item.ano_instalacao_origem),
                Atributo(nome="profundidade_m", valor=item.profundidade_m, unidade="m", origem=item.profundidade_origem),
            ]
            if item.diametro_cadastral_mm is not None:
                atributos.append(Atributo(nome="diametro_cadastral_mm", valor=item.diametro_cadastral_mm, unidade="mm",
                                          origem="cadastro"))
            cadastro = BlocoAtributos(bloco="cadastro_complementar", atributos=tuple(atributos), fonte="mock_gis",
                                      proveniencia=self._dados.proveniencia_sintetica)
            qualidade = qualidade_cadastro_trecho((item.material_origem, "modelo", "modelo",
                                                   item.ano_instalacao_origem, item.profundidade_origem))
        else:
            modelo = self._bloco_modelo([
                Atributo(nome="estado_inicial", valor=inp.estado_inicial, unidade=None, origem="modelo")])
        agora = self._agora()
        hidraulica = None
        if agora.instante is not None:
            hidraulica = self._hidraulica.for_pipe(pipe_id, agora.reproducao.replay_id, agora.cursor)
        sensores = tuple(sensor.id for sensor in self._dados.catalogo.sensores if sensor.localizacao_trecho_id == pipe_id)
        ocorrencias = tuple(ocorrencia.id for ocorrencia in self._dados.catalogo.ocorrencias
                            if pipe_id in ocorrencia.trechos_candidatos and agora.instante is not None
                            and ocorrencia.timestamp_deteccao <= agora.instante)
        return PipeDetail(id=pipe_id, id_nativo=elemento.id_nativo, tipo=elemento.tipo,
                          no_montante_id=elemento.no_montante_id, no_jusante_id=elemento.no_jusante_id, modelo=modelo,
                          cadastro=cadastro, qualidade_cadastro=qualidade, hidraulica=hidraulica,
                          sensores_ids=sensores, ocorrencias_ids=ocorrencias)

    def get_node_detail(self, node_id: str) -> NodeDetail:
        elemento = _no(self._dados, node_id)
        inp = self._dados.nos_inp[node_id]
        cadastro = self._dados.cadastro_nos[node_id]
        atributos = [Atributo(nome="elevacao_m", valor=None if cadastro.elevacao_origem == "desconhecido"
                              else round(inp.elevacao_m, 4), unidade="m", origem=cadastro.elevacao_origem,
                              hipotese=cadastro.elevacao_hipotese)]
        if elemento.tipo == "reservatório":
            atributos.append(Atributo(nome="carga_reservatorio_m", valor=round(inp.carga_m, 4), unidade="m",
                                      origem="modelo"))
        if elemento.tipo == "tanque":
            atributos.extend(Atributo(nome=nome, valor=round(valor, 4), unidade="m", origem="modelo")
                             for nome, valor in (("nivel_inicial_m", inp.nivel_inicial_m), ("nivel_min_m", inp.nivel_min_m),
                                                 ("nivel_max_m", inp.nivel_max_m), ("diametro_m", inp.diametro_m)))
        agora = self._agora()
        hidraulica = None
        if agora.instante is not None:
            hidraulica = self._hidraulica.for_node(node_id, agora.reproducao.replay_id, agora.cursor)
        sensores = tuple(sensor.id for sensor in self._dados.catalogo.sensores if sensor.localizacao_no_id == node_id)
        return NodeDetail(id=node_id, id_nativo=elemento.id_nativo, tipo=elemento.tipo,
                          modelo=self._bloco_modelo(atributos),
                          qualidade_cadastro=qualidade_cadastro_no(cadastro.elevacao_origem),
                          hidraulica=hidraulica, sensores_ids=sensores)

    def get_sensor_detail(self, sensor_id: str) -> SensorDetail:
        _exigir_texto(sensor_id, "sensor_id")
        sensor = self._dados.sensores.get(sensor_id)
        if sensor is None:
            raise ElementoInexistente(f"sensor desconhecido: {sensor_id}")
        agora = self._agora()
        return self._sensores.detalhe(sensor, agora.cursor, agora.instante)

    def get_occurrence_detail(self, occurrence_id: str) -> OccurrenceDetail:
        _exigir_texto(occurrence_id, "occurrence_id")
        ocorrencia = self._dados.ocorrencias.get(occurrence_id)
        agora = self._agora()
        if ocorrencia is None or agora.instante is None or ocorrencia.timestamp_deteccao > agora.instante:
            raise ElementoInexistente(f"ocorrência desconhecida até o instante simulado: {occurrence_id}")
        return OccurrenceDetail(
            id=ocorrencia.id, setor_id=SETOR_ID, tipo=ocorrencia.tipo, status=ocorrencia.status,
            severidade=ocorrencia.severidade, origem_deteccao=ocorrencia.origem_deteccao,
            descricao=ocorrencia.descricao, timestamp_deteccao=ocorrencia.timestamp_deteccao,
            localizacao_ids=ocorrencia.localizacao_ids, trechos_candidatos=tuple(sorted(ocorrencia.trechos_candidatos)),
            fonte="mock_manutencao", proveniencia=self._dados.proveniencia_sintetica)

    def get_map_snapshot(self, camada: Literal["pressao", "vazao", "cadastro", "prioridade"]) -> InstantaneoMapa:
        if camada not in CAMADAS:
            raise ValueError(f"camada fora de {CAMADAS}: {camada!r}")
        if camada == "cadastro":
            valores = tuple(ValorElemento(elemento_id=elemento.id, classe=qualidade_cadastro_trecho((
                item.material_origem, "modelo", "modelo", item.ano_instalacao_origem, item.profundidade_origem)))
                for elemento in self._dados.topologia.ligacoes if elemento.tipo == "tubulacao"
                for item in (self._dados.cadastro_trechos[elemento.id],))
            return InstantaneoMapa(camada=camada, estado="disponivel", indice_amostra=None, instante_simulado=None,
                                   unidade=None, valores=valores, fonte="mock_gis",
                                   proveniencia=self._dados.proveniencia_sintetica)
        if camada == "prioridade":                               # F07: interface e serviço demo na DF-05
            return InstantaneoMapa(camada=camada, estado="indisponivel", indice_amostra=None, instante_simulado=None,
                                   unidade=None, valores=(), fonte=None, proveniencia=None)
        agora = self._agora()
        if agora.instante is None:
            return InstantaneoMapa(camada=camada, estado="nao_iniciada", indice_amostra=None, instante_simulado=None,
                                   unidade=GRANDEZAS[camada], valores=(), fonte=None, proveniencia=None)
        if camada == "pressao":
            valores = []
            for elemento in self._dados.topologia.nos:
                pressao = self._hidraulica.pressao_no(elemento.id, agora.cursor)
                valores.append(ValorElemento(elemento_id=elemento.id, valor=None if pressao is None else pressao.valor,
                                             validade=None if pressao is None else pressao.validade))
        else:
            linhas = self._dados.ligacoes_por_amostra[agora.cursor]
            valores = [ValorElemento(elemento_id=elemento.id, valor=round(linhas[elemento.id].vazao_ls, CASAS_LEITURA)
                                     + 0.0, validade="valida") for elemento in self._dados.topologia.ligacoes]
        return InstantaneoMapa(camada=camada, estado="disponivel", indice_amostra=agora.cursor,
                               instante_simulado=agora.instante, unidade=GRANDEZAS[camada], valores=tuple(valores),
                               fonte="replay_net3", proveniencia=self._dados.proveniencia_hidraulica)


def montar_servicos(dados: DadosDemo, relogio: RelogioDemonstracao, regras: Regras):
    """Os quatro serviços da base, ligados ao mesmo relógio: (consulta, alertas, hidraulica, telemetria)."""
    telemetria = TelemetriaDemo(dados, relogio, regras)
    sensores = _AvaliadorSensores(dados, relogio, regras, telemetria)
    alertas = AlertasDemo(dados, relogio, regras, sensores)
    hidraulica = DadosHidraulicosDemo(dados, relogio, regras)
    consulta = ConsultaRedeDemo(dados, relogio, regras, alertas=alertas, hidraulica=hidraulica, sensores=sensores)
    return consulta, alertas, hidraulica, telemetria
