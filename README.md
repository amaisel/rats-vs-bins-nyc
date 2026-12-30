# Rats vs bins NYC

[![tests](https://github.com/amaisel/rats-vs-bins-nyc/actions/workflows/tests.yml/badge.svg)](https://github.com/amaisel/rats-vs-bins-nyc/actions/workflows/tests.yml)

Did West Harlem's street trash bins cut rats more than would have happened anyway?

**December 30, 2026 correction.** The West Harlem results were rebuilt from an archived December 29–30 NYC Open Data snapshot, with rat reports deduplicated within districts. The headline estimate and conclusion hold. [Correction notes](docs/deviations.md#december-30-2026-correction) · [Original version](https://github.com/amaisel/rats-vs-bins-nyc/tree/e58f906a658b33763e87b7e059bf8b2434b611f0)

**There's no sign of it in 311 reports.** In the bins' first full year (June 2025 to May 2026), West Harlem's rat reports ran 16% above what 10 similar districts predict, with a 90% range from 21% below to 68% above. With only one district to study, a modest benefit could still be hidden: only a drop of about 40% beyond similar districts would have had an 80% chance of showing up clearly.

![Left: West Harlem's quarterly rat reports against the number predicted from similar districts. Right: the same test on 52 districts without bins](outputs/fig_main.png)

**The city's data has no rat reports from its 311 app for ten months, most likely because the app wasn't taking them. That makes the reported drops look bigger than they are.** The city reported a 23% drop in West Harlem's raw counts. After deduplication, reports fell 22% across all channels and 2% using phone and web alone. The true figure is probably somewhere in between, because some app users switched to the website. West Harlem and the comparison districts each filed about 30% of reports through the app before the gap. Using phone and web reports alone gives a similar result: 14% above prediction (90% range: 22% below to 66% above).

West Harlem was already running above prediction in the months just before the bins. The write-up explains why those months were left out, as planned, and what changes if they aren't. Measured against only those months, reports fell 18% more than predicted, which is also within the range of chance (90% range: 42% drop to 7% rise).

**[Read the write-up](docs/writeup.md)** (three minutes), or the [full results and checks](docs/details.md).

## Where rat reports rose and fell

![Two maps of New York neighborhoods: rat reports rose in most between 2018-19 and 2022-23, then eased in some by 2025](outputs/maps/rat_reports_change.png)

The maps show reports, not rats, and are exploratory. An interactive version is in `outputs/maps/rat_reports_map.html` (download it and open it in a browser).

## What's here

- [Analysis plan](docs/analysis-plan.md), frozen at commit [`eee1eec`](https://github.com/amaisel/rats-vs-bins-nyc/commit/eee1eec0cefcc930b5b58f41559a022a11bd36f7) (called `plan-v3` in the docs), and the [log of changes](docs/deviations.md) made after it.
- [Expansion plan](docs/expansion-plan.md) for testing the next seven districts, written before their results exist. The main result could come around March 2029 if the last three districts finish by December 2027.
- [Reviews](docs/reviews/) of the plan, results and write-ups. I built this with AI coding agents, and separate agents that hadn't done the work did the reviews. Their recomputation code is in `review/`.
- `outputs/results.json`: West Harlem estimates for this version.

**Not a blind analysis.** Before the plan was written, I had already looked at raw West Harlem numbers in an earlier project, including a simple comparison with the whole city (sightings down 22% against 23% citywide, June to November, 2024 to 2026), and had drawn draft maps. The city's 23% was also public. The plan was written without seeing those maps, and before this study downloaded its own data. The early maps are in commit `35d993b`.

## Rerun

```bash
pip install -r requirements.txt
python3 -m pytest
python3 scripts/did.py            # estimates; rewrites outputs/results.json
python3 scripts/figure.py         # the main chart
python3 scripts/followup_checks.py  # other figures quoted in the write-ups
```

All three read the committed data in `data/derived`, so they need no download.

To replay the December 30 correction, extract the archived inputs into `data/raw` from the maintainer’s `nyc-open-data-inputs.tar.zst`. The input manifest records the datasets, queries, retrieval dates and file checksums. [Input manifest](docs/inputs-2026-12-30.json)

```bash
python3 scripts/build_panels.py --through 2026-09-30
python3 scripts/build_panels.py --through 2026-09-30 --s3   # without the Hamilton Heights pilot area
python3 scripts/power_check.py
python3 scripts/did.py --matched-only
python3 scripts/did.py
python3 scripts/figure.py
python3 scripts/followup_checks.py
python3 scripts/app_gap.py --src data/raw/sr311_rodent.csv
python3 scripts/maps.py                # draft maps
```

The West Harlem panel builder defaults to September 30, 2026, the same cutoff used by the draft maps. The inspection panels include only complete quarters. The West Harlem estimator requires a 311 panel through September 2026 or earlier. The historical October extension is available with the original results. [Original results](https://github.com/amaisel/rats-vs-bins-nyc/blob/e58f906a658b33763e87b7e059bf8b2434b611f0/outputs/results.json)

The published address-year map and the frozen expansion study use their own inputs. `map311.py` and `build_expansion_panel.py` expect `data/raw/sr311_rodent_to_2026-09.csv.gz` from the same two 311 datasets, filtered to `complaint_type = 'Rodent'` from January 2015 through September 2026, with columns `unique_key, created_date, descriptor, open_data_channel_type, community_board, incident_address, bbl, latitude, longitude`. `expansion_power.py` also runs from its committed panel.

For the future unlocked expansion run, use `python3 scripts/build_panels.py --uncapped` for the panel-building step in section 6 of the frozen plan. Run it in the separate checkout specified by the plan, so the expansion estimator receives HEAT negative-control data through the full analysis window. [Frozen expansion plan](docs/expansion-plan.md)

`scripts/fetch.py` downloads the current NYC Open Data vintage. The city revises the source data, so a live download can yield different values. The December 22 raw extracts used for the original version were unavailable for this correction.

Data: [NYC Open Data](https://opendata.cityofnewyork.us/). Code is under the [MIT license](LICENSE).
