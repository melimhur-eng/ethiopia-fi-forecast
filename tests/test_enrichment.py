import pandas as pd

from src.data_loader import RAW_DATA_PATH, load_unified_data
from src.enrichment import (
    NEW_EVENTS,
    NEW_IMPACT_LINKS,
    NEW_OBSERVATIONS,
    UNIFIED_COLUMNS,
    build_enriched_dataset,
)


def test_enriched_dataset_is_a_strict_superset_of_the_raw_dataset():
    raw = load_unified_data(RAW_DATA_PATH)
    enriched = build_enriched_dataset()
    assert len(enriched) == len(raw) + len(NEW_OBSERVATIONS) + len(NEW_EVENTS) + len(NEW_IMPACT_LINKS)
    assert set(raw["record_id"]) <= set(enriched["record_id"])


def test_new_record_ids_are_unique_and_unused():
    raw = load_unified_data(RAW_DATA_PATH)
    new_ids = [r["record_id"] for r in NEW_OBSERVATIONS + NEW_EVENTS + NEW_IMPACT_LINKS]
    assert len(new_ids) == len(set(new_ids)), "duplicate record_id among new records"
    assert not (set(new_ids) & set(raw["record_id"])), "new record_id collides with an existing one"


def test_new_events_have_no_pillar():
    for row in NEW_EVENTS:
        assert row.get("pillar") in (None, "", pd.NA)


def test_new_observations_and_impact_links_have_a_pillar():
    for row in NEW_OBSERVATIONS + NEW_IMPACT_LINKS:
        assert row.get("pillar")


def test_new_impact_links_reference_a_parent_event_in_the_dataset():
    enriched = build_enriched_dataset()
    event_ids = set(enriched.loc[enriched["record_type"] == "event", "record_id"])
    for row in NEW_IMPACT_LINKS:
        assert row["parent_id"] in event_ids


def test_enriched_dataset_matches_unified_column_schema():
    enriched = build_enriched_dataset()
    assert list(enriched.columns) == UNIFIED_COLUMNS
