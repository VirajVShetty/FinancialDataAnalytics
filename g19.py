"""Loader / cleaner for the Federal Reserve G.19 Consumer Credit release."""
from __future__ import annotations
import pandas as pd, numpy as np, csv

# Core seasonally-adjusted series (levels in $ millions, rates in % SAAR)
CORE = {
    "DTCTL.M":            "total_level",
    "DTCTLR.M":           "revolving_level",
    "DTCTLN.M":           "nonrevolving_level",
    "DTCTL_@%A_BA.M":     "total_pct_saar",
    "DTCTLR_@%A_BA.M":    "revolving_pct_saar",
    "DTCTLN_@%A_BA.M":    "nonrevolving_pct_saar",
    "DTCTL_XDF_BA.M":     "total_flow",
    "DTCTLR_XDF_BA.M":    "revolving_flow",
    "DTCTLN_XDF_BA.M":    "nonrevolving_flow",
    "DTCTLNS_N.M":        "student_loans_nsa",
    "DTCTLNV_N.M":        "motor_vehicle_nsa",
}

# NBER US recession periods (peak month -> trough month), monthly
RECESSIONS = [
    ("1945-02","1945-10"), ("1948-11","1949-10"), ("1953-07","1954-05"),
    ("1957-08","1958-04"), ("1960-04","1961-02"), ("1969-12","1970-11"),
    ("1973-11","1975-03"), ("1980-01","1980-07"), ("1981-07","1982-11"),
    ("1990-07","1991-03"), ("2001-03","2001-11"), ("2007-12","2009-06"),
    ("2020-02","2020-04"),
]


def load_raw(path: str = "FRB_G19.csv") -> pd.DataFrame:
    """Read the G.19 CSV, skipping its 5 metadata header rows.

    Row 0 = long description, 1 = Unit, 2 = Multiplier, 3 = Currency,
    4 = Unique Identifier, 5 = short series codes (the real header).
    'ND' marks not-disclosed values and is coerced to NaN.
    """
    df = pd.read_csv(path, skiprows=5, na_values=["ND", "NA", ""], low_memory=False)
    df = df.rename(columns={df.columns[0]: "date"})
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m")
    df = df.set_index("date").sort_index()
    df = df.apply(pd.to_numeric, errors="coerce")
    df.index.freq = None
    return df


def series_catalog(path: str = "FRB_G19.csv") -> pd.DataFrame:
    """Map short series codes to their human-readable descriptions."""
    rows = list(csv.reader(open(path)))
    return (pd.DataFrame({"code": rows[5][1:], "description": rows[0][1:],
                          "unit": rows[1][1:]})
            .drop_duplicates("code").set_index("code"))


def load_core(path: str = "FRB_G19.csv") -> pd.DataFrame:
    """Tidy frame of the revolving / nonrevolving analysis series + derived metrics."""
    raw = load_raw(path)
    df = raw[[c for c in CORE if c in raw.columns]].rename(columns=CORE)

    # Levels are in $ millions; convert to $ billions for readability.
    for c in [c for c in df.columns if c.endswith(("_level", "_flow", "_nsa"))]:
        df[c] = df[c] / 1_000.0

    # Composition
    df["revolving_share"]    = 100 * df.revolving_level    / df.total_level
    df["nonrevolving_share"] = 100 * df.nonrevolving_level / df.total_level

    # Year-over-year growth off the SA levels
    for c in ["total", "revolving", "nonrevolving"]:
        df[f"{c}_yoy"] = df[f"{c}_level"].pct_change(12) * 100

    # 12m rolling volatility of the SAAR growth rates
    for c in ["total", "revolving", "nonrevolving"]:
        df[f"{c}_vol12"] = df[f"{c}_pct_saar"].rolling(12).std()

    # Ratio: revolving dollars per dollar of nonrevolving
    df["rev_to_nonrev"] = df.revolving_level / df.nonrevolving_level
    return df


def add_recession_bands(ax, start=None, end=None, color="grey", alpha=0.15):
    """Shade NBER recessions on a matplotlib axis."""
    lo = pd.Timestamp(start) if start is not None else pd.Timestamp.min
    hi = pd.Timestamp(end) if end is not None else pd.Timestamp.max
    for s, e in RECESSIONS:
        s, e = pd.Timestamp(s), pd.Timestamp(e)
        if e >= lo and s <= hi:
            ax.axvspan(max(s, lo), min(e, hi), color=color, alpha=alpha, lw=0)
