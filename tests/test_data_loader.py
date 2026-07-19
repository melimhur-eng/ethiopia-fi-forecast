from src.data_loader import (
    RAW_DATA_PATH,
    events,
    impact_links,
    impact_links_with_event_details,
    load_reference_codes,
    load_unified_data,
    observations,
    targets,
)


def test_raw_dataset_loads_and_has_expected_record_types():
    df = load_unified_data(RAW_DATA_PATH)
    assert df.shape[0] == 57
    assert set(df["record_type"].unique()) == {"observation", "event", "impact_link", "target"}


def test_events_have_no_pillar_assigned():
    df = load_unified_data(RAW_DATA_PATH)
    evts = events(df)
    assert evts["pillar"].isna().all()


def test_observations_and_targets_have_pillar_assigned():
    df = load_unified_data(RAW_DATA_PATH)
    for view in (observations(df), targets(df)):
        assert view["pillar"].notna().all()


def test_impact_links_join_to_events_without_dropping_rows():
    df = load_unified_data(RAW_DATA_PATH)
    links = impact_links(df)
    joined = impact_links_with_event_details(df)
    assert len(joined) == len(links)
    assert joined["event_record_id"].notna().all()


def test_reference_codes_cover_record_type_values():
    df = load_unified_data(RAW_DATA_PATH)
    ref = load_reference_codes()
    valid_record_types = set(ref.loc[ref["field"] == "record_type", "code"])
    assert set(df["record_type"].unique()) <= valid_record_types
