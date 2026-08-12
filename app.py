"""
US Consumer Credit Dashboard — Revolving vs. Nonrevolving
Data: Federal Reserve Board G.19 Consumer Credit release (FRB_G19.csv)

Run with:  streamlit run app.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from g19 import CORE, RECESSIONS, load_core, load_raw, series_catalog

CSV = Path(__file__).parent / "FRB_G19.csv"

REV, NON, TOT = "#d62728", "#1f77b4", "#6c757d"

st.set_page_config(
    page_title="US Consumer Credit — G.19",
    page_icon="💳",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 2.2rem; padding-bottom: 2rem;}
      [data-testid="stMetricValue"] {font-size: 1.6rem;}
      [data-testid="stMetricLabel"] {font-size: 0.82rem; opacity: 0.75;}
      h1 {font-size: 2.0rem !important;}
    </style>
    """,
    unsafe_allow_html=True,
)


# ──────────────────────────────────────────────────────────────────────────────
# Data
# ──────────────────────────────────────────────────────────────────────────────
@st.cache_data(show_spinner="Loading G.19 data…")
def get_data():
    core = load_core(CSV).loc["1968":]
    cat = series_catalog(CSV)
    return core, cat


@st.cache_data
def get_raw():
    return load_raw(CSV)


try:
    df, catalog = get_data()
except FileNotFoundError:
    st.error(f"Could not find **{CSV.name}** next to `app.py`. Put the G.19 CSV in this folder.")
    st.stop()


def shade_recessions(fig, lo, hi):
    """Add NBER recession bands to a plotly figure."""
    for s, e in RECESSIONS:
        s, e = pd.Timestamp(s), pd.Timestamp(e)
        if e >= lo and s <= hi:
            fig.add_vrect(
                x0=max(s, lo), x1=min(e, hi),
                fillcolor="grey", opacity=0.16, line_width=0, layer="below",
            )
    return fig


def style(fig, title=None, ytitle=None, pct=False, dollars=False, height=460):
    fig.update_layout(
        title=title,
        height=height,
        margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1),
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis=dict(showgrid=False),
        yaxis=dict(gridcolor="rgba(128,128,128,0.2)", title=ytitle),
    )
    if pct:
        fig.update_yaxes(ticksuffix="%")
    if dollars:
        fig.update_yaxes(tickprefix="$", ticksuffix="B")
    return fig


# ──────────────────────────────────────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────────────────────────────────────
st.sidebar.title("💳 Controls")

PRESETS = {
    "Full history (1968–)": ("1968-01-01", None),
    "Modern era (1990–)": ("1990-01-01", None),
    "Post-GFC (2008–)": ("2008-01-01", None),
    "Post-COVID (2020–)": ("2020-01-01", None),
    "Custom": None,
}
preset = st.sidebar.radio("Time period", list(PRESETS), index=1)

dmin, dmax = df.index.min().date(), df.index.max().date()
if preset == "Custom":
    start, end = st.sidebar.slider(
        "Range", min_value=dmin, max_value=dmax, value=(dmin, dmax), format="YYYY-MM"
    )
else:
    start = pd.Timestamp(PRESETS[preset][0]).date()
    end = dmax
    st.sidebar.caption(f"{start:%b %Y} → {end:%b %Y}")

lo, hi = pd.Timestamp(start), pd.Timestamp(end)
d = df.loc[lo:hi]

st.sidebar.divider()
show_series = st.sidebar.multiselect(
    "Series shown",
    ["Revolving", "Nonrevolving", "Total"],
    default=["Revolving", "Nonrevolving", "Total"],
)
log_scale = st.sidebar.toggle("Log scale on levels", value=False,
                              help="A constant slope on a log axis means a constant growth rate.")
recessions = st.sidebar.toggle("Shade NBER recessions", value=True)
smooth = st.sidebar.slider("Smoothing on growth charts (months)", 1, 24, 12,
                           help="Rolling average applied to the noisy SAAR growth series.")

SERIES = {"Revolving": ("revolving", REV), "Nonrevolving": ("nonrevolving", NON), "Total": ("total", TOT)}
picked = {k: SERIES[k] for k in show_series}

st.sidebar.divider()
st.sidebar.caption(
    "**Source:** Federal Reserve Board, "
    "[G.19 Consumer Credit](https://www.federalreserve.gov/releases/g19/)  \n"
    f"Levels are seasonally adjusted, $ billions. Data through **{dmax:%b %Y}**."
)


# ──────────────────────────────────────────────────────────────────────────────
# Header + KPIs
# ──────────────────────────────────────────────────────────────────────────────
st.title("US Consumer Credit: Revolving vs. Nonrevolving")
st.caption(
    "Revolving credit is **credit cards** — discretionary, and it moves when households change "
    "their minds. Nonrevolving is **auto and student loans** — contractual, and it grinds upward "
    "almost regardless of the cycle. They are halves of the same aggregate that behave nothing alike."
)

last, prev = d.iloc[-1], d.iloc[-13] if len(d) > 13 else d.iloc[0]

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Total credit", f"${last.total_level/1000:,.2f}T",
          f"{last.total_yoy:+.1f}% YoY" if pd.notna(last.total_yoy) else None)
k2.metric("Revolving", f"${last.revolving_level/1000:,.2f}T",
          f"{last.revolving_yoy:+.1f}% YoY" if pd.notna(last.revolving_yoy) else None)
k3.metric("Nonrevolving", f"${last.nonrevolving_level/1000:,.2f}T",
          f"{last.nonrevolving_yoy:+.1f}% YoY" if pd.notna(last.nonrevolving_yoy) else None)
k4.metric("Revolving share", f"{last.revolving_share:.1f}%",
          f"{last.revolving_share - prev.revolving_share:+.1f} pp vs 1y ago")
k5.metric("Peak revolving share", f"{df.revolving_share.max():.1f}%",
          f"{df.revolving_share.idxmax():%b %Y}", delta_color="off")

st.divider()

tabs = st.tabs([
    "📈 Levels", "📊 Growth", "🥧 Composition", "⚖️ Comparison",
    "🏦 Components", "🗂️ Data",
])


# ── Tab 1: Levels ─────────────────────────────────────────────────────────────
with tabs[0]:
    fig = go.Figure()
    for label, (key, colour) in picked.items():
        fig.add_trace(go.Scatter(
            x=d.index, y=d[f"{key}_level"], name=label,
            line=dict(color=colour, width=2.2, dash="dot" if label == "Total" else "solid"),
            hovertemplate="%{y:$,.0f}B<extra>" + label + "</extra>",
        ))
    if log_scale:
        fig.update_yaxes(type="log")
    if recessions:
        shade_recessions(fig, lo, hi)
    st.plotly_chart(style(fig, "Consumer credit outstanding", dollars=True, height=520),
                    width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("##### Monthly net flow (new credit extended)")
        flow = d[["revolving_flow", "nonrevolving_flow"]].rolling(3).mean().dropna()
        f = go.Figure()
        f.add_trace(go.Bar(x=flow.index, y=flow.revolving_flow, name="Revolving", marker_color=REV))
        f.add_trace(go.Bar(x=flow.index, y=flow.nonrevolving_flow, name="Nonrevolving", marker_color=NON))
        f.update_layout(barmode="relative")
        f.add_hline(y=0, line_width=1, line_color="black")
        st.plotly_chart(style(f, None, ytitle="$B / month (3m avg)"), width="stretch")

    with c2:
        st.markdown("##### Drawdown from running peak")
        f = go.Figure()
        for label, (key, colour) in picked.items():
            v = d[f"{key}_level"].dropna()
            dd = 100 * (v / v.cummax() - 1)
            f.add_trace(go.Scatter(x=dd.index, y=dd, name=label, line=dict(color=colour, width=2),
                                   fill="tozeroy", opacity=0.3))
        if recessions:
            shade_recessions(f, lo, hi)
        st.plotly_chart(style(f, None, ytitle="% below prior peak", pct=True), width="stretch")

    st.info(
        "**Revolving credit is the only series that meaningfully falls.** Its worst drawdown was "
        "−18.4% (May 2011). Nonrevolving credit has not had a serious drawdown since 1992 — it rose "
        "straight through both the financial crisis and COVID. It's a ratchet, not a cycle.",
        icon="💡",
    )


# ── Tab 2: Growth ─────────────────────────────────────────────────────────────
with tabs[1]:
    metric = st.radio("Growth measure", ["Year-over-year", "Monthly SAAR"],
                      horizontal=True, label_visibility="collapsed")
    col = "yoy" if metric == "Year-over-year" else "pct_saar"

    fig = go.Figure()
    for label, (key, colour) in picked.items():
        s = d[f"{key}_{col}"]
        if smooth > 1:
            fig.add_trace(go.Scatter(x=d.index, y=s, name=f"{label} (raw)",
                                     line=dict(color=colour, width=0.8), opacity=0.3,
                                     showlegend=False, hoverinfo="skip"))
            s = s.rolling(smooth).mean()
        fig.add_trace(go.Scatter(x=d.index, y=s, name=label,
                                 line=dict(color=colour, width=2.2,
                                           dash="dot" if label == "Total" else "solid")))
    fig.add_hline(y=0, line_width=1.2, line_color="black")
    if recessions:
        shade_recessions(fig, lo, hi)
    st.plotly_chart(
        style(fig, f"{metric} growth" + (f" — {smooth}-month average" if smooth > 1 else ""),
              pct=True, height=500),
        width="stretch",
    )

    c1, c2 = st.columns([1.3, 1])
    with c1:
        st.markdown("##### Rolling 12-month volatility of SAAR growth")
        f = go.Figure()
        for label, (key, colour) in picked.items():
            f.add_trace(go.Scatter(x=d.index, y=d[f"{key}_vol12"], name=label,
                                   line=dict(color=colour, width=2)))
        if recessions:
            shade_recessions(f, lo, hi)
        st.plotly_chart(style(f, None, ytitle="std. dev. (pp)", height=380), width="stretch")

    with c2:
        st.markdown("##### Distribution of monthly SAAR growth")
        f = go.Figure()
        for label, (key, colour) in picked.items():
            f.add_trace(go.Histogram(x=d[f"{key}_pct_saar"].dropna(), name=label,
                                     marker_color=colour, opacity=0.65, nbinsx=40))
        f.update_layout(barmode="overlay")
        f.add_vline(x=0, line_width=1.2, line_color="black")
        st.plotly_chart(style(f, None, ytitle="months", height=380), width="stretch")

    vol_r = d.revolving_pct_saar.std()
    vol_n = d.nonrevolving_pct_saar.std()
    st.info(
        f"Over **{lo:%b %Y}–{hi:%b %Y}**, revolving credit growth is "
        f"**{vol_r/vol_n:.1f}x more volatile** than nonrevolving "
        f"({vol_r:.1f}pp vs {vol_n:.1f}pp std. dev.). Nonrevolving growth sits in a tight band to the "
        "right of zero and almost never turns negative; revolving straddles zero.",
        icon="💡",
    )


# ── Tab 3: Composition ────────────────────────────────────────────────────────
with tabs[2]:
    c1, c2 = st.columns([1.5, 1])
    with c1:
        f = go.Figure()
        f.add_trace(go.Scatter(x=d.index, y=d.nonrevolving_level, name="Nonrevolving",
                               stackgroup="one", line=dict(width=0), fillcolor=NON))
        f.add_trace(go.Scatter(x=d.index, y=d.revolving_level, name="Revolving",
                               stackgroup="one", line=dict(width=0), fillcolor=REV))
        st.plotly_chart(style(f, "Stacked composition", dollars=True, height=430),
                        width="stretch")
    with c2:
        f = go.Figure(go.Pie(
            labels=["Nonrevolving", "Revolving"],
            values=[last.nonrevolving_level, last.revolving_level],
            marker_colors=[NON, REV], hole=0.55, sort=False,
            texttemplate="%{label}<br>%{percent}",
        ))
        f.update_layout(showlegend=False, title=f"Split, {d.index[-1]:%b %Y}",
                        height=430, margin=dict(l=10, r=10, t=50, b=10),
                        annotations=[dict(text=f"${last.total_level/1000:,.2f}T",
                                          showarrow=False, font_size=18)])
        st.plotly_chart(f, width="stretch")

    f = go.Figure()
    f.add_trace(go.Scatter(x=d.index, y=d.revolving_share, name="Revolving share",
                           line=dict(color=REV, width=2.4)))
    pk = df.revolving_share.idxmax()
    if lo <= pk <= hi:
        f.add_annotation(x=pk, y=df.revolving_share.max(),
                         text=f"peak {df.revolving_share.max():.1f}%<br>{pk:%b %Y}",
                         showarrow=True, arrowhead=2, ay=40, font_color=REV)
    f.add_hline(y=last.revolving_share, line_dash="dash", line_color="grey",
                annotation_text=f"now {last.revolving_share:.1f}%")
    if recessions:
        shade_recessions(f, lo, hi)
    st.plotly_chart(style(f, "Revolving credit as a share of total", pct=True, height=380),
                    width="stretch")

    st.info(
        "The revolving share peaked at **41.2% in April 1998** and fell to **22.5% by June 2021**. "
        "That was mostly a *denominator* effect — student loans exploding underneath — not households "
        "abandoning credit cards. See the **Components** tab.",
        icon="💡",
    )


# ── Tab 4: Comparison ─────────────────────────────────────────────────────────
with tabs[3]:
    st.markdown("#### Long-run growth")
    years = (d.index[-1] - d.index[0]).days / 365.25
    rows = []
    for label, (key, _) in SERIES.items():
        v = d[f"{key}_level"].dropna()
        rows.append({
            "Series": label,
            f"{d.index[0]:%Y-%m} ($B)": round(v.iloc[0], 1),
            f"{d.index[-1]:%Y-%m} ($B)": round(v.iloc[-1], 1),
            "Multiple": f"{v.iloc[-1]/v.iloc[0]:,.1f}x",
            "CAGR": f"{100*((v.iloc[-1]/v.iloc[0])**(1/years) - 1):.2f}%",
            "Best 12m": f"{d[f'{key}_yoy'].max():.1f}%",
            "Worst 12m": f"{d[f'{key}_yoy'].min():.1f}%",
        })
    st.dataframe(pd.DataFrame(rows).set_index("Series"), width="stretch")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Average YoY growth by decade")
        dec = (df[["total_yoy", "revolving_yoy", "nonrevolving_yoy"]]
               .groupby((df.index.year // 10) * 10).mean().round(2))
        dec.index = [f"{i}s" for i in dec.index]
        dec.columns = ["Total", "Revolving", "Nonrevolving"]
        st.dataframe(
            dec.style.format("{:.2f}%").background_gradient(cmap="RdYlGn", axis=None),
            width="stretch",
        )
        st.caption(
            "The 1960s–70s numbers are a base effect — revolving credit started at \\$1.3B in 1968. "
            "The real signal is the **flip around 2000**: revolving won every decade through the "
            "1990s and has lost every decade since."
        )

    with c2:
        st.markdown("#### Behaviour in recessions")
        rrows = []
        for s, e in RECESSIONS:
            if pd.Timestamp(s) < df.index[0]:
                continue
            sl = df.loc[s:e]
            r = {"Recession": f"{s} → {e}"}
            for label, (key, _) in SERIES.items():
                v = sl[f"{key}_level"]
                r[label] = round(100 * (v.iloc[-1] / v.iloc[0] - 1), 2)
            rrows.append(r)
        rec = pd.DataFrame(rrows).set_index("Recession")
        st.dataframe(
            rec.style.format("{:+.2f}%").background_gradient(
                cmap="RdYlGn", vmin=-10, vmax=10, axis=None),
            width="stretch",
        )
        st.caption(
            "In every pre-2001 recession revolving credit **grew** — the card was a shock absorber. "
            "In 2008 (−3.8%) and 2020 (−7.1%) it **fell**: first banks cut lines, then stimulus let "
            "households pay balances down."
        )

    st.markdown("#### Do the two series move together?")
    c1, c2 = st.columns([1, 1.2])
    with c1:
        sub = d[["revolving_yoy", "nonrevolving_yoy"]].dropna().copy()
        sub["Year"] = sub.index.year
        f = px.scatter(sub, x="nonrevolving_yoy", y="revolving_yoy", color="Year",
                       color_continuous_scale="Viridis",
                       labels={"nonrevolving_yoy": "Nonrevolving YoY (%)",
                               "revolving_yoy": "Revolving YoY (%)"})
        f.add_hline(y=0, line_width=1, line_color="black")
        f.add_vline(x=0, line_width=1, line_color="black")
        f.update_traces(marker=dict(size=6, opacity=0.75))
        st.plotly_chart(style(f, "YoY growth, coloured by year", height=420),
                        width="stretch")
    with c2:
        roll = d.revolving_yoy.rolling(60).corr(d.nonrevolving_yoy)
        f = go.Figure(go.Scatter(x=roll.index, y=roll, line=dict(color="#7b3294", width=2.2)))
        f.add_hline(y=0, line_width=1, line_color="black")
        f.update_yaxes(range=[-1, 1])
        if recessions:
            shade_recessions(f, lo, hi)
        st.plotly_chart(style(f, "Rolling 5-year correlation of YoY growth", height=420),
                        width="stretch")

    corr = d[["revolving_yoy", "nonrevolving_yoy"]].corr().iloc[0, 1]
    st.info(
        f"Correlation of YoY growth over this window: **{corr:.2f}**. For two components of the same "
        "aggregate that is close to nothing — and the rolling correlation swings from roughly −0.6 to "
        "+0.8 by era. *\"Consumer credit grew X%\"* is a nearly meaningless headline; always look at "
        "the split.",
        icon="💡",
    )


# ── Tab 5: Components ─────────────────────────────────────────────────────────
with tabs[4]:
    st.markdown("#### What's inside nonrevolving credit?")
    st.caption("Student and motor-vehicle loan detail begins in March 2006 and is *not* seasonally adjusted.")

    sv = df.loc[max(lo, pd.Timestamp("2006-03-01")):hi,
                ["student_loans_nsa", "motor_vehicle_nsa", "nonrevolving_level", "revolving_level"]].dropna(
        subset=["student_loans_nsa"])

    if sv.empty:
        st.warning("Selected window starts before March 2006 detail is available. Widen the range.")
    else:
        sv = sv.copy()
        sv["other"] = sv.nonrevolving_level - sv.student_loans_nsa - sv.motor_vehicle_nsa

        c1, c2 = st.columns([1.5, 1])
        with c1:
            f = go.Figure()
            for name, col, colour in [("Student loans", "student_loans_nsa", "#2ca02c"),
                                      ("Motor vehicle loans", "motor_vehicle_nsa", "#ff7f0e"),
                                      ("Other nonrevolving", "other", "#adb5bd"),
                                      ("Revolving (for scale)", "revolving_level", REV)]:
                f.add_trace(go.Scatter(x=sv.index, y=sv[col], name=name,
                                       line=dict(color=colour, width=2.2,
                                                 dash="dot" if "scale" in name else "solid")))
            st.plotly_chart(style(f, "Components since 2006", dollars=True, height=440),
                            width="stretch")
        with c2:
            g = 100 * (sv.iloc[-1] / sv.iloc[0] - 1)
            bars = pd.Series({
                "Student loans": g.student_loans_nsa,
                "Motor vehicle": g.motor_vehicle_nsa,
                "Revolving": g.revolving_level,
                "Other nonrev.": g.other,
            }).sort_values()
            f = go.Figure(go.Bar(x=bars.values, y=bars.index, orientation="h",
                                 marker_color=["#adb5bd", REV, "#ff7f0e", "#2ca02c"],
                                 texttemplate="%{x:+.0f}%", textposition="outside"))
            st.plotly_chart(
                style(f, f"Total growth, {sv.index[0]:%b %Y} → {sv.index[-1]:%b %Y}",
                      pct=True, height=440),
                width="stretch")

        share = 100 * sv.student_loans_nsa / sv.nonrevolving_level
        st.info(
            f"**Student loans are the story.** They went from "
            f"${sv.student_loans_nsa.iloc[0]:,.0f}B to ${sv.student_loans_nsa.iloc[-1]:,.0f}B "
            f"(**{g.student_loans_nsa:+.0f}%**) and from {share.iloc[0]:.0f}% to "
            f"**{share.iloc[-1]:.0f}% of all nonrevolving credit**. Revolving grew "
            f"{g.revolving_level:+.0f}% over the same period. The collapse in revolving *share* was "
            "the denominator growing, not the numerator shrinking.",
            icon="💡",
        )


# ── Tab 6: Data ───────────────────────────────────────────────────────────────
with tabs[5]:
    st.markdown("#### Analysis dataset")
    st.caption(
        "Levels and flows in $ billions (seasonally adjusted); growth rates in percent. "
        "Derived columns — shares, YoY, rolling volatility — are computed in `g19.py`."
    )

    cols = st.multiselect("Columns", list(d.columns),
                          default=["total_level", "revolving_level", "nonrevolving_level",
                                   "revolving_share", "revolving_yoy", "nonrevolving_yoy"])
    view = d[cols] if cols else d
    st.dataframe(view.sort_index(ascending=False).round(2), width="stretch", height=380)

    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Download filtered data (CSV)",
                       view.to_csv().encode(), "g19_analysis.csv", "text/csv",
                       width="stretch")
    c2.download_button("⬇️ Download full core dataset (CSV)",
                       df.to_csv().encode(), "g19_core_full.csv", "text/csv",
                       width="stretch")

    with st.expander("Series definitions used in this dashboard"):
        st.dataframe(
            catalog.loc[[c for c in CORE if c in catalog.index], ["description", "unit"]],
            width="stretch",
        )

    with st.expander("Explore any of the ~150 raw G.19 series"):
        raw = get_raw()
        opts = [c for c in raw.columns if raw[c].notna().sum() > 24]
        labels = {c: f"{c} — {catalog.description.get(c, '')[:80]}" for c in opts}
        pick = st.multiselect("Series", opts, default=opts[:2],
                              format_func=lambda c: labels[c], max_selections=6)
        if pick:
            sub = raw.loc[lo:hi, pick].dropna(how="all")
            f = px.line(sub, labels={"value": "", "variable": ""})
            st.plotly_chart(style(f, None, height=420), width="stretch")


st.divider()
st.caption(
    "Built from the Federal Reserve G.19 Consumer Credit release. Levels are seasonally adjusted "
    "and shown in billions of dollars. Recession shading uses NBER peak-to-trough dates. "
    "G.19 tracks *balances*, not delinquency — for household stress, see the NY Fed Household Debt "
    "& Credit report."
)
