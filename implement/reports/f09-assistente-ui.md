# F09 — Assistente AquaGraph · Interface (T09-05, testes de UI do T09-06)

Branch `feature/f09-assistente-ui` (base `feature/ui-paleta` @e4c97ae). O serviço (`src/assistant/`, T09-01 a
T09-04) é feito em paralelo na branch `feature/f09-assistente-ia`; aqui a interface usa o contrato combinado e é
testada com um **serviço falso identificado** (`FakeService` em `tests/test_assistant_ui.py`). Nenhum LLM nem
chave de API foi usado.

## Interface

**Forma:** copiloto lateral à direita, fechado por padrão, aberto por um botão pequeno e discreto no canto
inferior direito, presente nas três seções (Centro Operacional, Instalar sensores, Envio de equipes).

| Elemento | Comportamento |
|---|---|
| Botão | 44 px, redondo, ícone `forum` (vira `close` aberto), `st.button(key="aq-assistant-toggle")`, posição fixa com `env(safe-area-inset-*)`. Rótulo para leitor de tela: "Abrir assistente, 3 notificações não lidas" / "Fechar assistente" (na tela, só o ícone; dica ao passar o mouse). Foco visível (contorno ciano). |
| Selo | Não lidas sobre o botão; cinza quando zero, ciano com número; "9+" acima de 9. |
| Toast | Painel fechado e notificação nova: um `st.toast` curto ("Nó 247 passou para Atenção do operador (+2)"); o painel não abre sozinho. As notificações da primeira avaliação vista entram só no selo. |
| Painel | `st.container(key="aq-assistant-panel")`, 360 px, fixo à direita, fundo `surface`, borda esquerda. Aberto, o conteúdo principal ganha `padding-right` de 360 px + margem (regra `:has`, sem CSS dinâmico); o botão passa para a esquerda do painel. Até 760 px o painel ocupa a largura toda e o "×" fecha. |
| Cabeçalho | "Assistente AquaGraph", selo do estado do modelo (texto de `service.status()["rotulo"]`; verde = `llm`, âmbar = `roteirizado`, cinza = indisponível) e "×". |
| Conversa | `st.chat_message` com rolagem interna (`height="stretch"`, `autoscroll`); efeitos das ações como "↳ …" abaixo da resposta. |
| Sugestões | Até 5: "Mostre a área de busca", "Por que o nó N caiu?", "Qual será a pressão se eu religar a bomba 10?", "Me avise se o nó N piorar", "Marque tudo como lido" (nó e bomba da tela exibida). |
| Campo e nota | `st.chat_input` dentro do painel; nota "IA em protótipo: confira na tela antes de agir." |
| Abertura | Ao abrir, briefing das não lidas por `service.briefing(...)` — **uma vez por (reprodução, amostra)**; abrir marca como lidas as que ele cobriu. Com o painel aberto, amostra nova com notificação vira mensagem proativa ("Nova amostra 38 (…): …"), começando por "Você pediu aviso sobre…" quando há aviso pessoal. |
| Movimento | Entrada do painel em 0,18 s; desligada com `prefers-reduced-motion`. |

Cores e medidas só por tokens do `theme.py` (grafite, ciano, areia); token novo `shadow`. Textos em
`help_texts.py` (curtos).

### Notificações (sem tabela nova)

Derivadas em `assistant_data.refresh_notifications` de `risk_overview(...)["history"]`/`["current"]` (avaliações
gravadas, DEC-029) e do snapshot exibido, uma leitura por (reprodução, amostra) guardada na sessão:

- `nivel`: o nível muda entre avaliações consecutivas, ou a primeira avaliação vista na sessão está em
  `atencao`/`acionar_equipe`; texto com os fatos do payload (queda truncada, pressão atual e média, área de busca).
- `bomba`: o estado de uma bomba (`status_code` do snapshot) muda entre amostras exibidas.
- `f07`: um trecho entra na categoria Crítica do Top 5 F07 gravado (a primeira avaliação vista é só a base).

Id `replay:amostra:tipo:alvo`; lidas em `st.session_state["assistant_read_ids"]`. A interface só lê (papel
leitor). Persistência de leitura por operador fica como pendência (PND a registrar na integração).

### Ações (agem só na interface)

As ações da resposta que mexem em widgets vão para `assistant_pending_actions` + `st.rerun()` e são aplicadas
em `app.main()` antes da página (`assistant_actions.apply_pending`):

| Ferramenta | Efeito na UI |
|---|---|
| `selecionar_trecho(pipe_id)` / `abrir_consulta_detalhada(pipe_id)` | `navigation.focus_pipe` (selected_pipe, pipe_choice, detail_open, screen); de outra seção, `navigation.go("centro")` |
| `camada_prioridade(ligar)` | `priority_layer`; abre o Centro Operacional |
| `acompanhar_ao_vivo(ligar)` | `live_monitor.FOLLOW_KEY` (+ `live_follow_for` para a seção 1 não voltar ao padrão) |
| `rascunho_cenario(tipo, alvo, estado?, vazao_ls?, horizonte_h?)` | trecho de origem selecionado, `scenario_entry.open_scenario()`, depois `scenario_kind`, `scenario_pump`, `scenario_pump_status` (+ `scenario_pump_for`), `scenario_leak_ls` (1–100), `scenario_horizon`. **Nunca executa.** |
| `ir_para_secao(secao)` | `navigation.go` (centro, sensores, equipes) |
| `criar_aviso(alvo, condicao)` | `assistant_watches` |
| `marcar_notificacoes_lidas(ids?)` | `assistant_read_ids` (todas sem `ids`) |

Ids que não existem na rede exibida (trecho, bomba, nó), seção desconhecida ou argumento inválido são
recusados e o efeito vira "↳ recusado: trecho 999 não existe nesta rede". Ferramentas de leitura só mostram o
efeito. Com `assistant_busy` verdadeiro, o `_poll` do ao vivo devolve `defer` e não recarrega a página.

### Degradação (AGENTS.md §3.6)

O serviço é importado sob demanda (`from src.assistant.service import AssistantService`) ao abrir o painel. Se
o import falhar, o construtor levantar ou `status`/`briefing`/`process_query` levantarem, o selo mostra
"IA indisponível", a abertura lista só os fatos das notificações e a resposta diz que a IA está indisponível;
as seções continuam iguais. `render` e `apply_pending` isolam qualquer falha do assistente.

## Pontos de integração com o serviço real

1. `assistant_panel._service()`: `AssistantService(data=assistant_data.SessionData())` — só `data` é passado
   (`client`/`settings` ficam com o padrão do serviço, configurado por ambiente). Uma instância por sessão.
2. `service.status()` → usa `modo` (`llm` / `roteirizado` / outro) e `rotulo`; cache de 30 s na sessão.
3. `service.briefing(notifications, context, now_hour)` → texto em markdown; `now_hour` = hora real local.
4. `service.process_query(message, context, history)` → usa `texto`, `acoes[].ferramenta/argumentos/efeito`;
   `history` = últimas 12 mensagens `{"role","content"}` (o briefing entra como `assistant`).
5. `SessionData` (adaptador `data`): `pipe_detail(pipe_id)` devolve `{"trecho","amostra","instante","material",
   "ano_instalacao","vazao_ls","velocidade_ms","pressoes_mca":{nó: mca},"categoria_f07","registros":[{"tipo",
   "id","dados"}]}` ou `None` se o trecho não existe; `risk_overview()` (sem argumentos: amostra exibida);
   `pipe_ids()`, `pump_ids()`, `node_ids()` ordenados; extra `pump_states()`. `registros` traz notas/laudos
   crus — o serviço deve isolá-los como dados (CA-013).
6. `context`: chaves do contrato; `instante` já formatado em pt-BR ("dd/mm/aaaa hh:mm UTC"), `queda_mca`
   truncada em 2 casas como o motivo gravado, `notificacoes` = não lidas, `avisos` = `assistant_watches`.
7. Notificação: `{"id","tipo","alvo","amostra","titulo","texto"}`; `texto` em markdown com os fatos gravados.
8. Nomes de argumentos aceitos: `pipe_id`, `ligar` (bool ou "sim"/"não"), `tipo` (`bomba`/`manobra_bomba`/
   `vazamento`), `alvo`, `estado` (`ligada`/`desligada`), `vazao_ls`, `horizonte_h` (0, 1, 3, 6, 12, 24),
   `secao` (`centro`/`sensores`/`equipes`), `condicao`, `ids`.

## Evidências

### Testes (PowerShell na raiz da worktree, um módulo por vez)

`$env:PYTHONPATH="implement;implement/tests"; $env:AQUAGRAPH_POSTGRES_TESTS="1"; .\.venv\Scripts\python.exe -B -m unittest <módulo>`

| Módulo | Resultado |
|---|---|
| `test_assistant_ui` (20 testes, 2 com o aplicativo real e PostgreSQL) | OK, 57 s |
| `test_secoes_app` | OK, 3 testes |
| `test_tela1_ao_vivo_ui` | OK, 22 testes |

A suíte completa não foi rodada nesta branch (pouca memória; fica para a integração).

### Navegador (porta 8550, Chrome headless 1440 × 900 e 390 × 844)

Capturas em `scratchpad/f09-ui/` (fora do repositório): `1-centro-fechado`, `2-centro-aberto`,
`3-centro-pergunta`, `4-sensores-aberto`, `5-equipes-aberto`, `6-equipes-fechado`, `7-sensores-fechado`,
`8-foco-visivel`, `9-celular-fechado`, `10-celular-aberto`; medidas em `medidas.json`.

- Botão 44 × 44 em (1380, 840) nas três seções, um único botão visível por vez; selo "0" cinza.
- Aberto: painel em x = 1080, 360 × 900; `padding-right` do conteúdo 40 px → 384 px; botão em x = 1020; nota
  inteira dentro do painel (y 871–890).
- Fechado pelo "×": painel sai e o recuo volta a 40 px.
- Sem rolagem horizontal em nenhuma captura (`scrollWidth − clientWidth = 0` no documento e no `.stMain`).
- Celular: painel 390 × 844 por cima do conteúdo, botão escondido enquanto aberto.
- Sem o pacote `src.assistant` nesta branch, o navegador mostrou o modo "IA indisponível" (abertura só com os
  fatos e resposta de indisponibilidade); a reprodução padrão do banco local não tinha avaliação gravada, então
  não houve notificações na verificação visual (cobertas pelos testes).

## Limitações

- Leitura das notificações só na sessão (some ao fechar o navegador); persistência por operador é pendência.
- Notificações de bomba e F07 comparam amostras exibidas nesta sessão: mudança entre amostras não exibidas
  (ex.: ao vivo desligado) não gera notificação; nível usa o histórico gravado e não perde transições.
- O DOM do Streamlit tem uma segunda cópia oculta do botão dentro do mesmo contêiner (causa não investigada);
  só uma fica visível e acessível ao clique.
- Briefing e respostas reais dependem do serviço da outra branch; aqui, só serviço falso e modo indisponível.
