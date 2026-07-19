import numpy as np
import pandas as pd
import pytest

from src.data_loader import ENRICHED_DATA_PATH, load_unified_data
from src.impact_model import (
    association_matrix,
    event_ramp_effect,
    historical_validation,
    indicator_event_effect_series,
    signed_effect,
)

DF = load_unified_data(ENRICHED_DATA_PATH)


def test_signed_effect_flips_sign_for_decrease_regardless_of_stored_sign():
    increase_row = pd.Series({"impact_estimate": 10.0, "impact_direction": "increase"})
    decrease_row = pd.Series({"impact_estimate": -10.0, "impact_direction": "decrease"})
    decrease_row_positive_stored = pd.Series({"impact_estimate": 10.0, "impact_direction": "decrease"})
    assert signed_effect(increase_row) == 10.0
    assert signed_effect(decrease_row) == -10.0
    assert signed_effect(decrease_row_positive_stored) == -10.0


def test_signed_effect_is_nan_when_impact_estimate_missing():
    row = pd.Series({"impact_estimate": np.nan, "impact_direction": "increase"})
    assert pd.isna(signed_effect(row))


def test_association_matrix_excludes_null_estimate_links():
    matrix = association_matrix(DF)
    # IMP_0002 (Telebirr -> USG_TELEBIRR_USERS) has a null impact_estimate and should not
    # contribute a column/value for that indicator via EVT_0001.
    assert "USG_TELEBIRR_USERS" not in matrix.columns
    assert matrix.loc["EVT_0001", "ACC_OWNERSHIP"] == 15.0


def test_event_ramp_effect_is_zero_before_lag_and_full_after_ramp():
    event_date = pd.Timestamp("2021-05-17")
    dates = pd.DatetimeIndex(["2021-05-17", "2022-11-17", "2023-05-17"])
    effect = event_ramp_effect(dates, event_date, lag_months=12, full_effect=15.0, ramp_months=12)
    assert effect[0] == 0.0  # before lag
    assert effect[-1] == 15.0  # lag (12mo) + full ramp (12mo) = 24mo elapsed
    assert 0.0 < effect[1] < 15.0  # partway through the ramp (18mo elapsed = 6mo into the ramp)


def test_indicator_event_effect_series_combines_multiple_events_additively():
    dates = pd.DatetimeIndex(["2026-01-01"])
    combined = indicator_event_effect_series(DF, "ACC_OWNERSHIP", dates)
    individual_total = 0.0
    for event_id in ["EVT_0001", "EVT_0004", "EVT_0011", "EVT_0012"]:
        individual_total += indicator_event_effect_series(
            DF, "ACC_OWNERSHIP", dates, enabled_event_ids=[event_id]
        ).iloc[0]
    assert combined.iloc[0] == pytest.approx(individual_total)


def test_historical_validation_calibration_reduces_the_telebirr_gap():
    results = historical_validation(DF)
    telebirr_check = results[results["check"].str.startswith("Telebirr -> ACC_OWNERSHIP")]
    uncalibrated_gap = telebirr_check.loc[~telebirr_check["calibrated"], "gap_pp"].iloc[0]
    calibrated_gap = telebirr_check.loc[telebirr_check["calibrated"], "gap_pp"].iloc[0]
    assert abs(calibrated_gap) < abs(uncalibrated_gap)
