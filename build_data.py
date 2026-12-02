"""Rebuild the 7 result CSVs the app reads, using the same steps as
Gold_SP500_Extended_Analysis_v2.ipynb (Steps 2-27).

Run once:  python build_data.py
The app also calls build() automatically when data/ is empty.
Downloads use the notebook's fixed end date, so results should match the notebook.
If Yahoo has revised its history since your notebook run, small differences are possible.
"""
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

END_DATE = "2026-11-20"   # same as the notebook; data runs through Nov 19, 2026
WINDOW = 10
SEED = 42
N_DRAWS = 10_000

FILES = [
    "paired_results.csv", "paired_results_close_to_close.csv", "sp_midterm_results.csv",
    "sp_same_season_all_years.csv", "gold_sp_same_season.csv", "sp_baseline_windows.csv",
    "resampled_means.csv",
]


def _yahoo(ticker, start):
    import yfinance as yf
    df = yf.download(ticker, start=start, end=END_DATE, interval="1d", auto_adjust=True, progress=False)
    if df.empty:
        raise RuntimeError(f"No data came back for {ticker}.")
    out = pd.DataFrame(index=df.index)
    for col in ("Open", "Close"):
        s = df[col]
        out[col] = s.iloc[:, 0] if isinstance(s, pd.DataFrame) else s
    return out.sort_index()


def election_tuesday(year):
    nov1 = date(year, 11, 1)
    first_monday = nov1 + timedelta(days=(0 - nov1.weekday()) % 7)
    return pd.Timestamp(first_monday + timedelta(days=1))


def year_type(year):
    return "Midterm" if year % 4 == 2 else ("Presidential" if year % 4 == 0 else "Odd year")


def window_change(df, anchor, buy_col, sell_col, window=WINDOW):
    before = df[df.index < anchor].tail(window)
    after = df[df.index > anchor].head(window)
    if len(before) < window or len(after) < window:
        return None
    buy, sell = before[buy_col].iloc[0], after[sell_col].iloc[-1]
    return (sell - buy) / buy * 100


PATHS_FILE = "event_paths.csv"
DAILY_FILE = "daily_prices.csv"


def compute_daily(sp_long, gold):
    """Daily closing prices for the buy-and-hold growth race: S&P 500 from 1950, gold futures from 2001.
    One row per S&P trading date; gold is left blank before its first date and carried forward
    over the few dates when the S&P traded but gold didn't."""
    df = pd.DataFrame({"SP500": sp_long["Close"]})
    g = gold["Close"].reindex(df.index.union(gold.index)).ffill().reindex(df.index)
    df["Gold"] = g.where(df.index >= gold.index[0])
    df.index.name = "Date"
    out = df.round(2).reset_index()
    out["Date"] = out["Date"].dt.date
    return out


def compute_paths(sp_long, prices, window=WINDOW):
    """Daily path for each midterm, T-10 .. T+10 trading days, as % change from the T-10 close.
    S&P 500: 1950-2026 on S&P trading dates. Gold: 2002-2026 on dates shared with the S&P (as in the notebook).
    Offset 0 (election day) appears only in years when the market was open that day."""
    rows = []
    series = [("S&P 500", sp_long["Close"], range(1950, 2027, 4)),
              ("Gold", prices["Gold_Close"], range(2002, 2027, 4))]
    for asset, close, years in series:
        for year in years:
            ed = election_tuesday(year)
            before = close[close.index < ed].tail(window)
            after = close[close.index > ed].head(window)
            if len(before) < window or len(after) < window:
                continue
            base = before.iloc[0]
            pts = [(o, dt, v) for o, (dt, v) in zip(range(-window, 0), before.items())]
            if ed in close.index:
                pts.append((0, ed, close.loc[ed]))
            pts += [(o, dt, v) for o, (dt, v) in zip(range(1, window + 1), after.items())]
            for o, dt, v in pts:
                rows.append({"Asset": asset, "Year": year, "Offset": o, "Date": dt.date(),
                             "Close": v, "Change (%)": (v - base) / base * 100})
    return pd.DataFrame(rows)


def build_paths(data_dir="data", download=None, progress=None):
    """Build only event_paths.csv (for data/ folders made before this file existed)."""
    download = download or _yahoo
    step = progress or (lambda msg, frac: None)
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    step("Downloading gold futures (GC=F), 2001–2026", 0.1)
    gold = download("GC=F", "2001-01-01")
    step("Downloading the S&P 500 (^GSPC), 1950–2026", 0.4)
    sp_long = download("^GSPC", "1950-01-01")
    sp500 = sp_long[sp_long.index >= "2001-01-01"]
    prices = pd.concat([gold["Close"], sp500["Close"]], axis=1, join="inner")
    prices.columns = ["Gold_Close", "SP500_Close"]
    step("Tracing each midterm day by day, T-10 to T+10", 0.8)
    compute_paths(sp_long, prices.sort_index()).to_csv(data_dir / PATHS_FILE, index=False)
    step("Done", 1.0)
    return data_dir / PATHS_FILE


def build_daily(data_dir="data", download=None, progress=None):
    """Build only daily_prices.csv (for data/ folders made before this file existed)."""
    download = download or _yahoo
    step = progress or (lambda msg, frac: None)
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    step("Downloading gold futures (GC=F), 2001–2026", 0.1)
    gold = download("GC=F", "2001-01-01")
    step("Downloading the S&P 500 (^GSPC), 1950–2026", 0.45)
    sp_long = download("^GSPC", "1950-01-01")
    step("Saving daily prices for the growth race", 0.85)
    compute_daily(sp_long, gold).to_csv(data_dir / DAILY_FILE, index=False)
    step("Done", 1.0)
    return data_dir / DAILY_FILE


def build(data_dir="data", download=None, progress=None):
    """progress(message, fraction) is called at each stage, for a loading UI."""
    download = download or _yahoo
    step = progress or (lambda msg, frac: None)
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)

    step("Downloading gold futures (GC=F), 2001–2026", 0.05)
    gold = download("GC=F", "2001-01-01")
    step("Downloading the S&P 500 (^GSPC), 1950–2026", 0.25)
    sp_long = download("^GSPC", "1950-01-01")
    sp500 = sp_long[sp_long.index >= "2001-01-01"]

    step("Aligning gold and S&P 500 on shared trading dates", 0.45)
    # Step 5: shared dates for the paired comparison
    prices = pd.concat([gold["Close"], gold["Open"], sp500["Close"], sp500["Open"]], axis=1, join="inner")
    prices.columns = ["Gold_Close", "Gold_Open", "SP500_Close", "SP500_Open"]
    prices = prices.sort_index()

    elections = {y: election_tuesday(y) for y in range(2002, 2027, 4)}
    midterms_long = {y: election_tuesday(y) for y in range(1950, 2027, 4)}

    # Steps 11 and 14: paired gold vs S&P (close -> open)
    paired, paired_cc = [], []
    for year, ed in elections.items():
        before = prices[prices.index < ed].tail(WINDOW)
        after = prices[prices.index > ed].head(WINDOW)
        if len(before) < WINDOW or len(after) < WINDOW:
            continue
        g = (after["Gold_Open"].iloc[-1] - before["Gold_Close"].iloc[0]) / before["Gold_Close"].iloc[0] * 100
        s = (after["SP500_Open"].iloc[-1] - before["SP500_Close"].iloc[0]) / before["SP500_Close"].iloc[0] * 100
        paired.append({"Year": year, "Buy date (close)": before.index[0].date(), "Sell date (open)": after.index[-1].date(),
                       "Gold return (%)": g, "SP500 return (%)": s, "Gold minus SP500 (%)": g - s,
                       "Better asset": "Gold" if g - s > 0 else "S&P 500"})
        paired_cc.append({
            "Year": year,
            "Gold close-to-close (%)": (after["Gold_Close"].iloc[-1] - before["Gold_Close"].iloc[0]) / before["Gold_Close"].iloc[0] * 100,
            "SP500 close-to-close (%)": (after["SP500_Close"].iloc[-1] - before["SP500_Close"].iloc[0]) / before["SP500_Close"].iloc[0] * 100,
        })

    step("Measuring the 20 midterm windows", 0.55)
    # Step 18: S&P midterms 1950-2026
    sp_rows = []
    for year, ed in midterms_long.items():
        before = sp_long[sp_long.index < ed].tail(WINDOW)
        after = sp_long[sp_long.index > ed].head(WINDOW)
        if len(before) < WINDOW or len(after) < WINDOW:
            continue
        buy_close, sell_open, sell_close = before["Close"].iloc[0], after["Open"].iloc[-1], after["Close"].iloc[-1]
        sell_date = after.index[-1]
        prior_close = sp_long[sp_long.index < sell_date]["Close"].iloc[-1]
        sp_rows.append({"Year": year, "Election date": ed.date(), "Buy date": before.index[0].date(), "Buy close": buy_close,
                        "Sell date": sell_date.date(), "Sell open": sell_open, "Sell close": sell_close,
                        "Previous close": prior_close, "Open equals previous close": abs(sell_open - prior_close) < 0.00001,
                        "Price change (%)": (sell_open - buy_close) / buy_close * 100,
                        "Close-to-close (%)": (sell_close - buy_close) / buy_close * 100})
    sp = pd.DataFrame(sp_rows)

    # Step 23: same season, every year
    season = []
    for year in range(1950, 2027):
        a = election_tuesday(year)
        co = window_change(sp_long, a, "Close", "Open")
        if co is None:
            continue
        season.append({"Year": year, "Type": year_type(year), "Anchor date": a.date(),
                       "Close-to-open (%)": co, "Close-to-close (%)": window_change(sp_long, a, "Close", "Close")})

    step("Building the baseline of every 4-week window", 0.7)
    # Step 24: all-windows baseline + resampling
    hold = 2 * WINDOW
    closes, opens, dates = sp_long["Close"].to_numpy(), sp_long["Open"].to_numpy(), sp_long.index
    all_w = pd.DataFrame({"Buy date": dates[:-hold].date,
                          "Close-to-open (%)": (opens[hold:] - closes[:-hold]) / closes[:-hold] * 100,
                          "Close-to-close (%)": (closes[hold:] - closes[:-hold]) / closes[:-hold] * 100})
    pos = np.arange(len(all_w))
    overlap = np.zeros(len(all_w), dtype=bool)
    for _, r in sp.iterrows():
        s0 = dates.get_loc(pd.Timestamp(r["Buy date"]))
        e0 = dates.get_loc(pd.Timestamp(r["Sell date"]))
        overlap |= (pos <= e0) & (pos + hold >= s0)
    baseline = all_w[~overlap].reset_index(drop=True)

    step("Running 10,000 resampling draws", 0.85)
    rng = np.random.default_rng(SEED)
    draws = rng.choice(baseline["Close-to-close (%)"].to_numpy(), size=(N_DRAWS, len(sp)), replace=True)

    # Step 26: gold vs S&P, same season
    gold_rows = []
    for year in range(2001, 2027):
        a = election_tuesday(year)
        g = window_change(prices, a, "Gold_Close", "Gold_Close")
        s = window_change(prices, a, "SP500_Close", "SP500_Close")
        if g is None:
            continue
        gold_rows.append({"Year": year, "Type": year_type(year), "Gold (%)": g, "SP500 (%)": s, "Gold minus SP500 (%)": g - s})

    step("Saving 7 result tables to data/", 0.95)
    # Step 27: save
    pd.DataFrame(paired).to_csv(data_dir / "paired_results.csv", index=False)
    pd.DataFrame(paired_cc).to_csv(data_dir / "paired_results_close_to_close.csv", index=False)
    sp.to_csv(data_dir / "sp_midterm_results.csv", index=False)
    pd.DataFrame(season).to_csv(data_dir / "sp_same_season_all_years.csv", index=False)
    pd.DataFrame(gold_rows).to_csv(data_dir / "gold_sp_same_season.csv", index=False)
    baseline.to_csv(data_dir / "sp_baseline_windows.csv", index=False)
    pd.Series(draws.mean(axis=1)).to_csv(data_dir / "resampled_means.csv", index=False, header=["Mean (%)"])
    compute_paths(sp_long, prices).to_csv(data_dir / PATHS_FILE, index=False)
    compute_daily(sp_long, gold).to_csv(data_dir / DAILY_FILE, index=False)
    step("Done", 1.0)
    return [data_dir / f for f in FILES] + [data_dir / PATHS_FILE, data_dir / DAILY_FILE]


if __name__ == "__main__":
    out = build(Path(__file__).parent / "data")
    print("Saved:", *[p.name for p in out], sep="\n  ")
