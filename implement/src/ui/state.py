"""TUI-02 (cap. 4 §4.4.1, §4.4.6 e §4.6.1; cap. 2 §2.5.8 e §2.7.1): contexto da UI, leitura do replay, chaves de
sessão e conferência da execução local.

Único módulo da UI que importa `src.bootstrap` (teste de arquitetura, regra 4).

- `contexto()`: o `ContextoAplicacao` injetado em `st.session_state["_aquagraph_contexto"]` (só testes) ou o do
  processo, montado uma vez por `criar_contexto` (`st.cache_resource`) com a configuração do ambiente. No perfil de
  persistência `postgres`, o usuário e o papel **não** vêm do ambiente nem do `.env` (REV-M2.a, achado A1):
  `configuracao_do_web_app` fixa o login `aquagraph_app_login`, sem papel (cap. 2 §2.6.4; DEC-026), seja qual for o
  `AQUAGRAPH_DB_USUARIO`/`AQUAGRAPH_DB_PAPEL` — com o `.env` do `.env.example` (`aquagraph_dev`), o comando documentado
  `python -B -m streamlit run src/ui/app.py` conectava como o dono.
- `problema_sessao_web_app(ctx)`: depois de conectar, confere a sessão — `session_user` e `current_user` iguais ao
  login, `current_setting('role') = 'none'` e `NOT pg_has_role(session_user, 'aquagraph_dev', 'MEMBER')` (o
  superusuário também é "membro" do dono) — pelo `engine` do contexto, só com `connect()`/`exec_driver_sql` (como a
  trava do agendador: a UI não importa `sqlalchemy`); `exigir_execucao_local()` para a página com `st.error` se a
  sessão não for essa. Banco indisponível não para a página: a faixa mostra a falha (CA-042).
- `leitura_replay(ctx)`: um `ReplayService` montado **só** com a porta de leitura (`ReplayReadRepository`,
  `repos.replay_leitura`) e os sinais de vida (`repos.heartbeats`): sem `repos.replay` nem `repos.tarefas`, nenhum
  comando (`liberar`, `aplicar_controle`, `pedir`) é possível a partir da interface (DEC-015, DEC-041, DEC-042).
- `servico_reproducao(ctx)` (DF-01): a leitura da reprodução que a faixa consome (`LeituraReproducao`) — no perfil
  `demo`, o relógio de demonstração do processo (`ctx.replay`, compartilhado entre sessões; DEC-054); nos perfis
  `memoria` e `postgres`, o `ReplayService` só de leitura acima.
- `consultar_reproducao()`: o view-model da faixa a partir de `estado_operacional()` — só consulta.
- `registrar_renderizado()` (DF-03): grava em `ag_cursor_renderizado` a chave `(cursor, estado, processamento)` do
  snapshot que a página vai desenhar (a faixa refaz a página quando ela muda; `replay_bar.deve_reexecutar`).
- `controle_demonstracao(ctx)` (DF-02; DEC-042): o `ControleDemonstracao` do contexto **só** com
  `AQUAGRAPH_MODO_OPERADOR=1` na partida (`ctx.config.modo_operador`) e no perfil `demo`; senão None, e a casca não
  desenha painel nenhum (avaliadores só leem). `aplicar_controle`/`ajustar_velocidade`: os callbacks do painel, que
  chamam **o serviço** (`pausar`, `retomar`, `reiniciar`, `ajustar_velocidade`); a UI nunca mexe no relógio por conta
  própria. Comando fora de hora (o estado mudou entre o desenho e o clique) é recusado pelo serviço sem efeito e vira
  um aviso (`st.toast`). Nos perfis `memoria` e `postgres`, o painel do operador (tarefas `controle_replay`) é da
  TUI-04.
- `exigir_execucao_local()`: para a página com `st.error` + `st.stop()` se o processo não roda a partir de
  `implement/` (o Streamlit só lê `<cwd>/.streamlit/config.toml`) ou se, no perfil `dev`, o servidor não escuta só
  em loopback. Sem shim de `sys.path` (DEC-024): `python -m streamlit` põe `implement/` no caminho.
"""

from dataclasses import replace
import logging
from pathlib import Path

import streamlit as st

from src.bootstrap import ContextoAplicacao, criar_contexto
from src.config import RAIZ, Configuracao, carregar_configuracao
from src.services.replay_service import ControleDemonstracao, LeituraReproducao, ReplayService
from src.ui.components import replay_bar, textos
from src.ui.components.vm import ControleVM, ReproducaoVM


APLICACAO = "aquagraph-app"
"""`application_name` das conexões do Web App."""

OPERADOR_UI = "operador (painel da demonstração)"
"""`solicitado_por` dos comandos do painel "Controle da demonstração" (log `demo.controle`)."""
COMANDOS_DO_PAINEL = frozenset({"pausar", "retomar", "reiniciar"})
"""Métodos de `ControleDemonstracao` que os botões do painel chamam (a velocidade tem callback próprio)."""

LOGIN_WEB_APP = "aquagraph_app_login"
"""O único login do Web App no perfil `postgres`: membro só de `aquagraph_app`, sem `SET ROLE` (cap. 2 §2.6.4)."""
DONO = "aquagraph_dev"
"""Dono dos objetos (migrações): a sessão do Web App não pode ser membro dele."""
CONSULTA_SESSAO = (f"SELECT session_user, current_user, current_setting('role'), "
                   f"pg_has_role(session_user, '{DONO}', 'MEMBER')")

ENDERECOS_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})

log = logging.getLogger("aquagraph.ui")

# Chaves de estado de sessão (cap. 4 §4.4.6). DF-03: as da seleção, do mapa e das camadas ficam em
# `components/sector_sync.py` (`ag_selecao`, `ag_mapa_versao`, `ag_mapa_alvo`, `ag_camada`, `ag_sobreposicoes`,
# `ag_busca`) e as do snapshot e do diálogo em `components/replay_bar.py` (`ag_cursor_renderizado`, `ag_dialogo`):
# os componentes não importam este módulo. Abas, diálogo e Tela 2 entram com as fatias que os usam.
CHAVE_CONTEXTO = "_aquagraph_contexto"           # ContextoAplicacao injetado — só testes (cap. 2 §2.8.2)


def configuracao_do_web_app(config: Configuracao) -> Configuracao:
    """No perfil `postgres`, a configuração com o login do Web App e sem papel; nos demais, a mesma."""
    if config.persistencia != "postgres" or config.banco is None:
        return config
    return replace(config, banco=replace(config.banco, usuario=LOGIN_WEB_APP, papel=None))


@st.cache_resource(show_spinner=False)
def _contexto_do_processo() -> ContextoAplicacao:
    """Contexto do processo do Web App (um por processo; o engine não conecta ao nascer)."""
    return criar_contexto(configuracao_do_web_app(carregar_configuracao()), aplicacao=APLICACAO)


def contexto() -> ContextoAplicacao:
    """O contexto injetado pelos testes ou, sem ele, o do processo."""
    injetado = st.session_state.get(CHAVE_CONTEXTO)
    return injetado if injetado is not None else _contexto_do_processo()


class _SoLeituraReplay:
    """Repositórios que a UI usa para o replay: só a leitura restrita ao cursor e os sinais de vida."""

    def __init__(self, repos) -> None:
        self.replay_leitura = repos.replay_leitura
        self.heartbeats = repos.heartbeats


def leitura_replay(ctx: ContextoAplicacao) -> ReplayService:
    """`ReplayService` só de leitura: `estado_ativo()` e `estado_operacional()`; os comandos falham por falta de
    `repos.replay`/`repos.tarefas`. O relógio do contexto só mede a idade do sinal do worker."""
    return ReplayService(_SoLeituraReplay(ctx.repos), relogio=ctx.relogio, regras=ctx.regras)


def servico_reproducao(ctx: ContextoAplicacao) -> LeituraReproducao:
    """A leitura da reprodução da faixa: a do perfil `demo` (`ctx.replay`, relógio de demonstração do processo) ou,
    sem ela, o `ReplayService` só de leitura (perfis `memoria` e `postgres`)."""
    return ctx.replay if ctx.replay is not None else leitura_replay(ctx)


def consultar_reproducao() -> ReproducaoVM:
    """View-model da faixa a partir de `estado_operacional()` (cap. 4 §4.4.2); no perfil `demo`, com a velocidade do
    relógio de demonstração (`ControleDemonstracao.segundos_por_amostra`)."""
    servico = servico_reproducao(contexto())
    segundos = servico.segundos_por_amostra if isinstance(servico, ControleDemonstracao) else None
    return replay_bar.vm_reproducao(servico.estado_operacional(), segundos_por_amostra=segundos)


def registrar_renderizado() -> tuple[int, str, str] | None:
    """DF-03 (cap. 4 §4.4.6 e §4.6.7): no início da execução da página, grava em `ag_cursor_renderizado` a chave
    `(cursor, estado, processamento)` do snapshot que a página vai desenhar e a devolve (para
    `replay_bar.observar_reproducao(…, renderizado=…)`); None se a consulta falhar (a faixa mostra a falha)."""
    try:
        chave = replay_bar.chave_renderizada(consultar_reproducao())
    except Exception:                                       # noqa: BLE001 — a faixa mostra a falha (CA-042)
        st.session_state.pop(replay_bar.CHAVE_RENDERIZADO, None)
        return None
    st.session_state[replay_bar.CHAVE_RENDERIZADO] = chave
    return chave


def controle_demonstracao(ctx: ContextoAplicacao | None = None) -> ControleDemonstracao | None:
    """O controle da demonstração para o painel do operador, ou None (sem modo operador, fora do perfil `demo` ou com
    a configuração ilegível — nesse caso a faixa mostra a falha, CA-042)."""
    if ctx is None:
        try:
            ctx = contexto()
        except Exception:                                   # noqa: BLE001 — a faixa mostra a falha
            return None
    if not ctx.config.modo_operador or not isinstance(ctx.replay, ControleDemonstracao):
        return None
    return ctx.replay


def consultar_controle(controle: ControleDemonstracao) -> ControleVM:
    """View-model do painel: o estado corrente da reprodução (que decide as ações oferecidas) e as velocidades do
    serviço de controle."""
    return replay_bar.vm_controle(servico_reproducao(contexto()).estado_operacional(),
                                  velocidade=controle.segundos_por_amostra, velocidades=controle.velocidades)


def aplicar_controle(acao: str, controle: ControleDemonstracao | None = None) -> bool:
    """Callback do painel: `pausar`, `retomar` ou `reiniciar`, sempre pelo serviço. Devolve se o comando valeu."""
    controle = controle_demonstracao() if controle is None else controle
    if controle is None or acao not in COMANDOS_DO_PAINEL:
        return False
    try:
        resultado = getattr(controle, acao)(solicitado_por=OPERADOR_UI)
    except ValueError:                                      # o estado mudou entre o desenho e o clique
        st.toast(textos.CONTROLE_RECUSADO, icon=":material/info:")
        return False
    # o aviso diz o estado que o serviço devolveu (ex.: "Pausar" no fim da série conclui, não pausa)
    aviso = textos.CONTROLE_REINICIADA if acao == "reiniciar" else textos.ESTADOS_REPRODUCAO[resultado.state]
    st.toast(aviso, icon=":material/check_circle:")
    return True


def ajustar_velocidade(segundos: int, controle: ControleDemonstracao | None = None) -> bool:
    """Callback do seletor de velocidade do painel, pelo serviço (`ControleDemonstracao.ajustar_velocidade`)."""
    controle = controle_demonstracao() if controle is None else controle
    if controle is None:
        return False
    try:
        controle.ajustar_velocidade(segundos, solicitado_por=OPERADOR_UI)
    except ValueError:
        st.toast(textos.CONTROLE_RECUSADO, icon=":material/info:")
        return False
    st.toast(textos.CONTROLE_VELOCIDADE_AJUSTADA.format(segundos=segundos), icon=":material/check_circle:")
    return True


def _mesma_pasta(a: Path, b: Path) -> bool:
    try:
        return a.resolve().samefile(b.resolve())
    except OSError:
        return False


def problema_execucao_local(*, cwd: Path, endereco: str | None, perfil: str | None) -> str | None:
    """Motivo para não servir a interface, ou None. `perfil` None (configuração ilegível) conta como `dev`."""
    if not (cwd / ".streamlit" / "config.toml").is_file() or not _mesma_pasta(cwd, RAIZ):
        return textos.EXECUCAO_FORA_DE_IMPLEMENT
    if perfil in (None, "dev") and (endereco or "").strip() not in ENDERECOS_LOOPBACK:
        return textos.ENDERECO_FORA_DO_LOOPBACK.format(endereco=(endereco or "").strip() or "todas as interfaces")
    return None


def problema_da_sessao(usuario: str, atual: str, papel: str, membro_do_dono: bool) -> str | None:
    """Motivo para recusar a sessão do banco do Web App (a linha de `CONSULTA_SESSAO`), ou None."""
    if usuario == LOGIN_WEB_APP and atual == LOGIN_WEB_APP and papel == "none" and not membro_do_dono:
        return None
    return textos.LOGIN_WEB_APP_RECUSADO.format(usuario=usuario, papel=papel)


def problema_sessao_web_app(ctx: ContextoAplicacao) -> str | None:
    """Confere, numa conexão do contexto, que o Web App entrou como `aquagraph_app_login` sem papel e sem acesso do
    dono (REV-M2.a, achado A1). None fora do perfil `postgres`, sem `engine` (repositórios de teste) ou com o banco
    indisponível (a faixa mostra a falha; a próxima carga da página confere de novo)."""
    engine = getattr(ctx.repos, "engine", None)
    if ctx.config.persistencia != "postgres" or engine is None:
        return None
    try:
        with engine.connect() as conexao:
            usuario, atual, papel, membro_do_dono = conexao.exec_driver_sql(CONSULTA_SESSAO).one()
            conexao.rollback()
    except Exception as erro:                               # noqa: BLE001 — banco indisponível: não é a sessão errada
        log.warning("sessão do Web App não conferida", extra={"evento": "ui.sessao_nao_conferida",
                                                              "erro": type(erro).__name__})
        return None
    return problema_da_sessao(usuario, atual, papel, bool(membro_do_dono))


def exigir_execucao_local() -> None:
    """Para a página com uma mensagem clara quando a execução não é a local suportada (cap. 4 §4.6.1) ou quando a
    sessão do banco não é a do login do Web App (REV-M2.a, achado A1)."""
    problema = problema_execucao_local(cwd=Path.cwd(), endereco=None, perfil="teste")   # 1º: a pasta
    ctx = None
    if problema is None:
        try:
            ctx = contexto()
            perfil = ctx.config.perfil
        except Exception:                                   # configuração ilegível: a faixa mostra a falha depois
            perfil = None
        problema = problema_execucao_local(cwd=Path.cwd(), endereco=st.get_option("server.address"), perfil=perfil)
    if problema is None and ctx is not None:
        problema = problema_sessao_web_app(ctx)
    if problema is not None:
        st.error(problema, icon=":material/error:")
        st.stop()
