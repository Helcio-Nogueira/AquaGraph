"""Tema visual do Centro Operacional (docs/design): apenas apresentação, sem regras de negócio."""
from datetime import datetime
from html import escape

BACKGROUND = "#071522"
MAP_BACKGROUND = "#071b2c"
PIPE = "#27c7e8"
SELECTED = "#f5b83d"
ALERT = "#ff5a5f"
CANDIDATE = "#ff7a59"

CSS = """<style>
.stApp {background:#071522;color:#e9f3fa}
.stMainBlockContainer {padding-top:3.6rem;max-width:1700px}
[data-testid="stHeader"] {background:#071522;border-bottom:1px solid #0f2a3d}
.stButton button, .stFormSubmitButton button {background:#0e2638;border:1px solid #1d4a63;color:#e9f3fa;border-radius:9px}
.stButton button:hover {border-color:#27c7e8;color:#ffffff}
.stButton button[kind="primary"] {background:#1aa6c4;border-color:#27c7e8;color:#04121d;font-weight:700}
.stButton button[kind="primary"]:hover {background:#27c7e8;color:#04121d}
[data-testid="stExpander"] details {background:#0b2030;border:1px solid #15344a;border-radius:10px}
[data-baseweb="select"] > div {background:#0e2638;border-color:#1d4a63}
[data-testid="stVerticalBlockBorderWrapper"] {background:#0b2030;border-radius:12px}
[data-testid="stMetric"] {background:#0b2030;border:1px solid #15344a;border-radius:12px;padding:12px 16px}
[data-testid="stMetricLabel"] p {text-transform:uppercase;letter-spacing:.08em;font-size:.72rem;color:#8fb3c9}
[data-testid="stMetricValue"] {font-size:1.7rem;color:#ffffff}
.aq-header {display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;
  border-bottom:1px solid #15344a;padding:4px 0 14px;margin-bottom:10px}
.aq-brand {display:flex;align-items:center;gap:14px}
.aq-logo {width:42px;height:42px;border-radius:12px;background:#0e2a3d;border:1px solid #1d4a63;color:#27c7e8;
  display:flex;align-items:center;justify-content:center;font-size:1.35rem}
.aq-title {font-size:1.55rem;font-weight:700;color:#ffffff;line-height:1.2}
.aq-sub {font-size:.82rem;color:#8fb3c9}
.aq-pills {display:flex;gap:8px;flex-wrap:wrap}
.aq-pill {display:inline-flex;align-items:center;gap:7px;border:1px solid #1d4a63;background:#0b2030;color:#cfe6f3;
  border-radius:999px;padding:5px 12px;font-size:.78rem;white-space:nowrap}
.aq-pill i {width:8px;height:8px;border-radius:50%;background:#8fb3c9;display:inline-block}
.aq-pill.live i {background:#3ddc84;box-shadow:0 0 0 3px rgba(61,220,132,.18)}
.aq-pill.paused i {background:#f5b83d}
.aq-pill.synthetic {border-color:#5b4a1d;color:#f5d68b}
.aq-alert {display:flex;gap:14px;align-items:flex-start;background:linear-gradient(90deg,#2a1418,#0b2030 60%);
  border:1px solid #4a2228;border-left:4px solid #ff5a5f;border-radius:12px;padding:14px 18px;margin:6px 0 10px}
.aq-alert.neutral {background:#0b2030;border-color:#15344a;border-left-color:#5f86a0}
.aq-alert-icon {width:36px;height:36px;border-radius:10px;background:#3a1a20;color:#ff7a7f;display:flex;
  align-items:center;justify-content:center;font-size:1.1rem;flex:none}
.aq-alert.neutral .aq-alert-icon {background:#12304a;color:#8fb3c9}
.aq-alert-title {font-weight:700;color:#ffffff;font-size:1.02rem}
.aq-alert-text {color:#b9d3e3;font-size:.86rem;margin-top:2px}
.aq-tag {margin-left:auto;align-self:center;border:1px solid #1d4a63;color:#7fd4ff;border-radius:6px;padding:3px 8px;
  font-size:.7rem;text-transform:uppercase;letter-spacing:.06em;white-space:nowrap}
.aq-levels {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin-bottom:10px}
.aq-level {display:flex;gap:12px;align-items:flex-start;background:#0b2030;border:1px solid #15344a;border-radius:12px;padding:12px 14px}
.aq-level b.letter {width:30px;height:30px;border-radius:8px;display:flex;align-items:center;justify-content:center;
  background:#12304a;color:#8fb3c9;flex:none}
.aq-level.done b.letter {background:#14432c;color:#3ddc84}
.aq-level.active {border-color:#2f8f5b;background:linear-gradient(180deg,#0d2a22,#0b2030)}
.aq-level.active b.letter {background:#2ecc71;color:#06231a}
.aq-level .name {color:#ffffff;font-weight:600;font-size:.92rem}
.aq-level .desc {color:#8fb3c9;font-size:.8rem}
.aq-badge {display:inline-block;margin-top:6px;border-radius:5px;padding:2px 7px;font-size:.68rem;font-weight:700;
  letter-spacing:.06em;text-transform:uppercase;background:#12304a;color:#8fb3c9}
.aq-badge.ok {background:#14432c;color:#3ddc84}
.aq-badge.out {background:#1b2733;color:#9aaab8}
.aq-badge.warn {background:#3d2f12;color:#f5b83d}
.aq-badge.alert {background:#3a1a20;color:#ff7a7f}
.aq-section {display:flex;align-items:center;gap:10px;color:#ffffff;font-weight:700;letter-spacing:.08em;
  text-transform:uppercase;font-size:.82rem;margin:4px 0 6px}
.aq-section span {color:#8fb3c9;font-weight:400;text-transform:none;letter-spacing:0}
.aq-kicker {text-transform:uppercase;letter-spacing:.08em;font-size:.7rem;color:#8fb3c9}
.aq-card-title {font-size:1.45rem;font-weight:700;color:#ffffff}
.aq-card-sub {font-size:.8rem;color:#b9d3e3;margin-bottom:8px}
.aq-tiles {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:6px 0 10px}
.aq-tile {background:#0e2638;border:1px solid #15344a;border-radius:10px;padding:9px 11px}
.aq-tile span {display:block;font-size:.68rem;text-transform:uppercase;letter-spacing:.06em;color:#8fb3c9}
.aq-tile b {font-size:1.25rem;color:#ffffff}
.aq-tile em {font-style:normal;font-size:.75rem;color:#8fb3c9;margin-left:4px}
.aq-tile.missing b {font-size:.85rem;color:#f5b83d}
.aq-tile.neg b {color:#ff7a7f}
.aq-tile.pos b {color:#3ddc84}
.aq-risk {background:#0b2030;border:1px solid #15344a;border-left:6px solid #5f86a0;border-radius:12px;
  padding:12px 16px;margin:4px 0 8px}
.aq-risk.ok {border-left-color:#3ddc84;background:linear-gradient(90deg,#0d2a22,#0b2030 55%)}
.aq-risk.warn {border-left-color:#f5b83d;background:linear-gradient(90deg,#2b2410,#0b2030 55%)}
.aq-risk.alert {border-left-color:#ff5a5f;background:linear-gradient(90deg,#2a1418,#0b2030 55%)}
.aq-risk-head {display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.aq-risk-head .aq-badge {margin-top:0}
.aq-risk-level {font-weight:800;font-size:1.1rem;color:#ffffff}
.aq-risk-reason {color:#e9f3fa;font-size:.9rem;margin-top:4px}
.aq-risk-rec {color:#b9d3e3;font-size:.85rem;margin-top:4px}
.aq-risk-meta {color:#8fb3c9;font-size:.74rem;margin-top:6px}
.aq-rows {display:flex;flex-direction:column;gap:6px;margin:4px 0 8px}
.aq-row {display:flex;gap:10px;align-items:center;background:#0e2638;border:1px solid #15344a;border-radius:9px;
  padding:7px 10px;font-size:.82rem;color:#cfe6f3}
.aq-row b {color:#ffffff;white-space:nowrap}
.aq-row .aq-badge {margin:0 0 0 auto;white-space:nowrap}
.aq-strip {display:flex;gap:3px;flex-wrap:wrap;margin:4px 0 2px}
.aq-strip span {flex:1 0 20px;max-width:36px;height:22px;border-radius:4px;display:flex;align-items:center;
  justify-content:center;font-size:.62rem;font-weight:700;color:#04121d;background:#5f86a0}
.aq-strip span.ok {background:#3ddc84}
.aq-strip span.warn {background:#f5b83d}
.aq-strip span.alert {background:#ff5a5f}
.aq-strip span.neutral {background:#5f86a0;color:#e9f3fa}
.aq-strip span.current {outline:2px solid #ffffff;outline-offset:1px}
</style>"""

RISK_BADGE = {"ok": "ok", "warn": "warn", "alert": "alert", "neutral": "out"}


def number(value, digits: int = 2) -> str:
    """Formata número em pt-BR; None vira traço (o chamador decide o rótulo de ausência)."""
    if value is None:
        return "—"
    text = f"{value:,.{digits}f}"
    return text.replace(",", "§").replace(".", ",").replace("§", ".")


def signed(value, digits: int = 2) -> str:
    if value is None:
        return "—"
    return ("+" if value > 0 else "−" if value < 0 else "") + number(abs(value), digits)


def header(title: str, subtitle: str, pills: list[tuple[str, str]]) -> str:
    chips = "".join(f'<span class="aq-pill {escape(kind)}"><i></i>{escape(text)}</span>' for kind, text in pills)
    return (f'<div class="aq-header"><div class="aq-brand"><div class="aq-logo">&#9672;</div><div>'
            f'<div class="aq-title">{escape(title)}</div><div class="aq-sub">{escape(subtitle)}</div></div></div>'
            f'<div class="aq-pills">{chips}</div></div>')


def section(title: str, note: str = "") -> str:
    return f'<div class="aq-section">{escape(title)}<span>{escape(note)}</span></div>'


def alert(title: str, text: str, tag: str, neutral: bool = False) -> str:
    return (f'<div class="aq-alert{" neutral" if neutral else ""}"><div class="aq-alert-icon">&#9678;</div>'
            f'<div><div class="aq-alert-title">{escape(title)}</div><div class="aq-alert-text">{escape(text)}</div></div>'
            f'<span class="aq-tag">{escape(tag)}</span></div>')


def levels(items: list[tuple[str, str, str, str, str, str]]) -> str:
    """items: (letra, estado_css, nome, descrição, badge, badge_css)."""
    cards = "".join(
        f'<div class="aq-level {escape(state)}"><b class="letter">{escape(letter)}</b><div>'
        f'<div class="name">{escape(name)}</div><div class="desc">{escape(desc)}</div>'
        f'<span class="aq-badge {escape(badge_kind)}">{escape(badge)}</span></div></div>'
        for letter, state, name, desc, badge, badge_kind in items)
    return f'<div class="aq-levels">{cards}</div>'


def tiles(items: list[tuple[str, str, str, str]]) -> str:
    """items: (rótulo, valor formatado, unidade, classe css extra)."""
    body = "".join(f'<div class="aq-tile {escape(kind)}"><span>{escape(label)}</span><b>{escape(value)}</b>'
                   f'<em>{escape(unit)}</em></div>' for label, value, unit, kind in items)
    return f'<div class="aq-tiles">{body}</div>'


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


def card_head(kicker: str, title: str, subtitle: str) -> str:
    heading = f'<div class="aq-card-title">{escape(title)}</div>' if title else ""
    return f'<div class="aq-kicker">{escape(kicker)}</div>{heading}<div class="aq-card-sub">{escape(subtitle)}</div>'
