# AquaGraph — Plano Mestre

> Plano para levar o AquaGraph do estado atual até a conclusão, seguindo toda a documentação
> SDD (`AGENTS.md`, `docs/`, `contracts/`, `mocks/` e as specs F01–F10). Elaborado em
> 2026-11-02 em quatro etapas: leitura integral do repositório (10 agentes), verificação
> cruzada (45 conflitos confirmados e 28 decisões reservadas ao PO), linha de base em cinco
> capítulos e revisão adversarial (57 apontamentos tratados).
>
> **Onde estamos agora e qual é o próximo passo:** [PROJECT_STATE.md](PROJECT_STATE.md).

## Como usar este plano

1. Comece sempre pelo [PROJECT_STATE.md](PROJECT_STATE.md): a §1 traz o próximo passo exato.
2. Localize o marco atual em [docs/plano/05-marcos.md](docs/plano/05-marcos.md) §5.6. Cada
   item da lista de passos é **um commit**, e o procedimento comum de todo passo está na §5.5.3.
3. Antes de começar uma tarefa, confira "Preparado" (§5.10.1). Ao terminar, confira "Pronto
   por tarefa" (§5.10.2) e atualize o `PROJECT_STATE.md` no formato da §5.11.
4. O detalhe de cada tema está no capítulo dono do tema:

| Cap. | Arquivo | Conteúdo |
|---|---|---|
| 1 | [docs/plano/01-decisoes.md](docs/plano/01-decisoes.md) | Tabelas das DEC-019..DEC-053 provisórias (§1.4–§1.12; o texto integral de cada DEC está em [docs/decisoes.md](docs/decisoes.md) §2 desde a T00-05): notas nas DECs antigas, parâmetros de `regras-v1.toml`, PNDs novas, itens a verificar, chave → DEC, resumo, matriz "decisão do PO → DEC", C-01..C-45 → DEC e reconciliações |
| 2 | [docs/plano/02-arquitetura.md](docs/plano/02-arquitetura.md) | Árvore alvo de `implement/`, camadas e teste de arquitetura, interfaces Python, esquema PostgreSQL, papéis e privilégios, execução local no Windows e estratégia de testes |
| 3 | [docs/plano/03-contrato-dados.md](docs/plano/03-contrato-dados.md) | Delta do contrato v1→v2, IDs canônicos da Net3, catálogo de fixtures FX-01..FX-22, taxonomia de proveniência, alinhamento temporal, gerador de mocks e regras de validação |
| 4 | [docs/plano/04-visual-telas.md](docs/plano/04-visual-telas.md) | Princípios de design, tokens, tema do Streamlit e CSS, componentes, mapa esquemático em pydeck, wireframes das duas telas, textos canônicos, estados de tela, acessibilidade, testes de UI e capturas |
| 5 | [docs/plano/05-marcos.md](docs/plano/05-marcos.md) | Inventário de tarefas, tarefas novas, marcos M0–M16 passo a passo, rastreabilidade RF → CA → teste, riscos, contingência, definição de pronto e formato de relatório |

> **Natureza deste plano.** As decisões DEC-019..DEC-053 são **provisórias** e aguardam a
> ratificação do PO, Helcio Nogueira (PND-020). Os experimentos citados nos capítulos rodaram
> fora do repositório durante o planejamento e **não contam como evidência versionada**. Cada
> um é reexecutado no repositório pela tarefa correspondente (ex.: TUI-01) antes de ser dado
> como aprovado. Depois da T00-05, o texto integral das DECs passa a viver só em
> `docs/decisoes.md`.

---

## Resumo executivo

> Consolidação e revisão final de 2026-11-02 sobre a branch `feature/mvp-aquagraph` (HEAD `02377f8`, 22 testes verdes). Capítulos: 1 Decisões (DEC-019…DEC-053) · 2 Arquitetura · 3 Contrato v2 e dados · 4 Visual e telas · 5 Marcos e rastreabilidade. No repositório (T00-02), o `PLANO_MESTRE.md` fica curto — este resumo, os marcos e as tarefas e links — e os capítulos 1–4 vão para `docs/plano/`; depois da T00-05, o texto das DECs fica só em `docs/decisoes.md`. As decisões reservadas ao PO entram como provisórias (DEC-019) e aguardam a ratificação de Helcio Nogueira (PND-020); três delas se afastam, na forma, da resolução recomendada pelo verificador e estão declaradas como desvios.

### Escopo de "finalizar" (DEC-053)

- **Etapa A completa:** F01–F08 nas telas "Monitoramento Operacional" e "Simulação e Testes".
- **Etapa B:** cenários da Tela 2 calculados no WNTR, com distinção visível entre calculado e ilustrativo.
- **Infraestrutura local:** PostgreSQL 17.11 dev (já instalado), worker, agendador e reprodução temporal persistente.
- **F10 experimental** (baseline de regras, score não calibrado) e **F09 opcional, por último** (Ollama só com nova confirmação).
- **Implantação só preparada:** artefatos em `deploy/`, sem execução.
- **Fora:** Etapa C (dados reais de concessionária), deploy em VPS, push ou merge na `main`.

### Arquitetura em 10 linhas

1. Monólito modular Python 3.12 com raiz `implement/` (pacote de namespace `src`); venv fora do OneDrive.
2. Três processos do mesmo código: Web App Streamlit 1.66.1, worker e agendador APScheduler 3.11; o PostgreSQL é a fonte canônica.
3. Banco via SQLAlchemy 2.1 Core + psycopg 3.3 (pool pequeno com `pool_pre_ping`, dentro de 17 conexões); migrações Alembic escritas à mão e bootstrap em fases; papéis NOLOGIN; o Web App entra pelo login `aquagraph_app_login`, só lê views e só insere versões de cenário, laudo, intervenção, ocorrência e parecer (RLS).
4. Replay: o agendador registra a tarefa `liberacao_replay` a cada 1 s e o worker libera as amostras numa transação; a UI nunca avança o relógio. `encerrar` leva ao estado terminal `encerrada`, distinto de `falhou`.
5. Nada além do cursor é visível, em três camadas: API dos repositórios, views `security_barrier` e privilégios do papel da aplicação. A terceira é fronteira para o Web App (login próprio também em desenvolvimento) e na VPS; para worker e ferramentas em desenvolvimento, que entram como o dono com `SET ROLE`, ela só valida os GRANTs. Nenhum processo da aplicação recebe a senha do superusuário.
6. Um único `WNTRSimulationAdapter`, com import tardio de `wntr`; os cenários rodam como `AnalyticalTask` num processo filho com limite de tempo.
7. Os cinco motores do contrato são Protocolos em `services/motores.py`, implementados pelos serviços das features; composição em `src/bootstrap.py`.
8. Entidades do contrato v2 gravadas como versões append-only em JSONB; séries, tarefas e integração em tabelas tipadas.
9. UI com mapa esquemático pydeck `OrthographicView` sem mapa-base, acima da dobra em telas de notebook; componentes que só formatam DTOs; textos canônicos em `textos.py`; proveniência uma vez por bloco; diálogos que sobrevivem às liberações do replay.
10. Testes unittest em seis níveis e teste de arquitetura por `ast`; rastreio CA → teste por `@rastreia` e `tools/matriz_ca.py`.

### Decisões mais impactantes

| DEC | Decisão |
|---|---|
| DEC-019 | Decisões do PO adotadas como provisórias; parâmetros em `implement/config/regras-v1.toml`; cada DEC traz "Como reverter"; desvios da resolução recomendada declarados à parte; reversão por commit de correção guiado pelo mapa do `PROJECT_STATE.md` §9. |
| DEC-023 | CA-019..022 mantêm o sentido da §2; a lista operacional vira CA-037..054; os RF duplicados viram RF-016/RF-017; status "Verificado em demonstração — não é validação operacional". |
| DEC-026/027 | PostgreSQL local com `aquagraph_test` e `aquagraph_app_login` num arquivo de senhas sem o superusuário. Pins exatos + lock em UTF-8; SQLAlchemy Core, psycopg e Alembic (de `docs/implantacao.md` §3 e do C-27) e APScheduler (único item da DEC-013) na infraestrutura; scikit-learn na F07, condicionado ao registro da PND-011. |
| DEC-029/030 | Mapa em coordenadas de desenho (`ESQUEMA:net3`); IDs `N-`/`TQ-`/`RSV-`/`T-`/`B-`/`V-` + ID nativo, que resolvem as 72 colisões; função SQL `id_canonico` nas views. |
| DEC-031/032 | Contrato v2 único: entidades `Bomba` e `Valvula` (**desvio declarado** do `Trecho.tipo_ligacao` recomendado), envelope `Proveniencia`, `ResultadoSimulacao` por execução + série, status de versão por seção, teste de conformidade. |
| DEC-033/035 | Leituras da Tela 1 só do replay (`origem = simulada`, classe `simulado`); "agora" = instante simulado do cursor; exibição em UTC; selo próprio "Modelo Net3 — exemplo EPANET" para os atributos do `.inp`. |
| DEC-037/038 | Catálogo FX-01..FX-22 no ramal `N-141→T-149→N-143→T-151→N-15`, escolhido por simulação; gerador determinístico, semente 20261101, que lê a `topologia-v1` e não importa `wntr`. |
| DEC-041/042 | Tick como tarefa, hash LF calculado em memória (sem regravar a cópia de trabalho) e estado `encerrada`; só o operador controla o replay; avaliadores só leem; banner com selo de proveniência. |
| DEC-043 | A Tela 2 nunca passa do cursor: cada execução grava a série até `limite_amostra`. |
| DEC-044/046 | Indistinguibilidade calculada nos sensores existentes pela tarefa `avaliacao_hipoteses`; limiares de 0,2 mca e 1,0 L/s (este sem fonte documental). |
| DEC-047 | F07 com Random Forest sobre base sintética, corte T = 2025-11-01; evento de falha por `Intervencao.motivo`; sem `pickle`/`joblib`; a incerteza nunca reduz a prioridade; selo "não validado". |
| DEC-049 | F10 experimental, classe `sintetico`, fora da fonte da Tela 1; ocorrência automática com severidade `atencao`; falso alarme medido nos controles de teste. |
| DEC-050/053 | F09 opcional e por último; implantação só preparada, com Caddy `basic_auth` previsto para o Web App público e compose em sintaxe JSON. |

**Consolidação.** Prevalece o capítulo dono do tema (decisões → 1; módulos → 2; entidades, IDs e fixtures → 3; UI → 4; tarefas → 5). Acima dessa regra ficam uma DEC Aceita e a resolução recomendada do verificador; onde o capítulo dono se afastou da resolução recomendada (C-07, C-08, C-22), o afastamento virou **desvio declarado**, com justificativa e custo de reversão, listado na PND-020. As reconciliações e a revisão final estão no cap. 1 §1.12.

### Marcos

São **189 passos no mínimo** (167 tarefas − 5 já feitas + 17 fechamentos + 10 passos de tarefas divididas obrigatoriamente); cada passo é um commit que também atualiza o `PROJECT_STATE.md`, e o push acontece ao fim de cada marco.

| Marco | Objetivo | Saída verificável |
|---|---|---|
| M0 | Fundação (15 passos) | DECs registradas com status por item, CA/RF renumerados, estado e auditoria sincronizados, pins + lock, regras versionadas, guardas de arquitetura e contrato; 1º push |
| M1 | PostgreSQL e base Net3 | Evidência local separada; bootstrap em fases; `aquagraph_test` acessível; portas e repositórios; Alembic; `reference-v1` importada (CA-021, CA-040) |
| M2 | Replay persistente + primeira fatia de UI | Worker, agendador, fila, logs e `replay_ctl`; 1 amostra por minuto, reinício e pausa; a faixa mínima da Tela 1 acompanha o cursor e F5 não o avança (CA-019, CA-037, CA-039, CA-041) |
| M3 | Contrato v2, topologia e mocks | TCV-01..07, `topologia-v1` exportada pelo adaptador, catálogo FX e gerador byte-determinístico (CA-022) |
| M4 | F01 | Modelo integrado e persistido, quarentena e leituras do replay ingeridas (CA-005, CA-040) |
| M5 | Tela 1 | Spike do mapa reexecutado no repositório; mapa acima da dobra, alertas e faixa completa; docs de produto sincronizados (CA-001, CA-004, CA-019) |
| M6 | F03 | Painel de trecho, linha do tempo até o cursor e aba Integração (CA-002, CA-003, CA-005) |
| M7 | F07 | Fila preventiva explicável e não calibrada (CA-009, CA-049) |
| M8 | Motor WNTR | Cenários como tarefa, manifesto do experimento, fixtures confirmadas (CA-017, CA-043) |
| M9 | F04 | Investigação com indistinguibilidade calculada (CA-007) |
| M10 | F05 / Tela 2 | Cenários isolados, ΔP/ΔQ, parecer e "Investigar no simulador" (CA-006, CA-020, CA-052) |
| M11 | F06 | Sensor virtual com e sem ganho (CA-008; CA-016 incluído pela DEC-046, adiável só com registro) |
| M12 | F08 | Laudos append-only e ciclo Detecta → Aprende (CA-010) |
| M13 | F10 experimental | Detecção e localização com divisão por evento, painel sobre a divisão de teste (CA-014, CA-015, CA-042) |
| M14 | Verificação integrada | Relatório de aceite ("verificado em demonstração", não validação operacional), reprodução real de 168 min e roteiro de demonstração |
| M15 | Implantação preparada | `deploy/` revisado estaticamente e restauração ensaiada localmente; nada executado em VPS |
| M16 | F09 opcional | Assistente com cliente falso (Ollama só com confirmação) e sincronização final (CA-011..013, CA-018) |

Caminho crítico: M0 → M1 → M2 → M4 → M5 → M6 → M9 → M10 → M12 → M14. Num bloqueio do banco, antecipam-se o M3 inteiro e, do M8, só as tarefas sem banco (T05-01, T05-02, TNET3-02, TMOCK-05); o resto do M8 depende do M2 e do M4.

### Riscos principais

1. **O PO rejeita uma decisão já implementada** (R01): mapa de reversão no `PROJECT_STATE.md` §9 (commits e arquivos por DEC); como um passo pode reunir várias DECs, a reversão é um commit de correção guiado pelo mapa, e `git revert` só vale para commit sem dependentes (CT-01). O caso caro é a forma de bomba/válvula (DEC-031), cuja ratificação é pedida com prioridade.
2. **Volume de ao menos 189 passos** (R15): caminho crítico primeiro; cada marco entrega algo demonstrável (a primeira tela já no M2); F10, implantação e F09 por ordem de valor.
3. **Fixtures CA-007/CA-008** (R05): valores medidos no planejamento e reverificados na TMOCK-05 (M8); CT-05 se não se confirmarem.
4. **Hash/CRLF, OneDrive e testes de banco pulados** (R08, R11, R16): hash LF calculado em memória, sem `git checkout --` nem regravação da cópia de trabalho; dados fora do OneDrive; `aquagraph_test` no arquivo de senhas dos processos e `AQUAGRAPH_EXIGIR_PG=1` no fechamento de marco.
5. **F07/F10 lidas como modelos calibrados ou como validação** (R06): selos obrigatórios e testados; F10 com classe `sintetico` e fora da fonte da Tela 1; nenhuma porcentagem ou probabilidade na UI; "verificado em demonstração" em vez de "validado".
6. **Push recusado em `origin`** (R12): testado no fim do M0; nunca `--force` (CT-07).

### O que depende do PO ou do usuário

- Ratificar DEC-019..DEC-053 (PND-020), em especial as alteradas na consolidação e na revisão final: DEC-027 (pilha de banco, sem precedência de DEC Aceita), DEC-033 (origem `simulada`), DEC-043 (horizonte por execução), DEC-041 (estado `encerrada`) e DEC-049 (F10 fora da Tela 1).
- **Desvios da resolução recomendada pelo verificador**, listados à parte na PND-020 e contrários à letra da decisão 1 do usuário, que pedem confirmação do PO e ciência do usuário: (1) C-08 — entidades `Bomba`/`Valvula` em vez de `Trecho.tipo_ligacao` (reversão **cara**; de preferência decidir antes da TCV-02.b) e nenhuma válvula experimental; (2) C-22 — "pendente de execução" derivado em `VisaoCenario`, não gravado em `Cenario.status` (reversão barata); (3) C-07 — vínculo narrativo → Net3 no catálogo de fixtures, não no `id_mapping.json` (reversão barata).
- Confirmar o limiar de vazão de 1,0 L/s (DEC-046). A PND-011 continua aberta quanto à elegibilidade da base real; a dependência scikit-learn fica decidida provisoriamente (DEC-027/DEC-047).
- Autorizar a instalação do Ollama/Nemotron (M16), a VPS, o domínio, os backups externos e o Tailscale (PND-012/013/014).

---

## Índice dos marcos (detalhe em `docs/plano/05-marcos.md` §5.6)

| Marco | Tema | Passos | Depende de |
|---|---|---|---|
| M0 | Fundação e governança | 15 | — |
| M1 | PostgreSQL local e base fixa Net3 persistida | 9 | M0 |
| M2 | Reprodução temporal persistente e primeira fatia de UI | 14 | M1 |
| M3 | Contrato v2, topologia exportada e dados demonstrativos | 15 | M0 |
| M4 | F01 — modelo digital integrado persistido | 14 | M1, M2, M3 |
| M5 | Tela 1 v1: mapa, F02 e faixa de reprodução completa | 14 | M2, M4 |
| M6 | F03 — inspeção de trecho, leituras e aba Integração | 9 | M5 |
| M7 | F07 — priorização preventiva na Tela 1 | 12 | M6 |
| M8 | Motor de simulação Net3/WNTR (Etapa B) | 11 | M2, M3, M4 |
| M9 | F04 — investigação de ocorrência | 8 | M6, M8 |
| M10 | F05 — Tela 2 (cenários) e "Investigar no simulador" | 10 | M9 |
| M11 | F06 — planejamento de sensores | 11 | M10 |
| M12 | F08 — registro de campo e ciclo "Aprende" | 10 | M9 |
| M13 | F10 — detecção e localização experimental | 11 | M8, M9 |
| M14 | Verificação integrada e roteiro de demonstração | 8 | M7, M11, M12, M13 |
| M15 | Artefatos de implantação (preparados, não executados) | 6 | M14 |
| M16 | F09 — assistente opcional e sincronização final | 12 | M15 |
| **Total** | | **189** | |

Caminho crítico: M0 → M1 → M2 → M4 → M5 → M6 → M9 → M10 → M12 → M14.
