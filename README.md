# Rats vs bins NYC

Did West Harlem's street trash bins cut rats more than would have happened anyway?

**Answer: there is no evidence that they cut 311 rat reports beyond similar districts.** In the first year of the full rollout (June 2025 to May 2026), West Harlem's reports ran 16% higher than predicted from how it had tracked 10 comparison districts between June 2022 and October 2024 (90% range: 21% lower to 68% higher). The comparison districts are the 10 non-adjacent ones whose earlier trends matched best.

**Part of the city's reported 23% drop in West Harlem is probably a change in the 311 app, not fewer rats seen.** The app had carried about 30% of rat sightings. The city's public data, which reproduces the 23%, has none from it between September 16, 2025 and July 28, 2026, while [other complaint types](outputs/app_other_complaints.json) kept coming. The app's [release notes](https://apps.apple.com/us/app/nyc-311/id324897619) say version 5.23.0, released July 28, 2026, let people submit rat complaints in the app. Year over year, West Harlem's reports fell 22% counting everything, but 2% counting only phone and web. Its comparison districts fell 19% and rose 2%. The truth is probably in between, since some app users switched to the website. The gap hit both about equally, so the answer above holds: phone and web reports alone give 14% higher (90% range: 22% lower to 66% higher).

The inspection estimate is slightly negative (12% lower odds of finding active rat signs, 90% range 76% lower to 35% higher), but the planned sensitivity checks sit near zero (-5% to +4%). It is not distinguishable from no effect.

The study can only detect large effects. 311 reports would need to fall at least about 26% beyond similar districts for a 50% chance of a clear result, and at least about 39% for an 80% chance. A modest real effect can't be ruled out.

- [Write-up](docs/writeup.md): results, checks and limits
- [Analysis plan](docs/analysis-plan.md), frozen at commit [`eee1eec`](https://github.com/amaisel/rats-vs-bins-nyc/commit/eee1eec0cefcc930b5b58f41559a022a11bd36f7) (called `plan-v3` in the docs), and the [deviations log](docs/deviations.md)
- [Independent reviews](docs/reviews/) of the plan, results and write-up
- `outputs/results.json`: every bin-effect estimate. `review/`: the independent recomputation code, kept as a record (its paths are hardcoded and most scripts need the raw files).
- [Expansion plan](docs/expansion-plan.md): a test across the next seven districts to get bins, written before their results exist

![Two maps of New York neighborhoods: rat reports rose in most between 2018-19 and 2022-23, then eased in some by 2025](outputs/maps/rat_reports_change.png)

An interactive version is in `outputs/maps/rat_reports_map.html`. The maps show reports, not rats, and are exploratory.

**Status:** the West Harlem analysis is finished. The seven-district test waits on the city's rollout, with a main result around 2029 at the earliest. The other maps in `outputs/maps` are older drafts and not ready to publish.

**Not a blind analysis.** Before the plan was frozen, earlier work had already downloaded this public data and looked at raw West Harlem numbers, including a simple comparison with the whole city (sightings down 22% against 23% citywide, June-November 2024 to 2026). It had also drawn draft neighborhood maps of changes from 2018-19 through 2025-26, and the city's published 23% drop was known. The session that wrote the plan had not seen those maps, and it wrote the plan before this study downloaded its own data. The early maps are in commit `35d993b`, which was added to git after the plan was frozen; the current study replaces them.

## Rerun

```bash
pip install -r requirements.txt
python3 -m pytest
python3 scripts/did.py            # estimates; rewrites outputs/results.json
```

`did.py` reads the committed panels in `data/derived` and `outputs/data_checks.json`, so it needs no download.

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
