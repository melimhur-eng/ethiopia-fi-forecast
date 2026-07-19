import pandas as pd

from src.data_loader import ENRICHED_DATA_PATH, load_unified_data
from src.eda import (
    confidence_distribution,
    events_timeline,
    gender_gap_trend,
    indicator_time_series,
    indicator_year_matrix,
    pairwise_correlations,
    temporal_coverage,
)

DF = load_unified_data(ENRICHED_DATA_PATH)


def test_temporal_coverage_counts_match_observation_count():
    coverage = temporal_coverage(DF)
    assert coverage.values.sum() == (DF["record_type"] == "observation").sum()


def test_confidence_distribution_covers_all_record_types():
    dist = confidence_distribution(DF)
    assert set(dist.index) == set(DF["record_type"].unique())


def test_account_ownership_series_spans_2011_to_2024():
    series = indicator_time_series(DF, "ACC_OWNERSHIP")
    assert series["year"].min() == 2011
    assert series["year"].max() == 2024
    assert len(series) == 5


def test_gender_gap_trend_has_positive_male_minus_female_gap():
    trend = gender_gap_trend(DF, "ACC_OWNERSHIP")
    assert (trend["gap_pp"] > 0).all()


def test_pairwise_correlations_respects_min_overlap():
    matrix = indicator_year_matrix(DF)
    corr = pairwise_correlations(matrix, min_overlap=2)
    assert (corr["n_shared_years"] >= 2).all()
    assert corr["correlation"].between(-1.0, 1.0).all()


def test_pairwise_correlations_handles_no_qualifying_pairs():
    matrix = indicator_year_matrix(DF)
    corr = pairwise_correlations(matrix, min_overlap=1000)
    assert corr.empty
    assert list(corr.columns) == ["indicator_a", "indicator_b", "n_shared_years", "correlation"]


def test_events_timeline_is_sorted_chronologically():
    timeline = events_timeline(DF)
    assert timeline["observation_date"].is_monotonic_increasing
    assert len(timeline) == (DF["record_type"] == "event").sum()
