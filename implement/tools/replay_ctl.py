"""Controle do replay pelo operador da demonstração (TOP-07; cap. 2 §2.2.4, §2.5.3 e §2.7.1; DEC-041, item 4a;
DEC-042).

Canal de linha de comando do operador (DEC-042, itens 1 e 2): os comandos **só registram** tarefas
`controle_replay` (origem `interface`) pelo `ReplayService.pedir`; quem aplica é o worker, dentro da transação do
replay (TOP-06.a). A ferramenta nunca libera amostras nem muda o estado de uma execução por conta própria; a única
escrita direta é a criação da execução no `iniciar` (`ReplayService.criar`, como no diagrama do cap. 2 §2.1) e, se a
preparação não passar na conferência, a falha na partida (abaixo) ou, se ela não gravar, o encerramento da execução
que a própria ferramenta acabou de criar. Avaliadores só leem (DEC-042, item 3): o login do
Web App não tem INSERT nem UPDATE em `replay_runs` e é recusado aqui.

- `iniciar [--cenario C | --preparacao DIR | --replay-id R]`: sem `--replay-id`, cria uma execução nova (novo ID,
  CA-052) sobre a preparação **importada** do cenário (`--cenario`, padrão `net3-reference-v1`; o diretório do artefato
  é procurado em `data/prepared/*/*/manifest.json` pelo `scenario_id`, ou dado por `--preparacao`) e registra o
  `controle_replay` `iniciar`; o worker libera a amostra 0. Antes, **conferência da preparação** (DEC-041, item 4a;
  spec F11, "Partida com preparação inválida"): a preparação registrada precisa ter status `passed` e ser igual ao
  artefato versionado — `carregar_preparacao` (status, SHA-256 de cada arquivo, hash da rede), `network_sha256`,
  `manifest_sha256` (bytes LF) e as linhas. Divergência -> a execução **nasce em `falhou`**, com o motivo em `erro`, e
  nenhum `iniciar` é registrado (saída 1). Criar e falhar são duas transações (a porta `ReplayRepository.criar` só cria
  em `pendente`): se o `falhar` não gravar (erro do banco), a ferramenta encerra a execução recém-criada, para que ela
  não fique `pendente` e ativa bloqueando a próxima, e sai com 2, dizendo se o encerramento também falhou (REV-M2.a,
  achado A6). Preparação não importada, outra execução ativa (DEC-042, item 4) ou artefato ausente -> recusado sem
  gravar nada. Com `--replay-id`, só pede o `iniciar` de uma execução `pendente` já criada.
- `pausar`, `retomar`, `encerrar [--replay-id R]`: pedem o comando para a execução indicada ou, sem `--replay-id`, para
  a ativa (`v_replay_ativo`). Comando incompatível com o estado atual (ex.: `retomar` numa execução `executando`) é
  recusado antes de registrar (saída 1), com o estado atual: a conferência só evita registrar uma tarefa que o worker
  recusaria; quem valida de fato continua sendo o núcleo, no worker.
- `status [--replay-id R]`: a execução indicada, ou a de referência (`ReplayService.estado_operacional()`, TOP-15):
  estado, cursor, total, instante simulado do cursor, número de liberações, processamento (`ativo`/`indisponivel` pelo
  heartbeat do worker) e o último pedido de controle da execução (com o erro, se o worker o recusou).
- `listar [--limite N]`: as execuções, da mais recente para a mais antiga (`v_replay_estado` + criação em
  `replay_transitions`).

Pedido que o worker recusa (pendência "Pedido de controle com falha definitiva", TOP-06.a): a chave do pedido é
`controle:{id}:{acao}:{revision}`, então repetir o mesmo comando no mesmo estado devolve a tarefa que já falhou; a
ferramenta mostra o erro dela e o estado atual (saída 1), sem registrar outra. `--aguardar S` espera até S segundos
pela aplicação (tarefa `concluida` -> saída 0 com o novo estado; `falhou` -> saída 1 com o erro e o estado atual;
prazo esgotado -> saída 0, "registrada", com o processamento). Sem `--aguardar`, a ferramenta só registra e avisa se
nenhum worker está ativo.

Conexão (sem senha no código; DEC-026, item 4): a `Configuracao` do processo (`implement/.env` e variáveis
`AQUAGRAPH_DB_*`), com `NullPool` e o papel `aquagraph_worker` (cap. 2 §2.6.4: worker, agendador e `replay_ctl`),
padrão quando `AQUAGRAPH_DB_PAPEL` não está definido nem no ambiente nem no `.env`; usuário padrão `aquagraph_dev`,
com a mesma regra. A senha vem do `pgpass-processos.conf`. Superusuário e login do Web App são recusados. O schema
precisa estar migrado até a `0002a_status_sistema`.

Saída: 0 = feito (registrado, aplicado ou consultado); 1 = recusado (estado incompatível, execução inexistente,
preparação não importada ou divergente — neste caso a execução fica em `falhou` —, outra execução ativa, pedido
recusado pelo worker); 2 = uso, configuração, banco indisponível ou sem migração, ou outro erro do banco
(`"resultado": "erro"` com o tipo e o SQLSTATE, sem a mensagem do servidor). A última linha do stdout é sempre um
JSON com o resultado.

Uso, a partir de implement/:
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py iniciar --cenario net3-reference-v1
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py status
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py pausar --aguardar 10
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py retomar
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py encerrar
    <venv>\\Scripts\\python.exe -B tools\\replay_ctl.py listar --limite 10
"""

import argparse
from collections.abc import Callable, Mapping, Sequence
import dataclasses
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import time

IMPLEMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(IMPLEMENT))
from src.config import ARQUIVO_ENV_PADRAO, carregar_configuracao, ler_arquivo_env  # noqa: E402
from src.domain.replay import (  # noqa: E402
    EstadoReproducao, PreparacaoNaoRegistrada, ReproducaoAtivaExistente, ReproducaoInexistente,
)
from src.domain.tarefas import ESTADOS_TERMINAIS, AnalyticalTask  # noqa: E402
from src.replay.clock import ESTADOS_ATIVOS  # noqa: E402
from src.replay.preparacao import (  # noqa: E402
    ARQUIVO_MANIFESTO, STATUS_APROVADO, PreparacaoInvalida, PreparacaoValidada, carregar_preparacao,
)
from src.services.replay_service import ReplayService  # noqa: E402


USUARIO_PADRAO = "aquagraph_dev"
PAPEL_PADRAO = "aquagraph_worker"            # replay_runs (SELECT, INSERT, UPDATE) e analytical_tasks (cap. 2 §2.6.4)
USUARIOS_PROIBIDOS = ("aquagraph_admin", "postgres")
LOGIN_WEB_APP = "aquagraph_app_login"       # avaliadores só leem (DEC-042, item 3)
APLICACAO = "aquagraph-replay-ctl"
CENARIO_PADRAO = "net3-reference-v1"
DIRETORIO_PREPARACOES = IMPLEMENT / "data" / "prepared"
OPERADOR_PADRAO = "operador (replay_ctl)"
INTERVALO_ESPERA_S = 0.5
LIMITE_PEDIDOS_CONSULTADOS = 200            # tarefas recentes lidas para achar o último pedido de uma execução

ESTADOS_DA_ACAO: Mapping[str, tuple[str, ...]] = {
    "iniciar": ("pendente",),
    "pausar": ("executando",),
    "retomar": ("pausada",),
    "encerrar": ESTADOS_ATIVOS,
}
"""Estados em que cada comando do operador é aceito pelo núcleo (`ReplayClock.start`/`pause`/`resume`/`encerrar`)."""

SAIDA_OK, SAIDA_RECUSADA, SAIDA_ERRO = 0, 1, 2


class Recusado(Exception):
    """Pedido recusado pela ferramenta (saída 1). `resultado` vai no JSON; `dados`, também."""

    def __init__(self, mensagem: str, *, resultado: str = "recusada", **dados) -> None:
        super().__init__(mensagem)
        self.resultado = resultado
        self.dados = dados


# --------------------------------------------------------------------------------------------------
# Representação


def _valor_json(valor):
    return valor.isoformat() if isinstance(valor, datetime) else valor


def estado_json(estado: EstadoReproducao | None) -> dict | None:
    if estado is None:
        return None
    return {campo: _valor_json(valor) for campo, valor in dataclasses.asdict(estado).items()}


def tarefa_json(tarefa: AnalyticalTask | None) -> dict | None:
    if tarefa is None:
        return None
    return {campo: _valor_json(valor) for campo, valor in dataclasses.asdict(tarefa).items()}


def descrever_estado(estado: EstadoReproducao) -> str:
    """Uma linha legível: estado, amostra liberada, instante simulado e erro (se houver)."""
    if estado.cursor < 0:
        posicao = f"nenhuma amostra liberada de {estado.sample_count}"
    else:
        posicao = f"amostra {estado.cursor + 1} de {estado.sample_count} (cursor {estado.cursor})"
    instante = estado.instante_simulado_cursor.isoformat() if estado.instante_simulado_cursor else "—"
    texto = f"reprodução {estado.replay_id}: {estado.state} · {posicao} · instante simulado {instante}"
    if estado.erro:
        texto += f" · erro: {estado.erro}"
    return texto


# --------------------------------------------------------------------------------------------------
# Preparação: localização do artefato e conferência na partida (DEC-041, item 4a)


def ler_manifesto(diretorio: Path) -> dict:
    """O `manifest.json` do diretório como dict; ausente ou ilegível -> `Recusado` (nada é gravado)."""
    caminho = Path(diretorio) / ARQUIVO_MANIFESTO
    try:
        manifesto = json.loads(caminho.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as erro:
        raise Recusado(f"manifesto da preparação ilegível ou ausente: {caminho} ({type(erro).__name__})",
                       resultado="preparacao_ausente") from None
    if not isinstance(manifesto, dict) or not isinstance(manifesto.get("id"), str) or not manifesto["id"].strip():
        raise Recusado(f"manifesto da preparação sem id: {caminho}", resultado="preparacao_ausente")
    return manifesto


def localizar_preparacao(cenario: str, raiz: Path = DIRETORIO_PREPARACOES) -> Path:
    """O diretório da preparação versionada do cenário (`<raiz>/*/*/manifest.json` com esse `scenario_id`).

    Nenhum ou mais de um -> `Recusado` (com mais de um, o operador escolhe por `--preparacao`)."""
    encontrados = []
    for caminho in sorted(Path(raiz).glob(f"*/*/{ARQUIVO_MANIFESTO}")):
        try:
            manifesto = json.loads(caminho.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(manifesto, dict) and manifesto.get("scenario_id") == cenario:
            encontrados.append(caminho.parent)
    if not encontrados:
        raise Recusado(f"nenhuma preparação do cenário {cenario!r} em {raiz}; use --preparacao DIR",
                       resultado="preparacao_ausente")
    if len(encontrados) > 1:
        lista = ", ".join(str(diretorio) for diretorio in encontrados)
        raise Recusado(f"mais de uma preparação do cenário {cenario!r} ({lista}); escolha com --preparacao DIR",
                       resultado="preparacao_ambigua")
    return encontrados[0]


def conferir_preparacao(registrada: PreparacaoValidada, diretorio: Path) -> str | None:
    """Motivo pelo qual a preparação registrada **não** pode iniciar uma reprodução, ou None se ela confere.

    DEC-041, item 4a: status ≠ `passed` ou hash da rede/manifesto divergente. O artefato versionado é revalidado por
    `carregar_preparacao` (status, SHA-256 de cada arquivo, hash da rede, contagens) e comparado com o registrado:
    `network_sha256`, `manifest_sha256` (bytes LF) e, por fim, todas as linhas."""
    status = registrada.manifest.get("status")
    if status != STATUS_APROVADO:
        return f"preparação registrada com status {status!r}; só {STATUS_APROVADO!r} inicia uma reprodução"
    try:
        local = carregar_preparacao(Path(diretorio))
    except PreparacaoInvalida as erro:
        return f"artefato da preparação recusado na conferência: {erro}"
    if local.id != registrada.id:
        return f"o artefato {diretorio} é da preparação {local.id}, não de {registrada.id}"
    if local.network_sha256 != registrada.network_sha256:
        return (f"hash da rede divergente: registrado {registrada.network_sha256}, artefato "
                f"{local.network_sha256}")
    if local.manifest_sha256 != registrada.manifest_sha256:
        return (f"hash do manifesto divergente: registrado {registrada.manifest_sha256}, artefato "
                f"{local.manifest_sha256}")
    if local != registrada:
        return "conteúdo registrado diferente do artefato versionado (mesmos hashes)"
    return None


# --------------------------------------------------------------------------------------------------
# Comandos


class ControleReplay:
    """Os comandos da ferramenta sobre os repositórios do processo (`Repositorios` do perfil `postgres`).

    `esperar(segundos)` e `relogio_espera()` (monotônico) só servem ao `--aguardar`; os testes os injetam."""

    def __init__(self, repos, servico: ReplayService, *, solicitado_por: str,
                 esperar: Callable[[float], None] = time.sleep,
                 relogio_espera: Callable[[], float] = time.monotonic) -> None:
        self._repos = repos
        self._servico = servico
        self._solicitado_por = solicitado_por
        self._esperar = esperar
        self._relogio_espera = relogio_espera

    # -- leitura -------------------------------------------------------------------------------

    def _estado(self, replay_id: str) -> EstadoReproducao:
        try:
            return self._servico.estado(replay_id)
        except ReproducaoInexistente:
            raise Recusado(f"reprodução inexistente: {replay_id}", resultado="inexistente",
                           replay_id=replay_id) from None

    def _ativa(self) -> EstadoReproducao:
        ativa = self._repos.replay_leitura.ativo()
        if ativa is None or ativa.state not in ESTADOS_ATIVOS:
            raise Recusado("nenhuma reprodução ativa; inicie uma com: replay_ctl.py iniciar --cenario "
                           f"{CENARIO_PADRAO}", resultado="sem_reproducao_ativa", replay=estado_json(ativa))
        return ativa

    def _processamento(self) -> dict:
        operacional = self._servico.estado_operacional()
        return {"processamento": operacional.processamento, "segundos_sem_sinal": operacional.segundos_sem_sinal,
                "limite_sem_sinal_s": operacional.limite_sem_sinal_s}

    @staticmethod
    def _texto_processamento(dados: dict) -> str:
        if dados["processamento"] == "ativo":
            return f"processamento ativo (último sinal do worker há {dados['segundos_sem_sinal']:.1f} s)"
        if dados["segundos_sem_sinal"] is None:
            return "processamento indisponível (nenhum worker deu sinal de vida)"
        return (f"processamento indisponível (último sinal do worker há {dados['segundos_sem_sinal']:.1f} s, "
                f"limite {dados['limite_sem_sinal_s']:g} s)")

    def ultimo_pedido(self, replay_id: str) -> AnalyticalTask | None:
        """O pedido de controle mais recente da execução (entre as tarefas recentes da fila)."""
        for tarefa in self._repos.tarefas.list_recent(limite=LIMITE_PEDIDOS_CONSULTADOS):
            if tarefa.tipo == "controle_replay" and tarefa.parametros.get("replay_id") == replay_id:
                return tarefa
        return None

    def status(self, replay_id: str | None) -> tuple[int, dict, str]:
        operacional = self._servico.estado_operacional()
        estado = self._estado(replay_id) if replay_id is not None else operacional.replay
        processamento = self._processamento()
        dados = {"resultado": "ok", "replay": estado_json(estado), **processamento}
        if estado is None:
            return SAIDA_OK, {**dados, "liberadas": 0}, (
                f"nenhuma reprodução registrada · {self._texto_processamento(processamento)}")
        liberadas = len(self._repos.replay.liberacoes(estado.replay_id))
        pedido = self.ultimo_pedido(estado.replay_id)
        dados.update(liberadas=liberadas, ultimo_pedido=tarefa_json(pedido))
        linhas = [descrever_estado(estado), f"liberações registradas: {liberadas}",
                  self._texto_processamento(processamento)]
        if pedido is not None:
            linha = f"último pedido: {pedido.parametros.get('acao')} ({pedido.estado}, tarefa {pedido.id})"
            if pedido.erro_resumido:
                linha += f" — {pedido.erro_resumido}"
            linhas.append(linha)
        return SAIDA_OK, dados, "\n".join(linhas)

    def listar(self, limite: int) -> tuple[int, dict, str]:
        if type(limite) is not int or limite < 1:
            raise Recusado("--limite deve ser inteiro positivo")
        execucoes = listar_execucoes(self._repos.engine, limite)
        dados = {"resultado": "ok", "execucoes": [{**estado_json(estado), "criada_em": _valor_json(criada_em)}
                                                  for estado, criada_em in execucoes]}
        linhas = [f"{criada_em.isoformat()}  {estado.state:<10} {estado.cursor + 1:>3}/{estado.sample_count:<3} "
                  f"{estado.replay_id}  {estado.scenario_id}" for estado, criada_em in execucoes]
        return SAIDA_OK, dados, "\n".join(linhas) or "nenhuma reprodução registrada"

    # -- comandos do operador ------------------------------------------------------------------

    def _conferir_acao(self, estado: EstadoReproducao, acao: str) -> None:
        if estado.state not in ESTADOS_DA_ACAO[acao]:
            aceitos = ", ".join(ESTADOS_DA_ACAO[acao])
            raise Recusado(f"{acao} recusado: a reprodução {estado.replay_id} está em {estado.state} ({acao} só em "
                           f"{aceitos}); nada foi registrado", resultado="estado_incompativel",
                           replay=estado_json(estado))

    def _aguardar(self, tarefa: AnalyticalTask, prazo_s: float) -> AnalyticalTask:
        limite = self._relogio_espera() + prazo_s
        while tarefa.estado not in ESTADOS_TERMINAIS and self._relogio_espera() < limite:
            self._esperar(INTERVALO_ESPERA_S)
            tarefa = self._repos.tarefas.get(tarefa.id) or tarefa
        return tarefa

    def pedir(self, acao: str, replay_id: str | None, *, aguardar_s: float = 0,
              dados_extras: dict | None = None) -> tuple[int, dict, str]:
        """Registra o `controle_replay` (`ReplayService.pedir`) e, com `aguardar_s`, acompanha a aplicação."""
        estado = self._estado(replay_id) if replay_id is not None else self._ativa()
        self._conferir_acao(estado, acao)
        tarefa = self._servico.pedir(estado.replay_id, acao, solicitado_por=self._solicitado_por)
        base = {**(dados_extras or {}), "acao": acao, "replay_id": estado.replay_id}
        if tarefa.estado == "falhou":                    # o mesmo pedido, no mesmo estado, já foi recusado pelo worker
            atual = self._estado(estado.replay_id)
            return SAIDA_RECUSADA, {**base, "resultado": "falhou", "tarefa": tarefa_json(tarefa),
                                    "replay": estado_json(atual)}, (
                f"{acao} já foi pedido neste estado e o worker o recusou (tarefa {tarefa.id}): "
                f"{tarefa.erro_resumido}\nestado atual: {descrever_estado(atual)}")
        if aguardar_s > 0:
            tarefa = self._aguardar(tarefa, aguardar_s)
        atual = self._estado(estado.replay_id)
        processamento = self._processamento()
        dados = {**base, "tarefa": tarefa_json(tarefa), "replay": estado_json(atual), **processamento}
        if tarefa.estado == "concluida":
            return SAIDA_OK, {**dados, "resultado": "aplicada"}, (
                f"{acao} aplicado pelo worker (tarefa {tarefa.id})\n{descrever_estado(atual)}")
        if tarefa.estado in ESTADOS_TERMINAIS:          # falhou ou cancelada
            return SAIDA_RECUSADA, {**dados, "resultado": tarefa.estado}, (
                f"{acao} não aplicado: tarefa {tarefa.id} em {tarefa.estado}: {tarefa.erro_resumido}\n"
                f"estado atual: {descrever_estado(atual)}")
        mensagem = (f"{acao} registrado: tarefa {tarefa.id} ({tarefa.estado}); o worker aplica o comando\n"
                    f"{descrever_estado(atual)} · {self._texto_processamento(processamento)}")
        if aguardar_s > 0:
            mensagem += f"\nainda não aplicado depois de {aguardar_s:g} s"
        if processamento["processamento"] != "ativo":
            mensagem += ("\natenção: nenhum worker ativo; o comando fica na fila até o worker rodar "
                         "(tools/aquagraph_dev.ps1 -Componente worker)")
        return SAIDA_OK, {**dados, "resultado": "registrada"}, mensagem

    def _partida_sem_falhou(self, novo_id: str, motivo: str, erro: Exception, extras: dict) -> tuple[int, dict, str]:
        """A preparação não conferiu, mas `falhar` não gravou `falhou` (REV-M2.a, achado A6): a execução recém-criada
        ficaria `pendente` e ativa, bloqueando novas reproduções (DEC-042, item 4). Tenta encerrá-la (compensação da
        própria criação; nenhum `iniciar` foi pedido) e sai com 2, dizendo o que ficou gravado."""
        dados = {**extras, "resultado": "erro", "acao": "iniciar", "replay_id": novo_id, "motivo": motivo,
                 "erro_falhar": _erro_do_banco(erro)}
        try:
            self._servico.aplicar_controle(novo_id, "encerrar", solicitado_por=self._solicitado_por)
            encerrada = True
        except Exception:                                # noqa: BLE001 — o operador encerra à mão (mensagem)
            encerrada = False
        try:
            dados["replay"] = estado_json(self._servico.estado(novo_id))
        except Exception:                                # noqa: BLE001 — o banco pode estar fora
            dados["replay"] = None
        dados["encerrada"] = encerrada
        situacao = ("ela foi encerrada e não bloqueia uma nova reprodução" if encerrada else
                    f"ela pode ter ficado pendente e ativa: encerre-a com replay_ctl.py encerrar --replay-id {novo_id}")
        return SAIDA_ERRO, dados, (
            f"erro: a preparação não confere ({motivo}), mas a reprodução {novo_id} não pôde ser registrada em falhou "
            f"({dados['erro_falhar']['tipo']}); {situacao}")

    def iniciar(self, *, cenario: str | None, preparacao: Path | None, replay_id: str | None,
                aguardar_s: float = 0, raiz: Path = DIRETORIO_PREPARACOES) -> tuple[int, dict, str]:
        """Nova execução sobre a preparação importada (conferida) + `controle_replay` `iniciar`; ou, com `replay_id`,
        só o pedido de `iniciar` de uma execução `pendente` já criada."""
        if replay_id is not None:
            return self.pedir("iniciar", replay_id, aguardar_s=aguardar_s)
        diretorio = Path(preparacao) if preparacao is not None else localizar_preparacao(cenario or CENARIO_PADRAO,
                                                                                          raiz)
        manifesto = ler_manifesto(diretorio)
        if cenario is not None and manifesto.get("scenario_id") != cenario:
            raise Recusado(f"a preparação {diretorio} é do cenário {manifesto.get('scenario_id')!r}, não de "
                           f"{cenario!r}", resultado="preparacao_ambigua")
        preparation_id = manifesto["id"]
        extras = {"preparation_id": preparation_id, "diretorio": str(diretorio)}
        registrada = self._repos.preparacoes.obter(preparation_id)
        if registrada is None:
            raise Recusado(f"preparação {preparation_id} não importada; execute antes: "
                           f"tools/importar_preparacao.py --preparacao {diretorio}", resultado="nao_importada",
                           **extras)
        motivo = conferir_preparacao(registrada, diretorio)
        try:
            novo_id = self._servico.criar(preparation_id, solicitado_por=self._solicitado_por)
        except ReproducaoAtivaExistente:
            ativa = self._repos.replay_leitura.ativo()
            raise Recusado(f"já há uma reprodução ativa ({ativa.replay_id if ativa else '?'}, "
                           f"{ativa.state if ativa else '?'}); encerre-a antes (replay_ctl.py encerrar) — uma só "
                           "por vez (DEC-042, item 4)", resultado="outra_ativa", replay=estado_json(ativa),
                           **extras) from None
        except PreparacaoNaoRegistrada:
            raise Recusado(f"preparação {preparation_id} não importada", resultado="nao_importada",
                           **extras) from None
        extras["criada"] = novo_id
        if motivo is not None:                           # DEC-041, item 4a: a execução nasce em `falhou`
            try:
                self._servico.falhar(novo_id, f"preparação recusada na partida (DEC-041, item 4a): {motivo}")
            except Exception as erro:                    # noqa: BLE001 — não deixa a execução pendente e ativa
                return self._partida_sem_falhou(novo_id, motivo, erro, extras)
            atual = self._estado(novo_id)
            return SAIDA_RECUSADA, {**extras, "resultado": "falhou", "acao": "iniciar", "replay_id": novo_id,
                                    "motivo": motivo, "replay": estado_json(atual)}, (
                f"recusada: a preparação não confere ({motivo}); a reprodução {novo_id} foi registrada em falhou e "
                "nenhum iniciar foi pedido")
        codigo, dados, mensagem = self.pedir("iniciar", novo_id, aguardar_s=aguardar_s, dados_extras=extras)
        return codigo, dados, f"reprodução criada: {novo_id} (preparação {preparation_id})\n{mensagem}"


def listar_execucoes(engine, limite: int) -> list[tuple[EstadoReproducao, datetime]]:
    """As execuções (`v_replay_estado`) com o instante de criação (transição de `revision` 0), da mais recente."""
    import sqlalchemy as sa

    from src.persistence.postgres import tabelas
    from src.persistence.postgres.replay import V_REPLAY_ESTADO

    v, t = V_REPLAY_ESTADO, tabelas.replay_transitions
    consulta = (sa.select(*v.c, t.c.em.label("criada_em"))
                .join(t, sa.and_(t.c.replay_id == v.c.replay_id, t.c.revision == 0))
                .order_by(t.c.em.desc(), v.c.replay_id.desc()).limit(limite))
    with engine.connect() as conexao:
        linhas = conexao.execute(consulta).mappings().all()
    campos = [campo.name for campo in dataclasses.fields(EstadoReproducao)]
    return [(EstadoReproducao(**{campo: linha[campo] for campo in campos}), linha["criada_em"]) for linha in linhas]


# --------------------------------------------------------------------------------------------------
# Linha de comando


def _relatar(resultado: dict, mensagem: str, *, erro: bool = False) -> None:
    print(mensagem, file=sys.stderr if erro else sys.stdout)
    print(json.dumps(resultado, ensure_ascii=False, default=str))


def definida_em(nome: str, variaveis: Mapping[str, str], arquivo_env: Path | None) -> bool:
    """`nome` tem valor não vazio no ambiente ou no `.env`; os padrões só entram quando nenhum o define."""
    if (variaveis.get(nome) or "").strip():
        return True
    arquivo = ARQUIVO_ENV_PADRAO if arquivo_env is None else Path(arquivo_env)
    return arquivo.is_file() and bool((ler_arquivo_env(arquivo).get(nome) or "").strip())


def _erro_do_banco(erro: BaseException) -> dict:
    """Tipo e SQLSTATE de um erro do banco, sem a mensagem do servidor (que pode citar dados)."""
    original = getattr(erro, "orig", None) or erro
    return {"tipo": type(original).__name__, "sqlstate": getattr(original, "sqlstate", None)}


def _segundos(texto: str) -> float:
    valor = float(texto)
    if not valor >= 0:
        raise argparse.ArgumentTypeError("deve ser um número de segundos >= 0")
    return valor


def _analisar(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Controle do replay pelo operador da demonstração (TOP-07, DEC-042).")
    comandos = parser.add_subparsers(dest="comando", required=True)
    for acao, ajuda in (("iniciar", "nova reprodução sobre a preparação importada (ou --replay-id pendente)"),
                        ("pausar", "pausa a reprodução ativa (processa o tick devido e congela o tempo)"),
                        ("retomar", "retoma a reprodução pausada"),
                        ("encerrar", "encerra a reprodução (estado terminal encerrada; não é falha)")):
        sub = comandos.add_parser(acao, help=ajuda)
        sub.add_argument("--replay-id", default=None)
        sub.add_argument("--aguardar", type=_segundos, default=0.0, metavar="S",
                         help="espera até S segundos pela aplicação do comando pelo worker")
        sub.add_argument("--operador", default=OPERADOR_PADRAO, help="quem pede (gravado em solicitado_por)")
        if acao == "iniciar":
            sub.add_argument("--cenario", default=None, help=f"cenário da preparação (padrão {CENARIO_PADRAO})")
            sub.add_argument("--preparacao", type=Path, default=None, help="diretório do artefato da preparação")
    status = comandos.add_parser("status", help="estado da reprodução e do processamento")
    status.add_argument("--replay-id", default=None)
    listar = comandos.add_parser("listar", help="as reproduções, da mais recente")
    listar.add_argument("--limite", type=int, default=20)
    args = parser.parse_args(argv)
    if args.comando == "iniciar" and args.replay_id is not None and (args.cenario or args.preparacao):
        parser.error("iniciar: --replay-id não se combina com --cenario/--preparacao")
    return args


def main(argv: Sequence[str] | None = None, *, ambiente: Mapping[str, str] | None = None,
         arquivo_env: Path | None = None, esperar: Callable[[float], None] = time.sleep,
         relogio_espera: Callable[[], float] = time.monotonic, raiz_preparacoes: Path = DIRETORIO_PREPARACOES) -> int:
    args = _analisar(argv)
    variaveis = dict(os.environ if ambiente is None else ambiente)
    resultado: dict = {"resultado": "erro", "comando": args.comando}
    try:
        for nome, padrao in (("AQUAGRAPH_DB_USUARIO", USUARIO_PADRAO), ("AQUAGRAPH_DB_PAPEL", PAPEL_PADRAO)):
            if not definida_em(nome, variaveis, arquivo_env):
                variaveis[nome] = padrao
        config = carregar_configuracao(variaveis, arquivo_env)
    except ValueError as erro:
        _relatar(resultado, f"erro de configuração: {erro}", erro=True)
        return SAIDA_ERRO
    if config.persistencia != "postgres" or config.banco is None:
        _relatar(resultado, "erro: o controle do replay exige AQUAGRAPH_PERSISTENCIA=postgres", erro=True)
        return SAIDA_ERRO
    banco = dataclasses.replace(config.banco, sem_pool=True)
    if banco.usuario in USUARIOS_PROIBIDOS:
        _relatar(resultado, f"erro: {banco.usuario} é superusuário; a ferramenta usa {USUARIO_PADRAO} com o papel "
                            f"{PAPEL_PADRAO} (DEC-026, item 4)", erro=True)
        return SAIDA_ERRO
    if banco.usuario == LOGIN_WEB_APP:
        _relatar(resultado, f"erro: {LOGIN_WEB_APP} é o login do Web App, que só lê (DEC-042, item 3); a ferramenta "
                            f"usa {USUARIO_PADRAO} com o papel {PAPEL_PADRAO}", erro=True)
        return SAIDA_ERRO
    resultado.update(banco=banco.nome, schema=banco.schema, usuario=banco.usuario, papel=banco.papel)

    import psycopg
    import sqlalchemy as sa

    from src.bootstrap import criar_contexto
    from src.persistence.postgres.engine import diagnosticar_conexao

    motivo = diagnosticar_conexao(banco, aplicacao=APLICACAO)
    if motivo is not None:
        _relatar(resultado, f"erro: PostgreSQL indisponível ({banco.host}:{banco.porta}/{banco.nome}): {motivo}",
                 erro=True)
        return SAIDA_ERRO
    contexto = criar_contexto(dataclasses.replace(config, banco=banco), aplicacao=APLICACAO)
    repos = contexto.repos
    try:
        with repos.engine.connect() as conexao:
            migrado = conexao.execute(sa.text("SELECT to_regclass('v_status_sistema')")).scalar_one()
        if migrado is None:
            _relatar(resultado, f"erro: o schema {banco.schema} de {banco.nome} não tem a revisão 0002a_status_sistema; "
                                "execute antes: PY -B -m alembic -c alembic.ini upgrade head", erro=True)
            return SAIDA_ERRO
        controle = ControleReplay(repos, ReplayService(repos, regras=contexto.regras),
                                  solicitado_por=getattr(args, "operador", OPERADOR_PADRAO), esperar=esperar,
                                  relogio_espera=relogio_espera)
        try:
            if args.comando == "status":
                codigo, dados, mensagem = controle.status(args.replay_id)
            elif args.comando == "listar":
                codigo, dados, mensagem = controle.listar(args.limite)
            elif args.comando == "iniciar":
                codigo, dados, mensagem = controle.iniciar(cenario=args.cenario, preparacao=args.preparacao,
                                                           replay_id=args.replay_id, aguardar_s=args.aguardar,
                                                           raiz=raiz_preparacoes)
            else:
                codigo, dados, mensagem = controle.pedir(args.comando, args.replay_id, aguardar_s=args.aguardar)
        except Recusado as recusa:
            resultado.update(recusa.dados, resultado=recusa.resultado)
            _relatar(resultado, f"recusada: {recusa}", erro=True)
            return SAIDA_RECUSADA
        resultado.update(dados)
        _relatar(resultado, mensagem, erro=codigo != SAIDA_OK)
        return codigo
    except (sa.exc.DBAPIError, psycopg.Error) as erro:
        detalhe = _erro_do_banco(erro)
        resultado.update(banco_erro=detalhe)
        _relatar(resultado, f"erro do banco ({detalhe['tipo']}, SQLSTATE {detalhe['sqlstate']}) como "
                            f"{banco.usuario} com o papel {banco.papel}", erro=True)
        return SAIDA_ERRO
    finally:
        repos.fechar()


if __name__ == "__main__":
    sys.exit(main())
