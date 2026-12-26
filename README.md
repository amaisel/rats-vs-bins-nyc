# Rats vs bins NYC

[![tests](https://github.com/amaisel/rats-vs-bins-nyc/actions/workflows/tests.yml/badge.svg)](https://github.com/amaisel/rats-vs-bins-nyc/actions/workflows/tests.yml)

Did West Harlem's street trash bins cut rats more than would have happened anyway?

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
- `outputs/results.json`: every estimate of the bins' effect.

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

To rebuild from raw data:

```bash
python3 scripts/fetch.py
python3 scripts/s3_polygon.py          # optional; its output is committed
python3 scripts/build_panels.py
python3 scripts/build_panels.py --s3   # panels without the Hamilton Heights pilot area
python3 scripts/power_check.py
python3 scripts/did.py --matched-only
python3 scripts/did.py
python3 scripts/maps.py                # draft maps
```

The 311 app check, the 311 map and the expansion plan's power check (`app_gap.py`, `map311.py`, `build_expansion_panel.py`, `expansion_power.py`) use `data/raw/sr311_rodent_to_2026-09.csv.gz`: the same two 311 datasets, `complaint_type = 'Rodent'`, January 2015 to September 2026, with columns `unique_key, created_date, descriptor, open_data_channel_type, community_board, incident_address, bbl, latitude, longitude`. `expansion_power.py` also runs from the committed panel.

These rebuild steps have not been rerun from this repo. The frozen raw files (about 170 MB) are not in git, and New York City revises its data, so a new download may not match exactly. The frozen street centerline file, used for one sensitivity check, was fetched separately (deviation 5); `fetch.py` now downloads it.

Data: [NYC Open Data](https://opendata.cityofnewyork.us/). Code is under the [MIT license](LICENSE).
