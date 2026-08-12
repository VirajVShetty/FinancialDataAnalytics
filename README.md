# US Consumer Credit — Revolving vs. Nonrevolving

Analysis of the Federal Reserve **G.19 Consumer Credit** release (monthly, Jan 1943 – Jun 2026).

## Files

| File | What it is |
|---|---|
| `FinancialAnalysis.ipynb` | Full analysis notebook — cleaning, 7 charts, comparative tables, written findings |
| `app.py` | Streamlit dashboard — the same data, interactive |
| `g19.py` | Shared loader/cleaner used by both |
| `FRB_G19.csv` | Source data |
| `chart_*.png` | Charts exported by the notebook |

## Setup

```bash
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py        # dashboard
jupyter lab                 # notebook
```

## Notes on the data

The raw CSV has a **5-row metadata preamble** (description, unit, multiplier, currency, identifier)
before the real header on row 6 — `g19.py` handles this. Currency series carry a multiplier of
1,000,000, so raw values are **millions of USD**; the loader converts to **billions**. `ND`
("not disclosed") is coerced to `NaN`.

Analysis is restricted to **1968 onward**, where the revolving/nonrevolving split begins. Levels
are seasonally adjusted. Student and motor-vehicle detail starts in March 2006 and is *not*
seasonally adjusted.

## Headline findings

1. **The two series are barely related** — YoY growth correlates at **0.16**. The "consumer credit
   grew X%" headline averages two things that routinely move in opposite directions.
2. **Regime change around 2000.** Revolving out-grew nonrevolving every decade through the 1990s
   (11.8% vs 4.6%), and has lost every decade since — most starkly the 2010s (1.2% vs 6.4%).
3. **Revolving share fell from 41.2% (Apr 1998) to 22.5% (Jun 2021), now ~26%** — mostly a
   denominator effect. Student loans grew **+286%** since 2006 and are now **49% of nonrevolving credit**.
4. **Revolving is cyclical, nonrevolving is a ratchet.** Post-2020 revolving growth is 4.4x more
   volatile; its worst drawdown was −18.4% (2011) vs nonrevolving's last real drawdown in 1992.
5. **Credit cards stopped absorbing recessions.** Revolving credit grew in every pre-2001 recession,
   but fell in 2008 (−3.8%) and 2020 (−7.1%).

Caveat: G.19 tracks **balances, not delinquency**. For household stress, see the NY Fed Household
Debt & Credit report.
