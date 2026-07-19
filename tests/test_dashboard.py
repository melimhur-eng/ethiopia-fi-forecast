"""Smoke tests for the Streamlit dashboard using Streamlit's AppTest framework.

These drive the actual app script (no mocking) and assert it runs without raising --
the closest thing to "opening it in a browser" available in a headless test environment.
"""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def _run(timeout: int = 30) -> AppTest:
    at = AppTest.from_file(APP_PATH, default_timeout=timeout)
    at.run()
    assert not at.exception, f"Unhandled exception on initial load: {at.exception}"
    return at


def test_overview_page_loads_without_error():
    at = _run()
    assert at.title[0].value.startswith("Ethiopia Financial Inclusion")


def test_trends_page_loads_and_indicator_selector_works():
    at = _run()
    at.sidebar.radio[0].set_value("Trends").run()
    assert not at.exception
    # switch to a single-observation indicator to exercise the "only one observation" branch
    select = at.selectbox[0]
    if "ENB_LITERACY" in select.options:
        select.set_value("ENB_LITERACY").run()
        assert not at.exception


def test_forecasts_page_all_pillar_model_scenario_combinations():
    at = _run()
    at.sidebar.radio[0].set_value("Forecasts").run()
    assert not at.exception

    pillar_radio = at.radio[0]
    model_radio = at.radio[1]
    scenario_slider = at.select_slider[0]

    for pillar in pillar_radio.options:
        for model in model_radio.options:
            for scenario in scenario_slider.options:
                pillar_radio.set_value(pillar)
                model_radio.set_value(model)
                scenario_slider.set_value(scenario)
                at.run()
                assert not at.exception, f"Failed for {pillar=} {model=} {scenario=}: {at.exception}"


def test_inclusion_projections_page_loads_without_error():
    at = _run()
    at.sidebar.radio[0].set_value("Inclusion Projections").run()
    assert not at.exception


def test_target_progress_table_uses_latest_observation_not_first_row():
    """Regression test: the target-progress table must show the chronologically latest
    observation (e.g. ACC_OWNERSHIP = 49%, 2024) as "Current", not whichever row happens to be
    physically last/first in the underlying CSV (e.g. the 2011 = 14% row, added by a later
    enrichment append)."""
    at = _run()
    at.sidebar.radio[0].set_value("Inclusion Projections").run()
    target_df = at.dataframe[0].value
    acc_row = target_df[target_df["Indicator"] == "Account Ownership Rate"].iloc[0]
    assert acc_row["Current"] == 49.0
