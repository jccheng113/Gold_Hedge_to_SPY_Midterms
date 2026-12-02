"""Is the Midterm Rally Real? Streamlit app.

Presents the results of Gold_SP500_Extended_Analysis_v2.ipynb from the CSV files the
notebook saves (Step 27). If data/ is empty, build_data.py rebuilds them with the
notebook's exact steps on first launch.
"""
import html
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

DATA = Path(__file__).parent / "data"

# Semantic colours: one hue per asset, separate hues for up/down, neutral UI accent.
GOLD, SPX = "#F59E0B", "#38BDF8"          # Gold futures, S&P 500 (9:1 contrast on the dark surface)
UP, DOWN = "#10B981", "#F43F5E"           # gains / losses (always paired with a +/− sign)
SLATE, MUTED, GRID, TEXT = "#475569", "#8A8F98", "#1F232B", "#C9CDD3"
TYPE_ORDER = ["Midterm", "Presidential", "Odd year"]
OFFSETS = list(range(-10, 11))

st.set_page_config(page_title="Is the Midterm Rally Real?", page_icon="📈", layout="wide",
                   initial_sidebar_state="expanded")

# ---------------------------------------------------------------------------
# Design system — Linear-style navigation, Stripe-style data panels
# ---------------------------------------------------------------------------
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root {
  --bg: #0B0D10; --panel: #111318; --panel-2: #161A20; --line: #1F232B; --line-2: #2A2F38;
  --text: #E6E8EB; --muted: #8A8F98; --faint: #5C626C; --accent: #7C8CFF;
  --gold: #F59E0B; --spx: #38BDF8; --up: #10B981; --down: #F43F5E;
  --r-sm: 8px; --r-md: 10px; --r-lg: 12px;
  --ease: cubic-bezier(.2, .8, .2, 1); --fast: 150ms; --med: 220ms;
  --ring: 0 0 0 2px var(--bg), 0 0 0 4px rgba(124, 140, 255, .55);
}
html, body, .stApp, .stApp *:not([translate="no"]):not([data-testid="stIconMaterial"]) {
  font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  font-variant-numeric: tabular-nums; font-feature-settings: "tnum" 1, "cv11" 1;
}
.js-plotly-plot text { font-variant-numeric: tabular-nums; font-feature-settings: "tnum" 1; }
.stApp { background: var(--bg); }
.block-container { padding-top: 2.4rem; max-width: 1240px; }
[data-testid="stHeader"] { background: transparent; }
h1, h2, h3, h4 { letter-spacing: -0.01em; color: var(--text); }
p, li { color: #C9CDD3; }

@keyframes fadeUp { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes shimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }

/* ---------- Sidebar: Linear-style navigation ---------- */
[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
[data-testid="stSidebar"] .block-container, [data-testid="stSidebarContent"] { padding-top: .6rem; }
.brand { display: flex; align-items: center; gap: 8px; padding: 6px 4px 14px; color: var(--text); font-weight: 600; font-size: .95rem; }
.brand .logo { width: 22px; height: 22px; border-radius: 6px; display: grid; place-items: center; font-size: .75rem;
               background: linear-gradient(135deg, var(--spx), var(--gold)); color: #0B0D10; font-weight: 700; }
.side-label { color: var(--faint); font-size: .72rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase;
              margin: 14px 4px 6px; }
.side-foot { color: var(--faint); font-size: .75rem; margin-top: 18px; line-height: 1.5; }
[data-testid="stSidebar"] [role="radiogroup"] { gap: 2px; width: 100%; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] {
  margin: 0; padding: 7px 10px; border-radius: var(--r-sm); width: 100%; cursor: pointer;
  transition: background-color var(--fast) var(--ease), transform var(--fast) var(--ease); }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child { display: none; }   /* hide radio dot */
[data-testid="stSidebar"] [data-testid="stRadioOption"] p { color: var(--muted); font-size: .88rem; font-weight: 500;
  transition: color var(--fast) var(--ease); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover { background: var(--panel-2); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover p { color: var(--text); }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] { background: #1C2028; }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p { color: var(--text); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:has(input:focus-visible) { box-shadow: var(--ring); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:active { transform: scale(.98); }

/* ---------- Top bar ---------- */
.topbar { display: flex; justify-content: space-between; align-items: center; padding: 2px 0 12px;
          border-bottom: 1px solid var(--line); margin-bottom: 14px; animation: fadeIn var(--med) var(--ease); }
.crumbs { color: var(--muted); font-size: .88rem; }
.crumbs b { color: var(--text); font-weight: 600; }
.meta { display: flex; gap: 6px; flex-wrap: wrap; }
.pill { display: inline-flex; align-items: center; gap: 6px; padding: 3px 9px; border-radius: 999px; font-size: .76rem;
        color: var(--muted); border: 1px solid var(--line-2); background: var(--panel);
        transition: border-color var(--fast) var(--ease), color var(--fast) var(--ease); }
.pill:hover { border-color: #3A404B; color: var(--text); }
.dot { width: 8px; height: 8px; border-radius: 2px; display: inline-block; flex: none; }
.dot.gold { background: var(--gold); } .dot.spx { background: var(--spx); }

/* ---------- KPI strip: Stripe-style, one panel split by hairlines ---------- */
.strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 1px; background: var(--line);
         border: 1px solid var(--line); border-radius: var(--r-lg); overflow: hidden; margin-bottom: 18px;
         animation: fadeUp var(--med) var(--ease) both; }
.cell { background: var(--panel); padding: 14px 16px 13px; outline: none;
        transition: background-color var(--fast) var(--ease); }
.cell:hover { background: #13161C; }
.cell:focus-visible { box-shadow: inset 0 0 0 2px rgba(124, 140, 255, .6); }
.cell .k { color: var(--muted); font-size: .76rem; font-weight: 500; margin-bottom: 6px;
           white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cell .v { color: var(--text); font-size: 1.55rem; font-weight: 600; letter-spacing: -0.02em; line-height: 1.15; white-space: nowrap; }
.cell .v small { font-size: .95rem; color: var(--muted); font-weight: 500; margin-left: 6px; }
.cell .v.up { color: var(--up); } .cell .v.down { color: var(--down); }
.cell .v small.up { color: var(--up); } .cell .v small.down { color: var(--down); }
.cell .row { display: flex; align-items: center; gap: 6px; color: var(--muted); font-size: .78rem; margin-top: 6px; white-space: nowrap; }
.cell .row b { color: var(--text); font-weight: 500; }
.cell .row .up { color: var(--up); } .cell .row .down { color: var(--down); }
@media (max-width: 900px) { .strip { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* ---------- View switch ---------- */
[class*="st-key-view-"] { animation: fadeUp var(--med) var(--ease) both; }

/* ---------- Panels, charts, tables ---------- */
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: var(--r-lg) !important; border-color: var(--line) !important;
  background: var(--panel); transition: border-color var(--fast) var(--ease); }
[data-testid="stPlotlyChart"] { border: 1px solid var(--line); border-radius: var(--r-lg); background: var(--panel);
  padding: 6px 8px; animation: fadeIn var(--med) var(--ease); transition: border-color var(--fast) var(--ease); }
[data-testid="stPlotlyChart"]:hover { border-color: var(--line-2); }
[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: var(--r-lg); overflow: hidden; }
.section { color: var(--text); font-weight: 600; font-size: 1.02rem; margin: 18px 0 8px; }
.sub { color: var(--muted); font-size: .86rem; margin: -4px 0 10px; }

/* ---------- Controls: tactile, crisp ---------- */
[data-testid^="stBaseButton"] { border-radius: var(--r-sm) !important;
  transition: transform var(--fast) var(--ease), background-color var(--fast) var(--ease), border-color var(--fast) var(--ease),
              box-shadow var(--fast) var(--ease) !important; }
[data-testid^="stBaseButton"]:hover { transform: translateY(-1px); }
[data-testid^="stBaseButton"]:active { transform: scale(.98); transition-duration: 80ms !important; }
[data-testid^="stBaseButton"]:focus-visible { outline: none; box-shadow: var(--ring) !important; }
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="base-input"] { border-radius: var(--r-sm) !important;
  transition: border-color var(--fast) var(--ease), box-shadow var(--fast) var(--ease); }
[data-baseweb="select"] > div:focus-within, [data-baseweb="input"]:focus-within { box-shadow: var(--ring); }
[role="slider"] { transition: transform var(--fast) var(--ease), box-shadow var(--fast) var(--ease); }
[role="slider"]:hover { transform: scale(1.15); }
[role="slider"]:focus-visible { box-shadow: var(--ring) !important; outline: none; }
[data-testid="stSliderThumbValue"], [data-testid="stSliderTickBarMin"], [data-testid="stSliderTickBarMax"] {
  font-variant-numeric: tabular-nums; }
[data-testid="stExpander"] details { border-radius: var(--r-lg); border-color: var(--line); background: var(--panel);
  transition: border-color var(--fast) var(--ease); }
[data-testid="stExpander"] details:hover { border-color: var(--line-2); }
[data-testid="stExpander"] summary { border-radius: var(--r-lg); transition: background-color var(--fast) var(--ease); }
[data-testid="stExpander"] summary:hover { background: var(--panel-2); }
[data-testid="stExpander"] summary:focus-visible { outline: none; box-shadow: var(--ring); }
[data-testid="stExpander"] details[open] > div { animation: fadeUp var(--med) var(--ease); }
[data-testid="stToast"] { border-radius: var(--r-md); animation: fadeUp var(--med) var(--ease); }

/* ---------- Hero, chips, states ---------- */
.hero h1 { font-size: 2.1rem; font-weight: 700; margin: 0 0 4px; padding: 0; }
.hero p { color: var(--muted); margin: 0 0 10px; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
.chip { padding: 3px 9px; border-radius: var(--r-sm); background: var(--panel); border: 1px solid var(--line);
        color: #C9CDD3; font-size: .8rem; transition: border-color var(--fast) var(--ease); }
.chip:hover { border-color: var(--line-2); }
.chip.live { color: var(--text); border-color: var(--line-2); }
.skeleton-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1px; border-radius: var(--r-lg); overflow: hidden; margin: 4px 0 16px; }
.skeleton { height: 88px; background: linear-gradient(90deg, #111318 25%, #181C23 50%, #111318 75%);
            background-size: 200% 100%; animation: shimmer 1.2s linear infinite; }
.skeleton.tall { height: 260px; grid-column: 1 / -1; margin-top: 12px; border-radius: var(--r-lg); }
.state { border: 1px dashed var(--line-2); border-radius: var(--r-lg); padding: 22px 20px; text-align: center;
         background: var(--panel); animation: fadeUp var(--med) var(--ease) both; margin: 6px 0 12px; }
.state .icon { font-size: 1.4rem; }
.state h4 { margin: .3rem 0 .2rem; padding: 0; font-size: 1rem; }
.state p { margin: 0; color: var(--muted); font-size: .88rem; }
.state.error { border-style: solid; border-color: rgba(244, 63, 94, .45); background: rgba(244, 63, 94, .06); }
.state.error h4 { color: var(--down); }

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 1ms !important; animation-iteration-count: 1 !important; transition-duration: 1ms !important; }
}
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def pct(v, d=2, unit="%"):
    """Signed number with a true minus sign; tabular figures keep widths stable."""
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "—"
    s = f"{v:+.{d}f}{unit}"
    return s.replace("-", "−")


def sign_cls(v):
    if v is None or (isinstance(v, float) and np.isnan(v)) or v == 0:
        return ""
    return "up" if v > 0 else "down"


def offset_label(o):
    return "T" if o == 0 else f"T{'+' if o > 0 else '−'}{abs(o)}"


@st.cache_data
def load():
    files = {
        "paired": "paired_results.csv",
        "paired_cc": "paired_results_close_to_close.csv",
        "sp": "sp_midterm_results.csv",
        "season": "sp_same_season_all_years.csv",
        "gold_season": "gold_sp_same_season.csv",
        "baseline": "sp_baseline_windows.csv",
        "resampled": "resampled_means.csv",
    }
    missing = [f for f in files.values() if not (DATA / f).exists()]
    if missing:
        return None, missing
    d = {k: pd.read_csv(DATA / f) for k, f in files.items()}
    d["paths"] = pd.read_csv(DATA / "event_paths.csv") if (DATA / "event_paths.csv").exists() else None
    d["daily"] = pd.read_csv(DATA / "daily_prices.csv") if (DATA / "daily_prices.csv").exists() else None
    return d, []


def style(fig, title, y_title="Price change (%)", height=400):
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color="#E6E8EB"), x=0, xanchor="left"),
        height=height, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=44, r=16, t=52, b=40), yaxis_title=y_title,
        font=dict(family="Inter, -apple-system, sans-serif", size=12, color=TEXT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#161A20", bordercolor="#2A2F38", font=dict(family="Inter", size=12, color="#E6E8EB")),
        transition=dict(duration=200, easing="cubic-in-out"),
    )
    fig.update_xaxes(gridcolor=GRID, linecolor="#2A2F38", zeroline=False, tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor=GRID, linecolor="#2A2F38", zeroline=True, zerolinecolor="#3A404B", tickfont=dict(color=MUTED))
    return fig


PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}


def chart(fig, container=st):
    container.plotly_chart(fig, width="stretch", config=PLOT_CONFIG)


def state_card(kind, icon, title, body):
    st.markdown(f'<div class="state {kind}" role="status"><div class="icon">{icon}</div>'
                f"<h4>{html.escape(title)}</h4><p>{body}</p></div>", unsafe_allow_html=True)


def section(title, sub=None):
    st.markdown(f'<div class="section">{title}</div>' + (f'<div class="sub">{sub}</div>' if sub else ""),
                unsafe_allow_html=True)


def strip(cells):
    """cells: list of dicts with k, v, (v_cls), (hint), rows=[html,...]"""
    out = []
    for c in cells:
        rows = "".join(f'<div class="row">{r}</div>' for r in c.get("rows", []))
        tip = html.escape(c.get("hint", "")).replace("&amp;amp;", "&amp;")
        out.append(f'<div class="cell" tabindex="0" role="group" title="{tip}" aria-label="{html.escape(c["aria"])}">'
                   f'<div class="k">{c["k"]}</div>'
                   f'<div class="v {c.get("v_cls", "")}">{c["v"]}</div>{rows}</div>')
    st.markdown(f'<div class="strip">{"".join(out)}</div>', unsafe_allow_html=True)


SW = {"gold": '<span class="dot gold"></span>', "spx": '<span class="dot spx"></span>'}

# ---------------------------------------------------------------------------
# Data: load, or build on first run (loading + error states)
# ---------------------------------------------------------------------------
def run_builder(fn, label):
    skeleton = st.empty()
    skeleton.markdown('<div class="skeleton-grid">' + '<div class="skeleton"></div>' * 4
                      + '<div class="skeleton tall"></div></div>', unsafe_allow_html=True)
    error = None
    with st.status(label, expanded=True) as status:
        bar = st.progress(0.0, text="Starting…")
        try:
            fn(DATA, progress=lambda msg, frac: bar.progress(min(max(frac, 0.0), 1.0), text=msg))
            status.update(label="Data ready", state="complete", expanded=False)
        except Exception as e:
            error = e
            status.update(label="Couldn't prepare the data", state="error", expanded=False)
    skeleton.empty()
    return error


d, missing = load()
if d is None:
    from build_data import build
    err = run_builder(build, "First run: preparing the data (about 30 seconds)")
    if err is not None:
        state_card("error", "⚠️", "We couldn't download the price data",
                   f"{html.escape(str(err))} Check your internet connection and try again.")
        st.button("Try again", type="primary", icon=":material/refresh:")
        with st.expander("Or use the CSV files from the notebook"):
            st.write("Run the notebook through Step 27, then copy its 7 CSV files into the app's `data/` folder "
                     "and refresh this page.")
        st.stop()
    load.clear()
    d, missing = load()
    if d is None:
        state_card("error", "⚠️", "Some data files are still missing", html.escape(", ".join(missing)))
        st.button("Try again", type="primary", icon=":material/refresh:")
        st.stop()
    st.toast("Data ready: result tables built and saved to data/", icon="✅")
elif d["paths"] is None:
    # Older data/ folders lack the day-by-day paths used by the Event window view; add them once.
    from build_data import build_paths
    err = run_builder(build_paths, "Adding day-by-day event paths (one-time, about 20 seconds)")
    if err is None:
        load.clear()
        d, _ = load()
        st.toast("Event window data added", icon="✅")
if d["daily"] is None:
    # Older data/ folders lack the daily prices used by the growth race; add them once.
    from build_data import build_daily
    err = run_builder(build_daily, "Adding daily prices for the growth race (one-time, about 20 seconds)")
    if err is None:
        load.clear()
        d, _ = load()
        st.toast("Daily prices added", icon="✅")

sp, paired, paired_cc = d["sp"], d["paired"], d["paired_cc"]
season, gold_season, baseline, resampled, paths = (d["season"], d["gold_season"], d["baseline"],
                                                   d["resampled"], d["paths"])
daily = d.get("daily")
YEAR_MIN, YEAR_MAX = int(sp["Year"].min()), int(sp["Year"].max())

# Full-sample numbers used in the narrative (independent of filters)
sp_up = int((sp["Price change (%)"] > 0).sum())
sp_mean = sp["Price change (%)"].mean()
type_mean = season.groupby("Type")["Close-to-close (%)"].mean()
mid_cc = sp["Close-to-close (%)"].mean()
base_pos = (baseline["Close-to-close (%)"] > 0).mean() * 100
p_resample = (resampled["Mean (%)"] >= mid_cc).mean()
gold_wins = int((paired["Gold return (%)"] > paired["SP500 return (%)"]).sum())

# ---------------------------------------------------------------------------
# Sidebar: navigation + global filters
# ---------------------------------------------------------------------------
PAGES = {
    "Overview": ":material/space_dashboard: Overview",
    "Event window": ":material/timeline: Event window",
    "Descriptive analytics": ":material/bar_chart: Descriptive analytics",
    "Statistical tests": ":material/functions: Statistical tests",
    "Backtest simulator": ":material/science: Backtest simulator",
    "Growth race": ":material/trending_up: Growth race",
    "Explorer": ":material/tune: Explorer",
}
for k, v in {"page": "Overview", "yr": (YEAR_MIN, YEAR_MAX), "rule": "Close → open", "dir": "All",
             "q": "", "sig": False, "seed": 42, "t": 10, "show_years": False}.items():
    st.session_state.setdefault(k, v)


def reset_filters():
    st.session_state["yr"] = (YEAR_MIN, YEAR_MAX)
    st.session_state["rule"] = "Close → open"
    st.session_state["dir"] = "All"
    st.toast("Filters reset", icon=":material/restart_alt:")


with st.sidebar:
    st.markdown('<div class="brand"><span class="logo">M</span>Midterm Rally</div>', unsafe_allow_html=True)
    page = st.radio("Navigation", list(PAGES), format_func=lambda p: PAGES[p], key="page",
                    label_visibility="collapsed")
    st.markdown('<div class="side-label">Filters</div>', unsafe_allow_html=True)
    yr = st.slider("Election years", YEAR_MIN, YEAR_MAX, step=4, key="yr")
    rule = st.segmented_control("Price rule", ["Close → open", "Close → close"], key="rule",
                                help="Close → open is the notebook's rule. Close → close avoids unreliable "
                                     "historical opening prices.") or "Close → open"
    st.button("Reset filters", on_click=reset_filters, icon=":material/restart_alt:", width="stretch", key="reset_side")
    st.markdown('<div class="side-foot">Yahoo Finance via yfinance · data through Nov 19, 2026<br>'
                'Descriptive history, not investment advice.</div>', unsafe_allow_html=True)

# Filtered views of the data used by the KPI strip and charts
SP_COL = "Price change (%)" if rule == "Close → open" else "Close-to-close (%)"
pair = paired[["Year", "Gold return (%)", "SP500 return (%)"]].merge(paired_cc, on="Year")
pair["Gold"] = pair["Gold return (%)"] if rule == "Close → open" else pair["Gold close-to-close (%)"]
pair["S&P"] = pair["SP500 return (%)"] if rule == "Close → open" else pair["SP500 close-to-close (%)"]
sp_f = sp[sp["Year"].between(*yr)]
pair_f = pair[pair["Year"].between(*yr)]

# ---------------------------------------------------------------------------
# Top bar + KPI strip (shared by every view)
# ---------------------------------------------------------------------------
st.markdown(
    f'<div class="topbar"><div class="crumbs">Midterm Rally &nbsp;/&nbsp; <b>{page}</b></div>'
    f'<div class="meta"><span class="pill">{yr[0]}–{yr[1]}</span><span class="pill">{rule}</span>'
    f'<span class="pill">{SW["spx"]}S&amp;P 500</span><span class="pill">{SW["gold"]}Gold</span></div></div>',
    unsafe_allow_html=True)

if sp_f.empty:
    strip([{"k": "No midterms in range", "v": "—", "aria": "No data", "rows": ["Widen the year range"]}] * 4)
else:
    s_vals = sp_f[SP_COL]
    s_avg, s_win = s_vals.mean(), (s_vals > 0).mean() * 100
    best = sp_f.loc[s_vals.idxmax()]
    worst = sp_f.loc[s_vals.idxmin()]
    has_gold = not pair_f.empty
    g_avg = pair_f["Gold"].mean() if has_gold else np.nan
    g_win = (pair_f["Gold"] > 0).mean() * 100 if has_gold else np.nan
    spread = (pair_f["Gold"] - pair_f["S&P"]) if has_gold else pd.Series(dtype=float)
    ahead = int((spread > 0).sum())
    strip([
        {"k": "Avg return T−10 → T+10", "hint": f"Rule: {rule.lower()}", "v": pct(s_avg), "v_cls": sign_cls(s_avg),
         "aria": f"Average S&P 500 return {pct(s_avg)}; gold {pct(g_avg)}",
         "rows": [f'{SW["spx"]}S&amp;P 500 · {len(sp_f)} midterms',
                  f'{SW["gold"]}Gold <b class="{sign_cls(g_avg)}">{pct(g_avg)}</b> · {len(pair_f)} midterms'
                  if has_gold else f'{SW["gold"]}Gold · no data before 2002']},
        {"k": "Win rate", "hint": "share with gains", "v": f"{s_win:.0f}%",
         "aria": f"S&P 500 win rate {s_win:.0f} percent",
         "rows": [f'{SW["spx"]}S&amp;P 500 · {int((s_vals > 0).sum())} of {len(sp_f)}',
                  f'{SW["gold"]}Gold <b>{g_win:.0f}%</b> · {int((pair_f["Gold"] > 0).sum())} of {len(pair_f)}'
                  if has_gold else f'{SW["gold"]}Gold · no data before 2002']},
        {"k": "Best / worst midterm", "hint": "S&P 500",
         "v": f'{int(best["Year"])}<small class="{sign_cls(best[SP_COL])}">{pct(best[SP_COL])}</small>', "v_cls": "",
         "aria": f'Best year {int(best["Year"])} {pct(best[SP_COL])}, worst year {int(worst["Year"])} {pct(worst[SP_COL])}',
         "rows": [f'Worst <b>{int(worst["Year"])}</b> <span class="{sign_cls(worst[SP_COL])}">{pct(worst[SP_COL])}</span>']},
        {"k": "Gold − S&amp;P spread", "hint": "avg, shared years",
         "v": pct(spread.mean(), unit=" pts") if has_gold else "—", "v_cls": sign_cls(spread.mean()) if has_gold else "",
         "aria": f"Average gold minus S&P spread {pct(spread.mean(), unit=' points') if has_gold else 'not available'}",
         "rows": ([f'Median <b>{pct(spread.median(), unit=" pts")}</b>',
                   f'Gold ahead in <b>{ahead} of {len(spread)}</b>']
                  if has_gold else ["Gold data starts in 2001"])},
    ])

# ---------------------------------------------------------------------------
# Views
# ---------------------------------------------------------------------------
def view_overview():
    team = ["Phone Aung", "Jordan Cheng", "Peri Canoglu", "Juipin (Chris) Chen", "Tzu-Chi (Eren) Huang"]
    st.markdown('<div class="hero"><h1>Is the Midterm Rally Real?</h1>'
                "<p>Gold vs. the S&amp;P 500 around U.S. midterm elections, 1950–2026 · "
                "Data and Programming for Analytics, UCI MSBA</p>"
                '<div class="chips">' + "".join(f'<span class="chip">{n}</span>' for n in team) + "</div></div>",
                unsafe_allow_html=True)
    section("The data and the question")
    st.write(
        "We downloaded daily prices for the S&P 500 index (from 1950) and gold futures (from 2001) from Yahoo Finance. "
        "For each U.S. midterm election we measured how much each asset's price changed from the close 10 trading days "
        "before the vote (T−10) to the open 10 trading days after it (T+10), roughly a four-week window. That gives 20 "
        "midterms for stocks (1950–2026) and 7 where we can compare gold with stocks on identical dates (2002–2026)."
    )
    section("Why it matters")
    st.write(
        "Every two years, financial media suggest that stocks rally around midterm elections and that gold protects "
        "investors from election uncertainty. If true, investors might time trades around the vote. If false, those "
        "headlines are noise, and it is better to know that before acting on them."
    )
    section("Our approach and findings")
    st.write(
        f"Taken alone, midterms look good for stocks: the S&P 500 rose in {sp_up} of {len(sp)} windows, averaging "
        f"{pct(sp_mean)}. But when we applied the same rule to the same November weeks in every year since 1950, "
        f"midterm years ({pct(type_mean.get('Midterm', np.nan))}) looked just like presidential years "
        f"({pct(type_mean.get('Presidential', np.nan))}) and years with no federal election "
        f"({pct(type_mean.get('Odd year', np.nan))}). Stocks rise in about {base_pos:.0f}% of all four-week windows, "
        f"so a run of up-years around midterms is what we'd expect anyway. Gold beat stocks in only {gold_wins} of "
        f"{len(paired)} midterms, a coin flip, and fell further than stocks around the 2026 election. Our conclusion: "
        "there is no midterm rally in the weeks around the vote, and gold is not a reliable midterm hedge."
    )
    with st.expander("How we measured this"):
        st.write(
            "Buy at the close 10 trading days before the election, sell at the open 10 trading days after; election "
            "day itself is excluded. Because older opening prices are sometimes filled-in values, every result was "
            "also rerun close-to-close (switch the price rule in the sidebar), and the conclusions did not change."
        )
    st.info("Descriptive historical analysis only. Not investment advice or a forecast.")


EVENT_HTML = (Path(__file__).parent / "event_window.html").read_text(encoding="utf-8")
BACKTEST_HTML = (Path(__file__).parent / "backtest.html").read_text(encoding="utf-8")
GROWTH_HTML = (Path(__file__).parent / "growth.html").read_text(encoding="utf-8")


def embed(template, payload, height):
    """Render one of our own HTML templates with our own data (never user-supplied HTML)."""
    data = json.dumps(payload).replace("</", "<\\/")   # can never close the <script> tag early
    doc = template.replace("/*__DATA__*/null", data)
    if hasattr(st, "iframe"):          # Streamlit 1.5x+ replacement for components.html
        st.iframe(doc, height=height)
    else:
        components.html(doc, height=height, scrolling=False)


@st.cache_data
def load_context():
    f = Path(__file__).parent / "cycle_context.csv"
    if not f.exists():
        return {}
    c = pd.read_csv(f, dtype=str).fillna("")
    yn = {"yes": True, "no": False}
    return {str(int(r["Year"])): {"flip": yn.get(r["House flipped"].strip().lower()),
                                  "rec": yn.get(r["Recession"].strip().lower())} for _, r in c.iterrows()}


def event_payload(p, years):
    paths_js, dates_js = {}, {}
    for year in years:
        entry = {}
        for asset, key in (("S&P 500", "spx"), ("Gold", "gold")):
            g = p[(p["Year"] == year) & (p["Asset"] == asset)]
            entry[key] = {int(o): round(float(v), 4) for o, v in zip(g["Offset"], g["Change (%)"])} if len(g) else None
        paths_js[str(year)] = entry
        # Calendar dates by offset (S&P trading dates, gold's where the S&P has none) for interest accrual
        dd = p[p["Year"] == year].sort_values("Asset", ascending=False).drop_duplicates("Offset")
        dates_js[str(year)] = {int(o): str(d)[:10] for o, d in zip(dd["Offset"], dd["Date"])}
    ctx = load_context()
    return {"years": [int(y) for y in years], "paths": paths_js, "dates": dates_js,
            "ctx": {str(y): ctx.get(str(y), {"flip": None, "rec": None}) for y in years}, "startDay": 10}


@st.fragment
def view_event_window():
    """Interactive T−10 → T+10 explorer. The chart runs in the browser, so scrubbing, play,
    hover and legend isolation are instant and never rerun the app."""
    if paths is None:
        state_card("empty", "🕒", "Day-by-day paths aren't available yet",
                   "They're added automatically when the app can reach Yahoo Finance. Refresh to try again.")
        return
    p = paths[paths["Year"].between(*yr)]
    years = sorted(p["Year"].unique())
    if not years:
        state_card("empty", "🔍", "No midterms in this range", "Widen the year range in the sidebar.")
        return

    section("Event window, T−10 → T+10",
            "Press <b>Play rally</b> to step day by day through Election Day, drag the scrubber, or hover the chart "
            "for a side-by-side breakdown. Click a year to toggle it; hover a year to isolate its curves.")
    embed(EVENT_HTML, event_payload(p, years), 740)
    st.caption("Paths use daily closing prices relative to the T−10 close, so the T+10 point equals the close → close "
               "result. Election Day (T) appears only in years the market was open that day. Cycle filters: "
               "'Incumbent party lost House' marks midterms where the House majority changed party (the president's "
               "party lost it each time); 'Recession' marks an NBER-dated recession in the election month. "
               "Labels live in cycle_context.csv; 2026's House result is left blank for you to fill in.")

    with st.expander("Data table: every midterm on one day"):
        t = st.select_slider("Day", options=OFFSETS, key="t", format_func=offset_label)
        at_t = p[p["Offset"] == t].pivot_table(index="Year", columns="Asset", values="Change (%)").reset_index()
        if "Gold" in at_t and "S&P 500" in at_t:
            at_t["Spread (pts)"] = at_t["Gold"] - at_t["S&P 500"]
        at_t = at_t.rename(columns={"S&P 500": f"S&P 500 at {offset_label(t)} (%)", "Gold": f"Gold at {offset_label(t)} (%)"})
        cfg = {c: st.column_config.NumberColumn(c, format="%+.2f") for c in at_t.columns if c != "Year"}
        cfg["Year"] = st.column_config.NumberColumn("Year", format="%d")
        st.dataframe(at_t.sort_values("Year", ascending=False), hide_index=True, width="stretch", column_config=cfg)


def view_backtest():
    if paths is None:
        state_card("empty", "🕒", "Day-by-day paths aren't available yet",
                   "They're added automatically when the app can reach Yahoo Finance. Refresh to try again.")
        return
    p = paths[paths["Year"].between(*yr)]
    years = sorted(p["Year"].unique())
    if not years:
        state_card("empty", "🔍", "No midterms in this range", "Widen the year range in the sidebar.")
        return
    section("Backtest & thesis simulator",
            "Pick a starting amount, an entry day before the vote and an exit day after it, and a gold / S&amp;P split. "
            "Every number and the verdict update instantly for every midterm in the sidebar's year range.")
    embed(BACKTEST_HTML, event_payload(p, years), 720)
    with st.expander("How the simulator and the verdict work"):
        st.markdown(
            "- **Trade:** buy at the close on the entry day, sell at the close on the exit day, split between gold and "
            "the S&P 500 at the chosen weights and held without rebalancing. Price changes only: no dividends, fees, "
            "taxes or futures roll costs.\n"
            "- **Sample:** the S&P 500 covers 1950–2026; any gold allocation limits the test to 2002–2026.\n"
            "- **Max drawdown:** the largest fall from a running peak (starting at the entry value) inside the window, per cycle.\n"

            "- **Verdict** (two-sided one-sample t-test of the cycle returns against zero):\n"
            "    - *Statistically consistent gains / losses:* p < 0.05 and the same sign in at least 70% of cycles.\n"
            "    - *Mixed / high variance:* |t| ≥ 1 but p ≥ 0.05, or p < 0.05 with a win rate between 30% and 70%.\n"
            "    - *No edge:* |t| < 1, so the average is within one standard error of zero.\n"
            "    - *Not enough cycles:* fewer than 5.\n"
            "- **Caution:** with 100 possible entry/exit pairs, about 5 would pass p < 0.05 by chance alone, and the "
            "test is against zero rather than against ordinary non-election windows (see Statistical tests)."
        )


@st.cache_data
def growth_payload(daily_df, years):
    """Daily closes as compact arrays (day numbers since 1970, S&P, gold) covering the chosen midterms,
    with room for up to 36 months before and 12 months after each Election Day."""
    from build_data import election_tuesday
    elections = {int(y): election_tuesday(int(y)) for y in years}
    lo = min(elections.values()) - pd.DateOffset(months=37)
    hi = max(elections.values()) + pd.DateOffset(months=13)
    df = daily_df.assign(Date=pd.to_datetime(daily_df["Date"]))
    df = df[(df["Date"] >= lo) & (df["Date"] <= hi)]
    t = ((df["Date"] - pd.Timestamp("1970-01-01")).dt.days).astype(int).tolist()
    g = [None if pd.isna(x) else round(float(x), 2) for x in df["Gold"]]
    default = 2022 if 2022 in elections else max(elections)
    return {"t": t, "p": [round(float(x), 2) for x in df["SP500"]], "g": g, "years": sorted(elections),
            "elections": {str(y): e.strftime("%Y-%m-%d") for y, e in elections.items()}, "defaultYear": default}


def view_growth():
    years = sorted(int(y) for y in sp.loc[sp["Year"].between(*yr), "Year"])
    if not years:
        state_card("empty", "🔍", "No midterms in this range", "Widen the year range in the sidebar.")
        return
    section("Buy-and-hold growth race",
            "Choose a midterm, how many months before Election Day you buy, and when you sell. Press <b>Play growth</b> "
            "to watch the same starting amount grow day by day in the S&amp;P 500, gold, a high-yield savings account "
            "and a regular savings account.")
    if daily is None:
        state_card("empty", "🕒", "Daily prices aren't available yet",
                   "They're added automatically when the app can reach Yahoo Finance. Refresh to try again.")
        return
    embed(GROWTH_HTML, growth_payload(daily, tuple(int(y) for y in years)), 800)
    with st.expander("How the growth race works"):
        st.markdown(
            "- **Buy:** at the close on the last trading day on or before the date that many calendar months before "
            "Election Day (1 to 36 months).\n"
            "- **Sell:** at the close on Election Day (or the last trading day before it if markets were closed), or "
            "1, 3, 6 or 12 calendar months later. Prices end Nov 19, 2026, so later sales in 2026 stop there.\n"
            "- **S&P 500 and gold:** price changes only, with no dividends, fees, taxes or futures roll costs. Gold "
            "futures prices start in January 2001, so earlier buy dates show the S&P and savings lines only.\n"
            "- **Savings accounts:** a fixed annual yield (APY), 4.00% and 0.03% by default, compounded daily over "
            "calendar days. These are today's typical rates applied to every era, not the rates banks actually paid "
            "at the time; edit them to test other rates.\n"
            "- **One cycle at a time:** a single midterm is an anecdote, not evidence. See Statistical tests for what "
            "holds across all of them."
        )


def view_descriptive():
    with st.container(border=True):
        c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
        direction = c1.segmented_control("S&P windows", ["All", "Rose", "Fell"], key="dir") or "All"
        c2.button("Reset", on_click=reset_filters, icon=":material/restart_alt:", width="stretch", key="reset_desc")

    sp_d = sp_f
    if direction == "Rose":
        sp_d = sp_d[sp_d[SP_COL] > 0]
    elif direction == "Fell":
        sp_d = sp_d[sp_d[SP_COL] <= 0]
    st.markdown(f'<span class="chip live" role="status" aria-live="polite">Showing {len(sp_d)} of {len(sp)} midterms · '
                f'{yr[0]}–{yr[1]} · {rule.lower()}</span>', unsafe_allow_html=True)

    if sp_d.empty:
        state_card("empty", "🔍", "No midterms match these filters",
                   "Widen the year range or switch the S&P filter back to All.")
        st.button("Reset filters", on_click=reset_filters, type="primary", key="reset_empty")
    else:
        f_up, f_mean = int((sp_d[SP_COL] > 0).sum()), sp_d[SP_COL].mean()
        fig = go.Figure(go.Bar(x=sp_d["Year"].astype(str), y=sp_d[SP_COL],
                               marker_color=[SPX if v > 0 else SLATE for v in sp_d[SP_COL]], marker_line_width=0,
                               hovertemplate="%{x}: %{y:+.2f}%<extra></extra>"))
        fig.add_hline(y=f_mean, line_dash="dash", line_color=MUTED, annotation_text=f"Mean {pct(f_mean)}",
                      annotation_font_color=MUTED, annotation_position="top left")
        chart(style(fig, f"S&P 500 change in each midterm window ({rule.lower()})"))
        st.caption(f"Each bar is one midterm. In this selection the S&P 500 rose in {f_up} of {len(sp_d)} windows "
                   f"(cyan), averaging {pct(f_mean)}. On its own this looks bullish, but it does not tell us whether "
                   "midterms differ from other periods, which the next charts test.")

    season_f = season[season["Year"].between(*yr)]
    if season_f.empty:
        state_card("empty", "📭", "No years in this range", "Widen the year range to compare year types.")
    else:
        summ = season_f.groupby("Type")["Close-to-close (%)"].agg(["mean", lambda s: (s > 0).mean() * 100])
        summ = summ.reindex([t for t in TYPE_ORDER if t in summ.index])
        summ.columns = ["Mean (%)", "Positive (%)"]
        counts = season_f["Type"].value_counts()
        labels = [f"{t} ({counts[t]})" for t in summ.index]
        colors = [SPX if t == "Midterm" else SLATE for t in summ.index]
        a, b = st.columns(2)
        g1 = go.Figure(go.Bar(x=labels, y=summ["Mean (%)"], marker_color=colors, marker_line_width=0,
                              text=[pct(v) for v in summ["Mean (%)"]], textposition="outside"))
        chart(style(g1, "Mean change, same November window every year", height=360), a)
        g2 = go.Figure(go.Bar(x=labels, y=summ["Positive (%)"], marker_color=colors, marker_line_width=0,
                              text=[f"{v:.0f}%" for v in summ["Positive (%)"]], textposition="outside"))
        chart(style(g2, "Share of windows that rose", "Share positive (%)", height=360), b)
        st.caption("Same rule, same November dates, every year in range (close → close). Midterm years look almost "
                   "exactly like presidential years and odd years with no federal election.")

    if pair_f.empty:
        state_card("empty", "🪙", "No gold data in this range",
                   "Gold futures start in 2001, so the comparison covers 2002–2026. Widen the range to include them.")
    else:
        pw = int((pair_f["Gold"] > pair_f["S&P"]).sum())
        fg = go.Figure()
        fg.add_bar(x=pair_f["Year"].astype(str), y=pair_f["Gold"], name="Gold futures", marker_color=GOLD,
                   marker_line_width=0, hovertemplate="Gold %{x}: %{y:+.2f}%<extra></extra>")
        fg.add_bar(x=pair_f["Year"].astype(str), y=pair_f["S&P"], name="S&P 500", marker_color=SPX,
                   marker_line_width=0, hovertemplate="S&P 500 %{x}: %{y:+.2f}%<extra></extra>")
        fg.update_layout(barmode="group", bargap=.3, bargroupgap=.08)
        chart(style(fg, f"Gold vs. S&P 500 in {len(pair_f)} shared midterms ({rule.lower()})"))
        st.caption(f"Gold beat the S&P 500 in {pw} of {len(pair_f)} midterms in this selection, with no consistent "
                   "direction. In 2026 both fell and gold fell further, the opposite of what a safe haven would do.")

    with st.expander("Resampling distribution (all years, close → close)", expanded=True):
        fr = go.Figure(go.Histogram(x=resampled["Mean (%)"], nbinsx=60, marker_color=SLATE, marker_line_width=0))
        fr.add_vline(x=mid_cc, line_color=SPX, line_width=2.5, annotation_text=f"Midterm mean {pct(mid_cc)}",
                     annotation_font_color=SPX)
        chart(style(fr, "Averages of 20 random non-midterm windows (10,000 draws)", "Number of draws"))
        st.caption(f"{p_resample:.0%} of random draws match or beat the midterm average, so the midterm result sits "
                   "in the middle of what chance alone produces.")


TESTS = pd.DataFrame([
    ["Paired t-test", "Gold vs. S&P 500, close → open", "7 pairs", 0.872],
    ["Wilcoxon signed-rank", "Gold vs. S&P 500, close → open", "7 pairs", 1.000],
    ["Paired t-test", "Gold vs. S&P 500, close → close", "7 pairs", 0.858],
    ["Wilcoxon signed-rank", "Gold vs. S&P 500, close → close", "7 pairs", 0.812],
    ["Welch t-test", "S&P midterm vs. other years, same season", "20 vs 57", 0.982],
    ["Mann-Whitney U", "S&P midterm vs. other years, same season", "20 vs 57", 0.812],
    ["Resampling (10,000 draws)", "Midterm mean vs. 20 random windows", "18,527 windows", 0.323],
    ["Binomial (one-sided)", "13 of 20 positive vs. 61.1% base rate", "20", 0.456],
    ["Mann-Whitney U", "Gold − S&P gap, midterm vs. other years", "7 vs 19", 0.692],
], columns=["Test", "Comparison", "n", "p-value"])


def clear_search():
    st.session_state["q"] = ""
    st.session_state["sig"] = False


def view_tests():
    st.write("This project tests hypotheses rather than training predictive models, so this view replaces a "
             "model-performance comparison with the full set of statistical tests, all from the full sample in "
             "the notebook (not affected by the sidebar filters).")
    with st.container(border=True):
        s1, s2, s3 = st.columns([3, 2, 1], vertical_alignment="bottom")
        q = s1.text_input("Search tests", key="q", placeholder="e.g. gold, Wilcoxon, same season",
                          icon=":material/search:")
        sig_only = s2.toggle("Only p < 0.05", key="sig")
        s3.button("Clear", on_click=clear_search, icon=":material/close:", width="stretch")

    tests = TESTS
    if q:
        mask = (TESTS["Test"].str.contains(q, case=False, regex=False)
                | TESTS["Comparison"].str.contains(q, case=False, regex=False))
        tests = tests[mask]
    if sig_only:
        tests = tests[tests["p-value"] < 0.05]
    st.markdown(f'<span class="chip live" role="status" aria-live="polite">{len(tests)} of {len(TESTS)} tests</span>',
                unsafe_allow_html=True)

    if tests.empty:
        if sig_only:
            state_card("empty", "🧪", "No test reaches p < 0.05",
                       "That's the finding: neither a midterm rally nor a gold advantage shows up in the data.")
        else:
            state_card("empty", "🔍", f"No tests match “{html.escape(q)}”",
                       "Try another word, such as gold, midterm or Wilcoxon.")
        st.button("Clear search", on_click=clear_search, type="primary", key="clear_empty")
    else:
        st.dataframe(tests, hide_index=True, width="stretch",
                     column_config={"p-value": st.column_config.ProgressColumn("p-value", format="%.3f",
                                                                                min_value=0.0, max_value=1.0)})
        ft = go.Figure(go.Bar(y=tests["Test"] + " · " + tests["Comparison"], x=tests["p-value"], orientation="h",
                              marker_color=SLATE, marker_line_width=0,
                              hovertemplate="%{y}<br>p = %{x:.3f}<extra></extra>"))
        ft.add_vline(x=0.05, line_color=DOWN, line_dash="dash", annotation_text="0.05", annotation_font_color=DOWN)
        ft.update_layout(yaxis=dict(autorange="reversed"))
        chart(style(ft, "p-values vs. the 0.05 threshold", "", height=max(260, 46 * len(tests) + 120))
              .update_xaxes(range=[0, 1.05], title="p-value"))
        st.caption("No test comes close to the 0.05 threshold. With only 7 or 20 events, a high p-value means "
                   "no evidence of an effect, not proof that the effect is exactly zero.")

    with st.expander("Robustness: close → open vs. close → close", expanded=True):
        rob = paired[["Year", "Gold return (%)", "SP500 return (%)"]].merge(paired_cc, on="Year")
        cfg = {c: st.column_config.NumberColumn(c, format="%+.2f") for c in rob.columns if c != "Year"}
        cfg["Year"] = st.column_config.NumberColumn("Year", format="%d")
        st.dataframe(rob, hide_index=True, width="stretch", column_config=cfg)


def on_year_change():
    st.session_state["_ftoast"] = (f"Showing the {st.session_state['year']} midterm", "🗳️")


def new_seed():
    st.session_state["seed"] = int(st.session_state["seed"]) + 1
    st.session_state["_ftoast"] = (f"Resampled with seed {st.session_state['seed']}", "🎲")


def reset_seed():
    st.session_state["seed"] = 42
    st.session_state["_ftoast"] = ("Seed reset to 42 (the notebook's seed)", ":material/restart_alt:")


@st.fragment
def view_explorer():
    queued = st.session_state.pop("_ftoast", None)
    if queued:
        st.toast(queued[0], icon=queued[1])
    st.write("Explore the saved results. Nothing here re-downloads data or refits anything; it filters and "
             "resamples the tables the notebook saved.")

    section("1. Look up a midterm")
    year = st.selectbox("Midterm year", sp["Year"].tolist(), index=len(sp) - 1, key="year", on_change=on_year_change)
    row = sp.loc[sp["Year"] == year].iloc[0]
    g = pair.loc[pair["Year"] == year]
    gold_co = g["Gold return (%)"].iloc[0] if len(g) else np.nan
    gold_cc = g["Gold close-to-close (%)"].iloc[0] if len(g) else np.nan
    strip([
        {"k": f'{SW["spx"]} S&amp;P 500, close → open', "v": pct(row["Price change (%)"]),
         "v_cls": sign_cls(row["Price change (%)"]), "aria": f"S&P 500 close to open {pct(row['Price change (%)'])}",
         "rows": [f'<b>{row["Buy date"]}</b> → <b>{row["Sell date"]}</b>']},
        {"k": f'{SW["spx"]} S&amp;P 500, close → close', "v": pct(row["Close-to-close (%)"]),
         "v_cls": sign_cls(row["Close-to-close (%)"]), "aria": f"S&P 500 close to close {pct(row['Close-to-close (%)'])}",
         "rows": ["Avoids the opening price"]},
        {"k": f'{SW["gold"]} Gold, close → open', "v": pct(gold_co), "v_cls": sign_cls(gold_co),
         "aria": f"Gold close to open {pct(gold_co)}",
         "rows": ["Gold series starts in 2001" if np.isnan(gold_co) else "Same dates as the S&amp;P 500"]},
        {"k": "Gold − S&amp;P spread", "v": pct(gold_co - row["Price change (%)"], unit=" pts") if len(g) else "—",
         "v_cls": sign_cls(gold_co - row["Price change (%)"]) if len(g) else "",
         "aria": "Gold minus S&P spread",
         "rows": [f'Close → close <b>{pct(gold_cc - row["Close-to-close (%)"], unit=" pts")}</b>' if len(g)
                  else "No gold data"]},
    ])
    if bool(row["Open equals previous close"]):
        st.caption("⚠️ The recorded exit-day open equals the previous close, so treat the open-based figure with caution.")

    section("2. Run your own resampling test")
    with st.container(border=True):
        c1, c2, c3 = st.columns(3)
        price_rule = c1.radio("Price rule", ["Close-to-close (%)", "Close-to-open (%)"])
        n_windows = c2.slider("Windows per draw", 5, 50, 20)
        n_draws = c3.select_slider("Number of draws", [1_000, 5_000, 10_000, 20_000], value=10_000,
                                   format_func=lambda v: f"{v:,}")
        s1, s2, s3 = st.columns([2, 1, 1], vertical_alignment="bottom")
        s1.number_input("Random seed", step=1, key="seed")
        s2.button("New seed", on_click=new_seed, icon=":material/casino:", width="stretch")
        s3.button("Reset", on_click=reset_seed, icon=":material/restart_alt:", width="stretch", key="seed_reset")

    mid_col = "Close-to-close (%)" if price_rule.startswith("Close-to-close") else "Price change (%)"
    observed = sp[mid_col].mean()
    rng = np.random.default_rng(int(st.session_state["seed"]))
    means = rng.choice(baseline[price_rule].to_numpy(), size=(n_draws, n_windows), replace=True).mean(axis=1)
    p = (means >= observed).mean()
    prev = st.session_state.get("last_p")
    change = None if prev is None or abs(p - prev) < 1e-12 else p - prev
    st.session_state["last_p"] = p
    strip([
        {"k": "p-value", "hint": "share of draws ≥ midterm mean", "v": f"{p:.3f}", "aria": f"p-value {p:.3f}",
         "rows": [f'<span class="{sign_cls(change)}">{pct(change, d=3, unit="")}</span> vs. last run'
                  if change is not None else "Change a setting to compare"]},
        {"k": f'{SW["spx"]} Midterm mean', "v": pct(observed), "v_cls": sign_cls(observed),
         "aria": f"Midterm mean {pct(observed)}", "rows": [price_rule.replace(" (%)", "").lower()]},
        {"k": "Random mean, median", "v": pct(float(np.median(means))), "aria": "Median of random means",
         "rows": [f"{n_draws:,} draws × {n_windows} windows"]},
        {"k": "Middle 90% of draws", "v": f'{pct(float(np.quantile(means, .05)), 1)} … {pct(float(np.quantile(means, .95)), 1)}',
         "aria": "Middle 90 percent range of random means", "rows": ["Where chance alone lands"]},
    ])
    fi = go.Figure(go.Histogram(x=means, nbinsx=60, marker_color=SLATE, marker_line_width=0))
    fi.add_vline(x=observed, line_color=SPX, line_width=2.5, annotation_text=f"Midterm mean {pct(observed)}",
                 annotation_font_color=SPX)
    chart(style(fi, f"{n_draws:,} draws of {n_windows} random windows", "Number of draws"))
    st.caption("Change the settings to see that the conclusion does not depend on one choice: the midterm average "
               "stays inside the range that random windows produce.")


VIEWS = {"Overview": view_overview, "Event window": view_event_window, "Descriptive analytics": view_descriptive,
         "Statistical tests": view_tests, "Backtest simulator": view_backtest, "Growth race": view_growth,
         "Explorer": view_explorer}
slug = page.lower().replace(" ", "-")
with st.container(key=f"view-{slug}"):
    VIEWS[page]()
