# Forecasting Ethiopia's Digital Financial Transformation

*A Selam Analytics report for the National Bank of Ethiopia consortium — 10 Academy KAIM 9, Week 11*

## Executive Summary

Ethiopia's mobile money story sounds like a triumph: Telebirr has over 54 million registered users
since its 2021 launch, M-Pesa entered in 2023 and passed 10 million, and P2P digital transfers have
overtaken ATM cash withdrawals for the first time. Yet the 2024 Global Findex survey put Ethiopia's
account ownership rate at just **49%** — only 3 percentage points above 2021, the slowest
inter-survey growth in the country's Findex history.

This report builds a forecasting system to reconcile that gap and project Ethiopia's two core
Global Findex dimensions — **Access** (account ownership) and **Usage** (digital payment adoption)
— through 2027. The headline findings:

- Access growth has **decelerated sharply** and is now almost entirely a **female-ownership**
  story; male account ownership looks close to saturated.
- The much-touted mobile money boom is largely a **registration** phenomenon — 107.5 million
  registered wallets translate into only a 9.45% Findex-measured mobile money account rate.
- A literature-sourced estimate of Telebirr's impact on Access (+15pp from Kenya's M-Pesa
  experience) **overstates observed Ethiopian growth by roughly 5x** — a finding with real
  implications for anyone extrapolating other countries' fintech experience onto Ethiopia.
- Base-case projections: Access reaches **~51.7%** and Usage **~39.8%** by 2027 (trend-only case);
  Ethiopia's NFIS-II target of 70% by 2025 looks very unlikely to be met on any scenario modeled.

All analysis, code, and an interactive dashboard are in the accompanying GitHub repository.

## Data and Methodology

### The dataset

The starter dataset uses a **unified schema**: every record — whether an `observation` (a measured
value), an `event` (a policy, launch, or milestone), an `impact_link` (a modeled event → indicator
relationship), or a `target` (an official goal) — shares the same table. Critically, **events are
not pre-assigned to a pillar** (Access, Usage, etc.) — a deliberate design choice to avoid baking
in the assumption that, say, "Telebirr = a Usage event," when in reality it plausibly affects both
Access and Usage simultaneously. Instead, every claim about *what* an event affects lives in a
separate, individually sourced `impact_link` record.

We enriched the starter set (57 records) with **13 new observations, 2 new events, and 2 new
impact_links**, closing five gaps: a missing 2011 Findex data point, a missing 2024 gender split,
the literal Findex Usage indicator (which the starter set lacked entirely — only usage *proxies*
existed), a "registered vs. surveyed" mobile money contrast, and several infrastructure/enabler
variables (electricity, literacy, mobile/smartphone ownership). Every addition is individually
sourced and documented in `data/processed/data_enrichment_log.md`, including three explicit
data-quality flags we chose to surface rather than paper over (see Limitations).

### Methodology by task

1. **Exploration & enrichment** — understand the schema, catalog what exists, add what's missing.
2. **Exploratory analysis** — coverage, trends, gender gap, infrastructure enablers, event timeline
   overlay, and (an honest) correlation analysis.
3. **Event impact modeling** — turn the `impact_link` catalog into a quantified association matrix
   and a lag/ramp/plateau functional form, then validate and refine it against real history.
4. **Forecasting** — log-linear trend regression with confidence intervals for Access; an anchored,
   assumption-driven approach for Usage (only 1 historical point exists); optimistic/base/
   pessimistic scenarios; and an event-augmented variant layering in Task 3's model.
5. **Dashboard** — an interactive Streamlit app exposing all of the above to stakeholders.

## Key Insights from Exploratory Analysis

**Access growth is decelerating despite a Usage-side boom.** Ethiopia's account ownership rate grew
+8pp (2011-14), +13pp (2014-17), +11pp (2017-21), then only **+3pp (2021-24)** — the slowest wave
yet, even as tens of millions of new mobile money accounts were opened.

![Access trajectory](figures/04_access_trajectory.png)

**Nearly all of that +3pp came from women.** Female account ownership rose from 36% to 41.6%
(+5.6pp) while male ownership was essentially flat (56%→56.5%, +0.5pp). Male Access in Ethiopia
looks close to a practical ceiling; closing the remaining ~15pp gender gap is the single biggest
lever left for aggregate Access growth.

![Gender gap](figures/06_gender_gap.png)

**"Registered" is not "included."** 107.5 million mobile money wallets were registered by mid-2024
— yet the Findex-measured mobile money account rate was only 9.45%. The difference is duplicate
SIM-linked wallets, dormant registrations, and already-banked users opening a second channel rather
than a first one. Any analysis (or dashboard) that treats operator registration counts as a proxy
for financial inclusion will be badly miscalibrated in Ethiopia's market.

**Classical correlation analysis doesn't work here — and that's itself a finding.** Across 23
indicators and 8 populated years, no pair of indicators shares even 3 co-observed years. This isn't
a shortcoming of the analysis; it's a property of a market where the primary survey (Global Findex)
runs once every three years. It's exactly why Task 3's impact model is built from **sourced,
qualitative evidence** rather than a fitted regression.

## Event Impact Model: Methodology and Results

We built an **events × indicators association matrix** from the 16 `impact_link` records (14
original + 2 added), each carrying a direction, magnitude, lag, and evidence basis:

![Association matrix](figures/12_association_matrix.png)

Effects are modeled as **zero until `event_date + lag_months`**, then a **linear 12-month ramp** to
the full sourced magnitude, then **flat** (a permanent level shift, appropriate for adoption-rate
indicators that plateau rather than mean-revert). Multiple simultaneous events combine additively.
These are explicit, documented simplifications — no data exists to fit a more specific curve shape.

**The critical test:** does the model's Telebirr estimate match what actually happened? Telebirr
launched May 2021; between the 2021 and 2024 Findex surveys, Account Ownership grew +3pp. The
model's literature-sourced estimate (+15pp, based on Kenyan M-Pesa evidence) predicts **+15pp** of
that growth from Telebirr alone — a **12-percentage-point overshoot**, i.e. the cross-country
estimate overstates Telebirr's Ethiopian Access effect by roughly **5x**.

Why the gap? Everything in our EDA points the same direction: Ethiopian banks were already broadly
accessible before Telebirr (unlike Kenya's 2007 context, where M-Pesa was often the *first* formal
financial touchpoint); the registration-vs-survey gap means most new mobile money signups aren't
becoming *net new* Findex-counted accounts; and the growth that did happen was concentrated in
female ownership, a compositional shift no single scalar estimate captures.

**We refined the estimate rather than ignore the mismatch:** a documented calibration factor
(×0.20) scales Telebirr's Access effect down to match observed history, applied narrowly to this
one link only — not as a blanket "shrink everything" rule. A second, independent check (Telebirr +
M-Pesa → mobile money account rate specifically) came within 1 percentage point of observed data
*without* any adjustment, supporting the idea that `ACC_MM_ACCOUNT` is a more event-responsive
proxy than aggregate Access. All other event effects (Fayda ID, foreign bank entry,
electrification) remain unvalidated — their events are too recent, or their lag windows haven't
elapsed — and are flagged as low-confidence hypotheses for the 2027 Findex wave to test.

## Forecasts: Access and Usage, 2025-2027

**Access** (5 Findex points, 2011-2024) supports a real trend fit: a log-linear OLS regression
(growth slows as it nears a ceiling), with **95% confidence intervals**, plus
optimistic/base/pessimistic scenarios (trend slope × 1.25/1.00/0.70) anchored to the last
observation, plus an event-augmented variant using the calibrated Task 3 model.

![Access forecast](figures/15_access_forecast_events.png)

Base case: **49.9% (2025) → 50.8% (2026) → 51.7% (2027)** on trend alone. With the (largely
unvalidated) event effects layered in, the base-with-events case reaches **~66.7% by 2027** —
treat this as an optimistic upper bound, not a confident point estimate, since 4 of 5 quantified
Access-side events have no Ethiopian post-event validation data yet. Either way, the NFIS-II target
of 70% by 2025 looks very unlikely to be reached.

**Usage** (`USG_DIGITAL_PAYMENT`, only **1** Findex point: 35% in 2024) cannot support a fitted
trend at all — there's no second point to derive a slope from. Instead we anchor on the 2024 value
and add a growth rate borrowed from the closest multi-point proxy (`ACC_MM_ACCOUNT`'s 2021-2024
pace), plus any applicable event effects, with a deliberately wide **judgment-based** (not
statistically fitted) uncertainty band.

![Usage forecast](figures/16_usage_forecast.png)

Base case: **~36.6% (2025) → 38.2% (2026) → 39.8% (2027)**, with the uncertainty band widening to
roughly ±9pp by 2027. A genuine gap surfaced here: **no impact_link in the current catalog targets
`USG_DIGITAL_PAYMENT` directly** — Telebirr/M-Pesa/EthioPay links all target proxy usage metrics
(P2P counts, registered/active users), not the literal Findex usage rate. Closing this gap is the
single highest-value next step for anyone extending this work.

## Dashboard

The Streamlit dashboard (`dashboard/app.py`) gives stakeholders four pages to explore this analysis
interactively, with 9 Plotly visualizations, model/scenario selectors, and CSV downloads throughout.

**Overview** — key metric cards, the P2P/ATM crossover gauge, and the growth-deceleration bar chart:

![Dashboard overview](figures/dashboard_screenshots/01_overview.png)

**Trends** — an indicator explorer (any of 23 indicators) with a date-range selector and event
overlay, channel comparison, gender-gap trend, and a temporal-coverage heatmap:

![Dashboard trends](figures/dashboard_screenshots/02_trends.png)

**Forecasts** — pillar (Access/Usage), model (trend-only vs. event-augmented), and scenario
(optimistic/base/pessimistic) selectors driving a live forecast chart with confidence/uncertainty
bands and projected milestones:

![Dashboard forecasts](figures/dashboard_screenshots/03_forecasts.png)

**Inclusion Projections** — progress toward official targets (NFIS-II, Fayda enrollment, female
mobile money share) and a Q&A section answering the consortium's three framing questions directly:

![Dashboard projections](figures/dashboard_screenshots/04_projections.png)

Run it locally with `streamlit run dashboard/app.py` (see the repo README for setup).

## Limitations and Future Work

- **Extreme data sparsity** underlies everything here: 5 Access points over 13 years, 1 Usage
  point. Wide uncertainty bands throughout are a feature, not a hedge — narrower bands would be
  dishonest given the data.
- **No urban/rural Access split exists** in the dataset — a real, not cosmetic, gap that prevents
  one of the brief's own suggested analyses.
- **Only 2 of 16 impact_links have been validated** against real Ethiopian data; the rest are
  sourced but unverified hypotheses, to be re-tested once the 2027 Findex wave lands.
- **The functional form is intentionally simple** — uniform 12-month ramps regardless of event
  type, and purely additive combination of simultaneous effects (no saturation as Access nears a
  ceiling). Both are documented simplifications, not hidden assumptions.
- **Cross-source disagreement on the gender gap magnitude** (13-20pp depending on source/year) was
  surfaced, not resolved — a caution against treating any single secondary source as ground truth.
- **The single highest-value next step:** source or estimate direct event effects on
  `USG_DIGITAL_PAYMENT` itself — currently the least-covered indicator in the entire dataset despite
  being one of the two headline targets of this whole exercise.

---
*Methodology, code, data sources, and full validation detail: see the project's GitHub repository —
`notebooks/01`-`04` for the complete analysis, `data/processed/data_enrichment_log.md` for every
sourced addition, and `src/` for all reusable modeling code.*
