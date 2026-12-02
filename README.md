# Is the Midterm Rally Real?

Gold vs. the S&P 500 around U.S. midterm elections, 1950–2026.
Final project for Data and Programming for Analytics, UCI MSBA, Fall 2026.

**Team:** Phone Aung · Jordan Cheng · Peri Canoglu · Juipin (Chris) Chen · Tzu-Chi (Eren) Huang

**Live app:** [add Streamlit Community Cloud URL]

## Findings in brief

- The S&P 500 rose in 13 of 20 midterm windows (buy at the close 10 trading days before, sell at the open 10 after), with a mean of +1.54%.
- Applying the same rule to the same November weeks in every year from 1950 to 2026 showed that midterm years (+1.10%) look like presidential years (+0.95%) and odd years (+1.14%) (Welch t-test p = 0.98). There is no midterm rally around the vote.
- Gold beat the S&P 500 in 4 of 7 midterms from 2002 to 2026 (paired t-test p = 0.87). It is not a reliable midterm hedge.
- The conclusions hold when we sell at the close instead of the open, which avoids unreliable historical opening prices.

## Repository contents

| File | What it is |
| --- | --- |
| `Gold_SP500_Extended_Analysis_v2.ipynb` | Full analysis: data download, cleaning, event windows, baselines, statistical tests (Steps 1–27) |
| `app.py` | Streamlit app with 4 tabs: executive summary, descriptive analytics, statistical tests, interactive explorer |
| `data/*.csv` | Result tables saved by the notebook (Step 27). The app reads only these and never re-downloads or recomputes the analysis |
| `build_data.py` | Rebuilds the 7 result CSVs with the notebook's exact steps if `data/` is empty |
| `event_window.html` | Interactive T−10 → T+10 chart (play mode, crosshair card, year toggles, cycle filters); runs in the browser |
| `backtest.html` | Backtest & thesis simulator: investment, entry/exit day, gold/S&P allocation, payout by midterm, win/loss, max drawdown and a verdict badge; runs in the browser |
| `growth.html` | Buy-and-hold growth race (its own Growth race tab): S&P 500 vs gold vs a 4% high-yield savings account vs a 0.03% savings account, bought N months before a midterm, with play, scrubber and hover; reads `data/daily_prices.csv` |
| `cycle_context.csv` | Cycle labels per midterm: House majority flip and NBER recession. Edit to change the filters (2026's House flip is left blank) |
| `requirements.txt` | Python packages for the app |

The project tests hypotheses rather than training predictive models, so there are no saved model files. The app loads the saved result tables instead, which keeps every number identical to the notebook.

## Run locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Data files the app needs (`data/`)

On first launch, if `data/` is empty, the app runs `build_data.py`. That script downloads the prices from Yahoo Finance with the notebook's fixed end date, recomputes the tables with the notebook's exact steps, and saves them to `data/` (takes about 30 seconds). You can also run `python build_data.py` yourself, or copy the 7 files from the notebook's Step 27 output instead:

`paired_results.csv`, `paired_results_close_to_close.csv`, `sp_midterm_results.csv`, `sp_same_season_all_years.csv`, `gold_sp_same_season.csv`, `sp_baseline_windows.csv`, `resampled_means.csv`

## Deploy on Streamlit Community Cloud

1. Push this repository to GitHub, including the `data/` folder.
2. At share.streamlit.io, choose **New app** and select this repo, the branch, and `app.py`.
3. Deploy, then open the public URL in an incognito window to confirm it works without your login.

## Data source and caveats

Daily prices for ^GSPC (S&P 500, from January 1950) and GC=F (gold futures, from January 2001) come from Yahoo Finance via the open-source `yfinance` library and were downloaded through November 19, 2026. These are price changes, not investment returns: they exclude dividends, futures roll effects and trading costs. This is descriptive historical analysis, not investment advice.
