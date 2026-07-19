# Interim Report — Ethiopia Financial Inclusion Forecast

**Selam Analytics | 10 Academy KAIM 9, Week 11 | Interim Submission**

This covers Task 1 (data exploration & enrichment) and Task 2 (exploratory data analysis).
Full detail, code, and all supporting visualizations are in `notebooks/01_data_exploration_enrichment.ipynb`
and `notebooks/02_eda.ipynb`.

## 1. Data Enrichment Summary

The starter dataset (57 records: 30 observations, 10 events, 14 impact_links, 3 targets) uses a
unified schema where `record_type` distinguishes observations, events, impact_links and targets,
and events are deliberately **not** pre-assigned to a pillar (see `data/raw/SCHEMA_README.md`).

Reviewing it against the challenge brief and the Additional Data Points Guide surfaced five gaps,
which were closed with independently sourced, documented additions
(full source list in `data/processed/data_enrichment_log.md`):

1. **Missing 2011 Findex wave.** The brief's own trajectory table cites 14% account ownership for
   2011, but the dataset's observations only started at 2014 — added back (`REC_0048`), completing
   the full 2011-2024, 5-point historical series.
2. **No 2024 gender-disaggregated Access split.** A male/female `ACC_OWNERSHIP` split already
   existed for 2021 (56%/36%) but not 2024 — added (`REC_0036`/`REC_0037`: 56.53%/41.62%) from the
   World Bank Gender Data Portal.
3. **No literal Global Findex "Usage" indicator.** The brief defines Usage as "made or received a
   digital payment," but the dataset only had supply-side proxies (P2P/ATM/Telebirr/M-Pesa counts).
   Added the actual 2024 Findex rate (`USG_DIGITAL_PAYMENT` = 35%) and a related wage-payment
   indicator (`USG_WAGE_DIGITAL` = 15%) — both high-confidence, straight from Global Findex 2024.
4. **No "registered vs. surveyed" contrast**, an Ethiopia-specific nuance flagged in the Additional
   Data Points Guide. Added `USG_MM_REGISTERED_TOTAL` = 107.5M (mid-2024, GSMA/NBE) against the
   existing Findex mobile money rate of 9.45% — a ~2-orders-of-magnitude gap.
5. **No enabler/proxy variables.** Added electricity access (national 55.4% / rural 43.6%, World
   Bank 2023), adult literacy (71.04%, UNESCO 2022), and mobile/smartphone ownership by gender
   (GSMA Mobile Gender Gap Report 2025).

Two new events were also added — Ethiopia's Banking Business Proclamation No. 1360/2024 (foreign
bank entry) and a World Bank electrification program — each with one conservative, low-confidence,
long-lag impact_link on Access.

**A correction is documented, not hidden:** an earlier enrichment draft duplicated the existing 2021
gender split with different, lower-confidence numbers from a secondary source. This was caught on
review and reverted before merging — see the enrichment log's "Correction made during review"
section. In total, **13 new observations, 2 new events, and 2 new impact_links** were added.

## 2. Key Insights from EDA (5+, with supporting evidence)

*(Figures referenced are in `reports/figures/`; see `notebooks/02_eda.ipynb` for full code and
additional charts.)*

**1. Access growth is decelerating sharply, despite a Usage-side boom.** +8pp (2011-14), +13pp
(2014-17), +11pp (2017-21), then only **+3pp (2021-24)** — even as 65M+ mobile money accounts were
opened in that window (`04_access_trajectory.png`, `05_access_growth_rates.png`).

**2. Nearly all 2021-2024 Access growth came from women, not men.** Female account ownership rose
36%→41.6% (+5.6pp) while male ownership was almost flat, 56%→56.5% (+0.5pp) — the gender gap
narrowed from 20pp to ~15pp, and male ownership looks close to saturated (`06_gender_gap.png`).

**3. "Registered" dramatically overstates "included."** 107.5M registered mobile money wallets
(mid-2024) vs. a 9.45% Findex-measured mobile money account rate — roughly two orders of magnitude
apart, driven by duplicate SIMs and dormant wallets, not net-new financially-included adults.

**4. Access and Usage appear to be driven by structurally different mechanisms.** Access-related
impact_links skew toward long-lag (24-36 month), enabling, theory/literature-based evidence (Fayda
ID, foreign bank entry, electrification); Usage-related impact_links skew toward short-lag (3-6
month), direct, empirical evidence (Telebirr, M-Pesa, EthSwitch).

**5. 4G coverage is the fastest-moving enabler and a plausible leading indicator.** It nearly
doubled in two years (37.5%→70.8%, mid-2023 to mid-2025) — much faster than electricity access or
literacy — suggesting its 2025 level may carry more forecasting information for 2026-2027 Usage
than any indicator lagging behind it (`09_connectivity_enablers.png`).

**6. Classical correlation analysis is not usable on this data.** No indicator pair shares 3+
observed years across the entire 23-indicator x 8-year matrix — a property of the data, not a
limitation of the analysis, that motivates the qualitative, evidence-sourced approach in Task 3
rather than a fitted statistical model.

## 3. Preliminary Observations on Event-Indicator Relationships

Every one of the 10 original cataloged events has at least one impact_link, but coverage is
asymmetric: Telebirr (2021) has 3 links spanning both Access and Usage with mixed empirical/
literature evidence; several other events (M-Pesa entry, FX reform, EthioPay) have only 1-2 links,
often theory-based. Visually overlaying events on the Access trajectory shows **no clear
acceleration after Telebirr's May 2021 launch** — the only post-launch Access data point (Nov 2024)
continues the pre-existing deceleration, not an acceleration, which flags the Telebirr → Access
literature estimate (+15pp) as a hypothesis to stress-test in Task 3, not a settled fact.

## 4. Data Limitations Identified

- **Extreme sparsity:** the primary Access target (`ACC_OWNERSHIP`) has only 5 points over 13
  years; the literal Usage target (`USG_DIGITAL_PAYMENT`) has only **1** point (2024) — no
  historical Usage trend exists to fit at all.
- **No urban/rural Access split** anywhere in the dataset — the brief's own suggested "urban vs.
  rural" analysis cannot be performed with current data.
- **Cross-source disagreement on the gender-gap magnitude** — different sources imply 13-20pp
  depending on the year and source; documented, not resolved.
- **A flagged, likely-inconsistent smartphone-ownership figure** (kept transparently, marked low
  confidence, with a recommendation to verify against GSMA's primary report).
- **~28% of impact_links (16 total) rest on `theoretical` or cross-country `literature` evidence**
  rather than direct Ethiopian empirical data — appropriate given the sparsity, but a real
  constraint on how confidently Task 3/4 can quantify event effects.

**Next steps (Task 3/4):** validate the impact model against the one case with real before/after
data (Telebirr), refine estimates where the data disagrees, and build trend + scenario forecasts
with honestly wide uncertainty bands given the above limitations.
