# Running Event Marketing Channel Analysis

> **Synthetic data — illustrative portfolio project, not historical Hikimus results.**

## Public repository

https://github.com/sina-roemer/running-event-marketing-sql-work-sample

## Business question

Which marketing channels bring the most attributed registrations across a series of running events, and how do click-through rate, visit-to-registration conversion, and cost per registration differ by channel?

## Scope and context

This independent portfolio project is inspired by experience supporting running events at Hikimus Event & Werbeagentur GmbH. It uses 11 generic events and 4 marketing channels, for 44 event-channel observations. It does not claim that these are actual Hikimus campaign results or that this analysis was conducted at Hikimus.

All performance data are synthetic and generated from a fixed random seed. Event labels are generic; no real event names or locations are implied.

## Metrics

- **Click-through rate (CTR):** total clicks divided by total impressions.
- **Visit-to-registration conversion:** attributed registrations divided by visits.
- **Cost per attributed registration:** total spend in EUR divided by attributed registrations.

Channel-level rates are calculated from the channel totals, so they are volume-weighted rather than averages of event-level rates.

## Run the project

```bash
python -m venv .venv
```

Activate the virtual environment, then install dependencies and run:

```bash
python -m pip install -r requirements.txt
python generate_data.py
python analyze.py
```

`generate_data.py` writes `data/marketing_performance.csv` using seed `20261206`. `analyze.py` runs the queries in `analysis.sql` with DuckDB and creates the channel chart, three-page PDF, SQL result screenshot, code excerpt screenshots, and application description under `outputs/`. The chart, result table, and findings are generated from the SQL result. The GitHub repository screenshot is a captured project-platform view included under `outputs/screenshots/`.

## SQL results

The following channel totals and weighted rates were returned by `channel_performance` when the analysis was run:

| Channel | Attributed registrations | Click-through rate | Visit-to-registration conversion | Cost per registration |
|---|---:|---:|---:|---:|
| Email | 7,429 | 5.36% | 9.31% | EUR 0.86 |
| Paid Search | 1,109 | 3.84% | 7.94% | EUR 5.50 |
| Event Partners | 1,075 | 2.95% | 8.10% | EUR 5.26 |
| Paid Social | 642 | 1.81% | 5.09% | EUR 10.15 |

In this generated sample, Email ranks first by attributed registrations (7,429) and has a cost per registration of EUR 0.86. This ranking reflects the channel-specific rates encoded in the synthetic data generator; it is not an empirically measured performance finding and does not describe historical Hikimus performance. A practical next-step hypothesis is to test a small, measurable allocation to Email at one event and compare registrations and cost per registration across channels.

## SQL analysis

`analysis.sql` creates event-level and channel-level views. It aggregates impressions, clicks, visits, registrations, and spend, then computes CTR, visit-to-registration conversion, and cost per attributed registration. `analyze.py` checks that the SQL returns 44 event-channel rows and 4 channel summaries before creating deliverables.

## Synthetic-data disclosure

**Synthetic data — illustrative portfolio project, not historical Hikimus results.** The figures are not historical Hikimus performance and should not be presented as such.
