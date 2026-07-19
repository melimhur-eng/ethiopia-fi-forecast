"""Reusable data-prep helpers for exploratory analysis (Task 2) and the dashboard.

Kept separate from plotting code: these functions return tidy DataFrames that
notebooks can plot with matplotlib/seaborn and the Streamlit dashboard can plot
with plotly, without duplicating the underlying pandas logic (or its edge cases,
like Ethiopia's very sparse -- 1-5 point -- indicator series) in two places.
"""
from __future__ import annotations

import pandas as pd

from src.data_loader import observations


def temporal_coverage(df: pd.DataFrame) -> pd.DataFrame:
    """Indicator x year observation counts, for a coverage heatmap."""
    obs = observations(df).copy()
    obs["year"] = obs["observation_date"].dt.year
    coverage = (
        obs.pivot_table(index="indicator_code", columns="year", values="record_id", aggfunc="count", fill_value=0)
        .astype(int)
    )
    return coverage.sort_index()


def confidence_distribution(df: pd.DataFrame) -> pd.DataFrame:
    """Count of records per record_type x confidence level."""
    return (
        df.pivot_table(index="record_type", columns="confidence", values="record_id", aggfunc="count", fill_value=0)
        .astype(int)
    )


def indicator_time_series(df: pd.DataFrame, indicator_code: str, gender: str = "all", location: str = "national") -> pd.DataFrame:
    """A single indicator's (year, value) series with period-over-period growth."""
    obs = observations(df)
    mask = (obs["indicator_code"] == indicator_code) & (obs["gender"].fillna("all") == gender)
    if "location" in obs.columns:
        mask &= obs["location"].fillna("national") == location
    series = obs.loc[mask, ["observation_date", "value_numeric"]].sort_values("observation_date").reset_index(drop=True)
    series["year"] = series["observation_date"].dt.year
    series["pp_change"] = series["value_numeric"].diff()
    series["years_elapsed"] = series["year"].diff()
    series["annualized_pp_per_year"] = series["pp_change"] / series["years_elapsed"]
    return series


def gender_gap_trend(df: pd.DataFrame, indicator_code: str = "ACC_OWNERSHIP") -> pd.DataFrame:
    """Male/female levels and the implied gap, for every year both are observed."""
    obs = observations(df)
    sub = obs[(obs["indicator_code"] == indicator_code) & (obs["gender"].isin(["male", "female"]))].copy()
    sub["year"] = sub["observation_date"].dt.year
    wide = sub.pivot_table(index="year", columns="gender", values="value_numeric", aggfunc="mean")
    wide = wide.dropna(subset=["male", "female"], how="all")
    if {"male", "female"}.issubset(wide.columns):
        wide["gap_pp"] = wide["male"] - wide["female"]
    return wide.reset_index()


def indicator_year_matrix(df: pd.DataFrame, gender: str = "all", location: str = "national") -> pd.DataFrame:
    """Wide year x indicator_code matrix (national, all-gender observations only), for correlation analysis."""
    obs = observations(df)
    mask = (obs["gender"].fillna("all") == gender) & (obs["location"].fillna("national") == location)
    sub = obs.loc[mask].copy()
    sub["year"] = sub["observation_date"].dt.year
    matrix = sub.pivot_table(index="year", columns="indicator_code", values="value_numeric", aggfunc="mean")
    return matrix


def pairwise_correlations(matrix: pd.DataFrame, min_overlap: int = 3) -> pd.DataFrame:
    """Pairwise Pearson correlation between indicator columns with >= min_overlap shared years.

    Ethiopia's series are extremely sparse (most indicators have 1-2 points), so a naive
    ``.corr()`` over the full year x indicator matrix is mostly undefined or based on only 2
    points (perfectly correlated by construction). This restricts to pairs with enough shared,
    non-null years to be a minimally meaningful correlation.
    """
    cols = matrix.columns
    rows = []
    for i, a in enumerate(cols):
        for b in cols[i + 1 :]:
            pair = matrix[[a, b]].dropna()
            if len(pair) >= min_overlap:
                corr = pair[a].corr(pair[b])
                rows.append({"indicator_a": a, "indicator_b": b, "n_shared_years": len(pair), "correlation": corr})
    columns = ["indicator_a", "indicator_b", "n_shared_years", "correlation"]
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows, columns=columns).sort_values("correlation", ascending=False).reset_index(drop=True)


def events_timeline(df: pd.DataFrame) -> pd.DataFrame:
    """Events sorted chronologically, for a timeline plot."""
    from src.data_loader import events

    evts = events(df).sort_values("observation_date").reset_index(drop=True)
    return evts[["record_id", "category", "indicator", "observation_date", "confidence"]]
