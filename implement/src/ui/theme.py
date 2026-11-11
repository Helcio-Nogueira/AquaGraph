"""Tema visual do Centro Operacional (docs/design): apenas apresentação, sem regras de negócio.

Tokens (TUI-02): todas as cores, tamanhos e raios saem dos dicionários abaixo. O CSS é
gerado a partir deles (`:root{--aq-…}` + regras) e os gráficos Plotly e `schematic_map.py`
usam as mesmas constantes, para que uma cor signifique a mesma coisa em todo lugar.

Regras de cor (uma cor, um significado):
- dourado (`select`) = seleção ou intervenção; nunca categoria de dado;
- vermelho (`alert`) = só "Acionar equipe técnica" e erros;
- laranja (`search`) = área de busca do ponto de atenção (F04), no banner e no mapa;
- lilás (`hypothesis`) = sugestão ou hipótese (sensores S1–S5).
"""
from datetime import datetime
from html import escape

# Neutros grafite (viés azul leve, ~210° e pouca saturação), texto levemente quente, acento areia para
# rótulos e títulos de seção; marca/foco em ciano e níveis de risco (só nos painéis).
TOKENS = {
    "bg": "#0b1015", "surface": "#121920", "surface-2": "#18212a", "surface-3": "#1f2a35", "map": "#0e151c",
    "border-subtle": "#232f3b", "border": "#2e3c4a", "border-input": "#66798a", "toggle-off": "#5c6d7c",
    "text-strong": "#fbf8f3", "text": "#ebe9e4", "text-soft": "#d6d8d6", "text-2": "#bfc6cc", "label": "#c9bfa9",
    "text-muted": "#9aa8b5", "accent-warm": "#d8c39c", "accent-teal": "#2fb9a0",
    "brand": "#27c7e8", "brand-strong": "#1aa6c4", "brand-soft": "#7fd4ff", "brand-tint": "#13303b",
    "on-brand": "#04121d", "select": "#f5b83d",
    "ok": "#3ddc84", "ok-tint": "#14432c", "ok-deep": "#0d2a22", "ok-border": "#2f8f5b", "ok-strong": "#2ecc71",
    "ok-text": "#9ff0c0",
    "warn": "#f5b83d", "warn-text": "#f5d68b", "warn-tint": "#2b2410", "warn-border": "#5b4a1d", "warn-icon": "#3d2f12",
    "alert": "#ff5a5f", "alert-text": "#ff7a7f", "alert-soft": "#ffb3b5", "alert-tint": "#3a1a20", "alert-bg": "#2a1418",
    "alert-border": "#4a2228",
    "neutral": "#6b8193", "out": "#9aa8b5", "out-tint": "#1f2830",
    "search": "#ff7a59", "search-text": "#ff9a7f", "search-tint": "#2a1a14", "search-border": "#4a2e22",
    "search-icon": "#3a2218",
    "hypothesis": "#c39bff",
    "shadow": "rgba(0,0,0,.6)",  # sombra de elementos flutuantes (assistente F09)
}

# Codificações de dados (nunca reaproveitam o dourado de seleção).
F07 = {"critica": "#ff4d6d", "alta": "#ff8c42", "media": "#9b8cff", "baixa": "#6fa8c7", "insignificante": "#5a7488"}
# Rótulo com acento por categoria F07 (painel, tabela, legenda do mapa): a chave crua fica só no dado.
F07_LABEL = {"critica": "Crítica", "alta": "Alta", "media": "Média", "baixa": "Baixa", "insignificante": "Insignificante"}
F07_BADGE = {"critica": ("#ff8fa3", "#3a1a26"), "alta": ("#ffad7a", "#3a2414"), "media": ("#b9adff", "#241f45"),
             "baixa": ("#9cc8e0", "#12304a"), "insignificante": ("#9fb3c8", "#1b2733")}
SENSOR_GAIN = {"alta": "#3ddc84", "media": "#8ee0c0", "baixa": "#7fa38f", "sem_ganho": "#8fa3b3"}
SENSOR_GAIN_BADGE = {"alta": ("#3ddc84", "#14432c"), "media": ("#8ee0c0", "#123a33"), "baixa": ("#a9c4b4", "#1f2d27"),
                     "sem_ganho": ("#9aaab8", "#1b2733")}
DELTA_P = {"negative": "#ff6b5e", "zero": "#5a7186", "positive": "#4da3ff"}
NODES = {"Junction": "rgba(127,212,255,0.55)", "Tank": "#7fd4ff", "Reservoir": "#9ad17c"}  # tipo de nó (forma + cor)
# Séries de gráfico: 1ª cheia em ciano; 2ª pontilhada clara; 3ª tracejada cinza.
SERIES = ({"color": "#27c7e8", "dash": "solid"}, {"color": "#e9f3fa", "dash": "dot"}, {"color": "#9fb3c8", "dash": "dash"})

# Escala tipográfica (base 16 px, Source Sans), espaçamentos e raios.
TYPE = {"title": "1.5rem", "card-title": "1.25rem", "section": ".8125rem", "body": "1rem", "small": ".875rem",
        "label": ".75rem", "badge": ".6875rem", "kpi": "1.75rem", "tile": "1.25rem"}
MIN_FONT_PX = 11  # mínimo absoluto em HTML e gráficos
SPACE = {"1": "4px", "2": "8px", "3": "12px", "4": "16px", "5": "24px", "6": "32px"}
RADIUS = {"badge": "6px", "control": "10px", "card": "16px", "pill": "999px"}
# Direção A (reformulação visual de 10/11): títulos em Archivo, números em JetBrains Mono, corpo em Source Sans.
FONTS = {"display": "'Archivo', 'Arial Narrow', 'Source Sans 3', sans-serif",
         "mono": "'JetBrains Mono', ui-monospace, Consolas, monospace"}
FONT_IMPORT = ("@import url('https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@100..125,500..800"
               "&family=JetBrains+Mono:wght@400;600&display=swap');")

BACKGROUND = TOKENS["bg"]
MAP_BACKGROUND = TOKENS["map"]
PIPE = TOKENS["brand"]
SELECTED = TOKENS["select"]
ALERT = TOKENS["alert"]
CANDIDATE = TOKENS["search"]
SUGGESTION = TOKENS["hypothesis"]
PIPE_BASE = "rgba(39,199,232,0.6)"  # traçado de fundo da Tela 2 (ciano a 60%, ≥ 3:1 contra o mapa)
SEARCH_HALO = "rgba(255,122,89,0.35)"  # halo da área de busca sob a cor F07 (camada ligada)
SEARCH_RING = "rgba(255,122,89,0.25)"  # preenchimento do anel do ponto de atenção


def _root() -> str:
    names = {**TOKENS, **{"font-" + k: v for k, v in FONTS.items()}, **{"fs-" + k: v for k, v in TYPE.items()}, **{"space-" + k: v for k, v in SPACE.items()},
             **{"radius-" + k: v for k, v in RADIUS.items()}}
    return ":root{" + ";".join(f"--aq-{name}:{value}" for name, value in names.items()) + "}"


RULES = """
.stApp{background:var(--aq-bg);color:var(--aq-text)}
.stMainBlockContainer{padding-top:3.6rem;max-width:1700px}
[data-testid="stHeader"]{background:var(--aq-bg);border-bottom:1px solid var(--aq-border-subtle)}
.stButton button,.stFormSubmitButton button{background:var(--aq-surface-2);border:1px solid var(--aq-border);
  color:var(--aq-text);border-radius:var(--aq-radius-control)}
.stButton button:hover{border-color:var(--aq-brand);color:var(--aq-text-strong)}
.stButton button[kind="primary"]{background:var(--aq-brand-strong);border-color:var(--aq-brand);color:var(--aq-on-brand);
  font-weight:700}
.stButton button[kind="primary"]:hover{background:var(--aq-brand);color:var(--aq-on-brand)}
[data-testid="stExpander"] details{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);border-radius:10px}
[data-testid="stHeading"] h3{font-size:var(--aq-fs-card-title);font-weight:700;color:var(--aq-text-strong)}
/* Campos (Streamlit 1.67, react-aria): borda >= 3:1 contra fundo e cartão; foco volta à marca. */
[data-testid="stSelectbox"] .react-aria-ComboBox>[role="group"],
[data-testid="stMultiSelect"] .react-aria-ComboBox>[role="group"],
[data-testid="stNumberInput"] [data-testid="stNumberInputContainer"]{border-color:var(--aq-border-input)}
[data-testid="stSelectbox"] .react-aria-ComboBox>[role="group"]:focus-within,
[data-testid="stMultiSelect"] .react-aria-ComboBox>[role="group"]:focus-within,
[data-testid="stNumberInput"] [data-testid="stNumberInputContainer"]:focus-within{border-color:var(--aq-brand)}
[data-testid="stMultiSelectTagsContainer"] [data-tag]{background:var(--aq-surface-3)!important;color:var(--aq-text)!important;
  border:1px solid var(--aq-brand)}
[data-testid="stCheckbox"] label:has(input[role="switch"]:not(:checked))>div:first-of-type{
  background-color:var(--aq-toggle-off)!important}
/* Contêineres com borda: a chave aq-card-* dá o fundo de cartão (1.67 não tem mais o BorderWrapper). */
[class*="st-key-aq-card"]{background:var(--aq-surface);border-color:var(--aq-border-subtle)!important;
  border-radius:var(--aq-radius-card)!important}
.st-key-aq-card-ref,.st-key-aq-card-h1{border-left:3px solid var(--aq-brand)!important}
.st-key-aq-card-alt,.st-key-aq-card-h2{border-left:3px solid var(--aq-select)!important}
.st-key-aq-transparency [data-testid="stMarkdownContainer"] :is(p,li){font-size:var(--aq-fs-small);line-height:1.45}
.st-key-aq-transparency [data-testid="stMarkdownContainer"] li{margin-bottom:2px}
/* Métricas: rótulo sem caixa alta (preserva "L/s" e "mca"), valor tabular. */
[data-testid="stMetric"]{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);
  border-radius:var(--aq-radius-card);padding:12px 16px}
[data-testid="stMetricLabel"] p{text-transform:none;letter-spacing:.01em;font-size:.8125rem;font-weight:600;
  color:var(--aq-label)}
[data-testid="stMetricValue"]{font-size:var(--aq-fs-kpi);font-weight:600;line-height:1.15;
  font-variant-numeric:tabular-nums;color:var(--aq-text-strong)}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{opacity:1!important;color:var(--aq-text-muted)!important}
/* Alertas padrão do Streamlit no tema. */
.stAlertContainer[data-testid="stAlertContainer"]{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);
  border-left:4px solid var(--aq-brand);border-radius:var(--aq-radius-card);font-size:.9rem;color:var(--aq-text-soft)}
.stAlertContainer[data-testid="stAlertContainer"]:has([data-testid="stAlertContentWarning"]){background:var(--aq-warn-tint);
  border-color:var(--aq-warn-border);border-left-color:var(--aq-warn)}
.stAlertContainer[data-testid="stAlertContainer"]:has([data-testid="stAlertContentError"]){background:var(--aq-alert-bg);
  border-color:var(--aq-alert-border);border-left-color:var(--aq-alert)}
[data-testid="stAlertContentInfo"],[data-testid="stAlertContentInfo"] p{color:var(--aq-text-soft)}
[data-testid="stAlertContentWarning"],[data-testid="stAlertContentWarning"] p{color:var(--aq-warn-text)}
[data-testid="stAlertContentError"],[data-testid="stAlertContentError"] p{color:var(--aq-alert-soft)}
.aq-note{border:1px solid var(--aq-warn-border);background:var(--aq-warn-tint);color:var(--aq-warn-text);
  border-radius:var(--aq-radius-control);padding:6px 12px;font-size:.8125rem;line-height:1.4;margin-bottom:4px}
/* Cabeçalho e pílulas. */
.aq-header{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;
  border-bottom:1px solid var(--aq-border-subtle);padding:4px 0 14px;margin-bottom:10px}
/* Marca encolhe (subtítulo quebra em 2 linhas) para as pílulas caberem na mesma linha a 1440 px. */
.aq-brand{display:flex;align-items:center;gap:14px;min-width:0;flex:1 1 420px}
.aq-logo{width:42px;height:42px;border-radius:var(--aq-radius-card);background:var(--aq-surface-3);border:1px solid var(--aq-border);
  color:var(--aq-brand);display:flex;align-items:center;justify-content:center;font-size:1.35rem;flex:none}
.aq-title{font-size:var(--aq-fs-title);font-weight:700;color:var(--aq-text-strong);line-height:1.2}
.aq-sub{font-size:.82rem;color:var(--aq-text-muted)}
.aq-pills{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}
.aq-pill{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--aq-border);background:var(--aq-surface);
  color:var(--aq-text-soft);border-radius:var(--aq-radius-pill);padding:5px 12px;font-size:.78rem;white-space:nowrap}
.aq-pill i{width:8px;height:8px;border-radius:50%;background:var(--aq-text-muted);display:inline-block;flex:none}
/* Selo único de estado (P2.5): ao vivo verde, pausada/sem acompanhamento âmbar, serviço parado âmbar tracejado
   com ponto vazado (pista sem depender só da cor). */
.aq-pill.live{border-color:var(--aq-ok-border);background:var(--aq-ok-deep);color:var(--aq-ok-text)}
.aq-pill.live i{background:var(--aq-ok);box-shadow:0 0 0 3px rgba(61,220,132,.18)}
.aq-pill.paused{border-color:var(--aq-warn-border);background:var(--aq-warn-tint);color:var(--aq-warn-text)}
.aq-pill.paused i{background:var(--aq-warn)}
.aq-pill.stalled{border:1px dashed var(--aq-warn);background:var(--aq-warn-tint);color:var(--aq-warn-text)}
.aq-pill.stalled i{background:transparent;border:2px solid var(--aq-warn);width:9px;height:9px;box-sizing:border-box}
.aq-pill.synthetic{border-color:var(--aq-warn-border);color:var(--aq-warn-text)}
/* Alertas do tema: kind alert (vermelho), warn (âmbar), search (área de busca), info (ciano), neutral. */
.aq-alert{display:flex;gap:14px;align-items:flex-start;background:linear-gradient(90deg,var(--aq-alert-bg),var(--aq-surface) 60%);
  border:1px solid var(--aq-alert-border);border-left:4px solid var(--aq-alert);border-radius:var(--aq-radius-card);
  padding:14px 18px;margin:6px 0 10px}
.aq-alert-icon{width:36px;height:36px;border-radius:10px;background:var(--aq-alert-tint);color:var(--aq-alert-text);
  display:flex;align-items:center;justify-content:center;font-size:1.05rem;font-weight:800;flex:none}
.aq-alert-body{flex:1;min-width:0}
.aq-alert-head{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px}
.aq-alert-title{font-weight:700;color:var(--aq-text-strong);font-size:1.02rem}
.aq-alert-text{color:var(--aq-text-2);font-size:var(--aq-fs-small);margin-top:4px;font-variant-numeric:tabular-nums}
.aq-tag{margin-left:auto;border:1px solid var(--aq-border);color:var(--aq-brand-soft);border-radius:var(--aq-radius-badge);
  padding:3px 8px;font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;max-width:100%}
.aq-alert.neutral{background:var(--aq-surface);border-color:var(--aq-border-subtle);border-left-color:var(--aq-neutral)}
.aq-alert.neutral .aq-alert-icon{background:var(--aq-surface-3);color:var(--aq-text-muted)}
.aq-alert.info{background:var(--aq-surface);border-color:var(--aq-border-subtle);border-left-color:var(--aq-brand)}
.aq-alert.info .aq-alert-icon{background:var(--aq-surface-3);color:var(--aq-brand-soft)}
.aq-alert.warn{background:linear-gradient(90deg,var(--aq-warn-tint),var(--aq-surface) 60%);border-color:var(--aq-warn-border);
  border-left-color:var(--aq-warn)}
.aq-alert.warn .aq-alert-icon{background:var(--aq-warn-icon);color:var(--aq-warn)}
.aq-alert.search{background:linear-gradient(90deg,var(--aq-search-tint),var(--aq-surface) 60%);
  border-color:var(--aq-search-border);border-left-color:var(--aq-search)}
.aq-alert.search .aq-alert-icon{background:var(--aq-search-icon);color:var(--aq-search-text)}
/* Bloco "Área de busca" (Tela 1): níveis A/B/C em chips e prioridade de ocorrência dentro do mesmo alerta. */
.aq-alert-extra{display:flex;flex-direction:column;gap:6px;margin-top:10px}
.aq-alert-extra .aq-chips,.aq-alert-extra .aq-rows{margin:0}
.aq-alert-extra .aq-chip{font-size:var(--aq-fs-label);padding:3px 10px}
.aq-alert-extra .aq-kicker{margin-top:4px}
.aq-alert-note{color:var(--aq-text-muted);font-size:.8125rem}
/* Título do mapa e chave da camada F07 na mesma linha, alinhados pelo centro. */
.st-key-aq-map-head{margin-top:var(--aq-space-5)}
.st-key-aq-map-head .aq-section,.st-key-aq-map-head [data-testid="stMarkdownContainer"]{margin:0}
/* Linha de status ao vivo (instante exibido + acompanhamento): duas legendas próximas. */
.st-key-aq-live-status{gap:.25rem!important}
/* Legenda do mapa: chips só do modo ativo, com a amostra da cor/traço usada no desenho. */
.aq-legend{display:flex;flex-wrap:wrap;gap:6px 8px;margin:6px 0 4px}
.aq-legend span{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--aq-border-subtle);
  background:var(--aq-surface);color:var(--aq-text-soft);border-radius:var(--aq-radius-pill);padding:3px 10px;
  font-size:var(--aq-fs-label)}
.aq-legend i{display:inline-block;width:18px;height:0;border-top:3px solid var(--c);flex:none}
.aq-legend i.dash{border-top-style:dotted;border-top-color:var(--aq-text-2)}
.aq-legend i.halo{height:9px;border:none;border-radius:5px;background:var(--c)}
.aq-legend i.ring{width:12px;height:12px;border:2px solid var(--c);border-radius:50%;background:transparent}
.aq-legend i.dot{width:10px;height:10px;border:none;border-radius:50%;background:var(--c)}
/* Níveis de localização e verificações. */
.aq-levels{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:10px;margin-bottom:10px}
.aq-level{display:flex;gap:12px;align-items:flex-start;background:var(--aq-surface);border:1px solid var(--aq-border-subtle);
  border-radius:var(--aq-radius-card);padding:12px 14px;min-width:0}
.aq-level>div{min-width:0}
.aq-level b.letter{width:30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;
  background:var(--aq-surface-3);color:var(--aq-text-muted);flex:none}
.aq-level.done b.letter{background:var(--aq-ok-tint);color:var(--aq-ok)}
.aq-level.active{border-color:var(--aq-ok-border);background:linear-gradient(180deg,var(--aq-ok-deep),var(--aq-surface))}
.aq-level.active b.letter{background:var(--aq-ok-strong);color:#06231a}
.aq-level .name{color:var(--aq-text-strong);font-weight:600;font-size:.92rem}
.aq-level .desc{color:var(--aq-text-muted);font-size:.8125rem}
.aq-chips{display:flex;flex-wrap:wrap;gap:6px 8px;margin:4px 0 8px}
.aq-chip{display:inline-flex;align-items:center;gap:6px;border:1px solid var(--aq-border-subtle);background:var(--aq-surface);
  color:var(--aq-text-soft);border-radius:var(--aq-radius-pill);padding:4px 12px;font-size:.8125rem}
.aq-chip b{font-weight:800;color:var(--aq-text-muted)}
.aq-chip.ok{border-color:var(--aq-ok-border)}
.aq-chip.ok b{color:var(--aq-ok)}
/* Badges: níveis, categorias F07 (com acento) e classes de ganho de sensor. */
.aq-badge{display:inline-block;margin-top:6px;border-radius:var(--aq-radius-badge);padding:2px 7px;font-size:var(--aq-fs-badge);
  font-weight:700;letter-spacing:.06em;text-transform:uppercase;background:var(--aq-surface-3);color:var(--aq-text-muted)}
.aq-badge.ok{background:var(--aq-ok-tint);color:var(--aq-ok)}
.aq-badge.out{background:var(--aq-out-tint);color:var(--aq-out)}
.aq-badge.warn{background:var(--aq-warn-icon);color:var(--aq-warn)}
.aq-badge.alert{background:var(--aq-alert-tint);color:var(--aq-alert-text)}
.aq-badge.info{background:var(--aq-brand-tint);color:var(--aq-brand-soft)}
/* Seções, cartões e tiles. */
.aq-section{display:flex;flex-wrap:wrap;align-items:baseline;gap:2px 10px;color:var(--aq-text-strong);font-weight:700;
  letter-spacing:.08em;text-transform:uppercase;font-size:var(--aq-fs-section);margin:var(--aq-space-5) 0 var(--aq-space-2)}
.aq-section span{color:var(--aq-text-muted);font-weight:400;text-transform:none;letter-spacing:0}
.aq-kicker{text-transform:uppercase;letter-spacing:.08em;font-size:var(--aq-fs-label);color:var(--aq-text-muted)}
.aq-card-title{font-size:var(--aq-fs-card-title);font-weight:700;color:var(--aq-text-strong);line-height:1.25}
.aq-card-sub{font-size:.8125rem;color:var(--aq-text-2);margin-bottom:8px}
.aq-tiles{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:6px 0 10px}
.aq-tiles.cols-3{grid-template-columns:repeat(3,minmax(0,1fr))}
.aq-tile{background:var(--aq-surface-2);border:1px solid var(--aq-border-subtle);border-radius:var(--aq-radius-control);
  padding:9px 11px;min-width:0}
.aq-tile span{display:block;font-size:var(--aq-fs-label);text-transform:uppercase;letter-spacing:.06em;color:var(--aq-text-muted)}
.aq-tile b{font-size:var(--aq-fs-tile);font-weight:600;color:var(--aq-text-strong);font-variant-numeric:tabular-nums}
.aq-tile em{font-style:normal;font-size:.75rem;color:var(--aq-text-muted);margin-left:4px}
.aq-tile.missing b{font-size:.85rem;color:var(--aq-warn)}
.aq-tile.neg b{color:var(--aq-alert-text)}
.aq-tile.pos b{color:var(--aq-ok)}
/* Faixa do nível gravado, linhas e faixa de histórico. */
.aq-risk{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);border-left:6px solid var(--aq-neutral);
  border-radius:var(--aq-radius-card);padding:12px 16px;margin:4px 0 8px}
.aq-risk.ok{border-left-color:var(--aq-ok);background:linear-gradient(90deg,var(--aq-ok-deep),var(--aq-surface) 55%)}
.aq-risk.warn{border-left-color:var(--aq-warn);background:linear-gradient(90deg,var(--aq-warn-tint),var(--aq-surface) 55%)}
.aq-risk.alert{border-left-color:var(--aq-alert);background:linear-gradient(90deg,var(--aq-alert-bg),var(--aq-surface) 55%)}
.aq-risk-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.aq-risk-head .aq-badge{margin-top:0}
.aq-risk-level{font-weight:800;font-size:var(--aq-fs-card-title);color:var(--aq-text-strong)}
.aq-risk-reason{color:var(--aq-text);font-size:.9rem;margin-top:4px;font-variant-numeric:tabular-nums}
.aq-risk-rec{color:var(--aq-text-2);font-size:.85rem;margin-top:4px}
.aq-risk-meta{color:var(--aq-text-muted);font-size:var(--aq-fs-label);margin-top:6px}
.aq-rows{display:flex;flex-direction:column;gap:6px;margin:4px 0 8px}
.aq-row{display:flex;flex-wrap:wrap;gap:4px 10px;align-items:center;background:var(--aq-surface-2);
  border:1px solid var(--aq-border-subtle);border-radius:var(--aq-radius-control);padding:7px 10px;font-size:.8125rem;
  color:var(--aq-text-soft);font-variant-numeric:tabular-nums}
.aq-row>span{min-width:0}
.aq-row b{color:var(--aq-text-strong);white-space:nowrap}
.aq-row .aq-badge{margin:0 0 0 auto;white-space:nowrap}
/* O stMarkdownContainer tem margin-bottom:-16px (anula o <p> final); sem isso a linha desce ~8 px no centro. */
.st-key-aq-suggestions .aq-rows,.st-key-aq-suggestions [data-testid="stMarkdownContainer"]{margin:0}
.aq-strip{display:flex;gap:3px;flex-wrap:wrap;margin:4px 0 2px}
.aq-strip span{flex:1 0 28px;max-width:44px;height:26px;border-radius:4px;display:flex;align-items:center;
  justify-content:center;font-size:var(--aq-fs-badge);font-weight:700;font-variant-numeric:tabular-nums;
  color:var(--aq-on-brand);background:var(--aq-neutral)}
.aq-strip span.ok{background:var(--aq-ok)}
.aq-strip span.warn{background:var(--aq-warn)}
.aq-strip span.alert{background:var(--aq-alert)}
.aq-strip span.neutral{background:var(--aq-neutral);color:var(--aq-on-brand)}
.aq-strip span.warn::after{content:"!";margin-left:1px}
.aq-strip span.alert::after{content:"!!";margin-left:1px}
.aq-strip span.current{outline:2px solid var(--aq-text-strong);outline-offset:1px}
/* Celular (390 px): componentes do tema sem rolagem horizontal; métricas em 2 colunas. */
@media (max-width:640px){
  .aq-title{font-size:1.2rem}.aq-sub{font-size:.75rem}.aq-logo{display:none}
  .aq-pills{justify-content:flex-start}
  .aq-pill{font-size:.72rem;padding:4px 10px;white-space:normal}
  .aq-alert{padding:12px}.aq-alert-icon{display:none}
  .aq-tiles.cols-3{grid-template-columns:repeat(2,minmax(0,1fr))}
  [class*="st-key-aq-kpis"] [data-testid="stColumn"]{flex:1 1 calc(50% - .5rem)!important;min-width:calc(50% - .5rem)!important}
  [class*="st-key-aq-kpis"] [data-testid="stMetric"]{padding:10px 12px}
  [class*="st-key-aq-kpis"] [data-testid="stMetricValue"]{font-size:1.2rem}
  [class*="st-key-aq-kpis"] :is([data-testid="stMetricValue"],[data-testid="stMetricLabel"]) .stMarkdownEllipsis,
  [class*="st-key-aq-kpis"] :is([data-testid="stMetricValue"],[data-testid="stMetricLabel"]) p{
    white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
}
"""


def _badge_rules() -> str:
    rules = [f".aq-badge.f07-{key}{{color:{fg};background:{bg}}}" for key, (fg, bg) in F07_BADGE.items()]
    # Ponto com a cor exata da camada F07 do mapa: painel e mapa usam a mesma cor por categoria
    # (o texto do badge segue o tom claro, para contraste ≥ 4,5:1).
    rules += [f'.aq-badge.f07-{key}::before{{content:"";display:inline-block;width:8px;height:8px;border-radius:50%;'
              f'background:{F07[key]};margin-right:5px;vertical-align:0}}' for key in F07_BADGE]
    rules += [f".aq-badge.gain-{key}{{color:{fg};background:{bg}}}" for key, (fg, bg) in SENSOR_GAIN_BADGE.items()]
    return "\n".join(rules)


DIRECTION_A = """
/* ---------- Direção A · Sala de controle (reformulação visual de 10/11) ---------- */
.aq-title,.aq-section,.aq-card-title,.aq-risk-level,[data-testid="stHeading"] h3{font-family:var(--aq-font-display)}
.aq-title{font-size:1.65rem;font-weight:800;letter-spacing:-.01em}
.aq-logo{width:44px;height:44px;border:0;background:linear-gradient(140deg,var(--aq-brand),var(--aq-accent-teal));color:var(--aq-on-brand)}
.aq-logo svg{width:24px;height:24px}
.aq-pill{padding:7px 14px;font-size:.8125rem}
.aq-section{letter-spacing:.1em}
.aq-risk{padding:18px 22px;border-radius:var(--aq-radius-card);border-left-width:6px}
.aq-risk.alert{background:linear-gradient(100deg,#2a1119,var(--aq-surface) 55%);border-color:#4a2230}
.aq-risk-level{font-size:1.5rem;line-height:1.15}
.aq-risk-reason{font-size:1rem}
.aq-strip{gap:6px}
.aq-strip span{flex:0 0 34px;max-width:34px;height:26px;border-radius:6px;font-family:var(--aq-font-mono)}
.aq-tile{padding:12px 14px;border-radius:12px}
.aq-tile span{text-transform:none;letter-spacing:0;font-size:.75rem}
.aq-tile b{font-family:var(--aq-font-mono);font-size:1.4rem}
[data-testid="stMetricValue"]{font-family:var(--aq-font-mono)}
[data-testid="stMetric"]{border-radius:14px;padding:14px 18px}
.stButton button,.stFormSubmitButton button{border-radius:var(--aq-radius-control);min-height:2.6rem}
.stButton button[kind="primary"]{background:var(--aq-brand);border-color:var(--aq-brand)}
.stButton button[kind="primary"]:hover{background:var(--aq-brand-soft);border-color:var(--aq-brand-soft)}
[class*="st-key-aq-card"]{padding:18px 20px!important}
.st-key-schematic-map,.st-key-delta-map,.st-key-sensor-map{border:1px solid var(--aq-border-subtle);border-radius:14px;
  overflow:hidden;background:radial-gradient(120% 90% at 30% 20%,#17222c,var(--aq-map) 70%)}
/* Botões do topo (Opções técnicas, Como ler, Glossário) abrem um painel flutuante por cima do conteúdo. */
[data-testid="stPopover"] button{background:var(--aq-surface);border:1px solid var(--aq-border);color:var(--aq-text);
  border-radius:var(--aq-radius-control);min-height:2.6rem}
[data-testid="stPopover"] button:hover{border-color:var(--aq-brand);color:var(--aq-text-strong)}
[data-testid="stPopoverBody"]{background:var(--aq-surface);border:1px solid var(--aq-border);border-radius:var(--aq-radius-card);
  max-width:min(640px,92vw);max-height:72vh;overflow-y:auto;box-shadow:0 18px 50px -18px rgba(0,0,0,.75)}
/* Tabelas (st.table): cabem na largura — o texto quebra e a fonte reduz; nunca rolagem horizontal. */
[data-testid="stTable"]{overflow-x:hidden!important;max-width:100%}
[data-testid="stTable"] table{width:100%!important;table-layout:auto;border-collapse:collapse;font-size:.8rem;
  font-variant-numeric:tabular-nums;color:var(--aq-text-soft);background:var(--aq-surface)}
[data-testid="stTable"] :is(th,td){white-space:normal!important;overflow-wrap:anywhere;word-break:break-word;
  padding:6px 8px!important;border-color:var(--aq-border-subtle)!important;vertical-align:top;min-width:0}
[data-testid="stTable"] th{background:var(--aq-surface-2);color:var(--aq-label);font-weight:600;font-size:.75rem}
[data-testid="stTable"] tbody tr:hover td{background:var(--aq-surface-2)}
@media (max-width:640px){[data-testid="stTable"] table{font-size:.7rem}[data-testid="stTable"] :is(th,td){padding:4px 5px!important}}
"""

APP_SHELL = """
/* ---------- Navegação de aplicativo (DEC-031): menu lateral com as seções e o estado da reprodução ---------- */
[data-testid="stSidebar"]{background:var(--aq-surface);border-right:1px solid var(--aq-border-subtle)}
/* Menu estreito e margens laterais menores: o conteúdo ocupa a largura liberada (sem vãos nas laterais). */
[data-testid="stSidebar"][data-collapsed="false"]{width:244px!important;min-width:244px!important;max-width:244px!important}
@media (min-width:900px){.stMainBlockContainer{padding-left:2.5rem;padding-right:2.5rem}}
[data-testid="stSidebarHeader"]{padding-bottom:4px}
[data-testid="stSidebarLogo"]{height:2.25rem;max-width:100%}
[data-testid="stSidebarNav"]{padding-top:4px}
[data-testid="stSidebarNavLink"]{border-radius:var(--aq-radius-control);margin:2px 0;padding:8px 12px;
  border-left:3px solid transparent}
[data-testid="stSidebarNavLink"] span{color:var(--aq-text-2);font-weight:600}
[data-testid="stSidebarNavLink"]:hover{background:var(--aq-surface-2)}
[data-testid="stSidebarNavLink"][aria-current="page"]{background:var(--aq-brand-tint);border-left-color:var(--aq-brand)}
[data-testid="stSidebarNavLink"][aria-current="page"] span{color:var(--aq-text-strong)}
[data-testid="stSidebarUserContent"]{padding-top:8px}
.aq-nav-status{border-top:1px solid var(--aq-border-subtle);padding-top:12px;display:flex;flex-direction:column;gap:6px}
.aq-nav-status .aq-pill{align-self:flex-start;white-space:normal}
.aq-nav-status small{color:var(--aq-text-muted);font-size:var(--aq-fs-label)}
/* Seção 3: cartões de ordem (prioridade, local, motivo, ação). */
.aq-order{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);border-left:5px solid var(--aq-neutral);
  border-radius:var(--aq-radius-card);padding:10px 14px;margin-bottom:8px}
.aq-order.alert{border-left-color:var(--aq-alert);background:linear-gradient(100deg,var(--aq-alert-bg),var(--aq-surface) 60%)}
.aq-order.warn{border-left-color:var(--aq-warn);background:linear-gradient(100deg,var(--aq-warn-tint),var(--aq-surface) 60%)}
.aq-order-head{display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.aq-order-head .aq-badge{margin:0}
.aq-order-title{font-family:var(--aq-font-display);font-weight:700;color:var(--aq-text-strong)}
.aq-order-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:4px 16px;margin-top:6px;font-size:.85rem;
  color:var(--aq-text-soft)}
.aq-order-grid span,.aq-order-action span{display:block;text-transform:uppercase;letter-spacing:.08em;
  font-size:var(--aq-fs-label);color:var(--aq-text-muted)}
.aq-order-action{margin-top:6px;font-size:.85rem;color:var(--aq-text)}
.aq-order-note{margin-top:6px;font-size:var(--aq-fs-label);color:var(--aq-text-muted)}
@media (max-width:900px){.aq-order-grid{grid-template-columns:1fr}}
"""


def _order_rules() -> str:
    """Cartão preventivo da seção 3: borda esquerda na cor F07 da categoria (a mesma do mapa)."""
    return "\n".join(f".aq-order.f07-{key}{{border-left-color:{color}}}" for key, color in F07.items())


CSS = ("<style>\n" + FONT_IMPORT + _root() + RULES + _badge_rules() + DIRECTION_A + APP_SHELL + _order_rules()
       + "\n</style>")

# Logotipo do menu lateral (st.logo): gota da marca e nome; SVG como <img>, então só fontes do sistema.
LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="176" height="36" viewBox="0 0 176 36">'
            '<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="' + TOKENS["brand"]
            + '"/><stop offset="1" stop-color="#2fb9a0"/></linearGradient></defs>'
            '<rect x="1" y="1" width="34" height="34" rx="10" fill="url(#g)"/>'
            '<path d="M18 7c4.2 5 7.2 8.9 7.2 12.6a7.2 7.2 0 0 1-14.4 0C10.8 15.9 13.8 12 18 7z" fill="none" stroke="'
            + TOKENS["on-brand"] + '" stroke-width="2.4" stroke-linejoin="round"/>'
            '<text x="44" y="24.5" font-family="Arial, Helvetica, sans-serif" font-size="19" font-weight="700" fill="'
            + TOKENS["text-strong"] + '">AquaGraph</text></svg>')

RISK_BADGE = {"ok": "ok", "warn": "warn", "alert": "alert", "neutral": "out"}
ALERT_KINDS = ("alert", "warn", "search", "info", "neutral")
_ALERT_ICON = {"alert": "!!", "warn": "!", "search": "&#9678;", "info": "i", "neutral": "i"}

# Plotly: mesmo fundo, fonte mínima de 11 px, rótulo flutuante e grades do tema; números em pt-BR
# (`separators`: vírgula decimal, ponto de milhar) nos eixos e rótulos de todos os gráficos.
CHART = {"paper_bgcolor": MAP_BACKGROUND, "plot_bgcolor": MAP_BACKGROUND, "separators": ",.",
         "font": {"color": TOKENS["text-soft"], "size": 12},
         "hoverlabel": {"bgcolor": TOKENS["surface"], "bordercolor": TOKENS["brand"],
                        "font": {"color": TOKENS["text"], "size": 12}},
         "legend": {"font": {"size": MIN_FONT_PX, "color": TOKENS["text-soft"]}, "bgcolor": "rgba(0,0,0,0)"}}
AXIS = {"gridcolor": TOKENS["border-subtle"], "zerolinecolor": TOKENS["border"], "linecolor": TOKENS["border"],
        "tickfont": {"size": MIN_FONT_PX, "color": TOKENS["text-2"]},
        "title": {"font": {"size": 12, "color": TOKENS["text-2"]}}}


def chart_layout(figure, height: int, *, axes: bool = True, **extra):
    """Layout Plotly único do tema; `extra` acrescenta ou sobrepõe chaves (dicionários são mesclados)."""
    layout = {key: dict(value) if isinstance(value, dict) else value for key, value in CHART.items()}
    for key, value in extra.items():
        layout[key] = {**layout[key], **value} if isinstance(value, dict) and isinstance(layout.get(key), dict) else value
    figure.update_layout(height=height, **layout)
    if axes:
        figure.update_xaxes(**AXIS)
        figure.update_yaxes(**AXIS)
    return figure


def number(value, digits: int = 2) -> str:
    """Formata número em pt-BR; None vira traço (o chamador decide o rótulo de ausência).

    Negativo usa o sinal tipográfico "−" (U+2212), como `signed`, em vez do hífen.
    """
    if value is None:
        return "—"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".").replace("-", "−")


def signed(value, digits: int = 2) -> str:
    if value is None:
        return "—"
    return ("+" if value > 0 else "−" if value < 0 else "") + number(abs(value), digits)


def header(title: str, subtitle: str, pills: list[tuple[str, str]], detail: str = "") -> str:
    """`detail`: explicação do subtítulo em `title` (dica ao passar o mouse)."""
    chips = "".join(f'<span class="aq-pill {escape(kind)}"><i></i>{escape(text)}</span>' for kind, text in pills)
    hint = f' title="{escape(detail)}"' if detail else ""
    return (f'<div class="aq-header"><div class="aq-brand"><div class="aq-logo"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3c3.5 4.2 6 7.4 6 10.5A6 6 0 0 1 6 13.5C6 10.4 8.5 7.2 12 3z"/></svg></div><div>'
            f'<div class="aq-title">{escape(title)}</div><div class="aq-sub"{hint}>{escape(subtitle)}</div></div></div>'
            f'<div class="aq-pills">{chips}</div></div>')


def section(title: str, note: str = "") -> str:
    return f'<div class="aq-section">{escape(title)}<span>{escape(note)}</span></div>'


def note(text: str) -> str:
    """Nota compacta (aviso de dado sintético); o texto é mantido integral."""
    return f'<div class="aq-note" role="note">{escape(text)}</div>'


def alert(title: str, text: str, tag: str, neutral: bool = False, kind: str | None = None, extra: str = "") -> str:
    """kind: alert (vermelho, só acionar equipe/erro), warn, search (área de busca), info ou neutral.

    Sem `kind`, `neutral=True` vira "neutral" e o padrão continua "alert" (assinatura compatível).
    `extra`: HTML já escapado, gerado por outros ajudantes deste módulo (chips, linhas), dentro do mesmo bloco.
    """
    kind = kind or ("neutral" if neutral else "alert")
    if kind not in ALERT_KINDS:
        raise ValueError("kind de alerta desconhecido: " + kind)
    more = f'<div class="aq-alert-extra">{extra}</div>' if extra else ""
    return (f'<div class="aq-alert {kind}"><div class="aq-alert-icon" aria-hidden="true">{_ALERT_ICON[kind]}</div>'
            f'<div class="aq-alert-body"><div class="aq-alert-head"><span class="aq-alert-title">{escape(title)}</span>'
            f'<span class="aq-tag">{escape(tag)}</span></div><div class="aq-alert-text">{escape(text)}</div>{more}'
            f'</div></div>')


def kicker(text: str) -> str:
    return f'<div class="aq-kicker">{escape(text)}</div>'


def alert_note(text: str) -> str:
    return f'<div class="aq-alert-note">{escape(text)}</div>'


LEGEND_STYLES = ("line", "dash", "halo", "ring", "dot")


def legend(items: list[tuple[str, str, str]]) -> str:
    """Legenda em chips: (cor do tema, rótulo, estilo da amostra: line/dash/halo/ring/dot)."""
    body = "".join(f'<span role="listitem"><i class="{style if style in LEGEND_STYLES else "line"}" '
                   f'style="--c:{escape(color)}" aria-hidden="true"></i>{escape(text)}</span>'
                   for color, text, style in items)
    return f'<div class="aq-legend" role="list">{body}</div>'


def levels(items: list[tuple[str, str, str, str, str, str]]) -> str:
    """items: (letra, estado_css, nome, descrição, badge, badge_css)."""
    cards = "".join(
        f'<div class="aq-level {escape(state)}"><b class="letter">{escape(letter)}</b><div>'
        f'<div class="name">{escape(name)}</div><div class="desc">{escape(desc)}</div>'
        f'<span class="aq-badge {escape(badge_kind)}">{escape(badge)}</span></div></div>'
        for letter, state, name, desc, badge, badge_kind in items)
    return f'<div class="aq-levels">{cards}</div>'


CHECKS_LABEL = "Detalhe das verificações"


def chips(items: list[tuple[str, str, str, str]]) -> str:
    """Linha de chips: (símbolo, texto, classe ok/out, detalhe acessível em title)."""
    body = "".join(f'<span class="aq-chip {escape(kind)}" title="{escape(detail)}"><b aria-hidden="true">'
                   f'{escape(symbol)}</b>{escape(text)}</span>' for symbol, text, kind, detail in items)
    return f'<div class="aq-chips" role="list">{body}</div>'


def checks_markdown(items: list[tuple[str, str, str, str]]) -> str:
    """Detalhe numérico dos mesmos chips, em lista (fica num expander)."""
    return "\n".join(f"- **{text}** — {detail}" for _, text, _, detail in items)


def tiles(items: list[tuple[str, str, str, str]], cols: int = 2) -> str:
    """items: (rótulo, valor formatado, unidade, classe css extra); cols 2 ou 3 (3 vira 2 no celular)."""
    body = "".join(f'<div class="aq-tile {escape(kind)}"><span>{escape(label)}</span><b>{escape(value)}</b>'
                   f'<em>{escape(unit)}</em></div>' for label, value, unit, kind in items)
    return f'<div class="aq-tiles{" cols-3" if cols == 3 else ""}">{body}</div>'


def instant(value: str | None, seconds: bool = False) -> str:
    """Instante ISO em dd/mm/aaaa HH:MM (UTC indicado quando o deslocamento é zero)."""
    if not value:
        return "—"
    moment = datetime.fromisoformat(value)
    utc = moment.utcoffset() is not None and not moment.utcoffset()
    return moment.strftime("%d/%m/%Y %H:%M" + (":%S" if seconds else "")) + (" UTC" if utc else "")


def risk_band(kind: str, level_label: str, reason: str, recommendation: str, meta: str) -> str:
    """Faixa do nível gravado; `kind` em ok/warn/alert/neutral (cor semântica de apresentação)."""
    return (f'<div class="aq-risk {escape(kind)}"><div class="aq-risk-head"><span class="aq-risk-level">'
            f'{escape(level_label)}</span><span class="aq-badge {RISK_BADGE.get(kind, "out")}">Avaliação agendada</span>'
            f'</div><div class="aq-risk-reason">{escape(reason)}</div><div class="aq-risk-rec">{escape(recommendation)}'
            f'</div><div class="aq-risk-meta">{escape(meta)}</div></div>')


def risk_rows(rows: list[tuple[str, str, str, str]]) -> str:
    """rows: (destaque, texto, badge, classe do badge)."""
    body = "".join(f'<div class="aq-row"><b>{escape(lead)}</b><span>{escape(text)}</span>'
                   f'<span class="aq-badge {escape(kind)}">{escape(badge)}</span></div>'
                   for lead, text, badge, kind in rows)
    return f'<div class="aq-rows">{body}</div>'


def risk_strip(cells: list[tuple[str, str, str, bool]]) -> str:
    """cells: (classe ok/warn/alert/neutral, rótulo curto, título acessível, é a avaliação exibida)."""
    body = "".join(f'<span class="{escape(kind)}{" current" if current else ""}" title="{escape(title)}" '
                   f'aria-label="{escape(title)}">{escape(label)}</span>' for kind, label, title, current in cells)
    return f'<div class="aq-strip" role="list">{body}</div>'


def risk_strip_box(cells: list[tuple[str, str, str, bool]], total: int) -> str:
    """Faixa curta (últimas amostras) com rótulo, dentro da caixa do histórico."""
    shown = len(cells)
    label = f"Últimas {shown} amostra{'s' if shown != 1 else ''}" + (f" de {total}" if total > shown else "")
    return f'<div class="aq-strip-box"><span class="aq-strip-label">{escape(label)}</span>{risk_strip(cells)}</div>'


def risk_history(rows: list[dict]) -> str:
    """Detalhe de cada quadradinho, da mais recente para a mais antiga.

    rows: {"kind" ok/warn/alert/neutral, "sample", "instant", "label", "detail", "current"}."""
    items = "".join(
        f'<li class="{"current" if row["current"] else ""}"><span class="aq-strip-chip {escape(row["kind"])}">'
        f'{escape(str(row["sample"]))}</span><div><b>{escape(row["label"])}</b>'
        f'{"<em>na tela</em>" if row["current"] else ""}<small>{escape(row["instant"])}</small>'
        f'<span>{escape(row["detail"])}</span></div></li>' for row in rows)
    return f'<ol class="aq-history" aria-label="Histórico das avaliações">{items}</ol>'


def nav_status(kind: str, text: str, detail: str = "") -> str:
    """Rodapé do menu lateral: selo do estado da reprodução (classes de `.aq-pill`) e uma linha curta."""
    small = f"<small>{escape(detail)}</small>" if detail else ""
    return (f'<div class="aq-nav-status"><span class="aq-pill {escape(kind)}"><i></i>{escape(text)}</span>'
            f'{small}</div>')


def order_card(kind: str, badge: str, badge_kind: str, title: str, fields: list[tuple[str, str]], action: str = "",
               note: str = "", detail: str = "") -> str:
    """Cartão de ordem da seção 3. kind: alert/warn (agora) ou f07-<categoria> (planejado).

    fields: (rótulo, texto) em grade; `action` em linha inteira; `detail` vai no title (texto longo ao passar o mouse).
    """
    grid = "".join(f"<div><span>{escape(label)}</span>{escape(text)}</div>" for label, text in fields)
    act = f'<div class="aq-order-action"><span>Ação</span>{escape(action)}</div>' if action else ""
    tail = f'<div class="aq-order-note">{escape(note)}</div>' if note else ""
    hint = f' title="{escape(detail)}"' if detail else ""
    return (f'<div class="aq-order {escape(kind)}"{hint}><div class="aq-order-head"><span class="aq-badge '
            f'{escape(badge_kind)}">{escape(badge)}</span><span class="aq-order-title">{escape(title)}</span></div>'
            f'<div class="aq-order-grid">{grid}</div>{act}{tail}</div>')


def card_head(kicker: str, title: str, subtitle: str) -> str:
    heading = f'<div class="aq-card-title">{escape(title)}</div>' if title else ""
    return f'<div class="aq-kicker">{escape(kicker)}</div>{heading}<div class="aq-card-sub">{escape(subtitle)}</div>'


def table(rows, *, precision: int = 2, height: int | None = None, key: str | None = None) -> None:
    """Tabela que cabe na largura: o texto quebra e a fonte reduz, sem rolagem horizontal (st.table + CSS).

    Os números continuam numéricos no dado (ordem e testes); só a exibição usa vírgula decimal e
    "sim"/"não". `height` limita a altura com rolagem vertical (listas longas, como o ranking F07).
    """
    import pandas as pd
    import streamlit as st
    frame = pd.DataFrame(list(rows))
    # O Streamlit 1.67 recusa height=None: só passa altura (e chave) quando foram dadas.
    options = {name: value for name, value in (("height", height), ("key", key)) if value is not None}
    box = st.container(border=False, **options)
    with box:
        if frame.empty:
            st.table(frame, hide_index=True)
            return
        bools = [name for name in frame.columns if frame[name].dtype == bool]
        styler = frame.style.format(precision=precision, decimal=",", thousands=".", na_rep="—")
        if bools:
            styler = styler.format({name: (lambda value: "sim" if value else "não") for name in bools})
        st.table(styler, hide_index=True)

DIRECTION_A_WARM = """
.aq-section span{color:var(--aq-text-muted)}
.aq-section{color:var(--aq-accent-warm)}
.aq-kicker{color:var(--aq-accent-warm)}
.aq-title{color:var(--aq-text-strong)}
[data-testid="stSidebarNavLink"][aria-current="page"]{box-shadow:inset 3px 0 0 var(--aq-accent-warm)}
"""
CSS = CSS.replace("\n</style>", DIRECTION_A_WARM + "\n</style>")

# ---------- F09 · Assistente: botão discreto no canto inferior direito e copiloto lateral à direita ----------
# Fechado por padrão; aberto, o painel (~360 px) fica fixo à direita e o conteúdo principal ganha recuo à direita
# (`:has`, sem CSS dinâmico). Até 760 px o painel ocupa a largura toda por cima do conteúdo.
ASSISTANT_WIDTH = "360px"
ASSISTANT = """
:root{--aq-assistant-w:""" + ASSISTANT_WIDTH + """}
.st-key-aq-assistant-root{position:fixed;top:0;left:0;width:0!important;height:0;overflow:visible;z-index:1000000}
.st-key-aq-assistant-dock{position:fixed;right:max(16px,env(safe-area-inset-right));
  bottom:calc(16px + env(safe-area-inset-bottom));z-index:1000001;width:auto!important;gap:0}
.st-key-aq-assistant-dock [data-testid="stElementContainer"]:has(.aq-assistant-count){position:absolute;top:-6px;
  right:-6px;width:auto!important;z-index:1;pointer-events:none}
.st-key-aq-assistant-toggle button{width:44px;height:44px;min-height:44px;padding:0;border-radius:var(--aq-radius-pill);
  background:var(--aq-surface-2);border:1px solid var(--aq-border);color:var(--aq-brand-soft);opacity:.88;
  box-shadow:0 8px 24px -12px var(--aq-shadow);transition:opacity .15s ease,border-color .15s ease}
.st-key-aq-assistant-toggle button:hover{opacity:1;border-color:var(--aq-brand);color:var(--aq-text-strong)}
:is(.st-key-aq-assistant-toggle,.st-key-aq-assistant-close) button:focus-visible{outline:2px solid var(--aq-brand);
  outline-offset:3px;opacity:1}
/* Rótulo legível para leitor de tela ("Abrir assistente, 3 notificações não lidas"); na tela, só o ícone. */
:is(.st-key-aq-assistant-toggle,.st-key-aq-assistant-close) button [data-testid="stMarkdownContainer"]{position:absolute;
  width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.aq-assistant-count{display:inline-block;min-width:18px;height:18px;padding:0 5px;border-radius:var(--aq-radius-pill);
  background:var(--aq-brand);color:var(--aq-on-brand);border:2px solid var(--aq-bg);font:700 var(--aq-fs-badge)/14px
  var(--aq-font-mono);text-align:center;box-sizing:border-box}
.aq-assistant-count.zero{background:var(--aq-surface-3);color:var(--aq-text-muted)}
.st-key-aq-assistant-panel{position:fixed;top:0;right:0;bottom:0;width:var(--aq-assistant-w)!important;height:100dvh;
  z-index:1000000;background:var(--aq-surface);border-left:1px solid var(--aq-border);
  padding:14px 14px calc(10px + env(safe-area-inset-bottom));flex-wrap:nowrap;gap:8px;overflow:hidden;
  box-shadow:-18px 0 40px -28px var(--aq-shadow);animation:aq-assistant-in .18s ease-out}
@keyframes aq-assistant-in{from{transform:translateX(24px);opacity:0}to{transform:none;opacity:1}}
@media (min-width:761px){
  .stApp:has(.st-key-aq-assistant-panel) .stMainBlockContainer{padding-right:calc(var(--aq-assistant-w) + 1.5rem)}
  .stApp:has(.st-key-aq-assistant-panel) .st-key-aq-assistant-dock{right:calc(var(--aq-assistant-w) + 16px)}
}
.st-key-aq-assistant-head{flex:none;border-bottom:1px solid var(--aq-border-subtle);padding-bottom:8px}
.aq-assistant-head{display:flex;flex-direction:column;gap:4px;min-width:0}
.aq-assistant-title{font-family:var(--aq-font-display);font-weight:700;color:var(--aq-text-strong);font-size:1rem}
.aq-assistant-head .aq-pill{align-self:flex-start;padding:3px 10px;font-size:var(--aq-fs-label)}
.st-key-aq-assistant-close button{width:32px;height:32px;min-height:32px;padding:0;border:0;background:transparent;
  color:var(--aq-text-muted)}
.st-key-aq-assistant-close button:hover{color:var(--aq-text-strong);background:var(--aq-surface-2)}
/* Só o histórico cresce e rola; cabeçalho, sugestões, campo e nota mantêm a altura (a nota não é cortada). */
.st-key-aq-assistant-panel > *{flex:none!important}
.st-key-aq-assistant-panel > :has(> .st-key-aq-assistant-history){flex:1 1 0!important;min-height:0}
.st-key-aq-assistant-history{height:100%!important;min-height:0;overflow-y:auto}
.st-key-aq-assistant-panel [data-testid="stChatMessage"]{background:var(--aq-surface-2);border:1px solid
  var(--aq-border-subtle);border-radius:var(--aq-radius-control);padding:8px 10px;gap:8px}
.st-key-aq-assistant-panel [data-testid="stChatMessage"] :is(p,li){font-size:var(--aq-fs-small);line-height:1.45}
.st-key-aq-assistant-suggestions{flex:none;gap:6px}
.st-key-aq-assistant-suggestions button{min-height:0;padding:3px 10px;border-radius:var(--aq-radius-pill);
  font-size:var(--aq-fs-label);background:var(--aq-surface);color:var(--aq-text-2)}
.st-key-aq-assistant-suggestions button p{font-size:var(--aq-fs-label)}
.st-key-aq-assistant-panel [data-testid="stChatInput"]{flex:none}
/* Seletor Conversar × Agir, logo acima da caixa de mensagem. */
.st-key-assistant_mode{flex:none}
.st-key-assistant_mode button{min-height:30px;padding:2px 10px}
.st-key-assistant_mode button p{font-size:var(--aq-fs-label)}
.st-key-aq-assistant-panel [data-testid="stChatInput"] > div{background:var(--aq-surface-2);border-color:var(--aq-border-input)}
.st-key-aq-assistant-panel [data-testid="stChatInput"]:focus-within > div{border-color:var(--aq-brand)}
.aq-assistant-note{color:var(--aq-text-muted);font-size:var(--aq-fs-label)}
.st-key-aq-assistant-panel [data-testid="stMarkdownContainer"]:has(.aq-assistant-note){margin-bottom:0}
@media (max-width:760px){
  .st-key-aq-assistant-panel{width:100vw!important;left:0;border-left:0}
  .stApp:has(.st-key-aq-assistant-panel) .st-key-aq-assistant-dock{display:none}
}
@media (prefers-reduced-motion:reduce){
  .st-key-aq-assistant-panel{animation:none}
  .st-key-aq-assistant-toggle button{transition:none}
}
"""
CSS = CSS.replace("\n</style>", ASSISTANT + "\n</style>")
# Selo de estado do modelo no cabeçalho do painel: mesma família de selos do cabeçalho (`.aq-pill`).
ASSISTANT_STATUS = {"llm": "live", "roteirizado": "paused"}


def assistant_head(title: str, mode: str | None, label: str) -> str:
    """Título do painel e selo do estado do modelo (rótulo vindo do serviço)."""
    kind = ASSISTANT_STATUS.get(mode or "", "")
    return (f'<div class="aq-assistant-head"><span class="aq-assistant-title">{escape(title)}</span>'
            f'<span class="aq-pill {kind}" role="status"><i></i>{escape(label)}</span></div>')


def assistant_count(unread: int) -> str:
    """Selo de não lidas do botão (cinza quando zero); o número também está no rótulo do botão."""
    shown = "9+" if unread > 9 else str(unread)
    return f'<span class="aq-assistant-count{" zero" if unread == 0 else ""}" aria-hidden="true">{shown}</span>'


def assistant_note(text: str) -> str:
    return f'<div class="aq-assistant-note" role="note">{escape(text)}</div>'


# Seção 3 · celular da equipe (demonstração mobile): faixa sob cada cartão e linha do servidor do celular.
FIELD_STEP = {"enviado": ("Aguardando confirmação da equipe", "sent"), "recebido": ("Recebido pela equipe", "go"),
              "a_caminho": ("Equipe a caminho", "go"), "no_local": ("Equipe no local", "go"),
              "concluido": ("Concluído", "done"), "cancelado": ("Cancelado pela central", "off")}
FIELD = """
[class*="st-key-aq-ord-"]{gap:0!important}
[class*="st-key-aq-ord-"] .aq-order{margin-bottom:0;border-bottom:0;border-bottom-left-radius:0;border-bottom-right-radius:0}
[class*="st-key-aq-ordbar-"]{background:var(--aq-surface-2);border:1px solid var(--aq-border-subtle);
  border-left:5px solid var(--aq-neutral);border-top:1px dashed var(--aq-border);padding:4px 8px 4px 12px;
  border-radius:0 0 var(--aq-radius-card) var(--aq-radius-card);margin-bottom:10px;min-height:44px}
[class*="st-key-aq-ordbar-alert-"]{border-left-color:var(--aq-alert)}
[class*="st-key-aq-ordbar-warn-"]{border-left-color:var(--aq-warn)}
[class*="st-key-aq-ordbar-"] .stButton button{min-height:32px;padding:2px 12px;font-size:.82rem;white-space:nowrap}
.aq-field{display:flex;align-items:center;gap:8px;font-size:.8rem;color:var(--aq-text-muted);line-height:1.3}
.aq-field i{width:8px;height:8px;border-radius:50%;background:var(--aq-text-muted);flex:none}
.aq-field b{font-family:var(--aq-font-mono);font-weight:600;color:var(--aq-text-2)}
.aq-field.sent{color:var(--aq-warn-text)}
.aq-field.sent i{background:var(--aq-warn);animation:aq-field-pulse 1.4s ease-in-out infinite}
.aq-field.go{color:var(--aq-ok-text)}
.aq-field.go i{background:var(--aq-ok);box-shadow:0 0 0 3px rgba(61,220,132,.18)}
.aq-field.done{color:var(--aq-text-2)}
.aq-field.done i{background:var(--aq-accent-teal)}
@keyframes aq-field-pulse{50%{box-shadow:0 0 0 5px rgba(245,184,61,.15)}}
.st-key-aq-field-phone{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);border-radius:var(--aq-radius-card);
  padding:6px 8px 6px 12px;margin-bottom:6px}
.st-key-aq-field-phone [data-testid="stPopover"] button{min-height:34px;font-size:.82rem;white-space:nowrap}
.aq-phone{display:flex;align-items:center;gap:10px;font-size:.84rem;color:var(--aq-text-2);flex-wrap:wrap}
.aq-phone svg{width:18px;height:18px;color:var(--aq-accent-warm);flex:none}
.aq-phone code{font-family:var(--aq-font-mono);font-size:.78rem;color:var(--aq-text-muted);background:none;padding:0}
@media (prefers-reduced-motion:reduce){.aq-field.sent i{animation:none}}
"""
FIELD += "".join(f'[class*="st-key-aq-ordbar-f07-{key}-"]{{border-left-color:{color}}}\n' for key, color in F07.items())
CSS = CSS.replace("\n</style>", FIELD + "\n</style>")
_PHONE_ICON = ('<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
               'stroke-linejoin="round" aria-hidden="true"><rect x="6" y="2" width="12" height="20" rx="2.5"/>'
               '<path d="M11 18h2"/></svg>')


def field_chip(call: dict | None) -> str:
    """Etapa do chamado deste destino no celular (ou "sem equipe enviada")."""
    if call is None:
        return '<div class="aq-field"><i></i>Sem equipe enviada</div>'
    label, kind = FIELD_STEP.get(call["status"], (call["status"], "off"))
    when = datetime.fromisoformat(call["atualizado_em"]).astimezone().strftime("%H:%M")
    return (f'<div class="aq-field {kind}" role="status"><i></i><b>{escape(call["id"])}</b>'
            f'{escape(label)} · {when}</div>')


def field_phone(online: bool, opened: int, url: str) -> str:
    """Linha do celular da equipe: servidor ligado, chamados abertos e endereço na rede local."""
    pill = ('<span class="aq-pill live"><i></i>Servidor do celular ligado</span>' if online else
            '<span class="aq-pill paused"><i></i>Servidor do celular desligado</span>')
    count = f"{opened} chamado{'s' if opened != 1 else ''} em aberto"
    where = f"<code>{escape(url)}</code>" if online else ""
    return f'<div class="aq-phone">{_PHONE_ICON}<b>Celular da equipe</b>{pill}<span>{count}</span>{where}</div>'


RISK_HISTORY = """
/* Faixa de amostras numa caixa (5 últimas) e histórico detalhado no popover. */
.st-key-aq-risk-history{background:var(--aq-surface);border:1px solid var(--aq-border-subtle);
  border-radius:var(--aq-radius-card);padding:8px 10px 8px 14px;margin-top:4px}
.st-key-aq-risk-history [data-testid="stPopover"] button{min-height:34px;font-size:.84rem;white-space:nowrap}
.aq-strip-box{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.aq-strip-box .aq-strip{margin:0}
.aq-strip-label{font-size:var(--aq-fs-label);color:var(--aq-text-muted);white-space:nowrap}
.aq-history{list-style:none;margin:0;padding:0;display:grid;gap:2px;max-height:420px;overflow-y:auto;min-width:min(420px,80vw)}
.aq-history li{display:grid;grid-template-columns:44px minmax(0,1fr);gap:12px;align-items:start;padding:8px 6px;
  border-radius:8px}
.aq-history li.current{background:var(--aq-surface-2)}
.aq-history b{color:var(--aq-text-strong);font-weight:650;margin-right:8px}
.aq-history em{font-style:normal;font-size:var(--aq-fs-badge);color:var(--aq-accent-warm);text-transform:uppercase;
  letter-spacing:.08em}
.aq-history small{display:block;color:var(--aq-text-muted);font-size:var(--aq-fs-label)}
.aq-history span:not(.aq-strip-chip){display:block;color:var(--aq-text-2);font-size:.86rem}
.aq-strip-chip{display:flex;align-items:center;justify-content:center;height:26px;border-radius:6px;
  font:700 var(--aq-fs-badge) var(--aq-font-mono);color:var(--aq-on-brand);background:var(--aq-neutral)}
.aq-strip-chip.ok{background:var(--aq-ok)}
.aq-strip-chip.warn{background:var(--aq-warn)}
.aq-strip-chip.alert{background:var(--aq-alert)}
.aq-strip-chip.warn::after{content:"!";margin-left:1px}
.aq-strip-chip.alert::after{content:"!!";margin-left:1px}
"""
CSS = CSS.replace("\n</style>", RISK_HISTORY + "\n</style>")
