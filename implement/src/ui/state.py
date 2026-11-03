"""TUI-02 (cap. 4 §4.4.1, §4.4.6 e §4.6.1; cap. 2 §2.5.8 e §2.7.1): contexto da UI, leitura do replay, chaves de
sessão e conferência da execução local.

Único módulo da UI que importa `src.bootstrap` (teste de arquitetura, regra 4).

- `contexto()`: o `ContextoAplicacao` injetado em `st.session_state["_aquagraph_contexto"]` (só testes) ou o do
  processo, montado uma vez por `criar_contexto` (`st.cache_resource`) com a configuração do ambiente — no Web App,
  o login `aquagraph_app_login`, sem papel, definido pelo lançador (`tools/aquagraph_dev.ps1 -Componente app`).
- `leitura_replay(ctx)`: um `ReplayService` montado **só** com a porta de leitura (`ReplayReadRepository`,
  `repos.replay_leitura`) e os sinais de vida (`repos.heartbeats`): sem `repos.replay` nem `repos.tarefas`, nenhum
  comando (`liberar`, `aplicar_controle`, `pedir`) é possível a partir da interface (DEC-015, DEC-041, DEC-042).
- `consultar_reproducao()`: o view-model da faixa a partir de `estado_operacional()` — só consulta.
- `exigir_execucao_local()`: para a página com `st.error` + `st.stop()` se o processo não roda a partir de
  `implement/` (o Streamlit só lê `<cwd>/.streamlit/config.toml`) ou se, no perfil `dev`, o servidor não escuta só
  em loopback. Sem shim de `sys.path` (DEC-024): `python -m streamlit` põe `implement/` no caminho.
"""

from pathlib import Path

import streamlit as st

from src.bootstrap import ContextoAplicacao, criar_contexto
from src.config import RAIZ, carregar_configuracao
from src.services.replay_service import ReplayService
from src.ui.components import replay_bar, textos
from src.ui.components.vm import ReproducaoVM


APLICACAO = "aquagraph-app"
"""`application_name` das conexões do Web App."""

ENDERECOS_LOOPBACK = frozenset({"127.0.0.1", "localhost", "::1"})

# Chaves de estado de sessão (cap. 4 §4.4.6). As demais (seleção, mapa, camadas, abas, diálogo, Tela 2) entram com as
# fatias que as usam.
CHAVE_CONTEXTO = "_aquagraph_contexto"           # ContextoAplicacao injetado — só testes (cap. 2 §2.8.2)


@st.cache_resource(show_spinner=False)
def _contexto_do_processo() -> ContextoAplicacao:
    """Contexto do processo do Web App (um por processo; o engine não conecta ao nascer)."""
    return criar_contexto(carregar_configuracao(), aplicacao=APLICACAO)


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


def consultar_reproducao() -> ReproducaoVM:
    """View-model da faixa a partir de `ReplayService.estado_operacional()` (cap. 4 §4.4.2)."""
    return replay_bar.vm_reproducao(leitura_replay(contexto()).estado_operacional())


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


def exigir_execucao_local() -> None:
    """Para a página com uma mensagem clara quando a execução não é a local suportada (cap. 4 §4.6.1)."""
    problema = problema_execucao_local(cwd=Path.cwd(), endereco=None, perfil="teste")   # 1º: a pasta
    if problema is None:
        try:
            perfil = contexto().config.perfil
        except Exception:                                   # configuração ilegível: a faixa mostra a falha depois
            perfil = None
        problema = problema_execucao_local(cwd=Path.cwd(), endereco=st.get_option("server.address"), perfil=perfil)
    if problema is not None:
        st.error(problema, icon=":material/error:")
        st.stop()
