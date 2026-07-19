"""Task 1 dataset enrichment.

Adds new, independently-sourced observations, events and impact_links to the
starter dataset, following the same unified schema (see data/raw/SCHEMA_README.md).
Every new record is documented in data/processed/data_enrichment_log.md with its
source_url, original_text, confidence and collection metadata.

Rationale for what was added (ties back to the Additional Data Points Guide):
- Gender-disaggregated Account Ownership (Sheet C: gender gap is a key enabler/proxy
  dimension) lets Task 2/3 analyze the gender gap directly instead of only the
  pre-computed gap statistic.
- The literal Global Findex "Usage" indicators (made/received a digital payment,
  received wages into an account) were missing from the starter set even though the
  challenge brief defines Usage as exactly this indicator - without it there is no
  historical series to forecast Usage against.
- Registered-vs-surveyed mobile money accounts captures the Ethiopia-specific
  "market nuance" (Sheet D) that supply-side registration counts vastly exceed
  Findex's demand-side survey estimate.
- Electricity access, adult literacy and mobile/smartphone ownership are the
  "indirect / enabler" proxy variables from Sheet C, useful as leading indicators.
- Two new events (bank sector liberalization, electrification program) that are
  documented, dated developments not in the original 10-event catalog, each with
  an evidence-based (low-confidence, long-lag) impact_link on Access.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_loader import ENRICHED_DATA_PATH, RAW_DATA_PATH, load_unified_data

COLLECTED_BY = "Anwar"
COLLECTION_DATE = "2026-07-19"

UNIFIED_COLUMNS = [
    "record_id", "parent_id", "record_type", "category", "pillar", "indicator",
    "indicator_code", "indicator_direction", "value_numeric", "value_text",
    "value_type", "unit", "observation_date", "period_start", "period_end",
    "fiscal_year", "gender", "location", "region", "source_name", "source_type",
    "source_url", "confidence", "related_indicator", "relationship_type",
    "impact_direction", "impact_magnitude", "impact_estimate", "lag_months",
    "evidence_basis", "comparable_country", "collected_by", "collection_date",
    "original_text", "notes",
]

_COMMON = {"collected_by": COLLECTED_BY, "collection_date": COLLECTION_DATE}

NEW_OBSERVATIONS = [
    {
        "record_id": "REC_0034", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Account Ownership Rate", "indicator_code": "ACC_OWNERSHIP",
        "indicator_direction": "higher_better", "value_numeric": 48.0, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2021-12-31", "gender": "male", "location": "national",
        "source_name": "World Bank Global Findex 2021 (gender breakdown)", "source_type": "news",
        "source_url": "https://shega.co/news/the-numbers-dont-lie-ethiopias-gender-gap-in-digital-financial-services-runs-deep",
        "confidence": "medium",
        "original_text": "only 35% of women in Ethiopia have access to formal financial services, compared to 48% of men",
        "notes": "Secondary source (Shega, summarizing World Bank Global Findex 2021). Could not independently "
                 "verify against the primary World Bank Gender Data Portal table (country-level tables not "
                 "directly retrievable); implies a 13pp gap, which differs from the pre-existing GEN_GAP_ACC "
                 "record of 20pp for 2021 -- flagged as a data-quality discrepancy across sources, not resolved.",
    },
    {
        "record_id": "REC_0035", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Account Ownership Rate", "indicator_code": "ACC_OWNERSHIP",
        "indicator_direction": "higher_better", "value_numeric": 35.0, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2021-12-31", "gender": "female", "location": "national",
        "source_name": "World Bank Global Findex 2021 (gender breakdown)", "source_type": "news",
        "source_url": "https://shega.co/news/the-numbers-dont-lie-ethiopias-gender-gap-in-digital-financial-services-runs-deep",
        "confidence": "medium",
        "original_text": "only 35% of women in Ethiopia have access to formal financial services, compared to 48% of men",
        "notes": "See notes on REC_0034 (same source/caveat, paired male/female figures for the same survey wave).",
    },
    {
        "record_id": "REC_0036", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Account Ownership Rate", "indicator_code": "ACC_OWNERSHIP",
        "indicator_direction": "higher_better", "value_numeric": 56.53, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2024-11-29", "gender": "male", "location": "national",
        "source_name": "World Bank Gender Data Portal (Global Findex 2024)", "source_type": "research",
        "source_url": "https://genderdata.worldbank.org/en/indicator/fx-own-totl-zs",
        "confidence": "medium",
        "original_text": "Women in Ethiopia (41.62%) have notably lower ownership rates than men (56.53%) in 2024",
        "notes": "Retrieved via search summary of the World Bank Gender Data Portal indicator page (direct table "
                 "not fetchable in this session); implies a ~15pp gender gap, vs. the pre-existing GEN_GAP_ACC "
                 "record of 18pp for 2024 (GSMA) -- another cross-source discrepancy, documented not resolved.",
    },
    {
        "record_id": "REC_0037", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Account Ownership Rate", "indicator_code": "ACC_OWNERSHIP",
        "indicator_direction": "higher_better", "value_numeric": 41.62, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2024-11-29", "gender": "female", "location": "national",
        "source_name": "World Bank Gender Data Portal (Global Findex 2024)", "source_type": "research",
        "source_url": "https://genderdata.worldbank.org/en/indicator/fx-own-totl-zs",
        "confidence": "medium",
        "original_text": "Women in Ethiopia (41.62%) have notably lower ownership rates than men (56.53%) in 2024",
        "notes": "See notes on REC_0036.",
    },
    {
        "record_id": "REC_0038", "record_type": "observation", "pillar": "USAGE",
        "indicator": "Digital Payment Adoption Rate", "indicator_code": "USG_DIGITAL_PAYMENT",
        "indicator_direction": "higher_better", "value_numeric": 35.0, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2024-11-29", "gender": "all", "location": "national",
        "source_name": "Global Findex 2024", "source_type": "survey",
        "source_url": "https://www.worldbank.org/en/publication/globalfindex",
        "confidence": "high",
        "original_text": "Made or received digital payment: ~35%",
        "notes": "This is the literal Global Findex 'Usage' pillar indicator named in the challenge brief "
                 "(the starter dataset only had proxy usage indicators -- P2P/ATM/Telebirr/M-Pesa counts -- "
                 "not this headline survey rate). No comparably reliable 2021 baseline could be sourced this "
                 "session (secondary sources disagreed, citing both +1pp and +12pp changes since 2021), so only "
                 "the 2024 point is added; the missing 2021 baseline is called out as a data gap in the EDA.",
    },
    {
        "record_id": "REC_0039", "record_type": "observation", "pillar": "USAGE",
        "indicator": "Wages Received into Account", "indicator_code": "USG_WAGE_DIGITAL",
        "indicator_direction": "higher_better", "value_numeric": 15.0, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2024-11-29", "gender": "all", "location": "national",
        "source_name": "Global Findex 2024", "source_type": "survey",
        "source_url": "https://www.worldbank.org/en/publication/globalfindex",
        "confidence": "high",
        "original_text": "Used account to receive wages: ~15%",
        "notes": "Depth-of-usage indicator from the challenge brief; useful as a secondary Usage proxy.",
    },
    {
        "record_id": "REC_0040", "record_type": "observation", "pillar": "USAGE",
        "indicator": "Registered Mobile Money Accounts (Supply-Side Total)", "indicator_code": "USG_MM_REGISTERED_TOTAL",
        "indicator_direction": "higher_better", "value_numeric": 107500000.0, "value_type": "count",
        "unit": "registered wallets", "observation_date": "2024-06-30", "gender": "all", "location": "national",
        "source_name": "GSMA/NBE mobile money statistics (via Shega Digital Finance Hub)", "source_type": "news",
        "source_url": "https://digitalfinance.shega.co/insights/articles/findex-2025-and-ethiopia-s-digital-financial-leap-momentum-without-maturity",
        "confidence": "medium",
        "original_text": "107.5 million total mobile money users as of June 2024",
        "notes": "Illustrates the Ethiopia-specific 'registered vs. active/surveyed' gap called out in the "
                 "Additional Data Points Guide (Sheet D): 107.5M registered wallets vs. Findex's demand-side "
                 "survey estimate of ACC_MM_ACCOUNT = 9.45% of adults (REC_0008) -- registration figures include "
                 "duplicate/dormant SIM-linked wallets and are not comparable 1:1 to the Findex rate.",
    },
    {
        "record_id": "REC_0041", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Electricity Access", "indicator_code": "ENB_ELECTRICITY",
        "indicator_direction": "higher_better", "value_numeric": 55.4, "value_type": "percentage",
        "unit": "% of population", "observation_date": "2023-12-31", "gender": "all", "location": "national",
        "source_name": "World Bank - Access to electricity (% of population)", "source_type": "research",
        "source_url": "https://data.worldbank.org/indicator/EG.ELC.ACCS.ZS?locations=ET",
        "confidence": "high",
        "original_text": "Access to electricity in Ethiopia was reported at 55.4% in 2023",
        "notes": "Enabler/proxy variable (Additional Data Points Guide, Sheet C) -- reliable electricity is a "
                 "precondition for agent networks, POS/QR uptime, and smartphone charging, all of which feed Usage.",
    },
    {
        "record_id": "REC_0042", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Electricity Access", "indicator_code": "ENB_ELECTRICITY",
        "indicator_direction": "higher_better", "value_numeric": 43.6, "value_type": "percentage",
        "unit": "% of population", "observation_date": "2023-12-31", "gender": "all", "location": "rural",
        "source_name": "World Bank - Access to electricity, rural (% of rural population)", "source_type": "research",
        "source_url": "https://data.worldbank.org/indicator/EG.ELC.ACCS.RU.ZS?locations=ET",
        "confidence": "high",
        "original_text": "Access to electricity in rural areas of Ethiopia was reported at 43.6% of the rural "
                         "population in 2023 ... In urban areas, access had reached near universal access",
        "notes": "Rural/urban electrification gap plausibly compounds the rural financial-access gap.",
    },
    {
        "record_id": "REC_0043", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Adult Literacy Rate", "indicator_code": "ENB_LITERACY",
        "indicator_direction": "higher_better", "value_numeric": 71.04, "value_type": "percentage",
        "unit": "% of adults 15+", "observation_date": "2022-12-31", "gender": "all", "location": "national",
        "source_name": "UNESCO Institute for Statistics (via World Bank)", "source_type": "research",
        "source_url": "https://data.worldbank.org/indicator/SE.ADT.LITR.ZS?locations=ET",
        "confidence": "high",
        "original_text": "Ethiopia's adult literacy rate was 71.04% in 2022, according to data compiled by "
                         "UNESCO Institute for Statistics",
        "notes": "Enabler/proxy variable: low literacy constrains onboarding and self-service digital finance use "
                 "(Additional Data Points Guide, Sheet C). Most recent value available at collection time.",
    },
    {
        "record_id": "REC_0044", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Mobile Phone Ownership", "indicator_code": "ENB_MOBILE_OWN",
        "indicator_direction": "higher_better", "value_numeric": 86.0, "value_type": "percentage",
        "unit": "% of adults", "observation_date": "2024-12-31", "gender": "male", "location": "national",
        "source_name": "GSMA Mobile Gender Gap Report 2025 (via Birr Metrics)", "source_type": "news",
        "source_url": "https://birrmetrics.com/ethiopia-narrows-mobile-gender-gap-to-24-but-smartphone-access-for-women-remains-just-6/",
        "confidence": "high",
        "original_text": "2024 data shows a 24% gender gap (down from 27% in 2023); Men: 86% ownership | Women: 65% ownership",
        "notes": "Corroborates the pre-existing GEN_GAP_MOBILE = 24pp record (REC_0030) with the underlying "
                 "male/female levels, enabling direct gender-gap trend analysis rather than only the gap scalar.",
    },
    {
        "record_id": "REC_0045", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Mobile Phone Ownership", "indicator_code": "ENB_MOBILE_OWN",
        "indicator_direction": "higher_better", "value_numeric": 65.0, "value_type": "percentage",
        "unit": "% of adults", "observation_date": "2024-12-31", "gender": "female", "location": "national",
        "source_name": "GSMA Mobile Gender Gap Report 2025 (via Birr Metrics)", "source_type": "news",
        "source_url": "https://birrmetrics.com/ethiopia-narrows-mobile-gender-gap-to-24-but-smartphone-access-for-women-remains-just-6/",
        "confidence": "high",
        "original_text": "2024 data shows a 24% gender gap (down from 27% in 2023); Men: 86% ownership | Women: 65% ownership",
        "notes": "See notes on REC_0044.",
    },
    {
        "record_id": "REC_0046", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Smartphone Ownership", "indicator_code": "ENB_SMARTPHONE",
        "indicator_direction": "higher_better", "value_numeric": 18.0, "value_type": "percentage",
        "unit": "% of adults", "observation_date": "2024-12-31", "gender": "male", "location": "national",
        "source_name": "GSMA Mobile Gender Gap Report 2025 (via Birr Metrics)", "source_type": "news",
        "source_url": "https://birrmetrics.com/ethiopia-narrows-mobile-gender-gap-to-24-but-smartphone-access-for-women-remains-just-6/",
        "confidence": "low",
        "original_text": "Smartphone Ownership by Gender: Men: 18% | Women: 6% | Gender gap: 43%",
        "notes": "Flagged low-confidence: these levels look inconsistent with mobile phone ownership (86%/65%) and "
                 "the 98% mobile-broadband-connection share reported by DataReportal for the same year, suggesting "
                 "the secondary source may mix denominators (e.g. % of population vs. % of mobile owners). Kept "
                 "for completeness but should be independently verified against GSMA's primary report before use "
                 "in modeling.",
    },
    {
        "record_id": "REC_0047", "record_type": "observation", "pillar": "ACCESS",
        "indicator": "Smartphone Ownership", "indicator_code": "ENB_SMARTPHONE",
        "indicator_direction": "higher_better", "value_numeric": 6.0, "value_type": "percentage",
        "unit": "% of adults", "observation_date": "2024-12-31", "gender": "female", "location": "national",
        "source_name": "GSMA Mobile Gender Gap Report 2025 (via Birr Metrics)", "source_type": "news",
        "source_url": "https://birrmetrics.com/ethiopia-narrows-mobile-gender-gap-to-24-but-smartphone-access-for-women-remains-just-6/",
        "confidence": "low",
        "original_text": "Smartphone Ownership by Gender: Men: 18% | Women: 6% | Gender gap: 43%",
        "notes": "See notes on REC_0046 (same reliability caveat).",
    },
]

NEW_EVENTS = [
    {
        "record_id": "EVT_0011", "record_type": "event", "category": "regulation",
        "indicator": "Banking Business Proclamation No. 1360/2024 (Foreign Bank Entry)",
        "indicator_code": "EVT_FOREIGN_BANKS", "observation_date": "2024-12-17",
        "source_name": "National Law Review / IR Global", "source_type": "policy",
        "source_url": "https://irglobal.com/article/foreign-banks-in-ethiopia-complete-legal-guide-to-proclamation-1360-2024/",
        "confidence": "high",
        "original_text": "On December 17, 2024, the Ethiopian Parliament approved the new Banking Business "
                         "Proclamation No. 1360/2024, marking a historic milestone as it allows foreign banks to "
                         "re-enter the Ethiopian market after a 50-year absence.",
        "notes": "Not pre-assigned to a pillar per schema rules -- category=regulation only. Modeled effect is "
                 "captured via IMP_0015 (long-lag, low-confidence, since retail-level account-ownership effects "
                 "of foreign bank entry take years to materialize through competition/branch build-out).",
    },
    {
        "record_id": "EVT_0012", "record_type": "event", "category": "infrastructure",
        "indicator": "World Bank Electrification Expansion Program",
        "indicator_code": "EVT_ELECTRIFICATION", "observation_date": "2024-04-03",
        "source_name": "World Bank Press Release", "source_type": "policy",
        "source_url": "https://www.worldbank.org/en/news/press-release/2024/04/03/energizing-afe-ethiopia-new-world-bank-program-expands-access-to-electricity",
        "confidence": "high",
        "original_text": "Energizing Ethiopia: New World Bank Program Expands Access to Electricity (April 3, 2024)",
        "notes": "Category=infrastructure, pillar left empty per schema rules. Effect modeled via IMP_0016 as an "
                 "enabling (not direct) driver of Access, since electrification is a precondition for agent/POS "
                 "uptime and device charging rather than a direct account-opening mechanism.",
    },
]

NEW_IMPACT_LINKS = [
    {
        "record_id": "IMP_0015", "parent_id": "EVT_0011", "record_type": "impact_link",
        "pillar": "ACCESS", "related_indicator": "ACC_OWNERSHIP", "relationship_type": "enabling",
        "impact_direction": "increase", "impact_magnitude": "low", "impact_estimate": 3.0,
        "lag_months": 36, "evidence_basis": "theoretical", "confidence": "low",
        "notes": "Foreign bank entry increases competition/product variety over several years; no Ethiopian "
                 "pre/post data exists yet (event occurred Dec 2024), so this is a theory-based placeholder "
                 "estimate, deliberately small and long-lagged, to be revised as post-2024 Findex data arrives.",
    },
    {
        "record_id": "IMP_0016", "parent_id": "EVT_0012", "record_type": "impact_link",
        "pillar": "ACCESS", "related_indicator": "ACC_OWNERSHIP", "relationship_type": "enabling",
        "impact_direction": "increase", "impact_magnitude": "low", "impact_estimate": 2.0,
        "lag_months": 24, "evidence_basis": "literature", "comparable_country": "Kenya",
        "confidence": "low",
        "notes": "Literature on rural electrification and mobile-money adoption in Kenya/Tanzania documents small "
                 "positive effects (agent uptime, device charging, network reliability); applied here as a "
                 "conservative, low-magnitude, indirect enabling effect on Access.",
    },
]


def _rows_to_frame(rows: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    for col in UNIFIED_COLUMNS:
        if col not in df.columns:
            df[col] = pd.NA
    df["collected_by"] = COLLECTED_BY
    df["collection_date"] = COLLECTION_DATE
    return df[UNIFIED_COLUMNS]


def build_enriched_dataset(raw_path: Path | str = RAW_DATA_PATH) -> pd.DataFrame:
    """Concatenate the starter dataset with all new enrichment records."""
    base = load_unified_data(raw_path)
    base = base.reindex(columns=UNIFIED_COLUMNS)
    new_rows = _rows_to_frame(NEW_OBSERVATIONS + NEW_EVENTS + NEW_IMPACT_LINKS)
    enriched = pd.concat([base, new_rows], ignore_index=True)
    return enriched


def save_enriched_dataset(out_path: Path | str = ENRICHED_DATA_PATH) -> Path:
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    enriched = build_enriched_dataset()
    enriched.to_csv(out_path, index=False)
    return out_path


if __name__ == "__main__":
    path = save_enriched_dataset()
    print(f"Wrote enriched dataset to {path}")
