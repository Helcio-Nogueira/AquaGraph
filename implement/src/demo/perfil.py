"""DF-01 (DEC-054; cap. 2 §2.5.8; docs/plano/06-demo-frontend.md §6.1): montagem do perfil `demo`.

`criar_perfil_demo(config, regras, relogio=…)` devolve os serviços da base que a raiz de composição
(`src/bootstrap.py`, o único importador de `src.demo`) põe no `ContextoAplicacao` quando
`AQUAGRAPH_PERSISTENCIA=demo`: `consulta` (`NetworkQueryService`), `alertas` (`AlertService`), `hidraulica`
(`HydraulicDataService`), `telemetria` (`SimulatedTelemetryService`) e `replay` (`RelogioDemonstracao`:
`LeituraReproducao` + `ControleDemonstracao`). Sem PostgreSQL, worker nem Ollama.

Os dados (preparação `reference-v1`, topologia Net3 e catálogo sintético) são carregados uma vez por processo e
compartilhados; cada perfil tem o seu relógio de demonstração, que **inicia ao ser criado** (amostra 0 no instante do
relógio injetado), na velocidade de `config.demo_s_por_amostra`. As interfaces de investigação, cenários, sensores F06,
priorização, registro de campo, detecção, assistente e integração entram nos passos DF-04 a DF-08, cada um com o seu
serviço demo (`docs/plano/06-demo-frontend.md` §6.3).
"""

from dataclasses import dataclass

from src.config import Configuracao, Regras
from src.demo.dados import DadosDemo, carregar_dados_demo
from src.demo.relogio import RelogioDemonstracao
from src.demo.servicos import AlertasDemo, ConsultaRedeDemo, DadosHidraulicosDemo, TelemetriaDemo, montar_servicos


@dataclass(frozen=True, kw_only=True)
class PerfilDemo:
    dados: DadosDemo
    consulta: ConsultaRedeDemo
    alertas: AlertasDemo
    hidraulica: DadosHidraulicosDemo
    telemetria: TelemetriaDemo
    replay: RelogioDemonstracao


def criar_perfil_demo(config: Configuracao, regras: Regras, *, relogio) -> PerfilDemo:
    """Serviços da base do perfil `demo` sobre `config.preparacao`, com o relógio de demonstração em `relogio`."""
    if config.persistencia != "demo":
        raise ValueError(f"criar_perfil_demo exige AQUAGRAPH_PERSISTENCIA=demo, obtido {config.persistencia!r}")
    dados = carregar_dados_demo(config.preparacao)
    replay = RelogioDemonstracao(dados.preparacao, relogio=relogio, regras=regras,
                                 segundos_por_amostra=config.demo_s_por_amostra)
    consulta, alertas, hidraulica, telemetria = montar_servicos(dados, replay, regras)
    return PerfilDemo(dados=dados, consulta=consulta, alertas=alertas, hidraulica=hidraulica, telemetria=telemetria,
                      replay=replay)
