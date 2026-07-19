import pandas as pd
import pytest

from src.data_loader import ENRICHED_DATA_PATH, load_unified_data
from src.forecasting import (
    access_forecast,
    fit_log_linear_trend,
    proxy_organic_growth_rate,
    scenario_trend_forecast,
    usage_forecast,
)

DF = load_unified_data(ENRICHED_DATA_PATH)


def test_fit_log_linear_trend_runs_on_the_access_series():
    from src.data_loader import indicator_series

    obs = indicator_series(DF, "ACC_OWNERSHIP")
    series = pd.DataFrame({"year": obs["observation_date"].dt.year, "value_numeric": obs["value_numeric"]})
    model, base_year = fit_log_linear_trend(series)
    assert base_year == series["year"].min() - 1
    assert model.nobs == 5


def test_scenario_trend_forecast_orders_scenarios_optimistic_above_pessimistic():
    from src.data_loader import indicator_series

    obs = indicator_series(DF, "ACC_OWNERSHIP")
    series = pd.DataFrame({"year": obs["observation_date"].dt.year, "value_numeric": obs["value_numeric"]})
    forecasts = scenario_trend_forecast(series, [2027])
    wide = forecasts.set_index("scenario")["value"]
    assert wide["optimistic"] > wide["base"] > wide["pessimistic"]


def test_scenarios_agree_with_last_observation_in_the_anchor_year():
    from src.data_loader import indicator_series

    obs = indicator_series(DF, "ACC_OWNERSHIP")
    last_year = int(obs["observation_date"].dt.year.max())
    last_value = float(obs["value_numeric"].iloc[-1])
    series = pd.DataFrame({"year": obs["observation_date"].dt.year, "value_numeric": obs["value_numeric"]})
    forecasts = scenario_trend_forecast(series, [last_year])
    for value in forecasts["value"]:
        assert value == pytest.approx(last_value, abs=1e-9)


def test_access_forecast_scenarios_are_monotonic_across_years_in_base_case():
    forecast = access_forecast(DF, forecast_years=[2025, 2026, 2027])
    assert forecast["base"].is_monotonic_increasing
    assert (forecast["base_ci_upper"] > forecast["base"]).all()
    assert (forecast["base_ci_lower"] < forecast["base"]).all()


def test_access_forecast_event_augmented_scenarios_are_at_least_the_baseline():
    forecast = access_forecast(DF, forecast_years=[2025, 2026, 2027])
    # Event effects on ACC_OWNERSHIP are all non-negative in this dataset (see association matrix).
    assert (forecast["base_with_events"] >= forecast["base"]).all()


def test_proxy_organic_growth_rate_is_positive():
    rate = proxy_organic_growth_rate(DF)
    assert rate > 0


def test_usage_forecast_scenarios_ordered_and_anchor_consistent():
    forecast = usage_forecast(DF, forecast_years=[2025, 2026, 2027])
    for year in [2025, 2026, 2027]:
        sub = forecast[forecast["year"] == year].set_index("scenario")["value"]
        assert sub["optimistic"] >= sub["base"] >= sub["pessimistic"]
    # All scenarios should grow relative to the 2024 anchor (35%) given a positive organic growth rate.
    assert (forecast["value"] > 35.0).all()
