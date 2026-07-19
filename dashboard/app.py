"""Ethiopia Financial Inclusion Forecast -- Streamlit dashboard (Task 5).

Run with: streamlit run dashboard/app.py   (from the repo root, with the venv active)
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.data_loader import (
    ENRICHED_DATA_PATH,
    events,
    load_unified_data,
    observations,
    targets,
)
from src.eda import gender_gap_trend, indicator_time_series, temporal_coverage
from src.forecasting import access_forecast, proxy_organic_growth_rate, usage_forecast

st.set_page_config(page_title="Ethiopia Financial Inclusion Forecast", layout="wide", page_icon="\U0001F1EA\U0001F1F9")

FORECAST_YEARS = [2025, 2026, 2027]
SCENARIO_COLORS = {"optimistic": "#2E9E5B", "base": "#2A6DB5", "pessimistic": "#C0392B"}


@st.cache_data
def get_data() -> pd.DataFrame:
    return load_unified_data(ENRICHED_DATA_PATH)


@st.cache_data
def get_access_forecast(_df: pd.DataFrame) -> pd.DataFrame:
    return access_forecast(_df, forecast_years=FORECAST_YEARS)


@st.cache_data
def get_usage_forecast(_df: pd.DataFrame) -> pd.DataFrame:
    return usage_forecast(_df, forecast_years=FORECAST_YEARS)


df = get_data()
obs = observations(df)
evts = events(df)


def download_button_for(data: pd.DataFrame, label: str, file_name: str) -> None:
    st.download_button(label, data.to_csv(index=False), file_name=file_name, mime="text/csv")


# --------------------------------------------------------------------------------------
# Overview page
# --------------------------------------------------------------------------------------
def render_overview() -> None:
    st.title("Ethiopia Financial Inclusion -- Overview")
    st.caption(
        "Selam Analytics financial inclusion forecasting system. Data: Global Findex, "
        "Ethio Telecom, Safaricom, EthSwitch, NBE and other sources -- see the Trends page "
        "for full source attribution."
    )

    acc = indicator_time_series(df, "ACC_OWNERSHIP")
    mm = indicator_time_series(df, "ACC_MM_ACCOUNT")
    dp = indicator_time_series(df, "USG_DIGITAL_PAYMENT")
    crossover = obs.loc[obs["indicator_code"] == "USG_CROSSOVER", "value_numeric"]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Account Ownership (Access)", f"{acc['value_numeric'].iloc[-1]:.0f}%",
        f"+{acc['pp_change'].iloc[-1]:.0f}pp since {int(acc['year'].iloc[-2])}",
    )
    col2.metric(
        "Mobile Money Account Rate", f"{mm['value_numeric'].iloc[-1]:.2f}%",
        f"+{mm['pp_change'].iloc[-1]:.2f}pp since {int(mm['year'].iloc[-2])}",
    )
    col3.metric("Digital Payment Adoption (Usage)", f"{dp['value_numeric'].iloc[-1]:.0f}%", "2024 Findex (only point)")
    col4.metric("P2P / ATM Crossover Ratio", f"{crossover.iloc[0]:.2f}", "P2P first overtook ATM, Oct 2024")

    st.divider()
    left, right = st.columns([3, 2])

    with left:
        st.subheader("Access growth between Findex waves")
        growth = acc.dropna(subset=["pp_change"]).copy()
        growth["wave"] = growth["year"].astype(int).astype(str)
        growth["label"] = [f"{int(a)}→{int(b)}" for a, b in zip(acc["year"][:-1], acc["year"][1:])]
        fig = px.bar(
            growth, x="label", y="pp_change", text="pp_change",
            labels={"label": "Findex wave", "pp_change": "Growth (pp)"},
            title="Account ownership growth between waves is decelerating",
        )
        fig.update_traces(texttemplate="+%{text:.0f}pp", textposition="outside", marker_color="#2A6DB5")
        st.plotly_chart(fig, width='stretch')

    with right:
        st.subheader("P2P vs. ATM crossover")
        p2p = obs.loc[obs["indicator_code"] == "USG_P2P_COUNT"].sort_values("observation_date")
        atm = obs.loc[obs["indicator_code"] == "USG_ATM_COUNT"].sort_values("observation_date")
        fig = go.Figure()
        fig.add_trace(go.Indicator(
            mode="number+gauge+delta",
            value=crossover.iloc[0],
            delta={"reference": 1.0, "increasing": {"color": "#2E9E5B"}},
            gauge={"axis": {"range": [0, 2]}, "threshold": {"line": {"color": "black", "width": 3}, "value": 1.0},
                   "bar": {"color": "#2A6DB5"}},
            title={"text": "P2P transactions / ATM withdrawals (mid-2025)"},
        ))
        fig.update_layout(height=280, margin=dict(t=60, b=10))
        st.plotly_chart(fig, width='stretch')
        st.caption(
            f"P2P: {p2p['value_numeric'].iloc[-1]/1e6:.0f}M transactions vs. "
            f"ATM: {atm['value_numeric'].iloc[-1]/1e6:.0f}M (mid-2025). A ratio above 1.0 means "
            "digital P2P transfers now outnumber cash withdrawals."
        )

    st.divider()
    st.subheader("Registered vs. surveyed: a key Ethiopia-specific nuance")
    registered = obs.loc[obs["indicator_code"] == "USG_MM_REGISTERED_TOTAL", "value_numeric"].iloc[0]
    st.info(
        f"**{registered/1e6:.0f} million** mobile money wallets are registered (mid-2024, operator "
        f"reports) vs. only **{mm['value_numeric'].iloc[-1]:.2f}%** of adults reporting a mobile money "
        "account in the Global Findex survey. Registration counts include duplicate SIMs and dormant "
        "wallets and should not be read as a proxy for Findex-measured Access -- see the EDA notebook "
        "(Task 2) for the full discussion."
    )


# --------------------------------------------------------------------------------------
# Trends page
# --------------------------------------------------------------------------------------
def render_trends() -> None:
    st.title("Trends")
    st.caption("Explore any indicator's full observed history, with events overlaid.")

    indicator_options = sorted(obs["indicator_code"].dropna().unique().tolist())
    default_idx = indicator_options.index("ACC_OWNERSHIP") if "ACC_OWNERSHIP" in indicator_options else 0
    indicator_code = st.selectbox("Indicator", indicator_options, index=default_idx)

    series = indicator_time_series(df, indicator_code)
    if series.empty:
        st.warning("No observations for this indicator.")
        return

    min_year, max_year = int(series["year"].min()), int(series["year"].max())
    if min_year == max_year:
        st.caption(f"Only one observation exists for this indicator ({min_year}) -- no range to select.")
        year_range = (min_year, max_year)
    else:
        year_range = st.slider("Date range", min_year, max_year, (min_year, max_year))

    show_events = st.checkbox("Overlay cataloged events", value=True)

    filtered = series[(series["year"] >= year_range[0]) & (series["year"] <= year_range[1])]

    fig = px.line(filtered, x="observation_date", y="value_numeric", markers=True,
                  labels={"observation_date": "Date", "value_numeric": "Value"},
                  title=f"{indicator_code}: observed history")
    fig.update_traces(line_color="#2A6DB5", marker=dict(size=10))

    if show_events:
        for _, ev in evts.iterrows():
            fig.add_vline(x=ev["observation_date"].timestamp() * 1000, line_dash="dot", line_color="gray", opacity=0.5)
    st.plotly_chart(fig, width='stretch')
    download_button_for(filtered, "Download this indicator's data (CSV)", f"{indicator_code}.csv")

    st.divider()
    st.subheader("Channel comparison: P2P vs. ATM vs. mobile money operators")
    channel_codes = ["USG_P2P_COUNT", "USG_ATM_COUNT", "USG_TELEBIRR_USERS", "USG_MPESA_USERS"]
    channel_obs = obs[obs["indicator_code"].isin(channel_codes)].copy()
    channel_obs["value_millions"] = channel_obs["value_numeric"] / 1e6
    fig2 = px.bar(
        channel_obs.sort_values("observation_date"), x="indicator_code", y="value_millions",
        color="indicator_code", text="value_millions",
        labels={"value_millions": "Millions", "indicator_code": "Channel metric"},
        title="Latest reported scale, by channel",
    )
    fig2.update_traces(texttemplate="%{text:.1f}M", textposition="outside")
    fig2.update_layout(showlegend=False)
    st.plotly_chart(fig2, width='stretch')

    st.divider()
    st.subheader("Gender gap trend")
    gap = gender_gap_trend(df, "ACC_OWNERSHIP")
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=gap["year"], y=gap["male"], name="Male", mode="lines+markers", line_color="#2A6DB5"))
    fig3.add_trace(go.Scatter(x=gap["year"], y=gap["female"], name="Female", mode="lines+markers", line_color="#C0392B"))
    fig3.update_layout(title="Account ownership by gender", yaxis_title="% of adults")
    st.plotly_chart(fig3, width='stretch')

    st.divider()
    st.subheader("Observation coverage (indicator x year)")
    coverage = temporal_coverage(df)
    fig4 = px.imshow(coverage, aspect="auto", color_continuous_scale="Blues",
                      labels={"x": "Year", "y": "Indicator", "color": "# observations"})
    st.plotly_chart(fig4, width='stretch')


# --------------------------------------------------------------------------------------
# Forecasts page
# --------------------------------------------------------------------------------------
def render_forecasts() -> None:
    st.title("Forecasts (2025-2027)")
    st.caption(
        "Access uses a log-linear trend regression (5 Findex points, 2011-2024) with a real "
        "confidence interval; Usage has only 1 Findex point (2024) so it is anchored + a borrowed "
        "growth rate + event effects, with a judgment-based uncertainty band. See notebooks "
        "03/04 for full methodology."
    )

    pillar = st.radio("Pillar", ["Access (Account Ownership)", "Usage (Digital Payment Adoption)"], horizontal=True)
    model_mode = st.radio("Model", ["Trend only", "Trend + event effects"], horizontal=True)
    scenario = st.select_slider("Scenario", options=["pessimistic", "base", "optimistic"], value="base")

    if pillar.startswith("Access"):
        acc_fc = get_access_forecast(df)
        history = indicator_time_series(df, "ACC_OWNERSHIP")
        value_col = f"{scenario}_with_events" if model_mode == "Trend + event effects" else scenario

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=history["year"], y=history["value_numeric"], mode="lines+markers",
                                  name="Observed", line_color="black", marker=dict(size=10)))
        years = [int(history["year"].iloc[-1])] + FORECAST_YEARS
        values = [history["value_numeric"].iloc[-1]] + acc_fc[value_col].tolist()
        fig.add_trace(go.Scatter(x=years, y=values, mode="lines+markers", name=scenario.title(),
                                  line=dict(color=SCENARIO_COLORS[scenario], dash="dash")))
        if model_mode == "Trend only":
            fig.add_trace(go.Scatter(
                x=years, y=[history["value_numeric"].iloc[-1]] + acc_fc["base_ci_upper"].tolist(),
                mode="lines", line=dict(width=0), showlegend=False,
            ))
            fig.add_trace(go.Scatter(
                x=years, y=[history["value_numeric"].iloc[-1]] + acc_fc["base_ci_lower"].tolist(),
                mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(42,109,181,0.15)",
                name="Base 95% CI",
            ))
        fig.update_layout(title="Access: Account Ownership Rate forecast", yaxis_title="% of adults 15+")
        st.plotly_chart(fig, width='stretch')

        target = targets(df)
        target_row = target[target["indicator_code"] == "ACC_OWNERSHIP"].iloc[0]
        proj_2027 = acc_fc.loc[acc_fc["year"] == 2027, value_col].iloc[0]
        st.subheader("Key projected milestones")
        st.markdown(
            f"- **2025:** {acc_fc.loc[acc_fc['year']==2025, value_col].iloc[0]:.1f}%\n"
            f"- **2026:** {acc_fc.loc[acc_fc['year']==2026, value_col].iloc[0]:.1f}%\n"
            f"- **2027:** {proj_2027:.1f}%\n"
            f"- NFIS-II target: **{target_row['value_numeric']:.0f}%** by "
            f"{target_row['observation_date'].year} -- projected gap in 2027: "
            f"**{target_row['value_numeric'] - proj_2027:.1f}pp**"
        )
        download_button_for(acc_fc, "Download Access forecast table (CSV)", "access_forecast.csv")

    else:
        usg_fc = get_usage_forecast(df)
        anchor_year, anchor_value = 2024, 35.0

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[anchor_year], y=[anchor_value], mode="markers", name="Observed",
                                  marker=dict(size=14, color="black")))
        sub = usg_fc[usg_fc["scenario"] == scenario]
        years = [anchor_year] + sub["year"].tolist()
        values = [anchor_value] + sub["value"].tolist()
        fig.add_trace(go.Scatter(x=years, y=values, mode="lines+markers", name=scenario.title(),
                                  line=dict(color=SCENARIO_COLORS[scenario])))
        fig.add_trace(go.Scatter(x=years, y=[anchor_value] + sub["judgment_ci_upper"].tolist(),
                                  mode="lines", line=dict(width=0), showlegend=False))
        fig.add_trace(go.Scatter(x=years, y=[anchor_value] + sub["judgment_ci_lower"].tolist(),
                                  mode="lines", line=dict(width=0), fill="tonexty",
                                  fillcolor="rgba(42,109,181,0.15)", name="Judgment-based band"))
        fig.update_layout(title="Usage: Digital Payment Adoption Rate forecast", yaxis_title="% of adults 15+")
        st.plotly_chart(fig, width='stretch')

        st.subheader("Key projected milestones")
        st.markdown(
            f"- **2025:** {sub.loc[sub['year']==2025, 'value'].iloc[0]:.1f}%\n"
            f"- **2026:** {sub.loc[sub['year']==2026, 'value'].iloc[0]:.1f}%\n"
            f"- **2027:** {sub.loc[sub['year']==2027, 'value'].iloc[0]:.1f}%\n"
            f"- Growth rate assumption borrowed from ACC_MM_ACCOUNT's 2021-2024 pace: "
            f"**{proxy_organic_growth_rate(df):+.2f}pp/year** (scaled by scenario)"
        )
        st.warning(
            "Usage has only one Findex observation (2024) -- this forecast is anchored plus "
            "assumption-driven, not a fitted statistical trend. Treat it as substantially more "
            "speculative than the Access forecast."
        )
        download_button_for(usg_fc, "Download Usage forecast table (CSV)", "usage_forecast.csv")


# --------------------------------------------------------------------------------------
# Inclusion Projections page
# --------------------------------------------------------------------------------------
def render_projections() -> None:
    st.title("Inclusion Projections & Consortium Q&A")

    scenario = st.select_slider("Scenario", options=["pessimistic", "base", "optimistic"], value="base", key="proj_scenario")

    acc_fc = get_access_forecast(df)
    usg_fc = get_usage_forecast(df)
    acc_2027 = acc_fc.loc[acc_fc["year"] == 2027, f"{scenario}_with_events"].iloc[0]
    usg_2027 = usg_fc.loc[(usg_fc["year"] == 2027) & (usg_fc["scenario"] == scenario), "value"].iloc[0]

    col1, col2 = st.columns(2)
    col1.metric("Access, projected 2027", f"{acc_2027:.1f}%", f"{scenario} scenario, with events")
    col2.metric("Usage, projected 2027", f"{usg_2027:.1f}%", f"{scenario} scenario")

    st.divider()
    st.subheader("Progress toward official targets")
    tgt = targets(df)
    rows = []
    for _, t in tgt.iterrows():
        # GEN_MM_SHARE's own observations are gender="female" by definition (it *is* the female
        # share); every other target indicator here is a gender="all" aggregate. Query the series
        # sorted by date and take the actual current gender for this indicator's series.
        current_gender = "female" if t["indicator_code"] == "GEN_MM_SHARE" else "all"
        current_series = indicator_time_series(df, t["indicator_code"], gender=current_gender)
        if current_series.empty:
            continue
        current_val = current_series["value_numeric"].iloc[-1]
        rows.append({
            "Indicator": t["indicator"], "Target": t["value_numeric"], "Target year": t["observation_date"].year,
            "Current": current_val, "Progress (%)": 100 * current_val / t["value_numeric"],
        })
    target_df = pd.DataFrame(rows)
    fig = px.bar(
        target_df, x="Indicator", y=["Current", "Target"], barmode="group",
        title="Current value vs. official target", labels={"value": "Value", "variable": ""},
    )
    st.plotly_chart(fig, width='stretch')
    st.dataframe(target_df, width='stretch', hide_index=True)

    st.divider()
    st.subheader("Answers to the consortium's key questions")
    with st.expander("What drives financial inclusion in Ethiopia?", expanded=True):
        st.markdown(
            "- **Access** has grown steadily (14%→49% 2011-2024) but decelerated sharply in "
            "2021-2024 (+3pp only), almost entirely driven by **female** account ownership growth "
            "(+5.6pp) while male ownership is nearly flat -- the remaining gender gap is the single "
            "biggest lever left for aggregate Access.\n"
            "- **Usage** proxies (P2P transactions, Telebirr/M-Pesa registrations) have grown "
            "explosively, but this is dominated by **registrations**, not Findex-measured Access "
            "or Usage -- a large registered-vs-surveyed gap exists (107.5M registered mobile money "
            "wallets vs. 9.45% Findex-measured mobile money account rate)."
        )
    with st.expander("How do events (product launches, policy changes, infrastructure) affect inclusion?"):
        st.markdown(
            "- See the **Trends** page (event overlay) and the project's Task 3 notebook for the "
            "full event-indicator association matrix.\n"
            "- Validated against real data: Telebirr's *literature-sourced* Access effect (+15pp) "
            "overstated observed growth by ~5x; it was calibrated down to +3pp to match. "
            "M-Pesa's mobile-money-account effect was much closer to observed without adjustment.\n"
            "- Most Access-side event effects (Fayda ID, foreign bank entry, electrification) are "
            "still **unvalidated** -- they have long lags (24-36 months) and no post-event Findex "
            "data yet."
        )
    with st.expander("How did inclusion change in 2025, and how will it look in 2026-2027?"):
        st.markdown(
            f"- No 2025 Findex survey has occurred (Findex runs every 3 years; 2024 was the latest "
            f"wave) -- 2025 progress is inferred from operator-reported proxies (Telebirr, M-Pesa, "
            f"EthSwitch), not measured directly.\n"
            f"- Projected ({scenario} scenario): Access **{acc_2027:.1f}%** and Usage "
            f"**{usg_2027:.1f}%** by 2027 -- see the **Forecasts** page for the full range across "
            f"scenarios and models, and the confidence-interval / judgment-band caveats."
        )

    st.divider()
    st.caption(
        "Data and methodology: see data/processed/data_enrichment_log.md (Task 1), "
        "notebooks/02_eda.ipynb (Task 2), notebooks/03_event_impact_modeling.ipynb (Task 3), and "
        "notebooks/04_forecasting.ipynb (Task 4) for full detail behind every number on this page."
    )


PAGES = {
    "Overview": render_overview,
    "Trends": render_trends,
    "Forecasts": render_forecasts,
    "Inclusion Projections": render_projections,
}

st.sidebar.title("Ethiopia FI Forecast")
page_names = list(PAGES.keys())
requested_page = st.query_params.get("page", page_names[0])
default_index = page_names.index(requested_page) if requested_page in page_names else 0
selected_page = st.sidebar.radio("Navigate", page_names, index=default_index)
st.query_params["page"] = selected_page
st.sidebar.divider()
st.sidebar.download_button(
    "Download full enriched dataset (CSV)", df.to_csv(index=False), file_name="ethiopia_fi_enriched.csv", mime="text/csv"
)
st.sidebar.caption("10 Academy KAIM 9 -- Week 11 Challenge | Selam Analytics")

PAGES[selected_page]()
