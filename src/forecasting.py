"""Task 4: forecasting Access and Usage, 2025-2027.

Two forecasting situations, handled differently because the data supports them
differently (see notebooks/04_forecasting.ipynb for the full reasoning):

- **Access** (`ACC_OWNERSHIP`): 5 Findex points, 2011-2024. Enough to fit a trend
  (log-linear, since percentage growth plausibly slows as it approaches a ceiling
  -- see Forecasting_Limited_Data.ipynb) with a real (if wide) confidence interval,
  then layer the Task 3 event-effect model and optimistic/base/pessimistic
  scenarios on top.
- **Usage** (`USG_DIGITAL_PAYMENT`): only **one** Findex point (2024 = 35%) exists
  -- there is no baseline trend to fit at all (a 2-point minimum is required for
  any slope, and even 2 points would give a zero-residual, degenerate CI). The
  forecast is instead anchored on the single observed point plus the Task 3
  event-effect model, with scenario multipliers applied to the event effects
  (since there's no trend slope to scale) and explicitly wide, judgment-based
  uncertainty bands rather than a statistically fitted CI.
"""
from __future__ import annotations

from typing import Iterable

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.impact_model import indicator_event_effect_series

SCENARIO_SLOPE_MULTIPLIERS = {"optimistic": 1.25, "base": 1.00, "pessimistic": 0.70}
SCENARIO_EVENT_MULTIPLIERS = {"optimistic": 1.25, "base": 1.00, "pessimistic": 0.70}


def fit_log_linear_trend(series: pd.DataFrame, base_year: int | None = None):
    """Fit value ~ const + b*log(year - base_year) via OLS. `series` needs year/value_numeric cols.

    Returns (fitted_results, base_year). base_year defaults to one year before the first
    observation (matches Forecasting_Limited_Data.ipynb's convention, avoids log(0)).
    """
    series = series.sort_values("year")
    if base_year is None:
        base_year = int(series["year"].min()) - 1
    log_years = np.log(series["year"] - base_year)
    X = sm.add_constant(log_years)
    model = sm.OLS(series["value_numeric"], X).fit()
    return model, base_year


def predict_log_linear(model, base_year: int, years: Iterable[int], alpha: float = 0.05) -> pd.DataFrame:
    """Point forecast + (alpha) confidence interval half-width for each year, from the fitted OLS fit.

    Only `ols_ci_halfwidth` is meant to be used downstream (as an uncertainty magnitude applied
    around the anchored scenario forecast -- see access_forecast). The raw (unanchored) OLS mean
    is *not* returned as "the" forecast: fit through all 5 historical points, it can sit below the
    most recent observation when recent growth has decelerated (exactly what Task 2 found for
    2021-2024), which reads as a nonsensical "forecast below last-observed-value" if shown as a
    standalone line. The anchored scenario lines in scenario_trend_forecast are the ones actually
    displayed as the trend forecast.
    """
    years = list(years)
    log_years = np.log(np.array(years) - base_year)
    X_new = sm.add_constant(log_years, has_constant="add")
    pred = model.get_prediction(X_new)
    summary = pred.summary_frame(alpha=alpha)
    return pd.DataFrame({
        "year": years,
        "ols_unanchored_mean": summary["mean"].to_numpy(),
        "ols_ci_halfwidth": ((summary["mean_ci_upper"] - summary["mean_ci_lower"]) / 2).to_numpy(),
    })


def scenario_trend_forecast(
    series: pd.DataFrame, forecast_years: Iterable[int],
    slope_multipliers: dict[str, float] = SCENARIO_SLOPE_MULTIPLIERS,
) -> pd.DataFrame:
    """Optimistic/base/pessimistic log-linear trend forecasts, anchored to the last observation.

    Mirrors Forecasting_Limited_Data.ipynb: each scenario re-scales the fitted log-linear slope,
    then re-solves the intercept so the scenario line passes exactly through the last observed
    point (so all three scenarios agree with history and only diverge going forward).
    """
    model, base_year = fit_log_linear_trend(series)
    last_row = series.sort_values("year").iloc[-1]
    last_log_year = np.log(last_row["year"] - base_year)

    rows = []
    for scenario, mult in slope_multipliers.items():
        slope = model.params.iloc[1] * mult
        intercept = last_row["value_numeric"] - slope * last_log_year
        for year in forecast_years:
            value = intercept + slope * np.log(year - base_year)
            rows.append({"year": year, "scenario": scenario, "value": value})
    return pd.DataFrame(rows)


def access_forecast(
    df: pd.DataFrame, forecast_years: Iterable[int] = (2025, 2026, 2027),
    indicator_code: str = "ACC_OWNERSHIP", apply_event_effects: bool = True, apply_calibration: bool = True,
) -> pd.DataFrame:
    """Full Access forecast table: trend + CI, scenarios, and event-augmented scenarios."""
    from src.data_loader import indicator_series

    obs = indicator_series(df, indicator_code)
    series = pd.DataFrame({"year": obs["observation_date"].dt.year, "value_numeric": obs["value_numeric"]})

    model, base_year = fit_log_linear_trend(series)
    forecast_years = list(forecast_years)
    trend = predict_log_linear(model, base_year, forecast_years)
    scenarios = scenario_trend_forecast(series, forecast_years)

    scenario_wide = scenarios.pivot(index="year", columns="scenario", values="value").reset_index()
    out = scenario_wide.merge(trend, on="year")
    # CI band applied around the anchored "base" scenario (not the raw unanchored OLS mean --
    # see predict_log_linear docstring), so uncertainty width is real but the line itself stays
    # continuous with the last observed value.
    out["base_ci_lower"] = out["base"] - out["ols_ci_halfwidth"]
    out["base_ci_upper"] = out["base"] + out["ols_ci_halfwidth"]

    if apply_event_effects:
        dates = pd.to_datetime([f"{y}-12-31" for y in forecast_years])
        event_effect = indicator_event_effect_series(
            df, indicator_code, dates, apply_calibration=apply_calibration
        ).to_numpy()
        out["event_effect"] = event_effect
        for scenario, mult in SCENARIO_EVENT_MULTIPLIERS.items():
            out[f"{scenario}_with_events"] = out[scenario] + event_effect * mult
    return out


def proxy_organic_growth_rate(df: pd.DataFrame, proxy_indicator_code: str = "ACC_MM_ACCOUNT") -> float:
    """Annualized pp/year growth borrowed from a related multi-point indicator.

    USG_DIGITAL_PAYMENT itself has only one observation (2024) -- not enough to derive its own
    pace of change. ACC_MM_ACCOUNT (mobile money account rate) has two points (2021, 2024) and is
    the closest available Usage-adjacent series with a real trend; its annualized pace is used as
    a documented proxy assumption for "how fast is Ethiopia's digital-finance usage moving",
    explicitly flagged as a cross-indicator borrow, not a property of USG_DIGITAL_PAYMENT itself.
    """
    from src.eda import indicator_time_series

    series = indicator_time_series(df, proxy_indicator_code)
    return float(series["annualized_pp_per_year"].dropna().iloc[-1])


def usage_forecast(
    df: pd.DataFrame, forecast_years: Iterable[int] = (2025, 2026, 2027),
    indicator_code: str = "USG_DIGITAL_PAYMENT", anchor_year: int = 2024, anchor_value: float | None = None,
    apply_calibration: bool = True, organic_growth_pp_per_year: float | None = None,
    judgment_band_pp: dict[str, float] | None = None,
) -> pd.DataFrame:
    """Usage forecast: single-point anchor + a borrowed organic-growth rate + event effects.

    No trend can be fit to USG_DIGITAL_PAYMENT itself (only 1 observation -- see module
    docstring), so growth is driven by `organic_growth_pp_per_year` (see
    proxy_organic_growth_rate) plus any applicable Task 3 event effects, both scaled by the
    scenario multiplier. `judgment_band_pp` is a widening, judgment-based (not statistically
    fitted) uncertainty band on top, since a real confidence interval cannot be estimated from a
    single observation.
    """
    from src.data_loader import indicator_series

    if anchor_value is None:
        obs = indicator_series(df, indicator_code)
        anchor_row = obs[obs["observation_date"].dt.year == anchor_year]
        anchor_value = float(anchor_row["value_numeric"].iloc[0])

    if organic_growth_pp_per_year is None:
        organic_growth_pp_per_year = proxy_organic_growth_rate(df)

    if judgment_band_pp is None:
        # Widens by 3pp per year-ahead of the anchor -- a deliberately wide, explicitly
        # judgment-based (not fitted) band reflecting the single-point baseline.
        judgment_band_pp = {str(y): 3.0 * (y - anchor_year) for y in forecast_years}

    forecast_years = list(forecast_years)
    dates = pd.to_datetime([f"{y}-12-31" for y in forecast_years])
    event_effect = indicator_event_effect_series(df, indicator_code, dates, apply_calibration=apply_calibration)

    rows = []
    for year, effect in zip(forecast_years, event_effect.to_numpy()):
        band = judgment_band_pp[str(year)]
        years_ahead = year - anchor_year
        for scenario, mult in SCENARIO_EVENT_MULTIPLIERS.items():
            organic_growth = organic_growth_pp_per_year * mult * years_ahead
            value = anchor_value + organic_growth + effect * mult
            rows.append({
                "year": year, "scenario": scenario, "value": value,
                "organic_growth_pp": organic_growth, "event_effect_pp": effect * mult,
                "judgment_ci_lower": value - band, "judgment_ci_upper": value + band,
            })
    return pd.DataFrame(rows)
