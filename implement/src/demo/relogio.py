"""DF-01 (DEC-017, DEC-035, DEC-041, DEC-042, DEC-054; cap. 3 §3.7; cap. 4 §4.6.7): relógio de demonstração do perfil
`demo` — a reprodução da `reference-v1` em memória, no processo do Web App, sem PostgreSQL nem worker.

`RelogioDemonstracao` satisfaz `LeituraReproducao` (o que a faixa consome: `estado_ativo`, `estado_operacional`) e
`ControleDemonstracao` (pausar, retomar, reiniciar; `src/services/replay_service.py`). O núcleo é o mesmo
`ReplayClock` puro do replay real (`src/replay/clock.py`), com as mesmas invariantes:

- **velocidade:** `segundos_por_amostra` reais por amostra horária (padrão 60 s = DEC-017; configurável por
  `AQUAGRAPH_DEMO_S_POR_AMOSTRA`, divisor de 3600); `acceleration = 3600 / segundos_por_amostra`;
- **compartilhado entre sessões:** um relógio por contexto, e o Web App guarda um contexto por processo
  (`st.cache_resource`): todas as sessões veem o mesmo cursor;
- **F5 não avança:** o cursor é função só do tempo real ativo decorrido (a amostra *i* vence com *i* ×
  `segundos_por_amostra` s de tempo ativo), nunca do número de consultas. Cada consulta aplica, sob trava, o `tick`
  devido até o instante do relógio injetado — o mesmo resultado que um worker com tick de 1 s produziria; consultar de
  novo no mesmo instante não muda nada (nem a `revision`). Relógio real que recua: a consulta não altera o estado;
- **sem futuro:** o estado expõe só o cursor e o instante simulado da amostra do cursor (RNF-014); quem lê dados usa
  `cursor_de(replay_id)`;
- **controle do operador da demo:** `pausar` (processa o devido e congela), `retomar`, `reiniciar` (encerra a
  execução corrente e cria uma **nova**, com novo ID, a partir da amostra 0 — CA-052) e `ajustar_velocidade` (DF-02:
  só no perfil `demo`, pelo painel "Controle da demonstração"). Mudar a velocidade não salta no tempo: o cursor e a
  fração já decorrida da amostra corrente se conservam, e só o ritmo das próximas liberações muda; a amostra *i*
  continua sendo liberada só depois da *i*−1 (desvio declarado da DEC-042, item 1, restrito à demonstração — a
  reprodução real segue com 60× fixo). Ao fim da série, `concluida`, sem reinício automático (CA-051);
- **sem acesso à série pela interface pública** (revisão do DF-01, nota a; RNF-014): a preparação inteira fica no
  atributo privado `_preparacao`; nenhum método ou propriedade pública devolve amostras, só o estado no cursor.

`processamento` é sempre `ativo`: na demo, quem libera as amostras é este relógio, no próprio processo; não há worker
a perder o sinal (a faixa mostra o modo demonstração; cap. 4 §4.6.7).
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import threading

from src.config import Regras
from src.domain.replay import EstadoOperacionalDTO, EstadoReproducao, ReproducaoInexistente
from src.replay.clock import ESTADOS_ATIVOS, ReplayClock
from src.replay.preparacao import PreparacaoValidada
from src.services.replay_service import novo_replay_id


SOLICITANTE_PADRAO = "perfil-demo"
VELOCIDADES_PADRAO = (60, 30, 10, 5, 1)
"""Segundos reais por amostra horária oferecidos ao operador da demo (60 = DEC-017; os outros, para ensaio)."""
log = logging.getLogger("aquagraph.demo")


@dataclass(kw_only=True)
class _Execucao:
    relogio: ReplayClock
    revision: int = 0
    started_at: datetime | None = None
    transicoes: list[tuple[str, str, datetime]] = field(default_factory=list)   # (de, para, quando)


class RelogioDemonstracao:
    """Reprodução da `reference-v1` no processo, para o perfil `demo` (thread-safe)."""

    def __init__(self, preparacao: PreparacaoValidada, *, relogio, regras: Regras, segundos_por_amostra: int = 60,
                 iniciar: bool = True, solicitado_por: str = SOLICITANTE_PADRAO) -> None:
        if not callable(relogio):
            raise TypeError("relogio deve ser chamável e devolver datetime com timezone")
        self._preparacao = preparacao
        self._validar_velocidade(segundos_por_amostra)
        self._relogio = relogio
        self._regras = regras
        self._segundos = segundos_por_amostra
        self._trava = threading.RLock()
        self._execucoes: dict[str, _Execucao] = {}
        self._atual: str | None = None
        self._criar()
        if iniciar:
            self.iniciar(solicitado_por=solicitado_por)

    # -- auxiliares ------------------------------------------------------------------------------

    @property
    def segundos_por_amostra(self) -> int:
        """Velocidade corrente: segundos reais por amostra horária (60 = DEC-017)."""
        return self._segundos

    @property
    def velocidades(self) -> tuple[int, ...]:
        """Velocidades que o painel oferece (segundos reais por amostra, da mais lenta para a mais rápida): as
        padrão que dividem o passo da preparação, mais a configurada em `AQUAGRAPH_DEMO_S_POR_AMOSTRA`."""
        passo = self._preparacao.sample_step_s
        opcoes = {segundos for segundos in VELOCIDADES_PADRAO if passo % segundos == 0} | {self._segundos}
        return tuple(sorted(opcoes, reverse=True))

    def _validar_velocidade(self, segundos_por_amostra) -> None:
        if type(segundos_por_amostra) is not int or segundos_por_amostra < 1 \
                or self._preparacao.sample_step_s % segundos_por_amostra:
            raise ValueError(
                f"segundos_por_amostra deve ser inteiro positivo que divida {self._preparacao.sample_step_s}")

    def _agora(self) -> datetime:
        agora = self._relogio()
        if not isinstance(agora, datetime) or agora.utcoffset() is None:
            raise ValueError("o relógio injetado deve devolver datetime com timezone")
        return agora

    def _criar(self) -> str:
        replay_id = novo_replay_id()
        self._execucoes[replay_id] = _Execucao(relogio=ReplayClock(
            replay_id, self._preparacao.id, self._preparacao.sample_count,
            acceleration=self._preparacao.sample_step_s // self._segundos,
            sample_step_s=self._preparacao.sample_step_s))
        self._atual = replay_id
        return replay_id

    def _execucao(self, replay_id: str) -> _Execucao:
        execucao = self._execucoes.get(replay_id)
        if execucao is None:
            raise ReproducaoInexistente(f"reprodução inexistente na demonstração: {replay_id}")
        return execucao

    def _sincronizar(self, execucao: _Execucao) -> None:
        """Aplica o tick devido até agora (só na execução `executando`); relógio que recua não muda nada."""
        relogio = execucao.relogio
        if relogio.state != "executando":
            return
        agora = self._agora()
        if agora < relogio.last_real_at:
            log.warning("relógio real retrocedeu; a demonstração não avança", extra={
                "evento": "demo.relogio_retrocedeu", "replay_id": relogio.replay_id})
            return
        novo, liberadas = relogio.tick(agora)
        if liberadas or novo.state != relogio.state:
            execucao.revision += 1
            if novo.state != relogio.state:
                execucao.transicoes.append((relogio.state, novo.state, agora))
        execucao.relogio = novo

    def _aplicar(self, execucao: _Execucao, operacao, acao: str, solicitado_por: str) -> None:
        if not isinstance(solicitado_por, str) or not solicitado_por.strip():
            raise ValueError("solicitado_por deve ser texto não vazio")
        relogio = execucao.relogio
        agora = self._agora()
        if relogio.last_real_at is not None and agora < relogio.last_real_at:
            agora = relogio.last_real_at                    # relógio que recuou: o comando vale no último instante
        novo = operacao(relogio, agora)
        execucao.revision += 1
        if novo.state != relogio.state:
            execucao.transicoes.append((relogio.state, novo.state, agora))
        if relogio.state == "pendente" and novo.state != "pendente":
            execucao.started_at = agora
        execucao.relogio = novo
        log.info("controle da demonstração", extra={"evento": "demo.controle", "replay_id": relogio.replay_id,
                                                    "acao": acao, "solicitado_por": solicitado_por,
                                                    "cursor": novo.cursor, "estado": novo.state})

    def _estado(self, execucao: _Execucao) -> EstadoReproducao:
        relogio = execucao.relogio
        instante = self._preparacao.amostras[relogio.cursor].simulated_at if relogio.cursor >= 0 else None
        return EstadoReproducao(
            replay_id=relogio.replay_id, preparation_id=self._preparacao.id,
            scenario_id=self._preparacao.scenario_id, rede_versao=self._preparacao.network_sha256,
            state=relogio.state, cursor=relogio.cursor, sample_count=relogio.sample_count,
            started_at=execucao.started_at, last_real_at=relogio.last_real_at, revision=execucao.revision,
            erro=relogio.erro, instante_simulado_cursor=instante)

    # -- leitura (LeituraReproducao) -------------------------------------------------------------

    def estado_ativo(self) -> EstadoReproducao | None:
        """A reprodução corrente da demonstração (a ativa ou, depois do fim, a última), no instante do relógio."""
        with self._trava:
            if self._atual is None:
                return None
            execucao = self._execucoes[self._atual]
            self._sincronizar(execucao)
            return self._estado(execucao)

    def estado(self, replay_id: str) -> EstadoReproducao:
        """Estado de uma reprodução desta demonstração (a corrente ou uma anterior, encerrada); inexistente →
        `ReproducaoInexistente`."""
        with self._trava:
            execucao = self._execucao(replay_id)
            self._sincronizar(execucao)
            return self._estado(execucao)

    def cursor_de(self, replay_id: str) -> int:
        """Maior índice liberado da reprodução (−1 antes do início): o limite de toda leitura de dados (RNF-014)."""
        return self.estado(replay_id).cursor

    def estado_operacional(self) -> EstadoOperacionalDTO:
        """O DTO da faixa (`ReplayService.estado_operacional` na demo): processamento `ativo` (o relógio é do
        próprio processo). A velocidade configurada é `segundos_por_amostra` (`ControleDemonstracao`)."""
        replay = self.estado_ativo()
        return EstadoOperacionalDTO(
            replay=replay, processamento="ativo", segundos_sem_sinal=0.0,
            limite_sem_sinal_s=float(self._regras["operacao"]["worker_sem_sinal_s"]), consultado_em=self._agora())

    # -- controle (ControleDemonstracao) ---------------------------------------------------------

    def iniciar(self, *, solicitado_por: str) -> EstadoReproducao:
        """`pendente` → `executando` (libera a amostra 0)."""
        with self._trava:
            execucao = self._execucoes[self._atual]
            self._aplicar(execucao, lambda relogio, agora: relogio.start(agora)[0], "iniciar", solicitado_por)
            return self._estado(execucao)

    def pausar(self, *, solicitado_por: str) -> EstadoReproducao:
        """`executando` → `pausada` (processa o devido e congela o tempo); outro estado → `ValueError`."""
        with self._trava:
            execucao = self._execucoes[self._atual]
            self._aplicar(execucao, lambda relogio, agora: relogio.pause(agora)[0], "pausar", solicitado_por)
            return self._estado(execucao)

    def retomar(self, *, solicitado_por: str) -> EstadoReproducao:
        """`pausada` → `executando` (o tempo pausado não conta); outro estado → `ValueError`."""
        with self._trava:
            execucao = self._execucoes[self._atual]
            self._aplicar(execucao, lambda relogio, agora: relogio.resume(agora), "retomar", solicitado_por)
            return self._estado(execucao)

    def reiniciar(self, *, solicitado_por: str) -> EstadoReproducao:
        """Encerra a execução corrente (se ainda ativa) e inicia uma nova, com novo ID, na amostra 0 (CA-052)."""
        with self._trava:
            atual = self._execucoes[self._atual]
            self._sincronizar(atual)
            if atual.relogio.state in ESTADOS_ATIVOS:
                self._aplicar(atual, lambda relogio, agora: relogio.encerrar(agora), "encerrar", solicitado_por)
            self._criar()
            return self.iniciar(solicitado_por=solicitado_por)

    def ajustar_velocidade(self, segundos_por_amostra: int, *, solicitado_por: str) -> EstadoReproducao:
        """Muda o ritmo das próximas liberações (DF-02; só a demonstração). Processa o devido no ritmo antigo e
        reescala o tempo ativo para o novo: o cursor e a fração decorrida da amostra corrente se conservam (sem salto
        no tempo, sem amostra futura). Em `pendente` ou num estado terminal, vale para a próxima execução."""
        if not isinstance(solicitado_por, str) or not solicitado_por.strip():
            raise ValueError("solicitado_por deve ser texto não vazio")
        self._validar_velocidade(segundos_por_amostra)
        with self._trava:
            execucao = self._execucoes[self._atual]
            self._sincronizar(execucao)
            relogio = execucao.relogio
            if relogio.state in ("executando", "pausada"):
                antigo = relogio.periodo_real
                decorrido = relogio.active_elapsed - antigo * relogio.cursor          # 0 ≤ decorrido < antigo
                fracao = decorrido * segundos_por_amostra // self._segundos
                execucao.relogio = ReplayClock.reidratar(
                    relogio.replay_id, relogio.preparation_id, relogio.sample_count, state=relogio.state,
                    cursor=relogio.cursor,
                    active_elapsed=timedelta(seconds=segundos_por_amostra) * relogio.cursor + fracao,
                    last_real_at=relogio.last_real_at,
                    acceleration=relogio.sample_step_s // segundos_por_amostra, sample_step_s=relogio.sample_step_s)
            elif relogio.state == "pendente":                                   # ainda não iniciou: só o ritmo
                execucao.relogio = ReplayClock(relogio.replay_id, relogio.preparation_id, relogio.sample_count,
                                               acceleration=relogio.sample_step_s // segundos_por_amostra,
                                               sample_step_s=relogio.sample_step_s)
            execucao.revision += 1
            anterior, self._segundos = self._segundos, segundos_por_amostra
            log.info("controle da demonstração", extra={
                "evento": "demo.controle", "replay_id": relogio.replay_id, "acao": "velocidade",
                "solicitado_por": solicitado_por, "cursor": relogio.cursor, "estado": relogio.state,
                "segundos_por_amostra": segundos_por_amostra, "anterior": anterior})
            return self._estado(execucao)
