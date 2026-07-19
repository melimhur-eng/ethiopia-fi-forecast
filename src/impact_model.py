"""Task 3: event -> indicator impact modeling.

Turns the `impact_link` catalog into (a) an events x indicators association
matrix and (b) a time-indexed effect series usable as a forecasting input
(Task 4). See notebooks/03_event_impact_modeling.ipynb for the full narrative,
validation against history, and refinement rationale.

Functional form (explicit, documented assumptions -- see the notebook for why):
- An event's effect on an indicator is **zero** until `lag_months` after the
  event date (the lag is "time for the effect to start showing up", not
  "time for it to fully materialize").
- It then **ramps up linearly** over a fixed `ramp_months` window (default 12)
  from 0 to the full signed `impact_estimate`.
- After the ramp, the effect **holds constant** (a permanent level shift) --
  appropriate for adoption-rate indicators, which plateau rather than decay.
- Effects from multiple events on the same indicator are **combined additively**
  -- no interaction/saturation terms are modeled (an explicit simplification).
- `impact_estimate` is signed by `impact_direction` (increase/decrease), read
  defensively (magnitude is taken via `abs()` and re-signed) so the module
  doesn't depend on the raw file already encoding the sign correctly.
"""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd

from src.data_loader import events, impact_links_with_event_details

RAMP_MONTHS_DEFAULT = 12

# Calibration factors applied on top of the sourced impact_estimate when generating
# forecasts (Task 4), *not* when displaying the association matrix (which always shows
# the original, sourced number). See notebooks/03_event_impact_modeling.ipynb Section 4
# ("Refine Your Estimates") for the validation evidence behind each one.
CALIBRATION_FACTORS = {
    # Telebirr -> ACC_OWNERSHIP: a Kenya-literature-based +15pp/12mo estimate implies Access
    # should have been well past 55% by the 2024 survey; observed growth was only +3pp over
    # the full 2021-2024 window. Ethiopia's market nuances (banks already broadly accessible,
    # registered-vs-surveyed gap, gender-gap drag) mean the Kenya M-Pesa transplant overstates
    # the effect by roughly 5x on this pillar. See historical_validation() for the numbers.
    "IMP_0001": 0.20,
}


def signed_effect(row: pd.Series) -> float:
    """Read impact_estimate defensively: magnitude x sign-from-direction."""
    if pd.isna(row["impact_estimate"]):
        return np.nan
    magnitude = abs(float(row["impact_estimate"]))
    direction = str(row["impact_direction"]).strip().lower()
    if direction == "decrease":
        return -magnitude
    if direction in ("increase", "stabilize", "mixed"):
        return magnitude
    raise ValueError(f"Unknown impact_direction: {direction!r}")


def association_matrix(df: pd.DataFrame, indicators: list[str] | None = None) -> pd.DataFrame:
    """Events x indicators matrix of signed impact_estimate (pp or %, per the source record).

    Rows where impact_estimate is null are excluded (see module docstring / notebook: these
    are "definitional" links -- e.g. Telebirr -> its own registered-user count -- where a
    percentage-point magnitude has no baseline to be relative to, rather than a spillover onto
    an existing trend).
    """
    links = impact_links_with_event_details(df).copy()
    links["signed_effect"] = links.apply(signed_effect, axis=1)
    quantified = links.dropna(subset=["signed_effect"])

    evts = events(df)
    if indicators is None:
        indicators = sorted(quantified["related_indicator"].dropna().unique().tolist())

    matrix = (
        quantified.pivot_table(
            index="parent_id", columns="related_indicator", values="signed_effect", aggfunc="sum", fill_value=0.0
        )
        .reindex(index=evts["record_id"].tolist(), columns=indicators, fill_value=0.0)
        .astype(float)
    )
    return matrix


def event_ramp_effect(dates: pd.DatetimeIndex, event_date: pd.Timestamp, lag_months: float,
                       full_effect: float, ramp_months: int = RAMP_MONTHS_DEFAULT) -> np.ndarray:
    """Zero before (event_date + lag), linear ramp to full_effect over ramp_months, then flat."""
    months_since_start = (dates.year - event_date.year) * 12 + (dates.month - event_date.month) - lag_months
    frac = np.clip(months_since_start / ramp_months, 0.0, 1.0)
    return frac * full_effect


def indicator_event_effect_series(
    df: pd.DataFrame,
    indicator_code: str,
    dates: pd.DatetimeIndex,
    enabled_event_ids: Iterable[str] | None = None,
    ramp_months: int = RAMP_MONTHS_DEFAULT,
    apply_calibration: bool = False,
) -> pd.Series:
    """Combined (additive) event effect on one indicator, evaluated at each of `dates`."""
    links = impact_links_with_event_details(df).copy()
    links["signed_effect"] = links.apply(signed_effect, axis=1)
    links = links.dropna(subset=["signed_effect"])
    links = links[links["related_indicator"] == indicator_code]
    if enabled_event_ids is not None:
        links = links[links["parent_id"].isin(set(enabled_event_ids))]

    total = np.zeros(len(dates))
    for _, link in links.iterrows():
        effect = link["signed_effect"]
        if apply_calibration:
            effect *= CALIBRATION_FACTORS.get(link["record_id"], 1.0)
        total += event_ramp_effect(
            dates, link["event_date"], float(link["lag_months"]), effect, ramp_months=ramp_months
        )
    return pd.Series(total, index=dates, name=f"{indicator_code}_event_effect")


def historical_validation(df: pd.DataFrame) -> pd.DataFrame:
    """Compare the model's predicted event contribution against observed change, for indicators
    with both an impact_link and a before/after observation pair (the brief's Telebirr check)."""
    from src.data_loader import observations

    obs = observations(df)
    checks = [
        {
            "label": "Telebirr -> ACC_OWNERSHIP (2021 survey -> 2024 survey)",
            "indicator_code": "ACC_OWNERSHIP",
            "before_date": "2021-12-31", "after_date": "2024-11-29",
            "event_ids": ["EVT_0001"],
        },
        {
            "label": "Telebirr + M-Pesa -> ACC_MM_ACCOUNT (2021 survey -> 2024 survey)",
            "indicator_code": "ACC_MM_ACCOUNT",
            "before_date": "2021-12-31", "after_date": "2024-11-29",
            "event_ids": ["EVT_0001", "EVT_0003"],
        },
    ]

    rows = []
    for check in checks:
        code = check["indicator_code"]
        series = obs[(obs["indicator_code"] == code) & (obs["gender"].fillna("all") == "all")]
        before = series.loc[series["observation_date"] == check["before_date"], "value_numeric"]
        after = series.loc[series["observation_date"] == check["after_date"], "value_numeric"]
        if before.empty or after.empty:
            continue
        observed_change = float(after.iloc[0]) - float(before.iloc[0])

        dates = pd.DatetimeIndex([check["before_date"], check["after_date"]])
        for calibrated in (False, True):
            effect_series = indicator_event_effect_series(
                df, code, dates, enabled_event_ids=check["event_ids"], apply_calibration=calibrated
            )
            predicted_change = float(effect_series.iloc[1] - effect_series.iloc[0])
            rows.append({
                "check": check["label"],
                "calibrated": calibrated,
                "observed_change_pp": observed_change,
                "model_predicted_change_pp": predicted_change,
                "gap_pp": predicted_change - observed_change,
            })
    return pd.DataFrame(rows)
