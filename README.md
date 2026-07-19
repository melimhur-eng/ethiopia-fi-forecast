# Ethiopia Financial Inclusion Forecast

A forecasting system for Ethiopia's digital financial transformation, built for Selam Analytics
(10 Academy KAIM 9 — Week 11 challenge). The system tracks and forecasts the two core Global
Findex dimensions of financial inclusion:

- **Access** — Account Ownership Rate
- **Usage** — Digital Payment Adoption Rate

It combines a sparse historical record (5 Findex survey waves, 2011–2024) with a catalog of
policy/product/infrastructure **events** and modeled **event → indicator impact links**, to produce
trend, event-augmented, and scenario forecasts through 2027.

## Project Structure

```
ethiopia-fi-forecast/
├── .github/workflows/unittests.yml   # CI: installs deps, runs pytest
├── data/
│   ├── raw/                          # Starter dataset (as provided) + reference codes
│   └── processed/                    # Enriched / analysis-ready data (Task 1 output)
├── notebooks/                        # Task 1-4 notebooks
├── src/                              # Reusable data/modeling/forecasting code
├── dashboard/app.py                  # Streamlit dashboard (Task 5)
├── tests/                            # Unit tests for src/
├── models/                           # Saved model artifacts / forecast tables
├── reports/figures/                  # Exported charts used in reports
├── requirements.txt
└── README.md
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Running the dashboard

```bash
source .venv/bin/activate
streamlit run dashboard/app.py
```

## Running tests

```bash
source .venv/bin/activate
pytest -q
```

## Data

The unified dataset (`data/raw/ethiopia_fi_unified_data.csv`) uses a single schema for four
record types, distinguished by `record_type`:

| record_type | `category` | `pillar` | Meaning |
|---|---|---|---|
| `observation` | empty | set | Measured value from a survey/operator/regulator source |
| `event` | set (policy, product_launch, ...) | **empty (not pre-assigned)** | A policy/launch/milestone |
| `impact_link` | empty | set | A modeled relationship between an event (`parent_id`) and an indicator it affects |
| `target` | empty | set | An official policy goal (e.g. NFIS-II) |

See `data/raw/SCHEMA_README.md` for the full schema rationale (events are deliberately **not**
pre-assigned to a pillar — see Task 1 notes) and `data/raw/reference_codes.csv` for valid field values.

`data/processed/data_enrichment_log.md` documents every record added beyond the starter dataset,
with source, original quote, confidence, and rationale.

## Methodology summary

- **Task 1 — Data enrichment**: additional observations, events and impact_links sourced from
  public references (IMF FAS, GSMA, NBE, Ethio Telecom/Safaricom/EthSwitch disclosures, Global Findex).
- **Task 2 — EDA**: coverage, trend, gender-gap, and correlation analysis; event timeline overlay.
- **Task 3 — Event impact modeling**: an event → indicator association matrix built from
  `impact_link` records, with a lag + build-up functional form, validated against the observed
  Telebirr-era mobile money growth (2021→2024).
- **Task 4 — Forecasting**: log-linear trend regression (statsmodels OLS with `get_prediction`
  confidence intervals) as the baseline, plus an event-augmented model that adds the Task 3 impact
  matrix, under optimistic/base/pessimistic scenarios, for 2025–2027.
- **Task 5 — Dashboard**: Streamlit app with Overview, Trends, Forecasts and Inclusion Projections
  pages.

## Reports

The interim and final reports (executive summary, methodology, insights, impact model, forecasts,
dashboard walkthrough, limitations) are submitted separately via the challenge's submission form,
not stored in this repository. `reports/figures/` still holds every chart (including dashboard
screenshots) referenced by those reports.

## Limitations

Ethiopia has only **5** Global Findex observations spanning 2011–2024 for Access, and 2 points for
Usage-adjacent mobile money ownership. All forecasts and event-impact estimates carry wide
uncertainty; see the notebooks for full caveats.
