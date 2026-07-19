"""Loading and splitting helpers for the unified Ethiopia FI schema.

The unified CSV stores four record types in one table (see data/raw/SCHEMA_README.md):
observation, event, impact_link, target. This module centralizes the logic for
loading that table and slicing it into the views each notebook/page needs, so the
same rules (e.g. how impact_links join back to events) aren't duplicated everywhere.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
RAW_DATA_PATH = REPO_ROOT / "data" / "raw" / "ethiopia_fi_unified_data.csv"
REFERENCE_CODES_PATH = REPO_ROOT / "data" / "raw" / "reference_codes.csv"
ENRICHED_DATA_PATH = REPO_ROOT / "data" / "processed" / "ethiopia_fi_enriched.csv"

DATE_COLUMNS = ["observation_date", "period_start", "period_end", "collection_date"]


def load_unified_data(path: Path | str = RAW_DATA_PATH) -> pd.DataFrame:
    """Load the unified schema CSV with dates parsed."""
    df = pd.read_csv(path)
    for col in DATE_COLUMNS:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col], errors="coerce", format="mixed")
    return df


def load_reference_codes(path: Path | str = REFERENCE_CODES_PATH) -> pd.DataFrame:
    return pd.read_csv(path)


def load_enriched_data(path: Path | str = ENRICHED_DATA_PATH) -> pd.DataFrame:
    """Load Task 1's enriched output, falling back to the raw starter dataset."""
    p = Path(path)
    if p.exists():
        return load_unified_data(p)
    return load_unified_data()


def observations(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["record_type"] == "observation"].copy()


def events(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["record_type"] == "event"].copy()


def impact_links(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["record_type"] == "impact_link"].copy()


def targets(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["record_type"] == "target"].copy()


def impact_links_with_event_details(df: pd.DataFrame) -> pd.DataFrame:
    """impact_link rows joined to their parent event's details via parent_id."""
    links = impact_links(df)
    evts = events(df)[
        ["record_id", "category", "indicator", "indicator_code", "observation_date", "source_name"]
    ].rename(
        columns={
            "record_id": "event_record_id",
            "category": "event_category",
            "indicator": "event_name",
            "indicator_code": "event_code",
            "observation_date": "event_date",
            "source_name": "event_source",
        }
    )
    return links.merge(evts, left_on="parent_id", right_on="event_record_id", how="left")


def indicator_series(df: pd.DataFrame, indicator_code: str, gender: str = "all", location: str = "national") -> pd.DataFrame:
    """A single indicator's observation time series, sorted by date."""
    obs = observations(df)
    mask = obs["indicator_code"] == indicator_code
    if "gender" in obs.columns:
        mask &= obs["gender"].fillna("all") == gender
    if "location" in obs.columns:
        mask &= obs["location"].fillna("national") == location
    out = obs[mask].sort_values("observation_date").reset_index(drop=True)
    return out
