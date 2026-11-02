# Capítulo 4 — Sistema visual e especificação das telas

> **Escolhas principais**
> - **Tema escuro único no MVP.** Tokens com contraste WCAG 2.x AA verificado numericamente: 88 pares, 0 falhas. O tema claro está especificado, mas não ativado.
> - **Quatro linguagens visuais, sem colisão:**
>   - severidade: chip preenchido;
>   - proveniência: selo com contorno;
>   - qualidade do dado: chip "fantasma";
>   - valor contínuo: só no mapa e nos gráficos.
> - **Streamlit 1.66.1** com `implement/.streamlit/config.toml` versionado (47 chaves validadas contra a versão instalada) e CSS mínimo que usa só classes próprias `.ag-*` e ganchos `.st-key-*`.
> - **Mapa da Net3 em pydeck `OrthographicView`**, em coordenadas de desenho e sem mapa-base. O spike S-UI-01 foi **aprovado em experimento de planejamento não versionado** (navegador real; evidência só no scratchpad desta sessão) e é **reexecutado dentro do repositório na TUI-01**, com teste e evidência versionados, antes de qualquer componente de mapa:
>   - 97 nós e 119 ligações;
>   - cor por severidade e tooltip;
>   - clique em nó e em ligação;
>   - zoom preservado entre reexecuções;
>   - lista sincronizada como alternativa acessível.
> - **Duas telas via `st.navigation`:** "Monitoramento Operacional" e "Simulação e Testes" (DEC-051). As abas da Tela 1 seguem o ciclo Detecta → Localiza → Investiga → Prioriza → Aprende.
> - **A UI só formata.** Fluxo: serviço do `ContextoAplicacao` → DTO pronto → view-model de apresentação → componente.
> - **Evidência visual:** `AppTest` dentro do `unittest`, mais capturas com Chrome ou Edge headless controlados por CDP. O `--screenshot` puro do navegador captura só o esqueleto de carregamento.

---

## 4.0 Escopo, fontes e convenções

**Fontes normativas:**
- `docs/produto.md` §6 e §8;
- `docs/architecture/SDD.md` §5.1;
- DEC-005, DEC-011, DEC-015, DEC-016 e DEC-017;
- specs F02–F10;
- `contracts/README.md` §2 e §5.2–5.3;
- `contracts/replay-temporal.md`;
- `docs/validacao.md`.

**Coerência com os demais capítulos do plano:**
- **Cap. 1 (decisões).** Este capítulo **aplica** os textos e regras da DEC-051, DEC-052, DEC-042, DEC-029, DEC-030, DEC-033 e das DECs de F04–F10. Nada aqui as substitui.
- **Cap. 2 (arquitetura).** Segue a árvore `src/ui/**` e o `ContextoAplicacao`.
- **Cap. 5 (marcos).** Segue as tarefas `TUI-01..08`.
- **Conflitos.** Os encontrados entre capítulos estão em §4.12.

**Convenções:**
- **Caminhos.** Relativos a `implement/` (DEC-024).
- **IDs.** Canônicos da DEC-030: `N-<id>` (junções), `TQ-<id>` (tanques), `RSV-<id>` (reservatórios), `T-<id>` (tubulações), `B-<id>` (bombas), `S-001…` (sensores).
  - O experimento S-UI-01 usou os prefixos provisórios `NO-`/`LG-`; os resultados medidos não dependem do prefixo.
  - A UI mostra o ID canônico e "EPANET: <id nativo>" no painel e no tooltip.
- **Imagem de referência.** `docs/design/frontend-reference.png` é inspiração não normativa (DEC-052, C-34).
  - **Mantido:** tema escuro azul-marinho com acento ciano, barra lateral com 2 itens, cartões com borda de severidade, mapa como protagonista e painel à direita, tooltip com linha de proveniência, rodapé de fontes, instante simulado no cabeçalho.
  - **Descartado:** cidade real, OSM, "ao vivo", "posição real", clima, seca/enchentes, probabilidades, métricas sem lastro, avatar, sino, rosa-dos-ventos, escala em km e "Iniciar Demo".
- **Experimentos.** Feitos todos fora do repositório, em `…\scratchpad\plan\experimentos\`:
  - log consolidado: `EVIDENCIAS-S-UI.log`;
  - capturas: `capturas\01..13-*.png`;
  - experimentos S-UI-01 a S-UI-07 e `raiz_implement\`.

  Esse diretório é temporário e pode não existir na sessão que executar a TUI-01. Por isso nenhuma tarefa do plano cita essa evidência como prova: o que ela mostrou é tratado como "aprovado em experimento de planejamento não versionado" e é **reverificado** no repositório (TUI-01 para o mapa; os demais padrões, nos testes das tarefas que os usam).

---

## 4.1 Princípios de design

1. **Uma pergunta por tela.**
   - Tela 1: "o que está acontecendo e onde prestar atenção?"
   - Tela 2: "o que aconteceria se?"
   - Elemento que não ajuda a responder a pergunta sai da tela. A pergunta orienta o desenho, mas **não é exibida** como subtítulo: o espaço vertical vai para o mapa (§4.6.2).
2. **O mapa é a âncora; o detalhe vem sob demanda.** Uma seleção, no mapa ou numa lista, abre o painel à direita. As listas ficam em abas abaixo do mapa.
3. **Uma cor, um significado.** Severidade, proveniência, qualidade e valor contínuo têm formas e paletas próprias. A prioridade preventiva (F07) nunca usa cores de severidade (produto §6.3).
4. **Nenhum número sem unidade, instante e origem, e nenhum sem lastro** (produto §6.7). Score não vira percentual nem probabilidade (§6.4, CA-015).
5. **A interface formata, não decide** (AGENTS §3.1). Limiares, severidade, atualidade, ordem, faixas e deltas chegam prontos dos serviços. A UI só converte para texto pt-BR e tokens.
6. **Todo estado é explícito.** Vazio, carregando, executando, pendente, falha, indisponível, desatualizado e ilustrativo têm texto canônico. Nenhum zero ou vazio aparece no lugar de dado ausente.
7. **Nada depende só de cor nem só do mapa.** Toda cor vem acompanhada de texto ou forma. Tudo que se faz no mapa também se faz numa lista operável por teclado.
8. **Calma por padrão.** O banner aparece só para severidade ≥ Alto ou falha de dados. Há uma única animação, desligável. A página inteira só se refaz quando o cursor, o estado do replay ou o estado do processamento mudam, e **nunca** com um formulário (diálogo) aberto (§4.6.7).

---

## 4.2 Tokens

**Fonte única:** o dicionário `TOKENS` em `src/ui/components/theme.py`, espelhado nas variáveis de `theme.css` e nas cores do `config.toml`.

**Verificação:** os contrastes foram calculados pela fórmula WCAG 2.x (`contraste_tokens.py` e `contraste_extra.py`): 88 pares, 0 falhas. Esse teste entra na suíte (§4.10).

### 4.2.1 Superfícies, texto e interação (tema escuro)

| Token | Hex | Uso | Contraste verificado |
|---|---|---|---|
| `bg.app` | `#0B1424` | fundo da aplicação | — |
| `bg.sidebar` | `#08101D` | barra lateral | — |
| `surface.1` | `#101C2E` | cartões, painéis, campos (`secondaryBackgroundColor`) | — |
| `surface.2` | `#152438` | tooltip, popover, cabeçalho de tabela | — |
| `surface.map` | `#0D1828` | fundo do mapa | — |
| `border` | `#1F3045` | divisórias decorativas, grade de tabela | decorativo |
| `border.strong` | `#4A6A8A` | `borderColor` do tema: contorno de campos e cartões | 3,26:1 em `bg.app`; 3,03:1 em `surface.1` (WCAG 1.4.11) |
| `text.primary` | `#E6EDF5` | texto principal | 15,61:1 (`bg.app`); 14,50:1 (`surface.1`); 13,27:1 (`surface.2`) |
| `text.secondary` | `#A5B4C6` | corpo secundário, quádrupla | 8,72:1; 8,10:1; 7,41:1 |
| `text.muted` | `#8797AB` | overlines e legendas (≥ .75rem) | 6,18:1; 5,74:1; 5,25:1 |
| `accent` | `#22D3EE` | interação: foco, seleção, item ativo, CTA | 10,20:1 em `bg.app`; 9,86:1 em `surface.map` |
| `on.accent` | `#04212B` | texto sobre o acento (CTA) | 9,24:1 sobre `#22D3EE` |
| `link` | `#7DD3FC` | links | 11,05:1; 10,26:1 |
| legenda nativa | `#E6EDF5` × opacidade 0,6 ≈ `#8E96A1` | `st.caption` (medido no navegador) | 6,17:1 em `bg.app`; 5,93:1 em `surface.1` |

### 4.2.2 Severidade (Normal, Atenção, Alto, Crítico)

**Quem decide a severidade:** o serviço, nunca a UI.
- O `AlertService` deriva `Alerta.severidade` segundo a DEC-042, que também escolhe o item do banner.
- A escala é o enum do contrato: `informativo < atencao < alerta < critico`.

**Rótulo "Alto".** Exibe o valor `alerta`. É mapeamento de apresentação (constante em `textos.py`), que evita a leitura "Alerta: alerta". O contrato não muda.

| Nível (UI) | Valor de contrato | Cor sólida (borda, ícone, marca) | Chip: texto / fundo | Contraste do chip | `st.badge(color=)` | Ícone | No mapa |
|---|---|---|---|---|---|---|---|
| **Crítico** | `critico` | `#EF4444` | `#FCA5A5` / `#382332` | 7,61:1 | `red` | `:material/error:` | anel 15 px, traço 3,5 px + rótulo "ID · Crítico"; ligação com sublinhado sólido |
| **Alto** | `alerta` | `#F97316` | `#FDBA74` / `#3A2C2A` | 7,91:1 | `orange` | `:material/warning:` | anel 13 px, traço 2,5 px + rótulo |
| **Atenção** | `atencao` | `#EAB308` | `#FDE047` / `#373727` | 9,16:1 | `yellow` | `:material/report:` | anel 11 px, traço 2 px + rótulo |
| **Normal** | estado declarado pelo serviço | `#22C55E` | `#86EFAC` / `#133A37` | 8,86:1 | `green` | `:material/check_circle:` | nenhuma marca |
| Informativo | `informativo` | `#64748B` | `#CBD5E1` / `#1F2C3F` | 9,49:1 | `gray` | `:material/info:` | sem anel; aparece só na lista |

**Contraste das marcas sólidas:** 4,74:1 a 9,29:1 sobre `surface.map`; 3,59:1 a 8,92:1 como borda esquerda de cartão.

**Origem de cada severidade** (aplicação da DEC-042):

| Situação | Severidade |
|---|---|
| Sensor sem comunicação | Atenção |
| Sensor intermitente | Informativo |
| Leitura desatualizada | Informativo |
| Pressão negativa simulada | Informativo |
| Ocorrência da fixture (`OCO-2026-001`) | Alto |
| Ocorrência criada pela detecção experimental (F10) | Atenção (mesmo teto da detecção; nunca acende o banner) |
| Evento operacional | a severidade do próprio evento, só se ≥ Atenção e ocorrido na última 1 h simulada; eventos Informativo (acionamentos de bomba e by-pass) não viram alerta e vão para a aba Aprende |
| Leitura inválida | Alto |
| Detecção experimental (F10) sem ocorrência aberta | Atenção (teto; nunca Crítico) |
| Reprodução em falha | Crítico |
| Reprodução encerrada pelo operador | sem alerta (só o estado na faixa) |

**Regras de exibição:**
- **Banner:** só com alerta ativo ≥ `alerta`. Texto: "N situação(ões) exige(m) atenção" + maior severidade + **selo de proveniência** do item (`BannerVM.selo`; ex.: `Sintético — dado demonstrativo` na `OCO-2026-001`). Item de origem experimental nunca aparece sem o selo `Experimental — eventos sintéticos`. As linhas de alerta e de ocorrência da aba Detecta levam o mesmo selo.
- **Normal:** só quando o serviço declara "sem alertas ativos na janela liberada" com dados válidos (CA-042). Ausência de dado nunca vira Normal.
- **Status sem cor de severidade:** status de ocorrência, cenário e tarefa usam chips neutros (`gray`). As faixas F07 usam paleta própria.

### 4.2.3 Proveniência e natureza do dado

O selo é um contorno com ponto colorido, e o texto aparece sempre.

**Regras:**
- **Um selo por bloco de dados**, não por número.
- **Popover "Proveniência"** no bloco, com dados vindos do serviço: fonte, versão (WNTR 1.5.0 / EPANET 2.2), id da preparação ou execução, hash curto e, para mocks, gerador, versão e semente (DEC-038).
- **Textos dos selos:** os da DEC-051 e da DEC-033.

| Selo (texto exato) | Quando | Cor | Estilo | Contraste (`surface.1` / `surface.2`) |
|---|---|---|---|---|
| `Simulado — Net3/WNTR` | valores do replay na Tela 1 e resultados calculados da Tela 2 | `#38BDF8` | contorno contínuo | 7,99:1 / 7,31:1 |
| `Modelo Net3 — exemplo EPANET` | atributos lidos do `.inp` (diâmetro, extensão, cota, topologia), com o chip de origem "Modelo"; nunca rotulados como mock (DEC-033, DEC-015) | `#CBD5E1` | contorno contínuo | 11,52:1 |
| `Sintético — dado demonstrativo` | cadastro complementar, histórico, perfis e eventos do gerador; registros da UI | `#A78BFA` | contorno contínuo | 6,29:1 / 5,75:1 |
| `Resultado Ilustrativo — Mock Demonstrativo` | resultado predefinido sem cálculo WNTR (só via "Carregar Resultado Ilustrativo") | `#F472B6` | tracejado + **hachura**; o bloco recebe também o banner ilustrativo | 6,46:1 / 5,91:1 |
| `Modelo demonstrativo — histórico sintético, não validado em rede real` | fila F07, de forma permanente (DEC-047) | `#CBD5E1` | contorno **tracejado** | 11,52:1 |
| `Experimental — eventos sintéticos` (+ `Não calibrado`) | saídas da F10 (classe `sintetico`) e qualquer ordenação por score não calibrado (DEC-049, DEC-044) | `#CBD5E1` | contorno tracejado | 11,52:1 |
| `Estimado` | atributo com `origem=estimativa` (hipótese no popover) | `#2DD4BF` | contorno contínuo | 9,19:1 / 8,41:1 |

**Origem e proveniência, cada uma uma vez** (DEC-033). A proveniência aparece **só no selo do bloco**. A quádrupla de qualidade mostra a **origem** e as três dimensões (`Simulada · Disponível · Válida · Atual`), sem repetir a proveniência. Resultados hidráulicos sem sensor (pressão no nó, vazão na ligação) não têm quádrupla de leitura; o bloco leva só o selo `Simulado — Net3/WNTR`. As fontes de dados ficam num único popover "Fontes de dados" no rodapé, e os IDs técnicos (reprodução, preparação, execução, `modelo_id`, `dataset_id`) ficam no popover de proveniência do bloco, nunca no corpo da tela.

**Rótulos de contexto (texto, não selo):**
- `UTC · data de demonstração` (DEC-035);
- `Esquema da rede Net3 — sem localização geográfica` (DEC-029);
- valores ausentes conforme §4.2.9.

### 4.2.4 Qualidade do dado (RNF-003)

A quádrupla é sempre visível, em linha compacta (`.ag-quadrupla`, .85rem, `text.secondary`), com a origem e as três dimensões (a proveniência está no selo do bloco):

`Simulada · Disponível · Válida · Atual`

As **exceções** viram chip "fantasma" (sem fundo, borda pontilhada, ícone nativo). Valor e timestamp originais são preservados (CA-003).

| Exceção | Texto | Cor | Contraste |
|---|---|---|---|
| Desatualizada | `Desatualizada há {duração}` + `:material/schedule:` | `#FDE047` | 12,98:1 |
| Suspeita | `Suspeita` + nota do serviço (ex.: pressão negativa do modelo, DEC-034) | `#A5B4C6` | 8,10:1 |
| Indisponível | `Indisponível` | `#A5B4C6` | 8,10:1 |
| Inválida | `Inválida` | `#FCA5A5` | 9,01:1 |

A atualidade e a duração vêm calculadas pelo repositório, em **tempo simulado** (DEC-036): desatualizada acima de 2 h, sem comunicação acima de 24 h. A UI não calcula "há quanto tempo".

### 4.2.5 Escalas e marcas do mapa

| Camada | Elemento | Classes e cores | Regras |
|---|---|---|---|
| **Pressão (mca)** | nós | `<20` `#3B82F6` · `20–40` `#38BDF8` · `40–60` `#67E8F9` · `60–80` `#A5F3FC` · `≥80` `#ECFEFF`; **`<0`**: marcador `#F8FAFC` fora da escala, legenda "< 0 mca · valor do modelo preservado" | 4,85:1 a 17,13:1. As classes são **constantes de apresentação** em `legend.py`/`theme.py`, não limiares de alerta. Domínio fixo, nunca mín./máx. da série (não vaza futuro). |
| **Vazão (L/s, valor absoluto)** | ligações | `<10` · `10–50` · `50–150` · `150–400` · `≥400` (mesmas cores). Largura por diâmetro: 1/2/3/4 px para `<250`/`<450`/`<700`/`≥700` mm; bombas com 3 px | O sentido vai em texto ("sentido montante→jusante"/"jusante→montante", DEC-034); o valor original é mantido |
| **Δ (Tela 2)** | ΔP nos nós; ΔQ nas ligações | redução forte `#F4A77A` · redução `#C98A6E` · ≈0 `#4A6F8F` · aumento `#6FB3E0` · aumento forte `#A5DCFF` | 3,36:1 a 12,12:1. Escala divergente centrada em 0 (DEC-045). Os cortes vêm do serviço de comparação e usam o limiar de discriminação (DEC-046) para a faixa ≈0; a UI só mapeia classe → cor. |
| **Prioridade preventiva (F07)** | tubulações | faixa **Alta** (`critica`/`alta`) `#E879F9` · **Média** `#C084FC` · **Baixa** (`baixa`/`insignificante`) `#818CF8`; incerteza `alta`/`indeterminada` = **tracejado** (`PathStyleExtension`), legenda "Incerteza alta" | 5,97:1 a 7,24:1. Faixas da DEC-047. Paleta própria, nunca cores de severidade. Bombas ficam fora. |
| **Cadastro** | tubulações | completo `#CBD5E1` · parcial `#8797AB` · estimado `#2DD4BF` · desconhecido `#64748B` tracejado | `qualidade_cadastro` |
| Rede neutra | ligações / nós | `#4A6F8F` (3,36:1) / `#6B8AA8` (4,94:1) | sem camada temática |
| Seleção | qualquer | halo `#22D3EE`: 3 px no nó, sublinhado de 9 px na ligação (9,86:1) | mesmo acento da interação |
| Candidatos (F04/F10) | tubulações | sublinhado `#F8FAFC` a 50% + rótulos `1º…5º` **só quando há score**; com todos os scores nulos (ex.: `OCO-2026-001`), rótulo pelo ID e legenda "Lista não ordenada"; com "evidência insuficiente", rótulo único "região" | posição relativa, nunca o score (DEC-044); "candidato" não significa confirmado |
| Sensores | nó (pressão) / ligação (vazão) | ativo: ponto `#22D3EE` 5 px · intermitente: ponto + anel `#EAB308` · sem comunicação: anel `#94A3B8` + "x" `#FCA5A5` (CA-004) · desativado: anel `#64748B` · virtual (Tela 2): anel duplo `#22D3EE` + "V" | Só caracteres ASCII no `TextLayer`, sem depender de fonte de símbolos |
| Rótulos | — | `#CBD5E1` 12 px/600 (12,00:1); rótulos de alerta na cor de texto da severidade | "Lake", "River", "Tanque 1–3"; alerta = "ID · nível" à direita |

### 4.2.6 Tema claro (especificado, **não ativado no MVP**)

| Token | Hex | Contraste |
|---|---|---|
| `bg.app` / `surface.1` | `#F5F7FA` / `#FFFFFF` | — |
| `border` | `#D5DDE6` | decorativo |
| `text.primary` | `#0F1B2A` | 16,16:1 / 17,35:1 |
| `text.secondary` | `#475569` | 7,06:1 / 7,58:1 |
| `text.muted` | `#5B6B80` | 5,07:1 / 5,44:1 |
| `accent` | `#0E7490` | 4,99:1 / 5,36:1 |
| `link` | `#0369A1` | 5,53:1 / 5,93:1 |

**Decisão:** só o tema escuro no MVP. O claro exigiria duplicar as paletas do mapa e rever todos os pares, então fica como incremento opcional ("modo projeção"). Caminho já verificado para quando vier: seções `[theme.light]`/`[theme.dark]` (aceitas no 1.66.1) e `st.context.theme.type` (existe) para escolher o CSS de tokens.

### 4.2.7 Tipografia

| Estilo | Especificação | Uso |
|---|---|---|
| Família | padrão do Streamlit (`font = "sans-serif"` → "Source Sans", servida localmente, sem CDN) | toda a UI |
| Corpo | `baseFontSize = 15` (15 px, medido) | texto geral |
| Título da tela | h2 (`headingFontSizes[1] = 1.25rem` ≈ 18,8 px, 700) | "Monitoramento Operacional" |
| Seção | h3 (1.05rem) | títulos de painel |
| Overline | `.ag-overline`: .75rem (11,25 px), 600, caixa alta, `letter-spacing .08em`, `text.muted` | "MAPA DA REDE", "DETALHES" |
| Valor de KPI | `metricValueFontSize = "1.75rem"` (26,25 px, medido) | `st.metric` |
| Legenda | `st.caption` nativo (≈13,1 px, opacidade 0,6) | fontes, quádrupla longa |
| Números | `.ag-num { font-variant-numeric: tabular-nums }` | tabelas e faixa |
| Mínimo | .75rem para qualquer texto | — |

### 4.2.8 Espaço, raio, borda, sombra, ícones e movimento

- **Espaço.** Grade de 4 px; espaçamentos de 4/8/12/16/24/32 px. Colunas com `gap="medium"`; blocos HTML próprios com `padding: 10px 14px`.
- **Raio.** `baseRadius = "medium"`, que equivale a .5rem (presets do bundle: small .35, medium .5, large 1, full 1.4rem). Blocos próprios usam `--ag-raio: .5rem`, selos `999px` e o contêiner do mapa `.75rem`.
- **Borda.** 1 px. Use `#4A6A8A` no contorno de campos e cartões (≥ 3:1) e `#1F3045` nas divisórias decorativas.
- **Sombra.** Nenhuma própria. A elevação vem de `surface.2` + borda.
- **Ícones.** Material Symbols **só pela API nativa** (`:material/nome:` em markdown, `st.badge`, `st.button`, `st.status`, `st.Page`):
  - páginas: `monitor_heart` (Tela 1), `science` (Tela 2), `water_drop` (ícone da aba do navegador);
  - estados de dado e sensor: `sensors`, `sensors_off`, `schedule`, `hourglass_empty`;
  - severidade e resultados: `error`, `warning`, `report`, `check_circle`, `info`, `inbox`;
  - ações e painéis: `travel_explore`, `assignment_turned_in`, `smart_toy`, `play_arrow`, `pause`, `draft`.

  Sem emoji. Ícone sempre acompanhado de texto.
- **Movimento.** Só o ponto pulsante de "Reprodução em andamento" (2 s), desligado com `prefers-reduced-motion`. Nenhuma transição animada de dados.

### 4.2.9 Formatação pt-BR (`src/ui/components/formatting.py`, funções puras)

| Item | Regra | Exemplo |
|---|---|---|
| Números | vírgula decimal, ponto de milhar, unidade separada por espaço (DEC-051) | `16.393`, `42,4 mca`, `12,3 L/s`, `1,25 m/s`, `305 mm`, `1.234 m` |
| Precisão | pressão e carga: 1 casa; vazão: 1; velocidade: 2; Δ: 2, com sinal; pontuação e propensão: 2, sem %; TRACE: 0 | `+0,42 mca`, `−0,42 mca` (sinal U+2212), `0,82`, `37 % de água do Lake` |
| Negativos do modelo | valor preservado + nota | `−0,7 mca (abaixo de zero; valor do modelo preservado)` (DEC-034) |
| Instante simulado | dia relativo + hora UTC; ISO completo só no popover | `Dia 2 · 23:00 UTC` + rótulo `UTC · data de demonstração`; Dia 1 = 2026-11-01 (DEC-035) |
| Duração (tempo simulado) | unidade natural | `45 min`, `3 h`, `26 h`, `2 d 3 h` |
| Atualização (tempo real) | só aparece quando passa de 90 s sem nova consulta bem-sucedida; antes disso, nada (um contador que muda a cada segundo é informação desnecessária) | `sem atualização há 3 min` |
| **Ausências** (DEC-051) | `Desconhecido` quando a origem do atributo é explicitamente "desconhecida" (`material_origem`, `elevacao_origem`); `Não informado` nos demais nulos cadastrais (ano, profundidade, diâmetro, extensão); `Não se aplica` em velocidade de bomba (DEC-031) | `Material Desconhecido`, `Ano Não informado`, `Velocidade Não se aplica` |
| Identificadores | tipo + ID canônico + ID EPANET (DEC-030) | `Tubulação T-101 · EPANET 101`, `Bomba B-335`, `Reservatório RSV-Lake` |
| Tabelas | números formatados como texto pt-BR (`TextColumn`) | `NumberColumn(format="%.2f")` usa ponto decimal (verificado), por isso não é usado |

---

## 4.3 Tema no Streamlit: `config.toml` e CSS mínimo

### 4.3.1 `implement/.streamlit/config.toml` (TUI-02)

- **Versionável.** O `.gitignore` já ignora só `secrets.toml` e `cache/`.
- **Execução.** A partir de `implement/`.
- **Validado.** As 47 chaves foram conferidas contra `streamlit.config.get_config_options()` no 1.66.1 (0 inválidas); resultado visual na captura `13-galeria-componentes.png`.

```toml
# implement/.streamlit/config.toml — tema e execução do AquaGraph (Streamlit 1.66.1)
[server]
address = "127.0.0.1"          # só local; sem isso o servidor escuta em todas as interfaces (verificado). Container: flag na partida
headless = true
runOnSave = false

[client]
toolbarMode = "viewer"         # esconde opções de desenvolvedor para avaliadores
showErrorDetails = "none"      # desenvolvimento: --client.showErrorDetails=full

[browser]
gatherUsageStats = false

[theme]
base = "dark"
primaryColor = "#22D3EE"
backgroundColor = "#0B1424"
secondaryBackgroundColor = "#101C2E"
textColor = "#E6EDF5"
linkColor = "#7DD3FC"
borderColor = "#4A6A8A"
dataframeBorderColor = "#1F3045"
dataframeHeaderBackgroundColor = "#152438"
showWidgetBorder = true
showSidebarBorder = true
baseRadius = "medium"
font = "sans-serif"
baseFontSize = 15
headingFontSizes = ["1.6rem", "1.25rem", "1.05rem"]
metricValueFontSize = "1.75rem"
redColor = "#EF4444"
redBackgroundColor = "#382332"
redTextColor = "#FCA5A5"
orangeColor = "#F97316"
orangeBackgroundColor = "#3A2C2A"
orangeTextColor = "#FDBA74"
yellowColor = "#EAB308"
yellowBackgroundColor = "#373727"
yellowTextColor = "#FDE047"
greenColor = "#22C55E"
greenBackgroundColor = "#133A37"
greenTextColor = "#86EFAC"
blueColor = "#38BDF8"
blueBackgroundColor = "#173952"
blueTextColor = "#7DD3FC"
violetColor = "#A78BFA"
violetBackgroundColor = "#2B3053"
violetTextColor = "#C4B5FD"
grayColor = "#64748B"
grayBackgroundColor = "#1F2C3F"
grayTextColor = "#CBD5E1"
chartCategoricalColors = ["#38BDF8", "#CBD5E1", "#A78BFA", "#2DD4BF", "#F472B6", "#818CF8"]
chartSequentialColors = ["#1D4ED8", "#2563EB", "#3B82F6", "#0EA5E9", "#38BDF8", "#22D3EE", "#67E8F9", "#A5F3FC", "#CFFAFE", "#ECFEFF"]

[theme.sidebar]
backgroundColor = "#08101D"
secondaryBackgroundColor = "#101C2E"
```

**Notas:**
- `chartSequentialColors` exige exatamente 10 cores (verificado no `config.py`).
- Fundos de chip = cor sólida a 18% sobre `surface.1`.
- A implantação (container atrás do Caddy, DEC-053) sobrescreve `server.address` na partida.

### 4.3.2 `implement/src/ui/components/theme.css` (carregado por `theme.py`)

Versão testada no S-UI-01/S-UI-06, com três ajustes de especificação: `.ag-quadrupla` separada de `.ag-q`, `--ag-raio: .5rem` e o selo `experimental`.

```css
/* AquaGraph — CSS mínimo. Só classes .ag-* e ganchos .st-key-NOME; nada de classes internas do Streamlit.
   Este arquivo não pode conter o sinal de menor: o sanitizador do st.html descarta o bloco inteiro. */
:root{
  --ag-bg:#0B1424; --ag-s1:#101C2E; --ag-s2:#152438; --ag-mapa:#0D1828;
  --ag-borda:#1F3045; --ag-borda-forte:#4A6A8A;
  --ag-t1:#E6EDF5; --ag-t2:#A5B4C6; --ag-t3:#8797AB; --ag-acento:#22D3EE; --ag-sobre-acento:#04212B;
  --ag-critico:#EF4444; --ag-alto:#F97316; --ag-atencao:#EAB308; --ag-normal:#22C55E; --ag-info:#64748B;
  --ag-sim:#38BDF8; --ag-mod:#CBD5E1; --ag-sint:#A78BFA; --ag-ilus:#F472B6; --ag-est:#2DD4BF; --ag-desc:#94A3B8;
  --ag-raio:.5rem;
}
.ag-overline{font-size:.75rem;font-weight:600;letter-spacing:.08em;text-transform:uppercase;color:var(--ag-t3);margin:0}
.ag-sub{color:var(--ag-t2);margin:0}
.ag-num{font-variant-numeric:tabular-nums}

/* Proveniência: selo com contorno + ponto; o texto é obrigatório */
.ag-selo{display:inline-flex;align-items:center;gap:6px;padding:1px 8px;border:1px solid currentColor;border-radius:999px;
  font-size:.75rem;font-weight:600;letter-spacing:.06em;text-transform:uppercase;line-height:1.5;white-space:nowrap}
.ag-selo::before{content:"";width:6px;height:6px;border-radius:50%;background:currentColor}
.ag-selo--simulado{color:var(--ag-sim)} .ag-selo--sintetico{color:var(--ag-sint)} .ag-selo--estimado{color:var(--ag-est)}
.ag-selo--experimental{color:var(--ag-mod);border-style:dashed}
.ag-selo--ilustrativo{color:var(--ag-ilus);border-style:dashed;
  background:repeating-linear-gradient(135deg,rgba(244,114,182,.16) 0 6px,transparent 6px 12px)}

/* Qualidade do dado (RNF-003) */
.ag-quadrupla{font-size:.85rem;color:var(--ag-t2);margin:0}
.ag-q{display:inline-flex;gap:4px;align-items:center;border:1px dotted currentColor;border-radius:6px;padding:0 6px}
.ag-q--desatualizada{color:#FDE047} .ag-q--invalida{color:#FCA5A5} .ag-q--neutra{color:var(--ag-t2)}
.ag-desconhecido{color:var(--ag-desc);font-style:italic;border-bottom:1px dashed var(--ag-desc)}

/* Banner prioritário e blocos com borda de severidade */
.ag-banner{display:flex;gap:12px;align-items:flex-start;background:var(--ag-s1);border:1px solid var(--ag-borda);
  border-left:4px solid var(--ag-sev,var(--ag-info));border-radius:var(--ag-raio);padding:10px 14px}
.ag-banner__titulo{font-weight:700;color:var(--ag-t1);margin:0}
.ag-banner__texto{color:var(--ag-t2);margin:2px 0 0 0;font-size:.9rem}
.ag-sev--critico{--ag-sev:var(--ag-critico)} .ag-sev--alto{--ag-sev:var(--ag-alto)}
.ag-sev--atencao{--ag-sev:var(--ag-atencao)} .ag-sev--normal{--ag-sev:var(--ag-normal)} .ag-sev--info{--ag-sev:var(--ag-info)}
.ag-ilustrativo{border:1px dashed var(--ag-ilus);border-radius:var(--ag-raio);padding:8px 12px;color:#FBCFE8;
  background:repeating-linear-gradient(135deg,rgba(244,114,182,.10) 0 8px,transparent 8px 16px)}

/* Faixa de reprodução */
.ag-replay{background:var(--ag-s1);border:1px solid var(--ag-borda);border-radius:var(--ag-raio);padding:10px 14px}
.ag-replay__linha{display:flex;flex-wrap:wrap;gap:6px 14px;align-items:center;color:var(--ag-t2);font-size:.85rem}
.ag-replay__modo{color:var(--ag-t1);font-weight:700;letter-spacing:.04em;text-transform:uppercase;font-size:.78rem}
.ag-replay__trilha{position:relative;height:6px;background:var(--ag-s2);border-radius:999px;margin:8px 0 4px 0;overflow:hidden}
.ag-replay__liberado{position:absolute;inset:0 auto 0 0;background:var(--ag-acento);border-radius:999px}
.ag-replay__marcas{display:flex;justify-content:space-between;font-size:.75rem;color:var(--ag-t3)}
.ag-pulso{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--ag-acento);animation:ag-pulso 2s ease-in-out infinite}
@keyframes ag-pulso{0%,100%{opacity:1}50%{opacity:.35}}
@media (prefers-reduced-motion:reduce){.ag-pulso{animation:none}}

/* Linha do tempo de eventos (Aprende) */
.ag-tl{list-style:none;margin:0;padding:0 0 0 18px;border-left:2px solid var(--ag-borda)}
.ag-tl__item{position:relative;padding:0 0 12px 8px}
.ag-tl__item::before{content:"";position:absolute;left:-25px;top:4px;width:10px;height:10px;border-radius:50%;
  background:var(--ag-s1);border:2px solid var(--ag-t3)}
.ag-tl__item--atual::before{border-color:var(--ag-acento);background:var(--ag-acento)}
.ag-tl__quando{font-size:.75rem;color:var(--ag-t3);font-variant-numeric:tabular-nums}
.ag-tl__titulo{color:var(--ag-t1);font-weight:600}
.ag-tl__texto{color:var(--ag-t2);font-size:.875rem}

/* Ganchos por key (classe st-key-NOME, estável) */
.st-key-ag-mapa{background:var(--ag-mapa);border-radius:.75rem}
.st-key-ag-detalhe{min-height:520px}
[class*="st-key-ag-cta-"] button,[class*="st-key-ag-cta-"] button *{color:var(--ag-sobre-acento)}
.ag-fim-pagina{display:none}
```

### 4.3.3 Regras de robustez (cada uma com teste ou evidência)

1. **Injeção única do CSS.** `theme.aplicar_tema()` chama `st.html(Path(".../theme.css"))` uma vez, em `app.py`.
   - Um `Path` `.css` vira `<style>` no contêiner de eventos e não ocupa espaço (código de `html.py` lido; comportamento verificado).
   - Uma *string* com caminho **não** é lida.
2. **O CSS não pode conter `<`, nem em comentário.** O sanitizador do `st.html` descarta o `<style>` inteiro: no S-UI-02, um comentário com `.st-key-<key>` anulou todo o tema. Teste: `test_css_sem_sinal_menor_que`.
3. **Seletores.**
   - Permitidos: `:root`, `.ag-*`, `.st-key-*`, `[class*="st-key-ag-"]`, elementos genéricos dentro desses ganchos, `@keyframes`, `@media`.
   - Proibidos: `[data-testid=…]`, classes geradas (`.st…`, `.css-…`, emotion), `iframe`.
   - Teste por expressão regular.
4. **HTML próprio só via `st.html`.** A exceção é a overline, com `st.markdown(unsafe_allow_html=True)`. Todo texto vindo de dados passa por `html.escape`. Notas de campo e laudos nunca entram em HTML próprio nem no tooltip (CA-013).
5. **Ícones só pela API nativa** (`:material/…:`). Fonte de ícones em HTML próprio depende de detalhe interno do Streamlit.
6. **Nativo antes de HTML próprio.** Usar `st.badge`, `st.metric(border=True)`, `st.container(border/key/horizontal)`, `st.dataframe`, `st.dialog`, `st.status`, `st.toast`, `st.segmented_control`, `st.pills`, `st.tabs`, `st.popover` e `st.expander`. HTML próprio só para selo, quádrupla, faixa, banner, linha do tempo e legenda.
7. **Botão primário sempre com `key` iniciada por `ag-cta-`.**
   - Problema medido: o Streamlit força texto branco no botão primário (`rgb(255,255,255)` sobre `#22D3EE`, ≈1,8:1, reprova AA).
   - Correção medida: o gancho `[class*="st-key-ag-cta-"] button` leva texto e ícone a `#04212B` (9,24:1).
   - Teste (AppTest): todo botão `primary` tem chave `ag-cta-*`.
8. **Chaves do `config.toml` validadas** contra `streamlit.config.get_config_options()`, porque o Streamlit só avisa no log quando encontra chave inválida.
9. **Versões fixas.** `streamlit==1.66.1`, `pydeck==0.9.3`, `altair==6.3.0` (DEC-027). Atualizar exige rodar de novo os `test_ui_*` e as capturas.

---

## 4.4 Arquitetura da UI e biblioteca de componentes

### 4.4.1 Arquivos (árvore do cap. 2, com os acréscimos deste capítulo marcados ✚)

```
implement/
├── .streamlit/config.toml                 TUI-02 (§4.3.1)
└── src/ui/
    ├── app.py                             confere cwd = implement/ e endereço de loopback (sem shim de sys.path), set_page_config,
    │                                      aplicar_tema(), st.logo, st.navigation  [TUI-02]
    ├── state.py                           contexto() → ContextoAplicacao (st.cache_resource → bootstrap; injeção por
    │                                      session_state["_aquagraph_contexto"]) e chaves de sessão (§4.4.6)  [TUI-02]
    ├── assets/aquagraph.svg            ✚  marca do st.logo (fontes do sistema no SVG — verificado)
    ├── pages/
    │   ├── tela1_monitoramento.py         Tela 1  [TUI-02 + tarefas F02/F03/F04/F07/F08/F10]
    │   ├── tela2_simulacao.py             Tela 2  [TUI-02 + tarefas F05/F06]
    │   └── galeria.py                  ✚  galeria de componentes com dados fictícios rotulados; só com AQUAGRAPH_GALERIA=1
    └── components/
        ├── textos.py                      textos canônicos (§4.7) — fonte única para UI e testes  [TUI-03]
        ├── theme.py  theme.css ✚          tokens + aplicar_tema()  [TUI-02]
        ├── formatting.py                  pt-BR, unidades, instantes, ausências (§4.2.9)  [TUI-03]
        ├── vm.py                       ✚  view-models de apresentação (§4.4.3), dataclasses congeladas  [TUI-03]
        ├── badges.py                      chip_status, chip_neutro, selo_proveniencia, linha_qualidade, valor_ausente  [TUI-03]
        ├── states.py                      estado(): vazio, carregando, executando, pendente, falha, indisponível, ilustrativo  [TUI-03]
        ├── cards.py                       cartao_kpi, banner_prioritario, linha_alerta, cartao_hipotese  [T02-05]
        ├── legend.py                      legenda_mapa e domínios FIXOS das escalas  [T02-04]
        ├── replay_bar.py                  faixa_reproducao + observar_reproducao (fragmento de 1 s) + deve_reexecutar (pura)  [TUI-02 mínima; TUI-04]
        ├── system_status.py               linha "Processamento: …", desenhada dentro do fragmento da faixa (cap. 2 §2.7.3)  [TUI-04]
        ├── dialogos.py                 ✚  abre e reabre diálogos pela chave ag_dialogo (§4.6.4)  [TUI-03]
        ├── map_layers.py                  camadas pydeck a partir de DTOs prontos (§4.5.3)  [T02-04]
        ├── map_viewer.py                  mapa_rede (MapViewer)  [T02-04, T04-03, T05-06, T07-05]
        ├── sector_dashboard.py            KPIs da F02  [T02-05]
        ├── sector_sync.py                 seleção única (tipo, id), externa × nativa (§4.5.4)  [T02-06]
        ├── pipe_inspector.py              painel_detalhes (trecho, nó, sensor, ocorrência)  [T03-03]
        ├── reading_timeline.py            grafico_serie (Altair) + linha_do_tempo (Aprende)  [T03-04]
        ├── occurrence_investigator.py     painel de investigação F04  [T04-02]
        ├── navigation.py                  "Investigar no Simulador" (session_state + query param)  [T04-04]
        ├── integration_panel.py           "Pendências de integração" (CA-005)  [TUI-05]
        ├── scenario_comparator.py         Tela 2, modo cenários  [T05-05]
        ├── sensor_planner.py              Tela 2, modo sensores  [T06-03, T06-04]
        ├── maintenance_prioritizer.py     tabela_ranking + detalhe F07  [T07-04]
        ├── priority_config.py             sensibilidade/importâncias (somente leitura)  [T07-06]
        ├── inspection_recorder.py         st.dialog "Registrar Resultado de Campo"  [T08-04]
        ├── detection_panel.py             resultados F10 (experimental)  [T10-07]
        └── chat_panel.py                  assistente; só se [f09] habilitado  [T09-05]
implement/tools/capturar_telas.py       ✚  capturas por CDP (§4.10.4)  [TUI-08]
```

### 4.4.2 Fluxo e fronteira

```
página → state.contexto() → ctx.<serviço>.<consulta>(…, cursor) → DTO pronto (contrato v2)
       → <componente>.vm_<x>(DTO) → view-model (strings pt-BR, tokens por nome)      # função pura, testável sem Streamlit
       → <componente>.<render>(vm, on_acao=…) → Streamlit
ação do usuário → componente devolve chave de ação → página chama o serviço → nova execução
```

- **As funções `vm_*`** (puras, junto de cada componente) formatam e mapeiam enum → rótulo/token. **Não** calculam limiar, severidade, atualidade, ordem, faixa, delta nem classe de Δ.
- **As funções de render** recebem só view-model. Não chamam serviços nem leem arquivos ou banco.
- **Serviços que a UI consome do `ContextoAplicacao`** (cap. 2). Os nomes de método ficam com o cap. 2 e o contrato v2 (DEC-032).

| Serviço (`ctx.…`) | O que a UI pede | Onde |
|---|---|---|
| `replay` | `estado_operacional()`: estado, cursor, total, instante simulado e processamento (`ativo`/`indisponivel`, com o limiar aplicado no serviço); pedidos `iniciar/pausar/retomar` (só modo operador) | faixa e linha de processamento (dentro do fragmento); painel "Controle da demonstração" |
| `consulta` | topologia esquemática (x/y de desenho, `sistema_coordenadas="ESQUEMA:net3"`), estado hidráulico **da amostra do cursor**, detalhe de elemento, série até o cursor, resumo do setor | mapa, KPIs, painel, gráficos |
| `alertas` | alertas ativos com severidade e duração; item do banner | aba Detecta, banner, anéis do mapa |
| `investigacao` | ocorrências, evidências, hipóteses, candidatos, recomendações, `hipoteses_indistinguiveis` | aba Localiza e investiga |
| `prioridade` | fila F07 na ordem do serviço, categoria/faixa, incerteza, fatores e fatores ausentes, `modelo_id`/`dataset_id` | aba Prioriza, camada F07 |
| `campo` | registrar inspeção/intervenção, histórico e versões de laudo, recomendação após inconclusivo | diálogo F08, aba Aprende |
| `integracao` | relatório de lote, registros em quarentena | aba Pendências de integração |
| `simulacao` | cenários, `estado_resultado`, criar/alterar, solicitar execução, comparação (Δ + classe), parecer | Tela 2, modo 1 |
| `sensores` | avaliação do sensor virtual (ganho, `sem_ganho`, prioridade, limitações) | Tela 2, modo 2 |
| `deteccao` | resultados F10 (com `[f10] habilitado`) | Detecta / Localiza |
| `tarefas` | estado de tarefa (fila, tentativa, limite) | `st.status` na Tela 2 |
| `assistente` | status e perguntas (com `[f09] habilitado`) | barra lateral |

- **Testes.** Injetam o contexto em memória: `at.session_state["_aquagraph_contexto"] = contexto_memoria(cursor=24)` (cap. 2), e herdam `CasoUI`, que limpa `st.cache_data`/`st.cache_resource` no `setUp` (§4.5.6).
- **Galeria.** A página `galeria.py` usa dados fictícios e mostra o selo "Dados de interface (fixture)". Só existe com `AQUAGRAPH_GALERIA=1`, nunca na implantação (AGENTS §2, regra 8).

### 4.4.3 View-models de apresentação (`src/ui/components/vm.py`)

`@dataclass(frozen=True)` contendo só strings formatadas, tokens por nome e números de controle (ex.: cursor). Nunca entidades de domínio.

```python
SeveridadeUI = Literal["critico", "alto", "atencao", "normal", "informativo"]
TipoSelo = Literal["simulado", "modelo", "sintetico", "ilustrativo", "experimental", "estimado"]
TipoEstado = Literal["vazio", "carregando", "executando", "pendente", "falha", "indisponivel", "ilustrativo", "concluido"]

@dataclass(frozen=True)
class RefElemento:
    tipo: Literal["no", "trecho", "sensor", "ocorrencia"]
    id: str                                   # canônico (DEC-030): N-10, T-101, B-335, S-001

@dataclass(frozen=True)
class AcaoVM:
    chave: str                                # ex.: "investigar_simulador"
    rotulo: str                               # sempre de textos.py
    icone: str | None = None
    primaria: bool = False                    # primária ⇒ key "ag-cta-<chave>"
    motivo_desabilitada: str | None = None
```

| View-model | Campos (resumo) | Consumido por |
|---|---|---|
| `KpiVM` | `rotulo`, `valor`, `detalhe`, `ajuda` | `cartao_kpi` |
| `SeloVM` | `tipo: TipoSelo`, `texto`, `detalhes: tuple[(rótulo, valor)]` (popover) | `selo_proveniencia` |
| `QualidadeVM` | `origem` (ex.: "Simulada"), `disponibilidade`, `validade`, `atualidade`, `excecoes: tuple[(tipo, texto)]`; a proveniência fica no `SeloVM` do bloco | `linha_qualidade` |
| `ReproducaoVM` | `estado`, `estado_rotulo`, `amostra_rotulo`, `instante_rotulo`, `velocidade_rotulo`, `processamento` (`ativo`/`indisponivel`) e `processamento_rotulo`, `sem_atualizacao_rotulo` (vazio até 90 s), `fracao_liberada` (0–1, dada pela consulta), `cursor`, `marcas`; IDs técnicos (cenário, reprodução) só em `detalhes` do popover | `faixa_reproducao` |
| `AtributoVM` / `SecaoVM` / `DetalheVM` | rótulo, valor, natureza (`modelo`/`cadastro`/`estimativa`/`desconhecido`/`nao_informado`/`nao_aplicavel`/`simulado`), nota/hipótese; seções (no trecho: "Modelo Net3" com DN, extensão e cotas, selo `Modelo Net3 — exemplo EPANET`; "Cadastro complementar" com material, ano e profundidade, selo `Sintético — dado demonstrativo`); selos; ações; severidade. As `vm_*` derivam `modelo` da origem `modelo` do atributo, nunca de `sintetico` | `painel_detalhes` |
| `LinhaRankingVM` | `posicao` (ordem do serviço), `trecho`, `categoria`, `pontuacao` (texto "0,82"), `incerteza`, `n_ausentes`, `selo_incerteza` | `tabela_ranking` |
| `EventoLinhaTempoVM` | `quando`, `titulo`, `texto`, `atual`, `versao`, `selos` | `linha_do_tempo` |
| `SerieVM` | `titulo`, `unidade`, `pontos` (instante, valor, origem, atualidade), `referencia`, `dominio_x` (fim = cursor/horizonte), `resumo` textual | `grafico_serie` |
| `BannerVM` | `nivel: SeveridadeUI \| "falha"`, `titulo`, `texto`, `acao`, `selo: SeloVM \| None` (proveniência do item; obrigatório quando a origem é mock ou experimental) | `banner_prioritario` |
| `LinhaAlertaVM` | `severidade`, `tipo_rotulo`, `texto`, `quando`, `selo: SeloVM \| None`, `ref: RefElemento` | `linha_alerta` (aba Detecta) |
| `EstadoVM` | `tipo: TipoEstado`, `titulo`, `texto`, `acoes` | `estado` |
| `MapaVM` / `LegendaVM` | camadas como `tuple[dict]` (x/y de desenho, RGBA de token, textos escapados), `centro`, `zoom`, `alt`, `tooltip_rodape`; legenda (unidade, classes, casos especiais, fonte) | `mapa_rede`, `legenda_mapa` |

### 4.4.4 Componentes: assinatura e limites

| Componente (módulo · assinatura) | Base | O que **NÃO** pode fazer |
|---|---|---|
| `cards.cartao_kpi(vm: KpiVM) -> None` | `st.metric(border=True)` | contar ou derivar valores; mostrar delta ou tendência (não há lastro); exibir "0" quando o serviço não informou (nesse caso usa `estado("indisponivel")`) |
| `badges.chip_status(rotulo: str, severidade: SeveridadeUI, *, ajuda: str \| None = None) -> None` | `st.badge` | deduzir severidade; usar cor de severidade em status de ocorrência, cenário ou tarefa, ou na F07 |
| `badges.chip_neutro(rotulo: str, *, icone: str \| None = None) -> None` | `st.badge(color="gray")` | — (para status, nunca para severidade) |
| `badges.selo_proveniencia(vm: SeloVM) -> None` e `badges.html_selo(vm) -> str` | `st.html` + `st.popover` | inferir proveniência; omitir o selo; escrever "medição real" ou "posição real" |
| `badges.linha_qualidade(vm: QualidadeVM) -> None` | `st.html` | calcular atualidade, validade ou duração; esconder a quádrupla; apagar valor desatualizado |
| `replay_bar.faixa_reproducao(vm: ReproducaoVM) -> None` | `st.html` | chamar `tick()`; avançar, recuar ou reiniciar; mostrar trecho futuro; oferecer velocidade (DEC-017); exibir controles |
| `replay_bar.observar_reproducao(consultar: Callable[[], ReproducaoVM], *, intervalo_s: float = 1.0) -> None` | `@st.fragment(run_every=intervalo_s)` + `st.rerun(scope="app")` quando `deve_reexecutar(renderizado, vm, interacao_aberta)` é verdadeiro | reexecutar a página se cursor, estado do replay **e** processamento não mudaram, ou se há diálogo aberto (`ag_dialogo`); escrever estado; consultar além do estado operacional (`replay.estado_operacional()`). Com diálogo aberto, a faixa continua se atualizando dentro do fragmento e mostra "Nova amostra disponível — a tela será atualizada ao fechar o formulário" |
| `replay_bar.deve_reexecutar(renderizado: tuple[int, str, str], vm: ReproducaoVM, interacao_aberta: bool) -> bool` | função pura | decidir por outra coisa que não (cursor, estado, processamento) e a flag de interação |
| `pipe_inspector.painel_detalhes(vm: DetalheVM \| None, *, on_acao: Callable[[str], None]) -> None` | `st.container(border=True, key="ag-detalhe")` | consultar serviço; interpolar pressão no trecho (pressão é de nó); transformar ausência em 0; executar a ação (só emite a chave) |
| `maintenance_prioritizer.tabela_ranking(linhas: Sequence[LinhaRankingVM], *, key: str, on_selecionar: Callable[[str], None]) -> None` | `st.dataframe(on_select=callback, selection_mode="single-row")` | reordenar ou reclassificar; mostrar % ou "probabilidade"; usar `ProgressColumn` (sugere probabilidade); esconder a coluna "Pos." |
| `reading_timeline.linha_do_tempo(eventos: Sequence[EventoLinhaTempoVM]) -> None` | `st.html` (`.ag-tl`) | inferir ou reordenar eventos; reescrever laudo (sempre citação; versão vigente com acesso às anteriores, DEC-048) |
| `reading_timeline.grafico_serie(vm: SerieVM, *, key: str) -> None` | `st.altair_chart` | buscar série; passar do cursor ou do horizonte no eixo; recortar negativos; derivar domínio do mín./máx. da série completa |
| `states.estado(vm: EstadoVM, *, on_acao: Callable[[str], None] \| None = None) -> None` | `st.container(border=True)` + markdown `:material/…:` + botões | tratar falha como vazio; mostrar zeros; esconder ações exigidas (CA-006) |
| `cards.banner_prioritario(vm: BannerVM \| None, *, on_acao=None) -> None` | `st.html` (`.ag-banner`) + botão | escolher o item; aparecer abaixo de `alerta` sem falha; usar linguagem diagnóstica ("provável vazamento"); omitir o selo de item mock ou experimental |
| `map_viewer.mapa_rede(vm: MapaVM, *, altura: int = 520, on_selecionar: Callable[[RefElemento \| None], None]) -> None` | `st.pydeck_chart` (`OrthographicView`) | ler `.inp` ou importar `wntr` (AGENTS §3.4); converter para lon/lat; usar mapa-base; calcular cor por regra; carregar a série completa |
| `legend.legenda_mapa(vm: LegendaVM) -> None` | `st.html` | legenda de camada invisível; omitir unidade ou caso `< 0` |

### 4.4.5 Proibições transversais da camada de UI (AGENTS §2–§3; teste `test_arquitetura` do cap. 2)

A UI **não**:
- implementa fórmula de diagnóstico, cálculo hidráulico ou regra de risco;
- chama `tick()` nem libera amostras (DEC-041);
- dispara simulação numa reexecução (CA-019 §2, RNF-008);
- lê amostras além do cursor (RNF-014);
- mistura a Tela 2 na Tela 1 (CA-020 §2);
- depende do assistente (DEC-011);
- importa `analysis`, `simulation`, `persistence`, `wntr`, `scipy` ou `networkx`;
- usa Plotly ou Folium;
- usa texto livre de dados como HTML ou como rótulo de botão.

### 4.4.6 Chaves de estado de sessão (`state.py`)

| Chave | Conteúdo | Escrita por |
|---|---|---|
| `_aquagraph_contexto` | `ContextoAplicacao` injetado | só testes (cap. 2) |
| `contexto_investigacao` | `{ocorrencia_id, hipotese_ids, trechos_candidatos, limite_amostra}` (cap. 3 §3.3.13) | "Investigar no Simulador" (DEC-045) |
| `ag_selecao` | `RefElemento \| None` | callbacks do mapa, listas, busca e banner |
| `ag_mapa_versao` | `int` (sufixo da key do mapa) | seleção externa (incrementa) |
| `ag_mapa_alvo` | `RefElemento \| None` (centralizar) | seleção externa |
| `ag_camada` / `ag_sobreposicoes` | camada temática / sobreposições | `st.segmented_control` / `st.pills` |
| `ag_cursor_renderizado` | (cursor, estado, processamento) do snapshot desenhado | início da execução da página |
| `ag_dialogo` | `{tipo, ids}` do diálogo aberto (registro de campo, assistente) ou ausente | botão que abre; limpo no envio e no `on_dismiss` (§4.6.4) |
| `ag_aba` | aba ativa da Tela 1 (`st.tabs(key="ag_aba", on_change="rerun")`) | usuário, banner, "Abrir Investigação", "Ver no Mapa" |
| `ag_modo_tela2` / `ag_cenario_ativo` | `"cenarios"`/`"sensores"` / id | Tela 2 |

---

## 4.5 Mapa da rede Net3

### 4.5.1 Técnica escolhida

**Mapa esquemático em coordenadas de desenho, com pydeck `OrthographicView(flip_y=False)`, sem mapa-base, sem escala métrica e sem norte** (DEC-029, C-06). Se o mapa falhar, a UI cai para a lista (F02).

**Por que essa técnica:**
- O manifesto tem `coordinate_crs: null`, e o desenho não tem escala: a razão comprimento/distância vai de 1 a ≈25.951.
- X 8–44,86 e Y 0–31,06 passariam silenciosamente como lon/lat.
- O pydeck já vem com o Streamlit, logo não há dependência nova.
- O `OrthographicView` está registrado no conversor JSON do bundle 1.66.1, e a seleção nativa e o tooltip funcionam (S-UI-01).

**O que foi rejeitado:**
- `st.map`: exige lat/lon e mapa-base.
- Georreferência sintética: proibida pela DEC-029.
- Folium e Plotly: excluídos pela DEC-027.

### 4.5.2 Evidência do spike S-UI-01 (TUI-01) — Streamlit 1.66.1, pydeck 0.9.3, Chrome 156 headless via CDP

| Verificação | Resultado observado | Como |
|---|---|---|
| Rede completa | 97 nós (92 junções, 2 reservatórios, 3 tanques) e 119 ligações (117 tubulações, 2 bombas); 72 IDs EPANET colidem entre nó e ligação → IDs tipados | `exportar_topologia.py` (papel do adaptador) + AppTest no JSON do deck |
| Vista | `OrthographicView`, `flipY=false`, sem `mapStyle`/`mapProvider`; extensão X 8,0–44,86 e Y 0,0–31,06; Lake no alto à esquerda, River no alto (Y para cima correto) | `test_s_ui_01` + captura 01 |
| Cor por severidade | ligações em vermelho/laranja e anéis em nós, com rótulo "ID · nível" | AppTest + captura 01 |
| Tooltip | aparece em 0,09–0,11 s com título (tipo + ID + EPANET), valor + instante e linha de proveniência | CDP (`.deck-tooltip`) |
| Seleção por clique | `st.pydeck_chart(on_select=callback, selection_mode="single-object", key=…)` aceito na 1.66.1. Nó → painel em 0,77–1,02 s; **ligação de 1–4 px** → 0,76 s | CDP + capturas 03–04 |
| Seleção pela lista | `st.dataframe(on_select, selection_mode="single-row")` → painel em 0,56 s (Chrome) / 0,63 s (Edge 156); mapa remontado e centralizado no elemento | CDP + captura 09 |
| Zoom/pan | **preservados** após reexecução que muda o spec (troca de camada), com a mesma `key` e o mesmo `initial_view_state` | capturas 06 × 07 |
| Desempenho | JSON do deck: 116,5 KiB (137,5 KiB antes de mover o texto constante para o template); serialização em 13–15 ms. View-model: 7,9 ms com cache por amostra (462–737 ms relendo os CSVs) | legenda de diagnóstico |
| Carga | `/_stcore/health` → `ok` em 1,9–2,7 s; 1ª carga até o mapa em 8,4–10,9 s (a frio); recarga em 2,46 s | CDP |
| WebGL | `WebGL 2.0 (OpenGL ES 3.0 Chromium)` no headless | CDP |
| Tracejado | `PathLayer` + `PathStyleExtension` desenha tracejado em `OrthographicView` | captura 11 |
| Testes | `test_s_ui_01`: 9 testes OK em ≈5 s | `unittest` |

**Conclusão:** spike **aprovado em experimento de planejamento não versionado**; o fallback em Altair não pareceu necessário. Como a evidência está só no scratchpad desta sessão, a **TUI-01 reexecuta o spike dentro do repositório** antes de qualquer componente de mapa: porta o `test_s_ui_01` para a primeira versão de `tests/test_ui_map_viewer.py` (sobre `topologia-v1`), refaz as verificações de navegador com `tools/capturar_telas.py` (clique em nó e em ligação, zoom preservado) e versiona o log e as capturas em `implement/reports/evidencias/M5/spike-s-ui-01/`. Só então a nota "aprovado" entra na DEC-029 e no `PROJECT_STATE.md`; se reprovar, vale a CT-04.

### 4.5.3 Camadas (`map_layers.py`, de baixo para cima)

| `id` | Tipo deck.gl | Dados | Codificação | `pickable` | Esmaecida com seleção ativa? |
|---|---|---|---|---|---|
| `destaque-lig` | `LineLayer` | ligação selecionada | `#22D3EE`, 9 px | não | — |
| `candidatos` | `LineLayer` | candidatos F04/F10 | `#F8FAFC` 50%, 7 px + rótulos `1º…` | não | sim (`getColor`) |
| `alerta-lig` | `LineLayer` | ligações com alerta | cor sólida da severidade, largura base + 2 px | não | sim |
| `ligacoes` | `LineLayer` (ou `PathLayer` tracejado) | 119 ligações | camada temática ou neutra; largura por diâmetro | **sim** | sim |
| `sensores` | `ScatterplotLayer` + `TextLayer` ("x"/"V") | 6 sensores do catálogo (DEC-037) + virtual | glifo por status | sim | preenchimento: sim |
| `nos` | `ScatterplotLayer` | 97 nós | temática ou neutra; 3 px (6 px em tanque e reservatório); contorno 1 px **em pixels** | **sim** | sim |
| `aneis` | `ScatterplotLayer` (`filled=False`) | nós com alerta | anel por severidade | não | **não** (só `getLineColor`) |
| `destaque-no` | `ScatterplotLayer` (`filled=False`) | nó selecionado | anel `#22D3EE` 11 px, traço 3 px | não | não |
| `rotulos` / `rotulos-alerta` | `TextLayer` (`character_set="auto"`) | tanques e reservatórios / "ID · nível" | `#CBD5E1` acima (−14 px) / cor da severidade à direita (+14 px) | não | a verificar |

### 4.5.4 Seleção, sincronização e foco (`sector_sync.py`, verificado no S-UI-01)

```python
def _chave() -> str:
    return f"mapa-{st.session_state['ag_mapa_versao']}"

def _ao_clicar_no_mapa() -> None:                       # on_select do st.pydeck_chart
    estado = st.session_state.get(_chave())             # PydeckState: selection.objects[<layer id>][0]
    st.session_state["ag_selecao"] = ref_do_evento(estado)   # clique vazio ou repetido → None
    st.session_state["ag_mapa_alvo"] = None

def selecionar_externamente(ref: RefElemento) -> None:       # lista, busca, banner, contexto, query param
    st.session_state["ag_selecao"] = ref
    st.session_state["ag_mapa_versao"] += 1            # nova key: zera a seleção nativa (sem esmaecimento)
    st.session_state["ag_mapa_alvo"] = ref             # novo initial_view_state centralizado (zoom 5)
```

- **Esmaecimento nativo.** Com seleção ativa, o Streamlit esmaece os objetos não selecionados a 40% (`unselectedOpacity = 102`, lido no bundle; visível nas capturas 03 e 04). Não é configurável e foi aceito como "foco". Por isso anéis de alerta e destaques usam só `get_line_color` e continuam nítidos.
- **Limpar seleção.** Clicar de novo no mesmo objeto limpa a seleção, assim como o botão nativo do gráfico (rótulo acessível `Clear selection: <alt>`).
- **Seleção externa.** Troca a `key`, e o deck é remontado centralizado no elemento, sem esmaecimento (captura 09).
- **Testes.** O AppTest não simula clique em pydeck. Testam-se a função pura `ref_do_evento()` e a injeção de `ag_selecao`.

### 4.5.5 Tooltip, legenda e textos

- **Tooltip.** Template com `{titulo}`, `{linha1}` e `{linha2}`; a linha de proveniência é constante, embutida no template (−15% no JSON). Os campos chegam formatados e escapados: IDs, números, rótulos e instantes, **nunca texto livre**. O tooltip nunca é o único lugar de uma informação.
- **Cabeçalho do mapa.** `Esquema da rede Net3 — sem localização geográfica` (DEC-051).
- **Legenda abaixo do mapa.** Unidade, classes, caso especial `< 0 mca · valor do modelo preservado` e fonte `Net3 · WNTR 1.5.0 / EPANET 2.2 · UTC · data de demonstração`.
- **`alt`.** `"Esquema da rede Net3 com 97 nós e 119 ligações"`, que vira `aria-label` também nos botões do gráfico.

### 4.5.6 Atualização com a reprodução

- **Quando redesenha.** O mapa só é redesenhado quando o cursor muda (`observar_reproducao`, §4.6.7), com a mesma `key` e o mesmo `initial_view_state`, o que preserva zoom e pan (verificado). Só as cores mudam.
- **O que pede.** A página pede **só a amostra do cursor**; as consultas atravessam as views liberadas (DEC-041, RNF-014).
- **Cache.** Topologia em `st.cache_data` por (`ctx.identidade`, id de preparação); amostra em `st.cache_data(max_entries=4)`, com a chave (`ctx.identidade`, preparação, replay, cursor). `ctx.identidade` identifica a instância de repositórios e a versão dos dados e entra como argumento hashable: o cache é global ao processo, e sem ela um teste AppTest receberia o valor deixado por outro (experimento `critica_viab/cache_apptest.py`: "teste B: contexto do teste A"). Os testes de UI herdam `CasoUI`, que limpa os caches no `setUp`; um teste de regressão roda dois contextos com o mesmo cursor em sequência e exige dados diferentes.

### 4.5.7 Desempenho (regras e orçamento)

- **Formato dos dados.** As camadas recebem `list[dict]`, nunca `DataFrame`. O Streamlit 1.66.1 tem um contorno interno para o pandas 3, mas não se deve depender dele.
- **Tooltip.** Textos constantes ficam no template.
- **Dimensões.** Altura de 520 px; canvas de ≈780×520 com `st.columns([0.68, 0.32])` numa janela de 1600 px. **Meta de dobra:** o topo do mapa fica a ≤ 380 px do topo da janela em 1366×768 e em 1536×864, conferido por `getBoundingClientRect` no roteiro de capturas (§4.10.4). Medido na revisão crítica com a pilha antiga (título, pergunta, faixa de 3 linhas, banner, KPIs, legenda e controles empilhados): o mapa começava em 728 px e não aparecia sem rolar em 1366×657 nem em 1536×730; daí o layout compacto do §4.6.2.
- **Orçamento por amostra.** JSON do deck ≤ 150 KiB, **asserção determinística** no `test_ui_map_viewer`. O tempo do view-model (alvo ≤ 50 ms) **não** é asserção da suíte, porque a suíte oscila entre 12 e 38 s nesta máquina e o CT-09 proíbe relaxar asserção depois: ele é medido como benchmark (mediana de 20 execuções) pelo `tools/relatorio_operacao.py` e registrado como evidência.

### 4.5.8 Armadilhas verificadas

| # | Armadilha | Correção |
|---|---|---|
| A1 | `<style>` com "<" + letra, mesmo em comentário, é descartado pelo sanitizador do `st.html` | CSS sem "<" + teste |
| A2 | O pydeck transforma qualquer string em expressão (`"pixels"` → `"@@=pixels"`) | `pydeck.types.String("pixels")` (e `String("auto")` em `character_set`) |
| A3 | Contorno do `ScatterplotLayer` sem `line_width_units` usa 1 unidade do mundo (≈15 px): os nós viram borrões | `line_width_units=String("pixels")`, `get_line_width=1` |
| A4 | Com seleção ativa, os não selecionados ficam esmaecidos a 40% | anéis e destaques só com `get_line_color`; seleção externa troca a `key` |
| A5 | `chrome --headless --screenshot` (sem CDP) captura só o esqueleto de carregamento (10 KB) | capturas via CDP (§4.10.4) |
| A6 | `innerText` aplica `text-transform` (overline em caixa alta) | verificar com `textContent` |
| A7 | `NumberColumn(format="%.2f")` usa ponto decimal | texto pt-BR pronto na `vm_*` |
| A8 | Botão primário com texto branco fixo (≈1,8:1) | `key="ag-cta-…"` + CSS (9,24:1) |
| A9 | `AppTest.from_file` resolve caminho relativo **a partir do arquivo de teste** | caminho absoluto (cap. 2 §2.8.2) |
| A10 | Sem `server.address`, o servidor escuta em todas as interfaces; e o `config.toml` só é lido em `<cwd>/.streamlit/` (1.66.1), então rodar fora de `implement/` ignora tema e endereço sem aviso | `address = "127.0.0.1"`; lançadores passam `--server.address 127.0.0.1`; o `app.py` para com `st.error` se o cwd não for `implement/` (§4.6.1) |

### 4.5.9 Quando o mapa não serve (alternativa)

- **Lista sincronizada sempre presente.** Não é só fallback: as abas e o `st.selectbox("Buscar elemento", …)` são operáveis por teclado. Isso atende à F02 ("falha no mapa → lista") e à acessibilidade.
- **Topologia indisponível.** O mapa dá lugar a `estado("falha")` com `Mapa indisponível no momento — use a lista abaixo.`; listas e painel continuam.
- **Navegador sem WebGL.** O canvas não desenha (mensagem nativa **a verificar**); a lista continua.
- **Plano B, não implementado agora.** Altair (`mark_rule` + `mark_circle`, `on_select`) caso uma atualização do pydeck regrida.

### 4.5.10 Proibido no mapa

- mapa-base ou tiles, `st.map`, escala em km, rosa-dos-ventos;
- "ao vivo" e "posição real";
- percentual ou probabilidade, inclusive o score dos candidatos (exibir só a posição);
- subsetores (DEC-028);
- colorir trecho por pressão, porque exigiria interpolação, que é cálculo;
- recortar pressão negativa;
- usar cores de severidade na camada F07.

---

## 4.6 Telas, navegação e fluxo

### 4.6.1 Casca e navegação (verificado no experimento `raiz_implement`)

```python
# src/ui/app.py — executado só a partir de implement/ (sem shim de sys.path; DEC-024, cap. 2 §2.7.1)
st.set_page_config(page_title="AquaGraph", page_icon=":material/water_drop:", layout="wide",
                   initial_sidebar_state="expanded")
state.exigir_execucao_local()                             # cwd/.streamlit/config.toml existe e, no perfil dev,
                                                          # server.address é de loopback; senão st.error + st.stop()
theme.aplicar_tema()                                      # st.html(Path(.../theme.css))
st.logo(str(ASSETS / "aquagraph.svg"), size="large")      # marca acima da navegação
paginas = [
    st.Page("pages/tela1_monitoramento.py", title="Monitoramento Operacional",
            icon=":material/monitor_heart:", url_path="monitoramento", default=True),
    st.Page("pages/tela2_simulacao.py", title="Simulação e Testes",
            icon=":material/science:", url_path="simulacao"),
]   # + st.Page("pages/galeria.py", ...) somente com AQUAGRAPH_GALERIA=1
pagina = st.navigation(paginas, position="sidebar")
with st.sidebar:
    controle_demonstracao()               # só com AQUAGRAPH_MODO_OPERADOR=1 (DEC-042)
    chat_panel.botao()                    # só com [f09] habilitado (DEC-050)
pagina.run()                              # cada página abre com a faixa (fragmento de 1 s), que inclui a linha
                                          # "Processamento: …" (system_status), e termina com o popover "Fontes de dados"
```

- **Execução** (DEC-025): a partir de `implement/`, `<venv>\Scripts\python.exe -m streamlit run src/ui/app.py --server.address 127.0.0.1`.
  - Verificado no planejamento: `python -m` põe `implement/` no `sys.path`, os imports `from src.ui…` funcionam e as rotas `/` e `/simulacao` respondem sem exceção.
  - Health `ok` em 1,9 s.
  - O Streamlit só lê o `config.toml` em `<cwd>/.streamlit/`; por isso rodar fora de `implement/` não é suportado e o `app.py` para com uma mensagem clara (A10).
- **Rotas.** `/` (igual a `/monitoramento`) e `/simulacao`.
- **Query params.** `?elemento=<tipo>:<id>` (Tela 1), `?ocorrencia=<id>` (DEC-045), `?cenario=<id>` e `?modo=sensores` (Tela 2). Todos entram por `selecionar_externamente`.
- **Fontes de dados.** Um único `st.popover("Fontes de dados")` no rodapé de cada tela, com o texto exato da DEC-052: `Rede: Net3 (WNTR 1.5.0) · Resultados: simulados (EPANET 2.2) · Cadastro complementar: sintético · Telemetria: simulada (reprodução)`. Não se repete na barra lateral nem na legenda do mapa.
- **Largura e altura.** Alvo ≥ 1280 px de largura; abaixo disso, as colunas empilham (comportamento nativo). Em altura, o topo do mapa fica a ≤ 380 px em 1366×768 e 1536×864 (§4.5.7).

### 4.6.2 Tela 1 — Monitoramento Operacional

```
┌──────────────────────┬──────────────────────────────────────────────────────────────────────────────────────┐
│ AquaGraph            │ Monitoramento Operacional                               Net3 — setor demonstrativo   │
│                      │ ┌ MODO DEMONSTRAÇÃO — TELEMETRIA SIMULADA ─────────────────────────────────────────┐ │
│ ▸ Monitoramento      │ │ ● Em andamento · Amostra 48 de 169 · Dia 2 · 23:00 UTC · Processamento: ativo    │ │
│   Operacional        │ └▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀▀───────────────────────────────────────────────────────────┘ │
│   Simulação e Testes │ ┌ ▌Alto ───────────────────────────────┐ ┌ Sensores ────┐ ┌ Alertas ┐ ┌ Ocorr. ─┐    │
│                      │ │ 1 situação exige atenção · [Abrir]   │ │ 6            │ │ 3      │ │ 1       │     │
│ ──────────────────── │ │ OCO-2026-001 em investigação         │ │ 1 sem comun. │ │ ativos │ │ abertas │     │
│ [Controle da         │ │ [Sintético — dado demonstrativo]     │ └──────────────┘ └────────┘ └─────────┘     │
│  demonstração]¹      │ └──────────────────────────────────────┘                                             │
│ [Assistente          │ ┌ MAPA DA REDE ──────────────────────────────────────┐ ┌ DETALHES ─────────────────┐ │
│  AquaGraph]³         │ │ Esquema da rede Net3 — sem localização geográfica  │ │ Tubulação T-169           │ │
│                      │ │ (Pressão)(Vazão)(Cadastro)(Prior.)  [x]Alertas     │ │ EPANET 169                │ │
│                      │ │ [x]Sensores [x]Candidatos  (rótulos recolhidos)    │ │ [Modelo Net3 — exemplo    │ │
│                      │ │ ┌──────────────────────────────────────────────┐   │ │  EPANET]                  │ │
│                      │ │ │  pydeck OrthographicView · 97 nós, 119 lig.  │   │ │ DN 203,2 mm · 1.389,9 m   │ │
│                      │ │ │  anel + rótulo "ID · nível" = alerta         │   │ │ [Sintético — dado         │ │
│                      │ │ │  halo ciano = selecionado · lista abaixo     │   │ │  demonstrativo]           │ │
│                      │ │ │  sem mapa-base, sem escala, sem norte        │   │ │ Material Desconhecido     │ │
│                      │ │ └──────────────────────────────────────────────┘   │ │ Ano      Não informado    │ │
│                      │ │ Pressão (mca) ■<20 ■20–40 ■40–60 ■60–80 ■≥80 ○<0   │ │ [Simulado — Net3/WNTR]    │ │
│                      │ └────────────────────────────────────────────────────┘ │ Vazão 12,4 L/s            │ │
│                      │                                                        │ sentido mont.→jus.        │ │
│                      │                                                        │ Simulada · Disponível ·   │ │
│                      │                                                        │ Válida · Atual            │ │
│                      │                                                        │ [Investigar no            │ │
│                      │                                                        │  Simulador]               │ │
│                      │                                                        │ [Registrar Resultado      │ │
│                      │                                                        │  de Campo]                │ │
│                      │                                                        └───────────────────────────┘ │
│                      │ Abas: [Detecta · Alertas] [Localiza e investiga · Ocorrências]                       │
│                      │       [Prioriza · Fila preventiva] [Aprende · Registros de campo]                    │
│                      │       [Pendências de integração]   (só a aba aberta é calculada)                     │
│                      │ Conteúdo da aba ativa: lista/tabela; selecionar uma linha sincroniza mapa            │
│                      │ e detalhes (e centraliza o mapa no elemento).                [Fontes de dados]⁴      │
└──────────────────────┴──────────────────────────────────────────────────────────────────────────────────────┘
```

Notas do wireframe (layout compacto, para o mapa ficar acima da dobra — §4.5.7):
- Sem subtítulo com a pergunta da tela (§4.1). A **faixa ocupa uma linha de texto**: o rótulo do modo é a borda superior e a trilha fina (2 px, liberada até o cursor) é a borda inferior; a velocidade `1 h simulada = 1 min (60×)` e os IDs da reprodução ficam no popover da faixa. "Sem atualização há N min" só aparece depois de 90 s.
- **Banner e KPIs na mesma linha** (`st.container(horizontal=True)`); o banner ocupa uma linha no navegador e leva o selo de proveniência do item (`BannerVM.selo`). Contagem de alertas na "Amostra 48 de 169" (cursor 47, Dia 2 · 23:00 UTC): `OCO-2026-001` (Alto), S-002 sem comunicação (Atenção) e pressão negativa do N-10 (Informativo; amostra 47 é uma das oito negativas); os acionamentos rotineiros de bomba e by-pass são eventos `informativo` e não contam (DEC-042).
- "Camada" e "Sobrepor" numa única linha, com `label_visibility="collapsed"`.
- No painel, um selo por bloco: `Modelo Net3 — exemplo EPANET` (DN e extensão do `.inp`), `Sintético — dado demonstrativo` (cadastro complementar) e `Simulado — Net3/WNTR` (hidráulica do instante, com a quádrupla `Simulada · Disponível · Válida · Atual`).
- ¹ Painel "Controle da demonstração" — `Iniciar`/`Pausar`/`Retomar` — só existe com `AQUAGRAPH_MODO_OPERADOR=1` (DEC-042).
- O banner só aparece com alerta ≥ Alto ou falha de dados; sem ele, os KPIs ocupam a linha.
- ³ O botão do assistente só existe com `[f09] habilitado` (DEC-050).
- ⁴ Popover único "Fontes de dados" no rodapé (DEC-052); a barra lateral e a legenda do mapa não repetem as fontes.

**Comportamento da Tela 1:**
- **Contexto único** (DEC-028): não há seletor de setor. O cabeçalho mostra `Net3 — setor demonstrativo`.
- **KPIs (F02).** Exatamente três, na linha do banner: Sensores (com "k sem comunicação"), Alertas ativos e Ocorrências abertas. As abas não repetem contagens.
- **Camadas.** Uma camada temática por vez (`st.segmented_control`), padrão "Pressão". As sobreposições ficam em `st.pills` com seleção múltipla: Alertas, Sensores e Candidatos.
- **Abas sob demanda.** `st.tabs(ABAS, key="ag_aba", on_change="rerun")`, renderizando só a aba com `.open` (por padrão o Streamlit 1.66.1 executa todas as abas a cada execução). O banner (`[Abrir]`), "Abrir Investigação" e "Ver no Mapa" trocam de aba gravando `st.session_state["ag_aba"]`. Um teste AppTest com espião prova que os serviços das abas fechadas não são chamados.
- **Painel de detalhes por tipo de elemento:**
  - **trecho (F03):** bloco "Modelo Net3" (atributos do `.inp`, natureza `modelo`); bloco "Cadastro complementar" com a natureza de cada atributo; hidráulica no instante (pressão nas extremidades = nós; vazão e velocidade = ligação); quádrupla; série (`grafico_serie`); intervenções;
  - **nó:** pressão, carga e demanda;
  - **sensor:** status, última comunicação, último valor com ressalva (CA-004);
  - **ocorrência:** resumo + botão `Abrir Investigação`.
- **Processamento.** A linha "Processamento: …" fica **dentro do fragmento** da faixa e vem de `replay.estado_operacional()` (limiar `[operacao] worker_sem_sinal_s` aplicado no serviço). Se o worker ficar mais de 10 s sem sinal, a mudança de `processamento` reexecuta a página mesmo sem o cursor andar, e a Tela 1 mostra estado de falha (`Processamento indisponível`) em vez de "sem alertas" (cap. 2 §2.7.3, CA-042).

### 4.6.3 Tela 1 — abas do ciclo Detecta → Localiza → Investiga → Prioriza → Aprende

```
┌ DETECTA · ALERTAS ───────────────────────────────────────────────────────────────────────────────────┐
│ Filtro: (Todos)(Sem comunicação)(Desatualizada)(Ocorrência)(Pressão negativa)(Detecção experim.)     │
│ [Alto]        Ocorrência aberta     OCO-2026-001 · 2 candidatos · [Sintético]         [Ver no Mapa]  │
│ [Atenção]     Sem comunicação       Sensor S-002 em T-149 · há 71 h (simulado)        [Ver no Mapa]  │
│ (nos cursores 3–6, 51–54, 99–102, 147–150: [Informativo] Leitura desatualizada · Sensor S-003)       │
│ [Informativo] Pressão negativa      N-10 · −0,7 mca · valor do modelo preservado      [Ver no Mapa]  │
│ Sem alertas: [Normal] Sem alertas ativos na janela liberada (até Dia 2 · 23:00 UTC).                 │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌ LOCALIZA E INVESTIGA · OCORRÊNCIAS ──────────────────────────────────────────────────────────────────┐
│ OCO-2026-001 · Anomalia de pressão · [Em investigação] · manual (relato) · 30/10 · [Sintético]       │
│ ┌ EVIDÊNCIAS ─────────────────────────────────────────┐ ┌ TRECHOS CANDIDATOS (não confirmados) ────┐ │
│ │ Relato EV-001: baixa pressão de madrugada no N-15   │ │ T-149 · derivação do ramal               │ │
│ │ Inspeção INSP-002 (acústica): inconclusiva          │ │ T-151 · única ligação do N-15            │ │
│ │ Ausente: pressão no N-15 (sem medição)              │ │ Lista não ordenada (sem pontuação)       │ │
│ └─────────────────────────────────────────────────────┘ └──────────────────────────────────────────┘ │
│ HIPÓTESES (candidatas, em ordem de ID; nenhuma pontuação exibida)                                    │
│ H1 Vazamento 10 L/s no T-151 | A favor: relato  | Contra: nenhuma | Ausente: pressão no N-15         │
│ H2 Consumo extra no N-15     | A favor: horário | Contra: nenhuma | Ausente: hidrômetro              │
│ [!] Hipóteses indistinguíveis com a instrumentação atual  (avaliado até Dia 2 · 23:00 UTC)           │
│ PRÓXIMA AÇÃO: [Investigar no Simulador] [Adicionar Medição] [Solicitar Inspeção de Campo]            │
│ Cada recomendação (expansor): Evidências · Limitações · Informações ausentes                         │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌ PRIORIZA · FILA PREVENTIVA ──────────────────────────────────────────────────────────────────────────┐
│ [Modelo demonstrativo — histórico sintético, não validado em rede real]                              │
│ Filtros: Categoria (Crítica)(Alta)(Média)(Baixa)(Insignificante) · Incerteza (Baixa)…(Indeterm.)     │
│ Pos │ Trecho │ Categoria │ Pontuação (não calibrada) │ Incerteza cadastral                  │ Aus.   │
│   1 │ T-<id> │ Alta      │ 0,82                      │ Incerteza Alta — Dados Insuficientes │ 3      │
│   2 │ T-<id> │ Média     │ 0,64                      │ Baixa                                │ 0      │
│ Linha selecionada: propensão 12 meses 0,52 (não calibrada) · ajuste de incerteza +0,30 ·             │
│ contribuição dos fatores (ablação) · fatores ausentes: Material, Ano de Instalação, Histórico        │
│ de Falhas · consequência estimada · recomendação · [Proveniência ▾] (modelo_id, dataset_id)          │
│ Expansor "Sensibilidade e importância" (T07-06): somente leitura; sem simular manutenção aqui.       │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌ APRENDE · REGISTROS DE CAMPO ────────────────────────────────────────────────────────────────────────┐
│ Filtro: ocorrência / trecho       ○ 30/10 · 09:00 UTC  Ocorrência aberta (relato EV-001)             │
│                                   ○ 30/10 · 09:30 UTC  Em investigação · 2 candidatos                │
│                                   ● 31/10 · 15:00 UTC  Inspeção acústica — inconclusiva [versão 1]   │
│                                     Recomenda-se reagendamento em período noturno ou                 │
│                                     realização de correlação acústica.                               │
│                                   ○ Dia 2 · 22:00 UTC  Bomba B-335 ligada (evento operacional)       │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘

┌ PENDÊNCIAS DE INTEGRAÇÃO ────────────────────────────────────────────────────────────────────────────┐
│ Lote <ID> · 24 recebidos · 23 validados · 0 rejeitados · 1 em quarentena                             │
│ Registro │ Fonte              │ ID externo │ Situação              │ Status   │ Motivo               │
│ OS-999   │ manutencao (sint.) │ PIPE-XYZ   │ Sem vínculo conhecido │ pendente │ trecho inexistente   │
└──────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Detecta**
- Alertas derivados no serviço, com a severidade definida em §4.2.2; cada linha leva o selo de proveniência do item (`LinhaAlertaVM.selo`: `Sintético` para itens dos mocks).
- Eventos operacionais `informativo` não aparecem aqui (vão para a aba Aprende). A lacuna do S-003 gera "Leitura desatualizada" nos cursores 3–6, 51–54, 99–102 e 147–150 (CA-003).
- Ocorrências automáticas da F10 aparecem como "Ocorrência aberta" com severidade Atenção e selo `Experimental — eventos sintéticos` (`[f10] habilitado`). Como a Tela 1 reproduz só a `reference-v1`, cujo resíduo é nulo, isso não acontece na demonstração normal; a F10 é demonstrada pelo painel experimental (§4.6.8).

**Localiza e investiga** (DEC-044)
- Evidências.
- Hipóteses em ordem de ID, **sem número** (a `confianca` não é exibida).
- Candidatos por posição `1º…` com selo `Não calibrado` **só quando há score**; com todos os scores nulos (a `OCO-2026-001`), em ordem de ID com o rótulo `Lista não ordenada`.
- Sob "evidência insuficiente" da F10, os candidatos aparecem como região sem ordem.
- O aviso de indistinguibilidade vem só do campo `hipoteses_indistinguiveis`, calculado pela tarefa `avaliacao_hipoteses` (DEC-044): `null` mostra `Não avaliado — execute os cenários das hipóteses` e a ação `Reavaliar Hipóteses` (só enfileira a tarefa). Nenhum texto afirma que uma hipótese é "mais provável".
- Recomendações com evidências, limitações e ausências.

**Prioriza** (DEC-047)
- Selo permanente do modelo.
- Tabela na ordem do serviço; detalhe com propensão (não calibrada), ajuste de incerteza, contribuições por ablação, fatores ausentes nomeados e consequência estimada; `modelo_id`/`dataset_id` só no popover de proveniência.
- O painel T07-06 é somente leitura. O "simular manutenção" da F07 §4.5 não entra na Tela 1, para respeitar a separação entre as telas.

**Aprende** (DEC-048)
- Histórico append-only de transições, inspeções e intervenções, mais os eventos operacionais `informativo` liberados (acionamentos de bomba e by-pass), que não viram alerta (DEC-042).
- Laudo vigente com acesso às versões anteriores.

**Pendências de integração** (DEC-039, CA-005)
- Lote com contagens: recebidos, validados, rejeitados, em quarentena.
- Registros com `Sem vínculo conhecido` e status `pendente` / `vinculado_manualmente` / `descartado_manualmente` (enum do contrato; cap. 3 §3.3.16-F).

### 4.6.4 Registro de campo (F08, T08-04)

```
┌ Registrar Resultado de Campo ────────────────────────────────────────────────────┐
│ Ocorrência OCO-2026-001 · Trecho T-151                                    [×]    │
│ Tipo de inspeção  (Visual)(Acústica)(Correlação)(Escavação)(CCTV)(Outro)         │
│ Data e hora       Dia 2 · 23:00 UTC — data de demonstração  [editar]             │
│ Resultado         (Normal)(Anomalia detectada)(Vazamento confirmado)             │
│                   (Ruptura confirmada)(Inconclusivo)                             │
│ Ponto verificado  nó/ligação (opcional, se diferente do trecho suspeito)         │
│ Notas do inspetor [ texto livre — exibido sempre como citação          ]         │
│ Reparo (se aplicável): tipo · material utilizado · diâmetro instalado            │
│ Justificativa     [ obrigatória (≥ 10 caracteres) se o resultado for Normal ]    │
│                                            [Cancelar]  [Registrar]               │
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **Diálogo.** `@st.dialog("Registrar Resultado de Campo", width="large", on_dismiss=limpar_dialogo)`, aberto pelo painel da ocorrência ou do trecho, ou pela recomendação `Solicitar Inspeção de Campo`.
  - **Aberto por estado, não por clique.** O botão só grava `st.session_state["ag_dialogo"] = {"tipo": "registro_campo", "ids": …}`; a página chama a função do diálogo **em toda execução** enquanto a chave existir, e a chave é limpa no envio e no `on_dismiss` (parâmetro existente na 1.66.1). Um diálogo aberto só por clique some na reexecução da página (experimento `critica_viab/rodar.py`: com a faixa a 1 s, o diálogo fechou quando o cursor mudou e o texto digitado se perdeu).
  - **Sem reexecução da página com diálogo aberto.** `deve_reexecutar(…, interacao_aberta=True)` devolve falso: a faixa continua se atualizando no fragmento e mostra `Nova amostra disponível — a tela será atualizada ao fechar o formulário`; o texto não confirmado é preservado. O mesmo padrão vale para o diálogo do assistente (F09).
  - **Teste.** `deve_reexecutar` como função pura; AppTest do fluxo completo com a flag (o AppTest não reproduz a reexecução restrita ao diálogo; sem a flag, o botão do diálogo some — `critica_viab/dialog_apptest.py`); no `roteiro_capturas.json`, um passo em que o diálogo continua aberto depois de uma liberação.
- **Opções.** Enums do contrato (DEC-048).
- **Data e hora.** O padrão é o "agora" simulado (DEC-035), editável.
- **Justificativa.** Obrigatória (≥ 10 caracteres) quando o resultado é `normal`, porque descarta a ocorrência.
- **Retorno.** `st.toast` de sucesso. Para `inconclusivo`, mostra a recomendação **vinda do serviço** (CA-010), e a ocorrência continua `Em investigação`.

### 4.6.5 Tela 2 — Simulação e Testes

Modo 1 — Cenários operacionais (F05):

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Simulação e Testes                                        [Ambiente de testes — resultados não alteram a Tela 1] │
│ Referência até Dia 2 · 23:00 UTC (Amostra 48 de 169) · [Proveniência ▾]                                          │
│ Contexto: OCO-2026-001 · rascunhos C-ALT-01 (H1), C-ALT-02 (H2) · candidatos T-151, T-149  [Limpar Contexto]     │
│ Modo: [ Cenários operacionais | Planejamento de sensores ]                                                       │
│ ┌ CENÁRIOS ──────────────────────────┐ ┌ DIFERENÇAS NO MAPA ────────────────┐ ┌ RESULTADO ─────────────────────┐ │
│ │ Referência [Calculado — Net3/WNTR] │ │ ( ΔP nos nós | ΔQ nas ligações )   │ │ C-ALT-03                       │ │
│ │ C-ALT-01   [Calculado — Net3/WNTR] │ │ ┌────────────────────────────────┐ │ │ Resultado Pendente de          │ │
│ │ C-ALT-03   [Pendente de Execução]  │ │ │ escala divergente centrada em 0│ │ │ Execução                       │ │
│ │ [Criar Cenário Alternativo]        │ │ │ ilustrativo = linhas tracejadas│ │ │                                │ │
│ │                                    │ │ │ pendente = nenhum valor        │ │ │ [Executar Simulação]           │ │
│ │ ALTERAÇÕES (Net3)                  │ │ └────────────────────────────────┘ │ │ [Carregar Resultado            │ │
│ │ Demanda no nó (× ou + L/s)         │ │ ΔP (mca)  −  ▒▒  0  ▒▒  +          │ │  Ilustrativo]¹                 │ │
│ │ Vazamento no nó (emissor)          │ │ Até Dia 2 · 23:00 UTC              │ │                                │ │
│ │ Vazamento na tubulação (L/s)       │ └────────────────────────────────────┘ │ Na fila → Em execução          │ │
│ │ Bomba B-10 / B-335: ligar,         │                                        │ tentativa 1 de 2 · 120 s       │ │
│ │ desligar, velocidade 0,5–1,2       │                                        │ [Proveniência ▾]               │ │
│ │ Fechar tubulação (equivale a       │                                        │ [Simulado — Net3/WNTR]         │ │
│ │ fechar registro)                   │                                        └────────────────────────────────┘ │
│ │ Net3 não possui válvulas           │                                                                           │
│ │                                    │                                                                           │
│ │ REVISÃO DE PARÂMETROS              │                                                                           │
│ │ N-<id>: demanda × 1,20             │                                                                           │
│ └────────────────────────────────────┘                                                                           │
│ ┌ CURVAS TEMPORAIS · elemento selecionado N-<id> ──────────────────────────────────────────────────────────────┐ │
│ │ Referência (contínua) × Alternativa (tracejada) · mesma escala · eixo até o horizonte                        │ │
│ │ Variação %: "—" quando |referência| < 0,1 (regra da comparação)                                              │ │
│ └──────────────────────────────────────────────────────────────────────────────────────────────────────────────┘ │
│ ┌ PARECER TÉCNICO ─────────────────────────────────────────────────────────────────────────────────────────────┐ │
│ │ Conclusões [ …                      ]  Limitações [ …                      ]  [Salvar Parecer]               │ │
│ │ Registro append-only (versão n; substitui a anterior sem apagá-la)                                           │ │
│ └──────────────────────────────────────────────────────────────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

Notas do modo 1:
- ¹ "Carregar Resultado Ilustrativo" só aparece quando existe resultado ilustrativo para o cenário (DEC-045).
- Vazamento em tubulação: divisão da tubulação no ponto médio, já exercitada no planejamento; a regra de extração (vazão do `T-151` = segmento do lado de alimentação; ponto de vazamento como pseudo-elemento `PV-<trecho>`, fora do mapa de IDs) é fixada e testada na T05-02.d (cap. 2 §2.5.4).
- IDs técnicos (preparação, execução, versão) ficam no popover `Proveniência`, não no corpo da tela.

Modo 2 — Planejamento de sensores (F06):

```
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ Simulação e Testes                                        [Ambiente de testes — resultados não alteram a Tela 1] │
│ Referência até Dia 2 · 23:00 UTC (Amostra 48 de 169) · [Proveniência ▾]                                          │
│ Contexto: OCO-2026-001 · rascunhos C-ALT-01 (H1), C-ALT-02 (H2) · candidatos T-151, T-149  [Limpar Contexto]     │
│ Modo: [ Cenários operacionais | Planejamento de sensores ]                                                       │
│ ┌ CENÁRIOS A DISTINGUIR (≥ 2) ───────┐ ┌ MAPA · clique posiciona o sensor ──┐ ┌ AVALIAÇÃO ─────────────────────┐ │
│ │ [x] C-ALT-01  [x] C-ALT-02         │ │ ┌────────────────────────────────┐ │ │ Modalidade: Investigação       │ │
│ │ Modalidade: (Investigação)         │ │ │ anel duplo + "V" = virtual     │ │ │ Objetivo: Discriminação        │ │
│ │             (Planejamento)         │ │ │ altera a observação, não a     │ │ │ Ganho: 0 de 1 par ainda        │ │
│ │ Objetivo: (Discriminação)          │ │ │ física; sensores por status    │ │ │ não discriminado               │ │
│ │           (Cobertura)              │ │ └────────────────────────────────┘ │ │ Prioridade: Baixa              │ │
│ │ SENSOR VIRTUAL                     │ └────────────────────────────────────┘ │                                │ │
│ │ Grandeza: (Pressão → nó)           │                                        │ [Sem ganho] A instalação       │ │
│ │           (Vazão → ligação)        │                                        │ de sensor neste nó não         │ │
│ │ Local: N-<id> (clique no mapa      │                                        │ melhora a discriminação        │ │
│ │ ou lista)                          │                                        │ entre as hipóteses             │ │
│ │ [Avaliar]                          │                                        │ investigadas                   │ │
│ └────────────────────────────────────┘                                        │ Limitações · Ausências         │ │
│                                                                               │ [Mover e Reavaliar]            │ │
│                                                                               └────────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

**Comportamento da Tela 2:**
- **Isolamento (CA-020 §2).** Faixa fixa "Ambiente de testes" no topo. Os resultados ficam em tabelas próprias e nada aparece na Tela 1.
- **Horizonte (DEC-043).** Curvas, Δ e avaliação F06 vão só até o cursor do snapshot, mostrado no cabeçalho. Com cursor −1, a mensagem é `Aguardando amostras liberadas — a comparação usa somente o período já reproduzido`.
- **Alterações oferecidas** (DEC-031):
  - demanda no nó: multiplicador ou acréscimo em L/s;
  - vazamento no nó, por coeficiente de emissor;
  - vazamento na tubulação (divisão no ponto médio; T05-02.d);
  - bombas `B-10`/`B-335`: ligar, desligar ou velocidade relativa de 0,5 a 1,2;
  - `Fechar tubulação (equivale a fechar registro)`.

  Não há controle de válvula: a Net3 não tem nenhuma.
- **Estado do resultado** (DEC-045):
  - chips `Pendente de Execução`, `Em execução`, `Falhou`, `Calculado — Net3/WNTR` e `Ilustrativo`;
  - o painel de resultado usa o texto do CA-006;
  - a execução é uma tarefa persistente: `st.status` mostra estado, "tentativa X de 2" e limite de 120 s, acompanhado por `st.fragment(run_every=2)`. A Tela 1 continua atualizando. Se a tarefa está na fila e `replay.estado_operacional().processamento` é `indisponivel`, o status mostra `Aguardando o processamento — a execução começa quando o worker voltar`, em vez de "Na fila" sem explicação.
- **Parecer técnico.** Conclusões + limitações, append-only com versão (DEC-045).
- **Modo 2** (DEC-046):
  - ≥ 2 cenários;
  - modalidade investigação/planejamento e objetivo discriminação/cobertura;
  - grandeza: pressão → nó, vazão → ligação;
  - o sensor virtual é posicionado pelo mesmo mecanismo de seleção (§4.5.4).
  - O ganho aparece como **pares**, por exemplo "0 de 1 par ainda não discriminado", e não como percentual. `sem_ganho` mostra o texto do CA-008.

### 4.6.6 Passagem de contexto entre as telas

- **"Investigar no Simulador"** (F04, T04-04, DEC-045): grava `st.session_state["contexto_investigacao"]` e chama `st.switch_page("pages/tela2_simulacao.py", query_params={"ocorrencia": id})`.
  - A Tela 2 **reabre os cenários já associados** às hipóteses (na `OCO-2026-001`, `C-ALT-01` e `C-ALT-02`) e só cria **rascunho** para hipótese sem cenário; nada é executado automaticamente. Ao fim de cada execução de cenário de hipótese, o worker reavalia a indistinguibilidade (tarefa `avaliacao_hipoteses`, DEC-044).
  - Já verificado no S-UI-03: troca por `session_state` + `switch_page`. A assinatura com `query_params` foi confirmada.
- **"Adicionar Medição"**: abre a Tela 2 no modo sensores, com os cenários das hipóteses pré-selecionados.
- **Tela 2 → Tela 1**: não há retorno automático de resultados. O link "Voltar à ocorrência" usa `?elemento=ocorrencia:<id>`.

### 4.6.7 Faixa de reprodução e controle

- **Conteúdo** (`replay_bar.py`; versão mínima na TUI-02, completa na TUI-04), numa linha de texto:
  - `Modo demonstração — telemetria simulada` (rótulo da borda) · estado · `Amostra k de 169` · `Dia N · HH:MM UTC` · `Processamento: ativo|indisponível`;
  - trilha fina liberada até o cursor (borda inferior), com marcas D1–D8 e **nenhum valor ou marcador futuro**;
  - no popover da faixa: `1 h simulada = 1 min (60×)`, IDs do cenário, da preparação e da reprodução;
  - `Sem atualização há N min` só depois de 90 s sem consulta bem-sucedida.
- **Estados** (DEC-051):
  - `Reprodução não iniciada`;
  - `Reprodução em andamento` (ponto pulsante);
  - `Reprodução pausada`;
  - `Reprodução concluída — sem reinício automático` (fim da série, CA-051);
  - `Reprodução encerrada pelo operador` (estado terminal `encerrada`, sem alerta; DEC-041);
  - `Reprodução interrompida por falha` (DEC-041).
- **Controle** (DEC-042):
  - **Avaliadores:** somente leitura, sem botões.
  - **Operador** (`AQUAGRAPH_MODO_OPERADOR=1`, só local): painel "Controle da demonstração" na barra lateral, com `Iniciar`, `Pausar` e `Retomar`, ou a CLI `tools/replay_ctl.py`. Os dois **só registram tarefas** `controle_replay`; a UI nunca libera amostras.
  - Velocidade fixa (DEC-017). Não há "reiniciar" nem salto no tempo.
- **Atualização** (padrão verificado no S-UI-04, com 1 s, em experimento de planejamento):
  - `observar_reproducao` roda num fragmento `run_every=1`, que redesenha só a faixa e a linha de processamento, a partir de `replay.estado_operacional()`;
  - quando cursor, estado **ou** processamento diferem de `ag_cursor_renderizado` **e não há diálogo aberto** (`ag_dialogo`), chama `st.rerun(scope="app")` e produz um snapshot coerente; com diálogo aberto, só a faixa muda e mostra `Nova amostra disponível — a tela será atualizada ao fechar o formulário` (§4.6.4). A decisão fica na função pura `deve_reexecutar(renderizado, vm, interacao_aberta)`;
  - assim, se o worker cai, a mudança de `processamento` para `indisponivel` reexecuta a página mesmo com o cursor parado (CA-042);
  - medido no planejamento: 13 consultas e só 2 execuções completas; a mudança apareceu em 1,14 s;
  - mudança de estado gera um único `st.toast`.

### 4.6.8 Onde cada feature aparece

| Feature | Onde | Componentes | Ciclo |
|---|---|---|---|
| F01 | aba **Pendências de integração**; selos e popover de proveniência | `integration_panel`, `badges` | base |
| F02 | Tela 1: cabeçalho do setor, KPIs, mapa e camadas, aba **Detecta** | `sector_dashboard`, `map_viewer`, `cards` | Detecta |
| F03 | Tela 1: painel de detalhes + série | `pipe_inspector`, `reading_timeline` | Localiza / Investiga |
| F04 | aba **Localiza e investiga**, candidatos no mapa, ações | `occurrence_investigator`, `navigation`, `map_layers` | Localiza / Investiga |
| F05 | Tela 2, modo 1 | `scenario_comparator`, `states`, `reading_timeline` | Investiga |
| F06 | Tela 2, modo 2 | `sensor_planner`, `map_viewer` | Investiga |
| F07 | aba **Prioriza** + camada "Prioridade preventiva" | `maintenance_prioritizer`, `priority_config`, `map_layers` | Prioriza |
| F08 | diálogo + aba **Aprende** | `inspection_recorder`, `reading_timeline` | Aprende |
| F09 (último, opcional) | barra lateral → `st.dialog` do assistente, aberto pela chave `ag_dialogo` (mesmo padrão do §4.6.4); atalhos pela ação permitida | `chat_panel`, `states`, `dialogos` | transversal |
| F10 (experimental) | **Detecta**: estado do detector sobre o replay (normalmente "sem detecção", porque a referência não tem vazamento) e, num expansor `Avaliação experimental — eventos sintéticos de teste`, o painel que mostra para um evento da divisão de teste o alarme por janela e os candidatos (ranking ou região), com os selos `Experimental — eventos sintéticos` e `Não calibrado`. A F10 não muda a fonte da Tela 1 (DEC-035, DEC-049) | `detection_panel` | Detecta / Localiza |

Comportamento da F09:
- **Desabilitada:** nada aparece.
- **Habilitada com o Ollama fora:** o diálogo mostra `Assistente indisponível no momento` (CA-011/CA-046), sem exceção e sem bloquear.

---

## 4.7 Textos canônicos de UI

**Fonte única:** `src/ui/components/textos.py` (§4.12, item 1), com constantes importadas pela UI e pelos testes.

**Origem dos textos:** a tabela aplica a DEC-051 e completa os casos que ela não lista. Os itens marcados **(+)** são acréscimos propostos à DEC-051.

**Caixa:** inicial maiúscula em cada palavra só em botões e selos (DEC-051).

| Caso | Texto canônico (exato) | Fonte |
|---|---|---|
| Nomes das telas | `Monitoramento Operacional` · `Simulação e Testes` | DEC-051 (DEC-015) |
| Faixa de modo | `Modo demonstração — telemetria simulada` | SDD §5.1 |
| Cabeçalho da Tela 2 (+) | `Ambiente de testes — resultados não alteram a Tela 1` | CA-020 (§2) |
| Setor | `Net3 — setor demonstrativo` | DEC-028 |
| Mapa | `Esquema da rede Net3 — sem localização geográfica` | DEC-051 |
| CA-006 | `Resultado Pendente de Execução`; ações `Executar Simulação` · `Carregar Resultado Ilustrativo` | DEC-051 |
| Chips de estado do cenário (+) | `Pendente de Execução` · `Em execução` · `Falhou` · `Calculado — Net3/WNTR` · `Ilustrativo` | DEC-045 |
| Proveniência | `Simulado — Net3/WNTR` · `Modelo Net3 — exemplo EPANET` (atributos do `.inp`; chip `Modelo`) · `Sintético — dado demonstrativo` · `Resultado Ilustrativo — Mock Demonstrativo` | DEC-033 |
| Selo F10 | `Experimental — eventos sintéticos` (+ `Não calibrado` no score) | DEC-049 |
| Selo F07 | `Modelo demonstrativo — histórico sintético, não validado em rede real` | DEC-047 |
| CA-009 | `Incerteza Alta — Dados Insuficientes` (`alta`); `Incerteza Indeterminada — Dados Insuficientes`; `Incerteza Média` | DEC-051 |
| Score (+) | coluna `Pontuação (não calibrada)`; selo `Não calibrado`; `Experimental` | produto §6.4; DEC-044; DEC-049 |
| CA-007 | `Hipóteses indistinguíveis com a instrumentação atual` | DEC-051 |
| F04 não avaliada (+) | `Não avaliado — execute os cenários das hipóteses` | DEC-044 |
| Candidatos sem score (+) | `Lista não ordenada` | DEC-044 |
| CA-008 | `A instalação de sensor neste nó não melhora a discriminação entre as hipóteses investigadas` (vem do serviço) | DEC-051 |
| CA-010 | `Recomenda-se reagendamento em período noturno ou realização de correlação acústica.` (vem do serviço) | DEC-051, DEC-048 |
| CA-011 / CA-046 | `Assistente indisponível no momento` | DEC-051 |
| CA-005 | `Sem vínculo conhecido`; painel `Pendências de integração` | DEC-051, DEC-039 |
| Ausências | `Desconhecido` (origem explicitamente desconhecida) · `Não informado` (demais nulos cadastrais) · `Não se aplica` (velocidade de bomba) | DEC-051 |
| Ações | `Investigar no Simulador` · `Solicitar Inspeção de Campo` · `Adicionar Medição` · `Criar Cenário Alternativo` · `Registrar Resultado de Campo` | DEC-051 |
| Outras ações (+) | `Salvar Parecer` · `Avaliar` · `Mover e Reavaliar` · `Ver no Mapa` · `Tentar Novamente` · `Ver Detalhes` · `Limpar Contexto` · `Abrir Investigação` · `Reavaliar Hipóteses` · `Assistente AquaGraph` · `Fontes de dados` · `Proveniência` | — |
| Atalhos do assistente | pela **ação permitida**: `abrir_tela_2` → `Investigar no Simulador`; `abrir_modal_inspecao` → `Solicitar Inspeção de Campo`. O rótulo produzido pelo LLM é ignorado | DEC-050 |
| Replay | `Reprodução não iniciada` · `Reprodução em andamento` · `Reprodução pausada` · `Reprodução concluída — sem reinício automático` · `Reprodução encerrada pelo operador` · `Reprodução interrompida por falha` | DEC-051 |
| Faixa com formulário aberto (+) | `Nova amostra disponível — a tela será atualizada ao fechar o formulário` | §4.6.4 |
| Sem atualização (+) | `Sem atualização há {N} min` (só depois de 90 s) | §4.2.9 |
| Velocidade (+) | `1 h simulada = 1 min (60×)` | DEC-017 |
| Instante (+) | `Dia {n} · {HH:MM} UTC` + `UTC · data de demonstração` | DEC-035 |
| Banner | `{N} situação(ões) exige(m) atenção` + nível | DEC-042 |
| Severidade (+) | `Crítico` · `Alto` · `Atenção` · `Normal` · `Informativo` | §4.2.2 |
| Sem alertas (+) | chip `Normal` + `Sem alertas ativos na janela liberada (até {instante}).` | CA-042 |
| Falha de dados (+) | `Falha ao obter os dados da reprodução.` + `Isto não indica ausência de anomalia.`; worker sem sinal: `Processamento indisponível`; tarefa na fila sem worker: `Aguardando o processamento — a execução começa quando o worker voltar` | CA-042; cap. 2 |
| Horizonte da Tela 2 | `Aguardando amostras liberadas — a comparação usa somente o período já reproduzido` | DEC-043 |
| Pressão negativa | `< 0 mca · valor do modelo preservado` (legenda); `{valor} mca (abaixo de zero; valor do modelo preservado)` (valor) | DEC-034 |
| Sentido (+) | `sentido montante→jusante` / `sentido jusante→montante` | DEC-034 |
| Fechamento de tubulação | `Fechar tubulação (equivale a fechar registro)` | DEC-031 |
| Vazios | `Nenhum sensor neste setor` · `Sem leituras disponíveis` · `Dados hidráulicos não disponíveis` · `Sem evidências disponíveis para análise` | DEC-051 |
| F04 sem candidatos (+) | `Nenhum trecho candidato com as evidências atuais — localização limitada` | F04 |
| F10 insuficiente (+) | `Evidência insuficiente para localizar — candidatos apresentados como região, sem ordem` | DEC-049 |
| Mapa indisponível (+) | `Mapa indisponível no momento — use a lista abaixo.` | F02 |
| Painel F10 (+) | `Avaliação experimental — eventos sintéticos de teste` | DEC-049 |
| Status de ocorrência (+) | `Aberta` · `Em investigação` · `Confirmada` · `Resolvida` · `Descartada` | DEC-048 |
| Tarefa (+) | `Na fila` · `Em execução` · `Concluída` · `Falhou` · `Aguardando nova tentativa` · `Cancelada` | `AnalyticalTask.estado` |
| Sensor (+) | `Ativo` · `Intermitente` · `Sem comunicação` · `Desativado` · `Sensor virtual` | contrato `Sensor` |

---

## 4.8 Estados: vazio, carregando, erro, indisponível (e correlatos)

```
┌ PENDENTE (CA-006) ───────────────────────────┐  ┌ ILUSTRATIVO (F05) ───────────────────────────┐
│ Resultado Pendente de Execução               │  │ Resultado Ilustrativo — Mock Demonstrativo   │
│ Nenhum valor numérico disponível.            │  │ Valores sem base Net3/WNTR identificável.    │
│ [Executar Simulação]                         │  │ Borda tracejada rosa + hachura (indelével)   │
│ [Carregar Resultado Ilustrativo]             │  │                                              │
└──────────────────────────────────────────────┘  └──────────────────────────────────────────────┘
┌ FALHA DE DADOS (CA-042) ─────────────────────┐  ┌ INDISPONÍVEL (CA-011 / CA-046) ──────────────┐
│ Falha ao obter os dados da reprodução.       │  │ Assistente indisponível no momento           │
│ Isto não indica ausência de anomalia.        │  │ As demais funções seguem disponíveis.        │
│ [Tentar Novamente]  [Ver Detalhes]           │  │                                              │
│                                              │  │                                              │
└──────────────────────────────────────────────┘  └──────────────────────────────────────────────┘
┌ VAZIO (F02/F03/F04) ─────────────────────────┐  ┌ EXECUTANDO (CA-043) ─────────────────────────┐
│ Nenhum sensor neste setor                    │  │ Executando simulação · tentativa 1 de 2      │
│ Sem leituras disponíveis                     │  │ limite 120 s · Execução <ID>                 │
│ Dados hidráulicos não disponíveis            │  │ A Tela 1 continua atualizando.               │
│ Sem evidências disponíveis para análise      │  │                                              │
└──────────────────────────────────────────────┘  └──────────────────────────────────────────────┘
```

| Estado | Quando | Como aparece | Proibido |
|---|---|---|---|
| **Vazio** | consulta válida sem itens | `estado(EstadoVM("vazio", …))`: `:material/inbox:` + texto canônico | zero; tabela vazia sem texto; chip "Normal" |
| **Carregando** (página) | primeira execução | esqueleto nativo; `st.spinner("Carregando dados da reprodução…")` só em consulta lenta | spinner sem fim; esconder falha |
| **Executando** (tarefa) | simulação ou avaliação na Tela 2 | `st.status` com estado, "tentativa X de 2", limite de 120 s e ID da execução (CA-043) | travar a Tela 1; botão de execução duplicada |
| **Pendente** | cenário sem resultado | CA-006; mapa e curvas sem valores | zeros, mapa colorido |
| **Erro / falha de dados** | serviço, consulta ou worker falha | banner `nivel="falha"` (borda neutra, **não** vermelha) + estado no bloco; `Tentar Novamente` / `Ver Detalhes` (ID técnico, sem traceback: `showErrorDetails="none"`) | verde ou "Normal"; traceback; esconder a idade dos dados anteriores |
| **Indisponível** | dependência fora (assistente, banco, topologia) | texto canônico discreto; o resto segue (CA-011, CA-046) | exceção; bloqueio da navegação |
| **Desatualizado** | `atualidade = desatualizada` | chip fantasma com a duração; valor e instante preservados (CA-003) | apagar o valor ou tratá-lo como inválido |
| **Ilustrativo** | só pela ação "Carregar Resultado Ilustrativo" | banner hachurado + selo + tracejado no mapa | misturar com calculado sem selo |
| **Concluído** (replay) | última amostra liberada | texto canônico, sem pulso (CA-051) | loop ou reinício automático |
| **Sem vínculo** | registro em quarentena (CA-005) | linha no painel de pendências | associar ao trecho vizinho |

---

## 4.9 Acessibilidade e checklist "sem informação desnecessária"

**Acessibilidade (meta: WCAG 2.1 AA naquilo que depende do AquaGraph)**
- **Contraste.**
  - Pares de tokens verificados: 88, com 0 falhas (texto ≥ 4,5:1; gráficos e contornos ≥ 3:1).
  - Medidos no navegador: legenda nativa (6,17:1) e CTA corrigido (9,24:1).
  - `test_ui_components` recalcula a cada mudança de token.
- **Nada só por cor.**
  - Severidade: texto + ícone + tamanho e espessura do anel + rótulo "ID · nível".
  - Proveniência: texto + contorno, tracejado ou hachura.
  - Qualidade: texto + ícone.
  - Incerteza F07: tracejado + texto.
  - Δ: sinal + legenda.
  - Sensores: forma + letra.
  - Candidatos: rótulos `1º…`.
- **Teclado.** O mapa (canvas) não é operável por teclado. Por isso toda seleção existe também na lista (`st.dataframe`) e em `Buscar elemento` (`st.selectbox`), e todas as ações ficam em botões fora do mapa.
- **Leitores de tela.**
  - `alt` no `st.pydeck_chart`.
  - `role="status"`/`role="alert"` nos blocos próprios, **sem** região viva na faixa (que muda a cada segundo).
  - Mudança relevante de estado gera um `st.toast` único.
- **Movimento.** Uma única animação, desligada por `prefers-reduced-motion`.
- **Texto.** Mínimo de .75rem.
- **Idioma.**
  - A interface está em pt-BR.
  - Os rótulos do próprio Streamlit continuam em inglês (`Clear selection`, `Fullscreen`, `Download as CSV`, `Search`, `Show/hide columns`), sem configuração na 1.66.1.
  - O atributo `lang` do documento está **a verificar**.
- **Tooltip.** Nunca é o único lugar de uma informação.

**Checklist "sem informação desnecessária"** (aplicar em toda fatia de UI antes do commit; a TUI-07 revisa tudo)
- [ ] Todo número tem unidade, instante e origem e vem de serviço. Nada de métrica decorativa (km de rede, habitantes, "x modelos", %, R$, "economia").
- [ ] No máximo os 3 KPIs da F02 na Tela 1. A faixa do ciclo 01–05 da referência não entra: o ciclo já está nas abas.
- [ ] Banner só com severidade ≥ Alto ou falha. Nenhum banner de "tudo certo".
- [ ] Um selo de proveniência por bloco, não por número.
- [ ] Uma camada temática por vez. Legenda só do que está visível.
- [ ] Tooltip com no máximo 4 linhas. Explicação vai em `help=` ou `st.expander`.
- [ ] Nenhuma probabilidade ou percentual para score. Nenhuma barra de progresso para pontuação. Candidatos só por posição.
- [ ] Nada de cidade, clima, avatar, sino, "ao vivo", "Iniciar Demo", seletor de setor ou controles de replay para avaliadores.
- [ ] F09 e F10 ocultas enquanto desabilitadas. Galeria nunca na implantação.
- [ ] Nenhuma informação repetida na mesma tela: proveniência só no selo do bloco (não na quádrupla nem na barra lateral); fontes só no popover do rodapé.
- [ ] Nenhum ID técnico (reprodução, preparação, execução, `modelo_id`, `dataset_id`) no corpo da tela; ficam no popover de proveniência.
- [ ] Nenhum contador que muda a cada segundo ("atualizado há N s").
- [ ] Ao retirar o elemento, a tarefa do usuário fica mais difícil? Se não, retirar.

---

## 4.10 Testes de UI e evidência visual

### 4.10.1 Níveis (nomes do cap. 2 e do cap. 5, com os acréscimos marcados ✚)

| Arquivo | Tarefa | Ferramenta | O que verifica |
|---|---|---|---|
| `tests/test_ui_shell.py` | TUI-02 | AppTest + `tomllib` + `streamlit.config.get_config_options()` | 2 páginas com os nomes canônicos; nenhuma exceção; **47 chaves do `config.toml` válidas**; CSS sem "<" e só com seletores permitidos; faixa mínima lida de `replay.estado_operacional()`; reexecutar a página não altera o cursor; `app.py` para com mensagem fora de `implement/` |
| `tests/test_ui_components.py` | TUI-03 | `unittest` + `AppTest.from_function` (verificado com `from src.ui…`) | textos canônicos; ausência nunca vira "0" nem vazio; quádrupla presente e **sem** a proveniência; contraste dos tokens ≥ mínimos; todo botão primário com `key` `ag-cta-*`; funções `vm_*` (ex.: `alerta` → "Alto"; ordem do serviço preservada); diâmetro, extensão e cota vindos do `.inp` aparecem como `Modelo`/`Modelo Net3 — exemplo EPANET` e **nunca** como `Sintético — dado demonstrativo` |
| `tests/test_ui_replay_bar.py` | TUI-04 | AppTest + função pura `deve_reexecutar(renderizado, vm, interacao_aberta)` | só lê; nada além do cursor; 6 estados (inclui "encerrada pelo operador"); faixa de modo; fim da série (CA-051); reexecuta quando cursor, estado **ou** processamento mudam e **nunca** com diálogo aberto; processamento indisponível vira estado de falha (CA-042) |
| `tests/test_ui_integracao.py` | TUI-05 | AppTest | relatório, quarentena e "Sem vínculo conhecido" (CA-005) |
| `tests/test_ui_map_viewer.py` ✚ | TUI-01 (spike portado), T02-04 | AppTest + `at.get("deck_gl_json_chart")[0].proto` (`.json`, `.tooltip`, `.selection_mode`) | `OrthographicView`/`flipY=false`; sem mapa-base; 97/119 a partir de `topologia-v1`; `radiusUnits == "pixels"`; cores = tokens; JSON ≤ 150 KiB (única asserção de orçamento; o tempo vai para o benchmark, §4.5.7); `ref_do_evento()` |
| `tests/test_ui_tela1.py` | TVAL-02, TVAL-05 | `AppTest.from_file(<absoluto>)` + `at.session_state["_aquagraph_contexto"] = contexto_memoria(cursor=24)`, em `CasoUI` | reexecutar não altera o cursor; nenhum dado além do cursor; CA-001..004; CA-042; banner e linhas de alerta com selo (`Sintético` na `OCO-2026-001`); serviços das abas fechadas não são chamados (espião) |
| `tests/test_ui_tela2.py` | TVAL-05 | idem + `at.switch_page(...)` | CA-006; CA-044 (formulário sem SLM); ilustrativo × calculado; contexto vindo da Tela 1 reabre `C-ALT-01`/`C-ALT-02`; tarefa na fila sem worker mostra "Aguardando o processamento…" |
| `tests/test_ui_ciclo.py` | TVAL-04 | AppTest, com o diálogo aberto pela chave `ag_dialogo` | ocorrência → simulador → laudo inconclusivo → continua "Em investigação" (o fluxo do laudo só conclui no AppTest com a flag; §4.6.4) |
| `tools/capturar_telas.py` ✚ | TUI-08 | Chrome/Edge headless via CDP, sobre a pilha local real (§4.10.4) | capturas por CA com a reprodução pausada no cursor-alvo; clique no mapa; zoom preservado; diálogo aberto durante uma liberação; topo do mapa ≤ 380 px em 1366×768 e 1536×864; `/_stcore/health` |

**Padrões verificados:**
- **Caminho do app.** `AppTest.from_file` com caminho absoluto (A9).
- **Navegação.** `at.switch_page("pages/tela2_simulacao.py")` funciona (S-UI-03: 3 testes OK).
- **Fronteira do AppTest.** Ele não executa clique em pydeck, nem `run_every`, nem a reexecução restrita a um `st.dialog` aberto só por clique. Por isso esses comportamentos são testados por funções puras (`ref_do_evento`, `deve_reexecutar`), por injeção em `session_state` e pelo padrão de diálogo aberto pela chave `ag_dialogo` (§4.6.4); o comportamento no navegador real fica nas capturas (§4.10.4).
- **Cache isolado.** Todo teste de UI herda `CasoUI` (limpa `st.cache_data` e `st.cache_resource` no `setUp`), e as chaves de cache incluem `ctx.identidade` (§4.5.6).
- **Asserções de texto.** Importam `textos.py`, nunca copiam strings.
- **Fixtures.** Resolvidas pelo papel (`fixture("FX-21")`, de `tests/apoio.py`), nunca por ID escrito à mão (DEC-037; catálogo no cap. 3 §3.5.2).

### 4.10.2 Cobertura por critério (parte de UI)

| CA | Fixture | Verificação de UI |
|---|---|---|
| CA-001 | — | Contexto único, sem seletor; a seleção sincroniza mapa, painel e listas |
| CA-002 | FX-10 (`T-169`) | Ausências com os textos canônicos (`Desconhecido`/`Não informado`), nada vazio nem zero |
| CA-003 | FX-06, FX-22 (S-003 no `N-127`) | Chip `Desatualizada há …`; valor, instante e origem `Simulada` preservados, com o selo do bloco `Simulado — Net3/WNTR` (visível nos cursores 3–6, 51–54, 99–102 e 147–150) |
| CA-004 | FX-04 (S-002 no `T-149`) | Alerta "Sem comunicação" (Atenção) com duração; glifo "x" no mapa; último valor com ressalva |
| CA-005 | FX-17 (`OS-999` → `PIPE-XYZ`) | Painel de pendências com `Sem vínculo conhecido` |
| CA-006 | FX-21 (`C-ALT-03`) | Texto + ações; mapa e curvas sem números |
| CA-007 | FX-20 (`OCO-2026-001`: `T-151` × `N-15`) | Aviso de indistinguíveis lido de `hipoteses_indistinguiveis` (ou "Não avaliado…" quando nulo); hipóteses sem número e em ordem de ID; candidatos com score nulo em `Lista não ordenada`, nunca 1º/2º |
| CA-008 | FX-07 (`N-60`, sem ganho), FX-08 (`N-15`, com ganho) | Texto de `sem_ganho` igual ao do serviço; ganho exibido como pares |
| CA-009 | FX-10 (`T-169`) | Linha fora do fim da fila (piso `media`), selo de incerteza e três fatores ausentes nomeados |
| CA-010 | FX-03 (`INSP-002` no `T-151`) | Recomendação exibida; status continua "Em investigação" |
| CA-011 / CA-046 | — | Assistente desligado → texto canônico, nenhuma exceção, telas funcionando |
| CA-015 / CA-016 | — | "não calibrado" em todo score; candidatos por posição; modalidade e objetivo visíveis |
| CA-019 (§2) | — | A faixa mostra só a posição liberada; recarregar não chama simulação nem `tick` (espião no contexto) |
| CA-020 (§2) | — | Executar na Tela 2 não altera o que a Tela 1 consulta (espião) |
| CA-042 / CA-043 / CA-044 / CA-051 | — | Falha ≠ Normal; `st.status` com tentativa e limite; formulário sem SLM; fim da série (numeração da DEC-023: antigos CA-024/025/026/033 da §5) |

### 4.10.3 Comandos

```bash
cd "/c/Users/lucas/OneDrive/Área de Trabalho/aquagraphvideo/AquaGraph/implement"
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B -m unittest discover -s tests -v          # inclui tests/test_ui_*
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -m streamlit run src/ui/app.py               # http://127.0.0.1:8501
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -m streamlit run src/ui/app.py \
    --client.showErrorDetails=full --client.toolbarMode=developer                                # desenvolvimento
curl -s http://127.0.0.1:8501/_stcore/health                                                     # esperado: ok
/c/Users/lucas/.venvs/aquagraph/Scripts/python.exe -B tools/capturar_telas.py \
    --roteiro tools/roteiro_capturas.json --saida reports/evidencias/M5/ui                       # capturas (CDP)
```

### 4.10.4 Capturas de tela como evidência (método verificado nesta máquina)

**O que já existe, sem instalar nada:**
- Google Chrome 156 (`C:\Program Files\Google\Chrome\Application\chrome.exe`);
- Microsoft Edge 156 (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`);
- pacote `websockets` 17.4, já instalado como dependência **declarada** do Streamlit 1.66.1 (`websockets<18,>=12.0.0`).

**Método que funciona: CDP.**
- O navegador headless sobe com `--remote-debugging-port`.
- O driver Python usa `websockets.sync.client.connect` com `Page.navigate`, `Runtime.evaluate`, `Input.dispatchMouseEvent` e `Page.captureScreenshot`.
- No planejamento foram feitas 13 capturas, com clique, passagem do mouse, zoom e troca de camada, nos dois navegadores.

**Método que não funciona:** `--headless --screenshot`, que salva só o esqueleto de carregamento (A5).

**Ferramenta: `tools/capturar_telas.py`** (TUI-08, adaptada de `cdp_s_ui_01.py`). Um processo Streamlit independente não consegue obter o `contexto_memoria(cursor=24)`, que vive no código de teste e só é injetado dentro do AppTest; o perfil `memoria` do bootstrap nasce vazio, e a UI nunca avança o cursor. Por isso as capturas rodam sobre a **pilha local real**, num schema dedicado, sem código de teste em `src/`. Passos:
1. `--preparar`: no banco `aquagraph_dev`, cria (ou recria) o schema **`aquagraph_capturas`** com `alembic upgrade head -x schema=aquagraph_capturas`, importa a preparação `reference-v1` e, a partir do M4, os mocks, e executa `replay_ctl iniciar`; sobe worker e agendador com `AQUAGRAPH_DB_SCHEMA=aquagraph_capturas` (o lock consultivo do agendador é chaveado pelo schema, então convive com o agendador do schema `aquagraph`; cap. 2 §2.5.6).
2. Sobe `python -m streamlit run src/ui/app.py --server.address 127.0.0.1` numa porta livre, com o mesmo schema, e espera `/_stcore/health`.
3. O roteiro JSON lista os **cursores-alvo em ordem crescente** (ex.: 4 para o CA-003; 23 para a pressão negativa do N-10; 47 para a tela de referência). Para cada alvo, a ferramenta espera o cursor (1 amostra por minuto real: o roteiro inteiro leva tantos minutos quanto o maior alvo), executa `replay_ctl pausar`, faz as capturas do alvo e executa `replay_ctl retomar`.
4. Abre o navegador (`--navegador auto|chrome|edge`) com perfil temporário, em **1600×1250, 1366×768 e 1536×864**. Para cada passo:
   - abre a URL (rota + query params);
   - espera o sentinela `.ag-fim-pagina` e, se houver mapa, o canvas mais 2 s;
   - mede o topo do mapa com `getBoundingClientRect` (meta: ≤ 380 px nas duas resoluções de notebook);
   - executa as ações (passar o mouse, clicar no elemento calculando a posição pela topologia e pelo `view_state`, clicar em botão por rótulo; um passo abre o diálogo de registro de campo, espera uma liberação com a reprodução retomada e confere que o diálogo e o texto digitado continuam lá);
   - salva `<id>.png`.
5. Grava `capturas.json` (URL, commit, versões, horário, **cursor de cada captura**, resolução e verificações) e encerra os processos; o schema `aquagraph_capturas` fica para inspeção e é recriado na próxima execução.

Comportamentos e regras da ferramenta:
- **Orçamento de conexões:** antes de subir os seus processos, a ferramenta confere que app, worker e agendador do schema `aquagraph` estão parados (17 conexões disponíveis; DEC-026, item 6) e, se não estiverem, termina com aviso.
- **Sem navegador:** termina com aviso, e o marco usa só AppTest.
- **Dependência:** `websockets==17.4` registrada na DEC-027 como direta (já transitiva do Streamlit, sem download novo). Uso só nessa ferramenta de evidência, nunca no produto.
- **Destino:** `implement/reports/evidencias/Mx/ui/` (cap. 5). Só se versionam as capturas citadas como evidência de CA (≈150–250 KB cada).

---

## 4.11 Ordem de construção da UI (tarefas do cap. 5; cada passo = 1 commit + `PROJECT_STATE.md`)

Commits atômicos com o ID da tarefa e atualização do `PROJECT_STATE.md` (DEC-020, DEC-022). A tabela detalha o conteúdo de UI de cada tarefa do cap. 5, incluindo a TUI-08 (incorporada ao cap. 5 na consolidação).

| Tarefa (marco) | Conteúdo de UI definido neste capítulo | Verificação |
|---|---|---|
| **TUI-02** (M2, fatia vertical "reprodução visível") | `.streamlit/config.toml` (§4.3.1), `theme.py` + `theme.css` (§4.3.2), `app.py` (com a conferência de cwd e endereço), `state.py`, páginas com título (sem a pergunta), `assets/aquagraph.svg` e a **faixa mínima** (estado, amostra e instante lidos de `replay.estado_operacional()`, sem quádrupla) | `test_ui_shell.py` + uma captura da faixa avançando |
| **TUI-08** (M2, logo após TUI-02) | `tools/capturar_telas.py` + roteiro (pilha local real no schema `aquagraph_capturas`, reprodução pausada nos cursores-alvo); pin `websockets==17.4` da DEC-027 | captura da casca + `capturas.json` |
| **TUI-01** (M5, antes de qualquer componente de mapa) | Spike S-UI-01 **reexecutado no repositório**: `test_s_ui_01` portado para a primeira versão de `tests/test_ui_map_viewer.py` sobre `topologia-v1`; clique, seleção e zoom conferidos com `capturar_telas.py`; log e capturas versionados em `implement/reports/evidencias/M5/spike-s-ui-01/`; só então a nota "aprovado" na DEC-029 e no `PROJECT_STATE.md` (§4.5.2) | `test_ui_map_viewer.py` + evidência versionada |
| **TUI-03** (M5) | `textos.py` (§4.7), `formatting.py` (§4.2.9), `vm.py` (§4.4.3), `badges.py`, `states.py`, `dialogos.py`, `galeria.py` | `test_ui_components.py` + captura da galeria |
| **TUI-04** (M5) | `replay_bar.py` completo (§4.6.7: `deve_reexecutar`, processamento no fragmento, diálogo aberto), painel "Controle da demonstração" (modo operador) e `system_status.py` | `test_ui_replay_bar.py`; CDP: 1 reexecução por mudança de cursor e nenhuma com diálogo aberto |
| **T02-04..06** (M5) | `map_layers.py`, `map_viewer.py`, `legend.py`, `sector_dashboard.py`, `sector_sync.py`, `cards.py`, aba Detecta | `test_ui_map_viewer.py` ✚, `test_ui_tela1.py` (TVAL-02); capturas de mapa, tooltip e seleção |
| **T03-03/04** (M5–M6) | `pipe_inspector.py`, `reading_timeline.py` | CA-002, CA-003 |
| **TUI-05** (M6) | `integration_panel.py` | `test_ui_integracao.py` (CA-005) |
| **T04-02..04** | `occurrence_investigator.py`, camada de candidatos, `navigation.py` | CA-007; contexto para a Tela 2 |
| **T05-05/06** + **TUI-06** (M10) | `scenario_comparator.py`, Δ no mapa, curvas, parecer, selo calculado × ilustrativo, rodapé | CA-006, CA-020 (§2), CA-043, CA-044 |
| **T06-03/04** | `sensor_planner.py` | CA-008, CA-016 |
| **T07-04..06** | `maintenance_prioritizer.py`, camada F07, `priority_config.py` | CA-009 |
| **T08-04** | `inspection_recorder.py` + aba Aprende | CA-010; `test_ui_ciclo.py` (TVAL-04) |
| **T10-07** | `detection_panel.py` (estado do detector no replay + painel experimental sobre a divisão de teste) | CA-015 (UI) |
| **TUI-07** (M14) | Revisão visual e de acessibilidade: checklist §4.9, contraste, capturas de todos os CAs de UI; meta de dobra (topo do mapa ≤ 380 px em 1366×768 e 1536×864) | `capturas.json` (com as medidas) + relatório |
| **T09-05** (último) | `chat_panel.py` | CA-011/046, CA-012, CA-013 (UI); instalar o Ollama exige nova confirmação (DEC-050) |

Antes dos serviços reais, os componentes de TUI-02/03/04 avançam contra `contexto_memoria` e a galeria. As telas são ligadas tarefa a tarefa, à medida que cada serviço fica pronto.

---

## 4.12 Pendências, riscos e itens a verificar

**Inconsistências entre capítulos — resolvidas na consolidação** (cap. 1 §1.12)
1. **`textos.py`** fica em `src/ui/components/textos.py` (DEC-051 ajustada).
2. **Faixa de replay:** `src/ui/components/replay_bar.py` (DEC-042 ajustada).
3. **Assistente:** `src/ui/components/chat_panel.py` (DEC-050 ajustada).
4. **Ausências:** `Desconhecido` / `Não informado` / `Não se aplica`, conforme a DEC-051 (cap. 2 ajustado).
5. **Regras:** `implement/config/regras-v1.toml`, lido por `src/config.py` (caps. 1, 2 e 3 ajustados).
6. **Intervalo do fragmento:** 1 s na faixa (cap. 2) e 2 s no acompanhamento de tarefa (DEC-045); ambos mantidos.
7. **Taxonomia, IDs e fixtures:** a quádrupla começa com `Simulada`, os IDs incluem `TQ-`/`RSV-` e as fixtures seguem o catálogo FX-01..FX-22 do cap. 3 (este capítulo ajustado).

**Riscos e itens a verificar**
1. **Dependências do contrato v2** (DEC-032): `Alerta.severidade`, proveniência em `ResultadoSimulacao`, `sistema_coordenadas`, `sem_ganho`, `hipoteses_indistinguiveis`, `estado_resultado`, classe de Δ. Os componentes podem avançar contra view-models e o contexto em memória; a ligação real espera o contrato.
2. **Comportamentos internos do Streamlit em uso:** esmaecimento da seleção (`unselectedOpacity` 102), classe `st-key-*` e texto branco do botão primário. Mitigação: versão fixa, `test_ui_*` e capturas a cada atualização. O `data-testid` aparece só em testes e ferramentas, nunca no CSS.
3. **Rótulos do Streamlit em inglês e atributo `lang`:** **a verificar**; sem correção prevista na 1.66.1.
4. **Sobreposição de rótulos no mapa.** "NO-189 · Atenção" sobre "Tanque 1" no S-UI-01. Resolver na T02-04 com deslocamento por quadrante ou `CollisionFilterExtension` (presente no bundle) — **a verificar**.
5. **`TextLayer` sob esmaecimento de seleção:** **a verificar**.
6. **Navegador sem WebGL:** mensagem nativa **a verificar**; a lista cobre o uso.
7. **Primeira carga de 8 a 11 s a frio** (inclui o bundle do deck.gl, ≈3 MB): medir na implantação — **a verificar**.
8. **Injeção de HTML pelo tooltip e pelo `st.html`.** Escape obrigatório; texto livre nunca vai para o tooltip nem para rótulo de botão (CA-013).
9. **Polling.** O fragmento de 1 s por sessão consulta só o estado operacional (replay + processamento), dentro do pool de 2+2 conexões do Web App (DEC-026, item 6). Medir com N sessões (CA-053 operacional) — **a verificar**.
10. **`st.switch_page(..., query_params=...)`:** assinatura confirmada; o comportamento com parâmetros está **a verificar**.
11. **Tema claro:** não ativado.
12. **Marca SVG:** usa fontes do sistema, e a aparência varia levemente entre sistemas operacionais.
13. **Autenticação pública:** fica com o Caddy (DEC-053); a UI não exibe usuário.
14. **Evidências dos experimentos:** estão fora do repositório, num scratchpad temporário. Nenhuma tarefa as cita como prova: a TUI-01 reexecuta o spike do mapa no repositório antes de anotar "aprovado", e as TUI-02..04 e a T02-04 convertem os demais padrões em testes e capturas versionados em `implement/`.
15. **Revisão final (2026-11-02):** layout compacto para o mapa ficar acima da dobra; diálogos abertos pela chave `ag_dialogo` e sem reexecução da página com diálogo aberto; processamento no fragmento (CA-042); abas sob demanda; chaves de cache com `ctx.identidade` e `CasoUI`; selo "Modelo Net3 — exemplo EPANET"; proveniência uma vez por bloco; candidatos sem score em lista não ordenada; F10 fora da fonte da Tela 1; capturas sobre a pilha real com reprodução pausada.

**Rastreabilidade dos conflitos tratados**

| Conflito | Tratamento neste capítulo |
|---|---|
| C-06 | Mapa esquemático: técnica, evidência, camadas e proibições (§4.5) |
| C-29 | Nomes da DEC-015 via DEC-051 (§4.6.1, §4.7) |
| C-34 | Referência visual não normativa: o que fica e o que sai (§4.0) |
| C-35 | Faixa de replay, controle do operador, fonte da severidade e do banner; TUI-01..08 (§4.2.2, §4.6.7, §4.11) |
| C-38 | Textos canônicos únicos em `textos.py` (§4.7) |
| C-45 | Horizonte da Tela 2 até o cursor (§4.6.5) |
