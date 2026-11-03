# 6. Marco MF — Front-end completo em modo demonstração

> Decisão do usuário (2026-11-03): interromper o back-end no M2 e construir **agora o front-end de
> tudo o que o produto terá**, para rodar uma demonstração do software completo. O back-end continua
> depois, do ponto registrado no `PROJECT_STATE.md`. Registro formal: DEC-054 em `docs/decisoes.md`.

## 6.1 Objetivo e princípio

Mostrar o AquaGraph inteiro, Tela 1 e Tela 2, com o fluxo Detecta → Localiza → Investiga → Prioriza →
Aprende, rodando localmente **sem PostgreSQL, worker nem Ollama**, com um único comando.

A demo não é uma maquete descartável. A UI é a definitiva (cap. 4) e consome **interfaces de serviço**
(cap. 2 §2.5.5). Nesta fase, essas interfaces são implementadas pelo **perfil `demo`** (`src/demo/`);
cada marco de back-end posterior troca a implementação demo pela real, sem reescrever telas.

Regras inegociáveis (AGENTS.md §2 regras 8–10):
- **Hidráulica do replay:** usa os resultados reais Net3/WNTR já preparados
  (`implement/data/prepared/net3/reference-v1`), com o selo `Simulado — Net3/WNTR`.
- **Cadastro complementar, sensores, ocorrências, ranking, laudos, detecções e integração:** são sintéticos,
  determinísticos (semente fixa) e ancorados nos elementos Net3 do catálogo de fixtures do cap. 3 §3.5
  (ramal `N-141→T-149→N-143→T-151→N-15`, `OCO-2026-001`, sensores `S-…`). Levam o selo
  `Sintético — dado demonstrativo`.
- **Resultados de cenário (Tela 2) e respostas do assistente sem o motor real:** têm o selo `ILUSTRATIVO`
  e o aviso de que o cálculo oficial entra no M8 (motor WNTR) ou no M16 (F09).
- **Modo demonstração:** é visível na faixa de reprodução. Nenhum número aparece sem unidade e sem origem.
- **Fronteira da UI:** os componentes visuais só formatam view-models; regras e números vêm do serviço,
  aqui o demo (AGENTS §3.1).

## 6.2 Como rodar (alvo do marco)

```powershell
cd implement
.\tools\demo.ps1          # ou: $env:AQUAGRAPH_PERSISTENCIA='demo'; & $py -B -m streamlit run src/ui/app.py --server.address 127.0.0.1
```

## 6.3 Passos (cada passo = executor + revisor independente + 1 commit)

| Passo | ID | Commit | Entrega | Pronto quando |
|---|---|---|---|---|
| 0 | DF-00 | `docs(plano)` | Este capítulo, DEC-054 e o ponto de parada do back-end no `PROJECT_STATE.md` | Documentos coerentes; a retomada do back-end está descrita |
| 1 | DF-01 | `feat(demo)` | **Interfaces de serviço da base e perfil `demo`.** Protocolos e DTOs imutáveis que as telas consomem, só os da base (cap. 2 §2.5.5 e §2.5.1; cap. 4 §4.4.3 e §4.6): consulta de rede (`NetworkQueryService`: topologia Net3 com coordenadas de desenho do `.inp`, atributos do modelo e cadastro complementar com lacunas), alertas e os 3 KPIs + banner do setor (`AlertService`), dados hidráulicos até o cursor (`HydraulicDataService`), telemetria simulada (`SimulatedTelemetryService`), sensores (status, última comunicação, atualidade em tempo simulado) e o estado da reprodução (`LeituraReproducao`, `ControleDemonstracao`); `src/demo/` com o catálogo sintético determinístico (semente fixa, fixtures do cap. 3 §3.5); replay da `reference-v1` em memória com relógio de demonstração (1 amostra por minuto, velocidade configurável por `AQUAGRAPH_DEMO_S_POR_AMOSTRA`, compartilhado entre sessões, F5 não avança; pausa, retomada e reinício pelo operador da demo); perfil `demo` (`AQUAGRAPH_PERSISTENCIA=demo`) na raiz de composição e na casca da TUI-02. As interfaces de investigação, cenários, sensores F06, priorização, registro de campo, detecção, assistente e integração entram nos passos DF-04 a DF-08, cada um com o seu serviço demo | Testes do provedor: determinismo, rótulos de proveniência, nada além do cursor, contagens coerentes com o catálogo, relógio da demo (pausa e F5); AppTest da casca no perfil demo; `test_arquitetura` atualizado e verde |
| 2 | DF-02 | `feat(ui)` | **Fundação visual completa** (TUI-03 + achados de UX B1–B5 da revisão do M2): textos canônicos, view-models, selos, chip de status, cartões de KPI, banner, estados, tabela, formatação pt-BR; faixa de reprodução **em uma linha**; painel "Controle da demonstração" (pausar, retomar, reiniciar e velocidade da demo, pelo `ControleDemonstracao`) só com `AQUAGRAPH_MODO_OPERADOR=1` no perfil `demo` | `test_ui_components` verde; capturas mostram a faixa numa linha; B1–B5 resolvidos |
| 3 | DF-03 | `feat(ui)` | **Tela 1: mapa e detalhes (F02, F03).** Mapa pydeck `OrthographicView` sem mapa-base, com camadas (Pressão, Vazão, Cadastro, Prioridade), sobreposições (Alertas, Sensores, Candidatos), legenda e seleção sincronizada com lista; banner e 3 KPIs; painel de detalhes por tipo (trecho, nó, sensor, ocorrência) com série até o cursor | AppTest das interações; topo do mapa ≤ 380 px em 1366×768; captura conferida |
| 4 | DF-04 | `feat(ui)` | **Tela 1: abas Detecta, Localiza e investiga, Pendências de integração (F02, F10, F04, F01).** Interfaces e serviços demo da investigação (`OccurrenceInvestigationService`), da detecção (`LeakDetectionService`) e da integração (`DataIntegrationService`); alertas; detector F10 com o expansor experimental; ocorrência com hipóteses, evidências a favor/contra/ausentes, candidatos no mapa e "Investigar no simulador"; relatório de integração (sem vínculo, conflitos, quarentena) | AppTest; abas fechadas não chamam serviço; captura conferida |
| 5 | DF-05 | `feat(ui)` | **Tela 1: abas Prioriza e Aprende (F07, F08).** Interfaces e serviços demo da priorização (`PriorityCalculationService`, camada `prioridade` do mapa) e do registro de campo (`FieldResultService`); fila preventiva com fatores explicáveis, incerteza e selo "não validado"; camada de prioridade; diálogo "Registrar Resultado de Campo", em que o laudo muda o estado da ocorrência na demo; histórico de registros | AppTest do ciclo completo Detecta → Aprende; captura conferida |
| 6 | DF-06 | `feat(ui)` | **Tela 2, modo 1: cenários (F05).** Interface e serviço demo dos cenários (`SimulationService`, `ILUSTRATIVO` sem o motor real); referência até o cursor; criar cenário (demanda, vazamento/emissor, fechar tubulação, bomba); pendente → Executar ou Carregar ilustrativo; ΔP/ΔQ em gráfico e no mapa; parecer técnico; contexto vindo de "Investigar no simulador" | AppTest; resultado `ILUSTRATIVO` rotulado; a Tela 1 não muda |
| 7 | DF-07 | `feat(ui)` | **Tela 2, modo 2: sensores (F06).** Interface e serviço demo da avaliação de sensores (`SensorEvaluationService`); sensor virtual em nó ou trecho; ganho e "sem ganho"; pares discriminados; mapa | AppTest; captura conferida |
| 8 | DF-08 | `feat(ui)` | **Transversais.** Interface e serviço demo do assistente (respostas pré-definidas rotuladas); assistente F09 (diálogo; desligado = nada aparece; demo = respostas pré-definidas rotuladas; Ollama fora = "Assistente indisponível no momento"); popover "Fontes de dados"; passagem de contexto entre as telas | AppTest das três situações do assistente |
| 9 | DF-09 | `feat(demo)` | **Demo pronta.** `tools/demo.ps1`; seção "Como rodar a demo" no `implement/README.md`; roteiro de demonstração (`docs/roteiro-demo.md`); capturas de todas as telas em `implement/reports/evidencias/MF/`; revisão UX independente final com correções | Demo sobe com um comando; roteiro executado; capturas conferidas; suíte verde; push |

## 6.4 Relação com o plano original (para o back-end depois)

- **UI antecipada:** a demo antecipa as partes de UI de TUI-03…TUI-07, T02-xx (UI), T03-xx (UI), T04-xx
  (UI), T05-xx (UI), T06-xx (UI), T07-xx (UI), T08-04 e a UI da F09/F10. Ao retomar cada marco, a tarefa
  de UI correspondente vira "ligar a tela existente ao serviço real e trocar os rótulos `Sintético`/
  `ILUSTRATIVO` pelos reais", e não "construir a tela".
- **Interfaces:** as interfaces criadas na DF-01 seguem o cap. 2 §2.5.5. Se um marco de back-end precisar
  mudá-las, a mudança é síncrona na UI, nos testes e no demo (AGENTS §3.7).
- **Perfil `demo`:** continua existindo depois do back-end como "modo demonstração offline", sempre rotulado.
- **Achados da revisão do M2, parte B:** os de UX (B1–B5) são resolvidos na DF-02. Os de logs e documentação
  (B6–B10) continuam na REV-M2.b quando o back-end for retomado.

## 6.5 Retomada do back-end (ordem)

1. Revisão independente do commit `8cc6eba` (REV-M2.a), que foi interrompida.
2. REV-M2.b só com B6–B10 (B1–B5 já resolvidos pela DF-02).
3. FECHA-M2 (demonstração com processos reais, aceite, relatório) e push.
4. M3 em diante, conforme `docs/plano/05-marcos.md` §5.6, adaptando as tarefas de UI conforme a §6.4.

## 6.6 Encerramento do MF (2026-11-03): atalho visual

A pedido do usuário ("era pra ser só o visual... não é pra demorar"), DF-01..DF-03 foram feitos com o processo completo
(executor, revisor e commit). O restante — abas Detecta, Localiza e investiga, Prioriza, Aprende e Pendências de
integração na Tela 1; a Tela 2 (cenários e sensores); o assistente F09 e o `tools/demo.ps1` — foi feito **só como
visual**. Os dados vêm de conteúdo estático rotulado em `implement/src/ui/vitrine/` (`tela1.py`, `tela2.py`), sem
interfaces de serviço novas nem revisor independente. A verificação foi feita com os testes de UI, de arquitetura
e da demo, mais capturas em `implement/reports/evidencias/MF/visual/`. Os passos DF-04..DF-09 da §6.3 ficam
substituídos por esse atalho. Ao retomar o back-end, cada feature troca a sua parte da vitrine pelo serviço real
(§6.4) e apaga os dados estáticos correspondentes.
